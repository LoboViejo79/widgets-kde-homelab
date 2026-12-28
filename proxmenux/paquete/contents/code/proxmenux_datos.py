#!/usr/bin/env python3
"""Lee ProxMenux Monitor y entrega, en JSON, lo que dibuja el widget de Plasma. También manda los avisos de copias.

  proxmenux_datos.py leer [--forzar]    datos de VM, LXC y copias
  proxmenux_datos.py preferir JSON      guarda columnas, orden y avisos elegidos
  proxmenux_datos.py configurar         pregunta la dirección y el token de solo lectura, y los guarda
  proxmenux_datos.py probar-aviso       manda un aviso de ejemplo

Sólo consulta: no puede cambiar nada en Proxmox. Hay un widget por pantalla y todos comparten la misma
lectura, así el servidor recibe una sola consulta y cada copia genera un solo aviso.
"""
import argparse
import base64
import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

PANEL = os.environ.get("PROXMENUX_PANEL", "")    # vacío: la dirección guardada con «configurar»
NOMBRE = "io.github.loboviejo79.proxmenux"
LLAVERO = ["servicio", "widget-kde-proxmenux"]
CASA = Path.home()
MARCHA = Path(os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}") / NOMBRE
PREFERENCIAS = Path(os.environ.get("XDG_CONFIG_HOME") or CASA / ".config") / f"{NOMBRE}.json"
SERVIDOR = PREFERENCIAS.with_name(f"{NOMBRE}-servidor.json")
MEMORIA = Path(os.environ.get("XDG_STATE_HOME") or CASA / ".local/state") / f"{NOMBRE}.json"

COLUMNAS = ["nombre", "tipo", "estado", "etiquetas", "ip", "encendido", "cpu", "memoria", "disco", "red", "es", "actualizaciones", "copia"]
DE_FABRICA = {
    "columnas": [c for c in COLUMNAS if c not in ("etiquetas", "es")],
    "orden": {"columna": "", "sentido": "asc"},
    "avisos": {"fin": True, "fallo": True, "falta": True, "inicio": False, "manuales": False},
}
# Segundos que vale cada lectura antes de volver a pedirla.
VIGENCIA = {"equipos": 8, "tareas": 30, "archivos": 300, "horarios": 600}
MARGEN = 3600          # una copia que empieza hasta una hora después de su horario es la programada
TOLERANCIA = 5400      # sin copia una hora y media después del horario: se avisa que falta
DIAS = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"]
INGLES = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"]


class Falla(Exception):
    """Problema que se le muestra a la persona. `clase` le dice al widget qué ofrecer."""
    def __init__(self, clase, mensaje):
        super().__init__(mensaje)
        self.clase = clase


# ---------- archivos propios ----------
def leer_json(ruta, vacio):
    try:
        d = json.loads(ruta.read_text())
        return d if isinstance(d, type(vacio)) else vacio
    except (OSError, ValueError):
        return vacio


