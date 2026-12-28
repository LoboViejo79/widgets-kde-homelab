#!/usr/bin/env python3
"""Pruebas del lector y de los avisos contra un ProxMenux de mentira. No usa la red, KWallet ni tus preferencias.
Uso: python3 probar_datos.py"""
import importlib.util, json, os, subprocess, sys, tempfile, threading, time, types
from datetime import datetime
from pathlib import Path
sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI))
import servidor_falso as sf
tmp = tempfile.TemporaryDirectory(); base = Path(tmp.name)
spec = importlib.util.spec_from_file_location("datos", AQUI.parent / "paquete/contents/code/proxmenux_datos.py"); d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
fallas = 0
def ver(que, bien, detalle=""):
    global fallas; fallas += not bien; print(("bien  " if bien else "FALLA ") + que + (f"   {detalle}" if not bien else ""))

# ---------- horarios ----------
f = lambda t: datetime.fromtimestamp(t).strftime("%a %d/%m %H:%M") if t else None
dom = datetime(2026, 12, 27, 19, 30).timestamp()
for texto, prox, prev, leible in [("0 3 * * 4", (2026,12,31,3,0), (2026,12,24,3,0), "jue 03:00"), ("mon 04:00", (2026,12,28,4,0), (2026,12,21,4,0), "lun 04:00"), ("0 3 * * 0", (2027,1,3,3,0), (2026,12,27,3,0), "dom 03:00"),
        ("0 3 * * 7", (2027,1,3,3,0), (2026,12,27,3,0), "dom 03:00"), ("30 2 * * *", (2026,12,28,2,30), (2026,12,27,2,30), "todos los días 02:30"), ("04:15", (2026,12,28,4,15), (2026,12,27,4,15), "todos los días 04:15"),
        ("mon..fri 21:00", (2026,12,28,21,0), (2026,12,25,21,0), "lun, mar, mié, jue, vie 21:00"), ("0 5 1 * *", (2027,1,1,5,0), (2026,12,1,5,0), "0 5 1 * *"), ("*/15 * * * *", (2026,12,27,19,45), (2026,12,27,19,30), "*/15 * * * *"), ("0 3 * * 1-5", (2026,12,28,3,0), (2026,12,25,3,0), "lun, mar, mié, jue, vie 03:00")]:
    h = d.Horario(texto); a, b = h.proxima(dom), h.anterior(dom)
    ver(f"horario {texto}", a == datetime(*prox).timestamp() and b == datetime(*prev).timestamp() and h.leible() == leible, f"{f(a)} {f(b)} {h.leible()}")
for malo in ("", "cualquiera", "61 3 * * 1", "* * *", "mon", "0 3 * * x"): ver(f"horario inválido {malo!r} no rompe", d.crear_horario(malo) is None)
ver("formatos", [d.tamano(26_693_000_000), d.tamano(0), d.duracion(16.13 * 3600), d.duracion(172800), d.duracion(30), d.tardanza(92)] == ["24.86 GB", "0 B", "16h 7m", "2d", "< 1 min", "1 min 32 s"], str([d.tamano(26_693_000_000), d.tamano(0), d.duracion(16.13 * 3600), d.duracion(172800), d.duracion(30), d.tardanza(92)]))

# ---------- lectura y avisos ----------
enviados, llave = [], {"t": sf.VALIDOS[0]}
def falsa_clave():
    if not llave["t"]: raise d.Falla("clave", "Falta el token")
    return llave["t"]
d.leer_token = falsa_clave
d.notificar = lambda titulo, texto, grave=False: (enviados.append((titulo, texto, grave)), True)[1]
servidor = None
def empezar(caso="normal"):
    global servidor, mundo
    if servidor: servidor.shutdown(); servidor.server_close()
    mundo = sf.mundo_del_caso(caso, d.Horario); servidor = sf.arrancar(mundo); threading.Thread(target=servidor.serve_forever, daemon=True).start()
    d.PANEL = f"http://127.0.0.1:{servidor.server_port}"; lugar = Path(tempfile.mkdtemp(dir=base))
    d.MARCHA, d.PREFERENCIAS, d.MEMORIA = lugar / "marcha", lugar / "pref.json", lugar / "mem.json"; enviados.clear()
def leer(): return d.leer(forzar=True)
def eq(r, i): return next(e for e in r["equipos"] if e["id"] == i)
def retroceder(h):  # hace de cuenta que el widget se usa desde hace h horas
    m = json.loads(d.MEMORIA.read_text()); m["desde"] = time.time() - h * 3600; d.MEMORIA.write_text(json.dumps(m))
def horario_en(minutos, v=109):  # la copia semanal de v tocaba hace tantos minutos
    t = datetime.fromtimestamp(time.time() - minutos * 60); viejo = mundo.responder
    cron = f"{t.minute} {t.hour} * * {t.isoweekday() % 7}"
    mundo.responder = lambda c: {"enabled": True, "backup": True, "cron": cron, "backup_storage": "copias-lxc"} if c == f"/api/vms/{v}/schedule" else viejo(c)
    return t.replace(second=0, microsecond=0).timestamp()

empezar(); r = leer()
ver("lee los 12 equipos", r["ok"] and len(r["equipos"]) == 12 and r["nodo"] == "pve")
ver("valores con el formato de ProxMenux", (eq(r, 100)["clase"], eq(r, 100)["memoria"], eq(r, 100)["red_texto"][1], eq(r, 101)["encendido_texto"], eq(r, 110)["actualizaciones"]) == ("vm", 87.1, "24.87 GB", "16h 6m", 71), str(eq(r, 100)))
ver("todas las copias al día", all(e["copia"]["situacion"] == "al_dia" and e["copia"]["cantidad"] == 4 for e in r["equipos"]))
ver("horarios de Proxmox y de ProxMenux", (eq(r, 100)["copia"]["quien"], eq(r, 100)["copia"]["horario"], eq(r, 109)["copia"]["quien"], eq(r, 109)["copia"]["horario"]) == ("Proxmox", "dom 05:00", "ProxMenux", "mié 04:15"))
ver("la primera vez no avisa de copias viejas", not enviados, str(enviados))
n = len(mundo.pedidos); a = [threading.Thread(target=d.leer) for _ in range(3)]; [t.start() for t in a]; [t.join() for t in a]
ver("tres pantallas, ninguna consulta de más", len(mundo.pedidos) == n)

empezar(); leer(); p = horario_en(2); mundo.tarea(109, p + 3); r = leer()
ver("copia en curso", eq(r, 109)["copia"]["situacion"] == "copiando" and not enviados, str(enviados))
mundo.tarea(109, p + 3, p + 95); mundo.archivo(109, p + 3); retroceder(1); leer()
ver("avisa al terminar la programada", len(enviados) == 1 and enviados[0][0] == "Copia lista: nube (109)" and "programada" in enviados[0][1] and "1 min 32 s" in enviados[0][1] and not enviados[0][2], str(enviados))
[leer() for _ in range(3)]; ver("no repite el aviso", len(enviados) == 1)

empezar(); leer(); retroceder(1); q = time.time() - 300; mundo.tarea(103, q, q + 60); mundo.archivo(103, q); leer()
ver("la copia a mano no avisa si no se tildó", not enviados, str(enviados))
d.guardar_json(d.PREFERENCIAS, d.preferencias({"avisos": {"manuales": True, "inicio": True}})); leer()
ver("y avisa cuando se tilda", len(enviados) == 1 and "manual" in enviados[0][1], str(enviados))
mundo.tarea(104, time.time() - 20); leer(); leer()
ver("avisa el comienzo una vez", len(enviados) == 2 and enviados[1][0].startswith("Empezó la copia de seguridad (104)"), str(enviados))

empezar(); leer(); retroceder(1); p = horario_en(10); mundo.tarea(109, p + 3, p + 40, "job errors"); r = leer(); leer()
ver("avisa la falla con el motivo", len(enviados) == 1 and enviados[0][2] and "no space left" in enviados[0][1] and eq(r, 109)["copia"]["situacion"] == "fallo", str(enviados))

empezar(); leer(); retroceder(24 * 8); p = horario_en(180)
mundo.tareas = []; mundo.copias = [c for c in mundo.copias if c["vmid"] != "109" or c["timestamp"] < p - 300]
d.guardar_json(d.PREFERENCIAS, d.preferencias({"avisos": {"fin": False}})); r = leer(); antes = len(enviados)
c = json.loads((d.MARCHA / "lectura.json").read_text()); c["sospechas"] = {k: v - 300 for k, v in c["sospechas"].items()}; (d.MARCHA / "lectura.json").write_text(json.dumps(c)); leer(); leer()
ver("avisa si no se hizo, tras confirmarlo", antes == 0 and len(enviados) == 1 and enviados[0][0] == "No se hizo la copia de nube (109)" and enviados[0][2] and eq(r, 109)["copia"]["situacion"] == "atrasada", str((antes, enviados, eq(r, 109)["copia"])))

empezar(); leer(); retroceder(24 * 8); mundo.tareas = []; leer(); leer()
ver("PC apagada una semana: un solo aviso con todas", len(enviados) == 1 and enviados[0][0].startswith("Se hicieron 1") and "fotos (111)" in enviados[0][1], str(enviados))

empezar(); leer(); retroceder(1); real, d.notificar = d.notificar, lambda *a, **k: False; p = horario_en(5); mundo.tarea(109, p, p + 60); mundo.archivo(109, p); leer(); d.notificar = real; leer()
ver("si el aviso no salió, lo reintenta", len(enviados) == 1, str(enviados))