def guardar_json(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    nuevo = ruta.with_name(ruta.name + ".nuevo")
    nuevo.write_text(json.dumps(datos, ensure_ascii=False))
    nuevo.chmod(0o600)
    nuevo.replace(ruta)


def preferencias(cambios=None):
    """Lo guardado, completado con lo de fábrica. Lo que no se reconoce se descarta."""
    guardado = leer_json(PREFERENCIAS, {})
    for k, v in (cambios or {}).items():
        if k == "avisos" and isinstance(v, dict):
            guardado["avisos"] = {**(guardado.get("avisos") or {}), **v}
        elif k in DE_FABRICA:
            guardado[k] = v
    cols = guardado.get("columnas")
    cols = [c for c in COLUMNAS if c in cols] if isinstance(cols, list) else list(DE_FABRICA["columnas"])
    if "nombre" not in cols and "tipo" not in cols:   # igual que ProxMenux: uno de los dos queda siempre
        cols.insert(0, "nombre")
    o = guardado.get("orden") if isinstance(guardado.get("orden"), dict) else {}
    a = guardado.get("avisos") if isinstance(guardado.get("avisos"), dict) else {}
    return {
        "columnas": cols,
        "orden": {"columna": o.get("columna") if o.get("columna") in COLUMNAS else "", "sentido": "desc" if o.get("sentido") == "desc" else "asc"},
        "avisos": {k: bool(a.get(k, v)) for k, v in DE_FABRICA["avisos"].items()},
    }


# ---------- conexión ----------
def panel():
    direccion = PANEL or leer_json(SERVIDOR, {}).get("direccion", "")
    if not direccion:
        raise Falla("clave", "Falta la dirección de ProxMenux.")
    return direccion


def ordenar_direccion(texto):
    """Completa «192.168.1.10» como http://192.168.1.10:8008. Devuelve "" si no es una dirección."""
    texto = texto.strip()
    if "://" not in texto:
        texto = "http://" + texto
        if not re.search(r":\d+/?$", texto):
            texto = texto.rstrip("/") + ":8008"
    try:
        p = urlsplit(texto)
        p.port   # un puerto inválido salta acá
    except ValueError:
        return ""
    if p.scheme not in ("http", "https") or not re.fullmatch(r"[\w.\-:]+", p.hostname or "") or p.username:
        return ""
    return f"{p.scheme}://{p.netloc}"


def leer_token():
    try:
        r = subprocess.run(["secret-tool", "lookup", *LLAVERO], capture_output=True, text=True, timeout=8)
    except FileNotFoundError:
        raise Falla("programa", "Falta el programa secret-tool (paquete libsecret).")
    except subprocess.TimeoutExpired:
        raise Falla("espera", "KWallet no respondió. ¿Está abierta la cartera?")
    if not r.stdout.strip():
        raise Falla("clave", "Falta el token de solo lectura de ProxMenux.")
    return r.stdout.strip()


def contenido_token(token):
    """Permiso y vencimiento que el propio token declara. No verifica la firma: eso lo hace ProxMenux."""
    try:
        parte = token.split(".")[1]
        d = json.loads(base64.urlsafe_b64decode(parte + "=" * (-len(parte) % 4)))
        return d if isinstance(d, dict) else {}
    except (IndexError, ValueError):
        return {}


class SinDesvios(HTTPRedirectHandler):
    """El token no se manda a otra dirección aunque el servidor lo pida."""
    def redirect_request(self, *a, **k):
        return None


def pedir(camino, token, espera=15):
    abrir, base = build_opener(ProxyHandler({}), SinDesvios), panel()
    try:
        with abrir.open(Request(base + camino, headers={"Authorization": "Bearer " + token, "Accept": "application/json"}), timeout=espera) as r:
            texto = r.read(30_000_000).decode("utf-8", "replace")
            return json.loads(texto) if "json" in r.headers.get("Content-Type", "") else texto
    except HTTPError as e:
        if e.code == 401:
            raise Falla("rechazo", "ProxMenux rechazó el token: venció o fue revocado.")
        if e.code == 403:
            raise Falla("rechazo", "El usuario de ese token no tiene permiso para ver esta parte de ProxMenux.")
        raise Falla("servidor", f"ProxMenux respondió con el error {e.code}.")
    except (URLError, TimeoutError, OSError):
        raise Falla("red", "No se pudo conectar con ProxMenux. ¿Está encendido el servidor?")
    except ValueError:
        raise Falla("servidor", "ProxMenux entregó una respuesta que no se entiende.")


# ---------- horarios ----------
def _campo(texto, desde, hasta, nombres=()):
    """Un campo de cron o de Proxmox: 3 · 1,4 · 1-5 · mon..fri · */2 · *"""
    valores = set()
    for parte in texto.lower().split(","):
        parte, _, paso = parte.partition("/")
        paso = int(paso) if paso else 1
        def numero(x):
            return nombres.index(x[:3]) if x[:3] in nombres else int(x)
        if parte == "*":
            a, b = desde, hasta
        elif re.search(r"\.\.|(?<=\w)-", parte):
            a, b = (numero(x) for x in re.split(r"\.\.|-", parte, maxsplit=1))
        else:
            a = numero(parte)
            b = hasta if "/" in texto and paso > 1 else a
        if paso < 1 or not (desde <= a <= hasta and desde <= b <= hasta):
            raise ValueError(texto)
        valores.update(range(a, b + 1, paso) if a <= b else [*range(a, hasta + 1, paso), *range(desde, b + 1, paso)])
    return valores


class Horario:
    """Cuándo toca una copia. Entiende cron (ProxMenux) y los horarios semanales y diarios de Proxmox."""
    def __init__(self, texto):
        self.texto = " ".join(str(texto).split())
        p = self.texto.split()
        self.dia_mes = self.mes = None
        if len(p) == 5:
            self.minutos, self.horas = _campo(p[0], 0, 59), _campo(p[1], 0, 23)
            self.dia_mes = None if p[2].startswith("*") and "/" not in p[2] else _campo(p[2], 1, 31)
            self.mes = None if p[3] == "*" else _campo(p[3], 1, 12)
            self.dia_sem = None if p[4] == "*" else {d % 7 for d in _campo(p[4], 0, 7, INGLES)}
        else:
            if self.texto == "daily":
                p = ["00:00"]
            if not 1 <= len(p) <= 2 or ":" not in p[-1]:
                raise ValueError(texto)
            h, _, m = p[-1].partition(":")
            self.horas, self.minutos = _campo(h, 0, 23), _campo(m, 0, 59)
            self.dia_sem = {d % 7 for d in _campo(p[0], 0, 6, INGLES)} if len(p) == 2 else None

    def _toca(self, dia):
        if self.mes and dia.month not in self.mes:
            return False
        semana = self.dia_sem is None or dia.isoweekday() % 7 in self.dia_sem
        if self.dia_mes is None:
            return semana
        # Regla de cron: con los dos campos puestos, alcanza con que se cumpla uno.
        return dia.day in self.dia_mes or (self.dia_sem is not None and semana)

    def _buscar(self, cuando, sentido):
        base = datetime.fromtimestamp(cuando)
        for n in range(0, 800):
            dia = base + timedelta(days=sentido * n)
            if not self._toca(dia):
                continue
            for h in sorted(self.horas, reverse=sentido < 0):
                for m in sorted(self.minutos, reverse=sentido < 0):
                    t = dia.replace(hour=h, minute=m, second=0, microsecond=0).timestamp()
                    if (t > cuando) if sentido > 0 else (t <= cuando):
                        return t
        return None

    def proxima(self, cuando):
        return self._buscar(cuando, 1)

    def anterior(self, cuando):
        return self._buscar(cuando, -1)

    def leible(self):
        if len(self.horas) > 3 or len(self.minutos) > 1 or self.dia_mes or self.mes:
            return self.texto
        horas = " y ".join(f"{h:02}:{min(self.minutos):02}" for h in sorted(self.horas))
        if self.dia_sem is None or len(self.dia_sem) == 7:
            return "todos los días " + horas
        return ", ".join(DIAS[d] for d in sorted(self.dia_sem, key=lambda d: d or 7)) + " " + horas


def crear_horario(texto):
    try:
        return Horario(texto) if texto else None
    except (ValueError, IndexError):
        return None


# ---------- textos ----------
def tamano(b, decimales=2):
    b = float(b or 0)
    for u in ("B", "KB", "MB", "GB", "TB", "PB"):
        if b < 1024 or u == "PB":
            t = f"{b:.{decimales}f}"
            return (t.rstrip("0").rstrip(".") if "." in t else t) + " " + u
        b /= 1024


def duracion(s):
    s = int(s or 0)
    d, h, m = s // 86400, s % 86400 // 3600, s % 3600 // 60
    if d:
        return f"{d}d {h}h" if h else f"{d}d"
    if h:
        return f"{h}h {m}m"
    return f"{m}m" if m else "< 1 min"


def tardanza(s):
    s = int(max(0, s))
    return f"{s} s" if s < 60 else f"{s // 60} min {s % 60} s" if s < 3600 else f"{s // 3600} h {s % 3600 // 60} min"


# ---------- lecturas ----------
def leer_tareas(token):
    """Copias (vzdump) que figuran en la lista de tareas de Proxmox."""
    tareas = []
    for e in (pedir("/api/events?limit=500", token) or {}).get("events", []):
        if e.get("type") != "vzdump":
            continue
        partes = str(e.get("upid", "")).split(":")
        try:
            inicio = int(partes[4], 16)      # la hora exacta viene dentro del identificador
        except (IndexError, ValueError):
            continue
        fin, estado = None, str(e.get("status") or "")
        try:
            largo = datetime.fromisoformat(e["endtime"]) - datetime.fromisoformat(e["starttime"])
            fin = inicio + int(largo.total_seconds())
        except (KeyError, ValueError):
            pass
        corre = fin is None
        bien = not corre and (estado == "OK" or estado.upper().startswith("WARNINGS"))
        tareas.append({"upid": e["upid"], "vmid": str(e.get("vmid") or ""), "inicio": inicio, "fin": fin, "corre": corre, "bien": bien, "estado": estado})
    return tareas


def leer_archivos(token):
    copias = {}
    r = pedir("/api/backups", token, 25)
    if not isinstance(r, dict) or r.get("error"):
        raise Falla("servidor", "ProxMenux no pudo listar las copias.")
    for b in r.get("backups", []):
        if b.get("vmid") and b.get("timestamp"):
            copias.setdefault(str(b["vmid"]), []).append({"cuando": int(b["timestamp"]), "bytes": b.get("size") or 0, "donde": b.get("storage", "")})
    for lista in copias.values():
        lista.sort(key=lambda c: -c["cuando"])
    return copias


def leer_horarios(token, equipos):
    """Horario de copia de cada equipo: las tareas de Proxmox y las de la pestaña Actualiz. de ProxMenux."""
    horarios = {}
    for t in (pedir("/api/vm-backup-jobs", token, 25) or {}).get("jobs", []):
        if str(t.get("enabled", 1)) not in ("1", "True", "true"):
            continue
        fuera = str(t.get("exclude") or "").split(",")
        ids = [str(e["vmid"]) for e in equipos if str(e["vmid"]) not in fuera] if str(t.get("all", 0)) in ("1", "True") else str(t.get("vmid") or "").split(",")
        for v in filter(None, ids):
            horarios.setdefault(v, []).append({"texto": t.get("schedule") or "", "quien": "Proxmox", "donde": t.get("storage", "")})
    lxc = [str(e["vmid"]) for e in equipos if e.get("type") == "lxc"]
    with ThreadPoolExecutor(4) as grupo:
        for v, s in zip(lxc, grupo.map(lambda v: pedir(f"/api/vms/{v}/schedule", token), lxc)):
            if isinstance(s, dict) and s.get("enabled") and s.get("backup") and s.get("cron"):
                horarios.setdefault(v, []).append({"texto": s["cron"], "quien": "ProxMenux", "donde": s.get("backup_storage", "")})
    return horarios


def refrescar(cache, token, forzar=False):
    """Renueva sólo lo que venció. Lo liviano y lo pesado tienen ritmos distintos."""
    ahora, hora = time.time(), cache.setdefault("hora", {})
    def vencido(que, plazo=None):
        return forzar or ahora - hora.get(que, 0) >= (plazo or VIGENCIA[que])
    corria = any(t["corre"] for t in cache.get("tareas", []))
    pedidos = {"equipos": lambda: pedir("/api/vms", token)}
    if vencido("tareas", 12 if corria else None):
        pedidos["tareas"] = lambda: leer_tareas(token)
    with ThreadPoolExecutor(2) as grupo:
        futuros = {k: grupo.submit(f) for k, f in pedidos.items()}
        nuevos = {k: f.result() for k, f in futuros.items()}
    if not isinstance(nuevos["equipos"], list) or not nuevos["equipos"]:
        raise Falla("servidor", "ProxMenux no entregó la lista de equipos.")
    termino = corria and "tareas" in nuevos and {t["upid"] for t in cache["tareas"] if t["corre"]} - {t["upid"] for t in nuevos["tareas"] if t["corre"]}
    cache.update(nuevos)
    hora.update({k: ahora for k in nuevos})
    if vencido("horarios"):
        cache["horarios"] = leer_horarios(token, cache["equipos"])
        hora["horarios"] = ahora
    if vencido("archivos") or termino:
        cache["archivos"] = leer_archivos(token)
        hora["archivos"] = ahora


# ---------- avisos ----------
def notificar(titulo, texto, grave=False):
    icono = Path(__file__).resolve().parent.parent / "ui" / "logo.svg"
    orden = ["notify-send", "-a", "ProxMenux", "-i", str(icono), "-u", "critical" if grave else "normal", "--", titulo, texto]
    try:
        return subprocess.run(orden, capture_output=True, timeout=8).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def motivo(token, tarea, vmid):
    """La explicación que dejó Proxmox en el registro de la tarea."""
    try:
        texto = pedir("/api/task-log/" + tarea["upid"], token)
    except Falla:
        texto = ""
    m = re.search(rf"ERROR: Backup of VM {vmid} failed - (.+)", texto) if isinstance(texto, str) else None
    return (m.group(1) if m else tarea["estado"] or "Proxmox no dio más detalles").strip()[:200]


def pendientes(cache, memoria, prefs, ahora, token=None):
    """Avisos que corresponden ahora: lista de (claves, título, texto, grave). No los manda."""
    desde, dichos = memoria["desde"], memoria["dichos"]
    avisos, elegidos = [], prefs["avisos"]
    nombres = {str(e["vmid"]): e.get("name", "") for e in cache["equipos"]}
    tareas = [t for t in cache.get("tareas", []) if t["vmid"]]

    def programada(v, inicio):
        for h in cache.get("horarios", {}).get(v, []):
            hr = crear_horario(h["texto"])
            previo = hr and hr.anterior(inicio + 300)
            if previo and inicio - previo <= MARGEN:
                return True
        return False

    def dicho(clave_v, inicio, tipo):
        """La tarea y su archivo pueden diferir en unos segundos: se los toma como la misma copia."""
        return any(k.startswith(f"{tipo}:{clave_v}:") and abs(int(k.rsplit(":", 1)[1]) - inicio) <= 180 for k in dichos)

    def quien(v):
        return f"{nombres.get(v) or 'Equipo'} ({v})"

    for t in tareas:
        v, inicio = t["vmid"], t["inicio"]
        if inicio < desde and (t["fin"] or ahora) < desde:
            continue
        prog = programada(v, inicio)
        cual = "programada" if prog else "manual"
        if t["corre"]:
            if elegidos["inicio"] and (prog or elegidos["manuales"]) and not dicho(v, inicio, "inicio"):
                avisos.append(([f"inicio:{v}:{inicio}"], f"Empezó la copia de {quien(v)}", f"Copia {cual}, desde las {datetime.fromtimestamp(inicio):%H:%M}.", False))
        elif not t["bien"] and elegidos["fallo"] and not dicho(v, inicio, "fin"):
            por = motivo(token, t, v) if token else t["estado"]
            avisos.append(([f"fin:{v}:{inicio}"], f"Falló la copia de {quien(v)}", f"Copia {cual} de las {datetime.fromtimestamp(inicio):%H:%M}. {por}", True))
    # Las copias buenas se confirman por su archivo: así también se cuentan las hechas con la PC apagada.
    buenas = []
    for v, lista in cache.get("archivos", {}).items():
        for c in lista:
            t = next((t for t in tareas if t["vmid"] == v and abs(t["inicio"] - c["cuando"]) <= 180), None)
            final = t["fin"] if t and t["fin"] else c["cuando"]
            if final < desde or (t and not t["bien"]) or dicho(v, c["cuando"], "fin"):
                continue
            prog = programada(v, t["inicio"] if t else c["cuando"])
            if elegidos["fin"] and (prog or elegidos["manuales"]):
                buenas.append((c["cuando"], v, c, t, prog))
    buenas.sort(key=lambda b: b[0])
    if len(buenas) > 3:
        lineas = [f"{quien(v)}: {datetime.fromtimestamp(q):%d/%m %H:%M}" for q, v, *_ in buenas]
        avisos.append(([f"fin:{v}:{q}" for q, v, *_ in buenas], f"Se hicieron {len(buenas)} copias", "\n".join(lineas[:12]) + (f"\ny {len(lineas) - 12} más" if len(lineas) > 12 else ""), False))
    else:
        for q, v, c, t, prog in buenas:
            tardo = f" en {tardanza(t['fin'] - t['inicio'])}" if t and t["fin"] else ""
            avisos.append(([f"fin:{v}:{q}"], f"Copia lista: {quien(v)}",
                           f"Copia {'programada' if prog else 'manual'} del {datetime.fromtimestamp(q):%d/%m a las %H:%M}. {tamano(c['bytes'])}{tardo}, en {c['donde']}.", False))
    # Horarios que pasaron sin dejar copia.
    if elegidos["falta"]:
        for v in nombres:
            p = atrasada(cache, v, ahora)
            if p and p >= desde and not dicho(v, p, "falta") and not any(k.startswith(f"fin:{v}:") and p - 300 <= int(k.rsplit(":", 1)[1]) for k in dichos):
                if any(f"fin:{v}:" in c for a in avisos for c in a[0]):
                    continue   # ya se avisa que esa copia falló
                avisos.append(([f"falta:{v}:{int(p)}"], f"No se hizo la copia de {quien(v)}", f"Estaba programada para el {datetime.fromtimestamp(p):%d/%m a las %H:%M} y no hay archivo de copia.", True))
    return avisos


def atrasada(cache, v, ahora):
    """Horario más reciente que venció sin dejar copia, o None."""
    if any(t["corre"] and t["vmid"] == v for t in cache.get("tareas", [])):
        return None
    peor = None
    for h in cache.get("horarios", {}).get(v, []):
        hr = crear_horario(h["texto"])
        p = hr and hr.anterior(ahora - TOLERANCIA)
        ultima = (cache.get("archivos", {}).get(v) or [{"cuando": 0}])[0]["cuando"]
        if p and ultima < p - 300:
            peor = max(peor or 0, p)
    return peor


def avisar(cache, prefs, token):
    ahora, memoria = time.time(), leer_json(MEMORIA, {})
    if not isinstance(memoria.get("desde"), (int, float)) or not isinstance(memoria.get("dichos"), dict):
        memoria = {"desde": ahora, "dichos": {}}    # primera vez: no avisa sobre copias viejas
        guardar_json(MEMORIA, memoria)
    enviados, antes, sospechas = False, cache.get("sospechas", {}), {}
    lectura = cache.get("hora", {}).get("archivos", 0)
    for claves, titulo, texto, grave in pendientes(cache, memoria, prefs, ahora, token):
        if claves[0].startswith("falta:"):
            # Si un almacenamiento no responde, ProxMenux lo entrega vacío. Se confirma con una segunda lectura.
            sospechas[claves[0]] = antes.get(claves[0], lectura)
            if lectura - sospechas[claves[0]] < 60:
                continue
        if notificar(titulo, texto, grave):         # si no salió, se reintenta en la próxima lectura
            memoria["dichos"].update({c: ahora for c in claves})
            enviados = True
    cache["sospechas"] = sospechas
    if enviados:
        memoria["dichos"] = {k: v for k, v in memoria["dichos"].items() if ahora - v < 60 * 86400}
        # Lo ya olvidado queda antes de `desde`: no se vuelve a avisar.
        memoria["desde"] = max(memoria["desde"], ahora - 45 * 86400)
        guardar_json(MEMORIA, memoria)


# ---------- armado de la respuesta ----------
def porcentaje(a, b):
    return round(100 * a / b, 1) if b else 0


def actualizaciones(e):
    """El mismo conteo que la columna de ProxMenux: paquetes, aplicaciones e imágenes de Docker."""
    if e.get("type") != "lxc":
        return 0
    apps = [a for a in e.get("app_watches") or [] if not a.get("exclude_from_badge")]
    n = (e.get("update_check") or {}).get("count") or 0
    n += sum(1 for a in apps if a.get("update_via") != "docker" and a.get("update_available") is True)
    if any(a.get("helper_slug") == "docker" for a in e.get("app_watches") or []):
        return n + ((e.get("docker_inventory") or {}).get("update_count") or 0)
    return n + len({a.get("docker_image_reference") or a.get("id") for a in apps if a.get("update_via") == "docker" and a.get("docker_update_available") is True})


def armar(cache, ahora):
    equipos = []
    tope_red = max([1] + [max(e.get("netin") or 0, e.get("netout") or 0) for e in cache["equipos"]])
    tope_es = max([1] + [max(e.get("diskread") or 0, e.get("diskwrite") or 0) for e in cache["equipos"]])
    for e in sorted(cache["equipos"], key=lambda e: e["vmid"]):
        v, anda = str(e["vmid"]), e.get("status") == "running"
        archivos = cache.get("archivos", {}).get(v) or []
        horarios = [(h, crear_horario(h["texto"])) for h in cache.get("horarios", {}).get(v, [])]
        tareas = sorted((t for t in cache.get("tareas", []) if t["vmid"] == v), key=lambda t: -t["inicio"])
        proximas = sorted(p for p in (hr.proxima(ahora) for _, hr in horarios if hr) if p)
        ultima = archivos[0] if archivos else None
        corre = next((t for t in tareas if t["corre"]), None)
        fallo = tareas and not tareas[0]["corre"] and not tareas[0]["bien"] and (not ultima or ultima["cuando"] < tareas[0]["inicio"] - 180)
        if corre:
            situacion = "copiando"
        elif fallo:
            situacion = "fallo"
        elif not horarios:
            situacion = "sin_programar"
        elif atrasada(cache, v, ahora):
            situacion = "atrasada" if ultima else "sin_copia"
        else:
            situacion = "al_dia" if ultima else "espera"
        equipos.append({
            "id": e["vmid"], "nombre": e.get("name", ""), "notas": e.get("description", ""),
            "clase": "vm" if e.get("type") != "lxc" else "oci" if (e.get("update_check") or {}).get("is_oci_lxc") else "lxc",
            "anda": anda, "estado": e.get("status", ""),
            "etiquetas": [t for t in re.split(r"[;,\s]+", e.get("tags") or "") if t],
            "ip": e.get("ip") or "", "ips": e.get("ips") or [],
            "encendido": e.get("uptime") or 0, "encendido_texto": duracion(e.get("uptime")) if anda else "—",
            "cpu": round((e.get("cpu") or 0) * 100, 1),
            "memoria": porcentaje(e.get("mem") or 0, e.get("maxmem")), "memoria_texto": f"{tamano(e.get('mem'))} de {tamano(e.get('maxmem'))}",
            "disco": porcentaje(e.get("disk") or 0, e.get("maxdisk")), "disco_texto": f"{tamano(e.get('disk'))} de {tamano(e.get('maxdisk'))}",
            "red": [e.get("netin") or 0, e.get("netout") or 0], "red_texto": [tamano(e.get("netin")), tamano(e.get("netout"))],
            "red_barra": [(e.get("netin") or 0) / tope_red, (e.get("netout") or 0) / tope_red],
            "es": [e.get("diskread") or 0, e.get("diskwrite") or 0], "es_texto": [tamano(e.get("diskread")), tamano(e.get("diskwrite"))],
            "es_barra": [(e.get("diskread") or 0) / tope_es, (e.get("diskwrite") or 0) / tope_es],
            "actualizaciones": actualizaciones(e), "seguridad": (e.get("update_check") or {}).get("security_count") or 0,
            "copia": {
                "situacion": situacion, "ultima": ultima["cuando"] if ultima else 0, "ultima_tamano": tamano(ultima["bytes"]) if ultima else "",
                "donde": ultima["donde"] if ultima else (horarios[0][0]["donde"] if horarios else ""), "cantidad": len(archivos),
                "proxima": proximas[0] if proximas else 0, "horario": " · ".join(hr.leible() if hr else h["texto"] for h, hr in horarios),
                "quien": horarios[0][0]["quien"] if horarios else "", "desde": corre["inicio"] if corre else 0,
            },
        })
    return equipos


def leer(forzar=False):
    MARCHA.mkdir(parents=True, exist_ok=True, mode=0o700)
    prefs = preferencias()
    with open(MARCHA / "turno", "w") as turno:
        fcntl.flock(turno, fcntl.LOCK_EX)      # los widgets de las tres pantallas pasan de a uno
        cache, ahora = leer_json(MARCHA / "lectura.json", {}), time.time()
        reciente = 0 <= ahora - cache.get("intento", 0) < VIGENCIA["equipos"]
        if reciente and not forzar:
            falla = cache.get("falla")
        else:
            token, falla = "", None
            try:
                panel()
                token = leer_token()
                huella = hashlib.sha256(token.encode()).hexdigest()[:16]
                # Con un token rechazado no se insiste: ProxMenux puede bloquear la dirección de la PC.
                if cache.get("rechazado") == huella and not forzar:
                    raise Falla("rechazo", cache["falla"]["mensaje"])
                refrescar(cache, token, forzar)
                cache.pop("rechazado", None)
                cache["leido"] = time.time()
                cache["vence"] = contenido_token(token).get("exp") or 0
            except Falla as e:
                falla = {"clase": e.clase, "mensaje": str(e)}
                if e.clase == "rechazo":
                    cache["rechazado"] = huella
            cache.update(intento=time.time(), falla=falla)
            if not falla:
                avisar(cache, prefs, token)
            guardar_json(MARCHA / "lectura.json", cache)
    hay = bool(cache.get("equipos"))
    return {"ok": not falla, "falla": falla, "leido": cache.get("leido", 0) * 1000, "vence": cache.get("vence", 0),
            "nodo": cache["equipos"][0].get("node", "") if hay else "", "panel": PANEL or leer_json(SERVIDOR, {}).get("direccion", ""),
            "equipos": armar(cache, time.time()) if hay else [], "preferencias": prefs}


# ---------- dirección y token ----------
def configurar():
    """Pide la dirección y el token en ventanas de KDE, o en la terminal. Los prueba y recién entonces los guarda."""
    global PANEL
    def cartel(tipo, texto):
        subprocess.run(["kdialog", "--title", "ProxMenux", tipo, texto], capture_output=True)
    texto = ("Pegá el token de solo lectura de ProxMenux.\n\nSe crea en ProxMenux: Administración → Seguridad → Tokens API → Generar nuevo token, "
             "con el permiso «Solo lectura».")
    antes = leer_json(SERVIDOR, {}).get("direccion", "")
    pregunta = "Dirección de ProxMenux Monitor, por ejemplo 192.168.1.10"
    if sys.stdin.isatty():
        import getpass
        direccion = input(f"{pregunta}{f' [{antes}]' if antes else ''}: ") or antes
        token = getpass.getpass("Token de solo lectura (no se ve al pegar): ")
        cartel = lambda _tipo, t: print(t)
    else:
        r = subprocess.run(["kdialog", "--title", "ProxMenux", "--inputbox", pregunta + ":", antes], capture_output=True, text=True)
        if r.returncode:
            return 1
        direccion = r.stdout
        r = subprocess.run(["kdialog", "--title", "ProxMenux", "--password", texto], capture_output=True, text=True)
        if r.returncode:
            return 1
        token = r.stdout
    PANEL = ordenar_direccion(direccion)
    if not PANEL:
        cartel("--error", "Esa dirección no sirve. Tiene que ser como 192.168.1.10 o https://proxmenux.ejemplo.com")
        return 1
    token = re.sub(r"^\s*(Authorization:)?\s*(Bearer\s+)?|\s+", "", token, flags=re.I)
    if not re.fullmatch(r"[\w-]+\.[\w-]+\.[\w-]+", token):
        cartel("--error", "Eso no es un token de ProxMenux. Tiene tres partes separadas por puntos y empieza con «eyJ».")
        return 1
    if contenido_token(token).get("scope") != "read_only":
        cartel("--error", "Ese token tiene permiso de administrador: con él se podría apagar el servidor. No se guardó.\n\nRevocalo y generá otro con el permiso «Solo lectura».")
        return 1
    try:
        pedir("/api/vms", token)
    except Falla as e:
        cartel("--error", f"{e}\n\nNo se guardó.")
        return 1
    # Va por la entrada estándar: en la línea de órdenes lo vería cualquier programa.
    g = subprocess.run(["secret-tool", "store", "--label=Widget de ProxMenux (solo lectura)", *LLAVERO], input=token, text=True, capture_output=True)
    if g.returncode:
        cartel("--error", "KWallet no guardó el token. Abrí la cartera y probá de nuevo.")
        return 1
    guardar_json(SERVIDOR, {"direccion": PANEL})
    cartel("--msgbox", "Listo. El token quedó guardado en KWallet y el widget ya puede leer ProxMenux.")
    return 0


def principal():
    p = argparse.ArgumentParser()
    p.add_argument("orden", choices=["leer", "preferir", "configurar", "probar-aviso"])
    p.add_argument("valor", nargs="?", default="")
    p.add_argument("--forzar", action="store_true")
    a = p.parse_args()
    if a.orden == "configurar":
        return configurar()
    if a.orden == "probar-aviso":
        return 0 if notificar("Copia lista: ejemplo (109)", "Así se ve el aviso cuando termina una copia programada.") else 1
    if a.orden == "preferir":
        try:
            cambios = json.loads(a.valor)
        except ValueError:
            cambios = {}
        MARCHA.mkdir(parents=True, exist_ok=True, mode=0o700)
        with open(MARCHA / "turno-preferencias", "w") as turno:
            fcntl.flock(turno, fcntl.LOCK_EX)
            nuevas = preferencias(cambios if isinstance(cambios, dict) else {})
            guardar_json(PREFERENCIAS, nuevas)
        print(json.dumps({"preferencias": nuevas}, ensure_ascii=False, separators=(",", ":")))
        return 0
    print(json.dumps(leer(a.forzar), ensure_ascii=False, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(principal())