empezar(); mundo.rechaza = True; r = d.leer(); c = json.loads((d.MARCHA / "lectura.json").read_text()); c["intento"] = 0; (d.MARCHA / "lectura.json").write_text(json.dumps(c)); n = len(mundo.pedidos); r2 = d.leer()
ver("token rechazado: no insiste", r["falla"]["clase"] == r2["falla"]["clase"] == "rechazo" and n == len(mundo.pedidos), str(r2["falla"]))
mundo.rechaza = False; ver("y se recupera a pedido", leer()["ok"])
llave["t"] = ""; r = leer(); ver("sin token lo dice, conserva lo leído", r["falla"]["clase"] == "clave" and len(r["equipos"]) == 12); llave["t"] = sf.VALIDOS[0]
servidor.shutdown(); servidor.server_close(); r = leer(); ver("servidor apagado: lo dice y conserva lo leído", r["falla"]["clase"] == "red" and len(r["equipos"]) == 12); servidor = None
empezar("detenido"); r = leer(); ver("equipo detenido", not eq(r, 108)["anda"] and eq(r, 108)["encendido_texto"] == "—")
todo = "".join(p.read_text() for p in base.rglob("*.json")); ver("el token no queda en ningún archivo", sf.VALIDOS[0] not in todo and "firma" not in todo)

# ---------- configuración ----------
casos = {"192.168.1.10": "http://192.168.1.10:8008", " pve.lan ": "http://pve.lan:8008", "192.168.1.10:9000/": "http://192.168.1.10:9000", "https://proxmenux.ejemplo.com/": "https://proxmenux.ejemplo.com",
         "http://pve:8008/#/x": "http://pve:8008", "": "", "ftp://pve": "", "file:///etc/passwd": "", "http://a:b@pve": "", "dos palabras": "", "pve:puerto": ""}
ver("ordena la dirección", all(d.ordenar_direccion(k) == v for k, v in casos.items()), str({k: d.ordenar_direccion(k) for k in casos}))
lugar = Path(tempfile.mkdtemp(dir=base)); d.PANEL, d.SERVIDOR, d.MARCHA, d.PREFERENCIAS, d.MEMORIA = "", lugar / "servidor.json", lugar / "marcha", lugar / "pref.json", lugar / "mem.json"
r = leer(); ver("sin dirección pide configurar", r["falla"] == {"clase": "clave", "mensaje": "Falta la dirección de ProxMenux."} and r["panel"] == "", str(r["falla"]))
mundo = sf.mundo_del_caso("normal", d.Horario); servidor = sf.arrancar(mundo); threading.Thread(target=servidor.serve_forever, daemon=True).start()
def configurar(direccion, token):   # hace de kdialog y de secret-tool
    d.PANEL, guardado, carteles = "", [], []
    def correr(orden, **k):
        if orden[0] == "secret-tool": guardado.append((orden, k["input"]))
        elif "--inputbox" in orden: return subprocess.CompletedProcess(orden, 0, direccion + "\n", "")
        elif "--password" in orden: return subprocess.CompletedProcess(orden, 0, token + "\n", "")
        else: carteles.append(orden[3])
        return subprocess.CompletedProcess(orden, 0, "", "")
    d.subprocess = types.SimpleNamespace(run=correr); sys.stdin = open(os.devnull)
    try: codigo = d.configurar()
    finally: d.subprocess = subprocess; d.PANEL = ""
    return codigo, guardado, carteles
aca = f"127.0.0.1:{servidor.server_port}"
for que, dir_, tok in [("un texto cualquiera", aca, "hola"), ("un token de administrador", aca, sf.token("full_admin")), ("un token inválido", aca, sf.token(dias=3)), ("una dirección mala", "ftp://x", sf.VALIDOS[0])]:
    c, g, _ = configurar(dir_, tok); ver("configurar rechaza " + que, c == 1 and not g and not d.SERVIDOR.exists())
c, g, _ = configurar(aca, "Authorization: Bearer " + sf.VALIDOS[0]); ver("configurar guarda dirección y token", c == 0 and g[0][1] == sf.VALIDOS[0] and sf.VALIDOS[0] not in str(g[0][0]) and json.loads(d.SERVIDOR.read_text()) == {"direccion": "http://" + aca}, str((c, g)))
r = leer(); ver("y con eso lee", r["ok"] and r["panel"] == "http://" + aca, str(r["falla"]))

# ---------- preferencias ----------
p = d.preferencias({"columnas": ["cpu", "inventada"], "orden": {"columna": "x", "sentido": "y"}, "avisos": {"fin": 0, "otro": 1}, "raro": 1})
ver("preferencias inválidas se limpian", p == {"columnas": ["nombre", "cpu"], "orden": {"columna": "", "sentido": "asc"}, "avisos": {"fin": False, "fallo": True, "falta": True, "inicio": False, "manuales": False}}, str(p))
ver("permiso del token", d.contenido_token(sf.token("full_admin"))["scope"] == "full_admin" and d.contenido_token("basura") == {})
servidor.shutdown(); print(f"\n{fallas} fallas"); sys.exit(bool(fallas))
