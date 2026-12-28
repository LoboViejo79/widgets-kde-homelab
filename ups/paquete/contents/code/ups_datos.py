#!/usr/bin/env python3
"""Lee el monitoreo de la UPS en Grafana y entrega, en JSON, lo que el widget de Plasma dibuja.

Interpreta el mismo tablero que usa el sitio (tablero.json): consultas, textos, colores y umbrales
salen de ahí. Sólo lee. La contraseña se pide a KWallet en cada consulta y no se escribe en disco.

  ups_datos.py --pestana Ahora --rango 24h     entrega los datos
  ups_datos.py --configurar                    pregunta la dirección, el usuario y la contraseña
"""
import argparse
import base64
import json
import math
import os
import re
import ssl
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, ProxyHandler, Request, build_opener
from zoneinfo import ZoneInfo

AQUI = Path(__file__).resolve().parent
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "io.github.loboviejo79.ups.json"
LLAVERO = ["servicio", "widget-kde-ups"]
RANGOS = {"1h": 3600, "6h": 21600, "24h": 86400, "7d": 604800, "30d": 2592000}
# Pasos redondos: Prometheus rechaza duraciones con decimales, como 2m57.8s.
PASOS = [5, 15, 30, 60, 120, 300, 600, 900, 1800, 3600, 7200]
TEXTO, GRIS = "#ccccdc", "#6e7480"
RESUMEN = ["estado", "tension", "bateria", "aguanta"]  # se piden siempre, para la barra
DIAS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]


# La tensión cruza el límite muchas veces por día durante unos segundos. Sólo se avisa si se mantiene:
# fuera de los límites al menos el 80 % de los últimos 5 minutos. El mínimo descarta los 0 V de un corte.
def limites(tablero):
    """Tensión mínima y máxima normales: las escribe generar_tablero.py en la consulta del estado."""
    for q in tablero["spec"]["elements"]["estado"]["spec"]["data"]["spec"]["queries"]:
        m = re.search(r"max\(ups:input_voltage < (\d+) or ups:input_voltage > (\d+)\)", q["spec"]["query"]["spec"].get("expr", ""))
        if m:
            return int(m[1]), int(m[2])
    raise Falla("programa", "El tablero instalado no es compatible con el widget. Volvé a ejecutar instalar.sh.")


def fuera(bajo, alto):
    return f"ups:input_voltage < {bajo} or ups:input_voltage > {alto}"


def sostenida(bajo, alto):
    return (f"(quantile_over_time(0.2, ups:input_voltage[5m]) > {alto}) or "
            f"((quantile_over_time(0.8, ups:input_voltage[5m]) < {bajo}) and (min_over_time(ups:input_voltage[5m]) > {bajo // 2}))")


def avisos(bajo, alto):
    return f'(ALERTS{{alertstate="firing", alertname!="UPSTension"}} or (ALERTS{{alertstate="firing", alertname="UPSTension"}} and on() ({sostenida(bajo, alto)})))'


FIRMES = 'ALERTS{alertstate="firing"}'


class Falla(Exception):
    """Problema que se le muestra a la persona. `clase` le dice al widget si conviene reintentar."""
    def __init__(self, clase, mensaje):
        super().__init__(mensaje)
        self.clase = clase


# ---------- conexión ----------
def leer_config():
    try:
        c = json.loads(CONFIG.read_text())
        return {"direccion": c["direccion"], "usuario": c["usuario"], "ca": c.get("ca") or ""}
    except (OSError, ValueError, KeyError, TypeError):
        raise Falla("clave", "Falta configurar el widget. En una terminal, ejecutá: bash instalar.sh configurar")


def leer_clave():
    try:
        r = subprocess.run(["secret-tool", "lookup", *LLAVERO], capture_output=True, text=True, timeout=8)
    except FileNotFoundError:
        raise Falla("clave", "Falta el programa secret-tool (paquete libsecret).")
    except subprocess.TimeoutExpired:
        raise Falla("clave", "KWallet no respondió. ¿Está abierta la cartera?")
    clave = r.stdout.strip()
    if not clave:
        raise Falla("clave", "No encontré la contraseña en KWallet. En una terminal, ejecutá: bash instalar.sh configurar")
    return clave


class SinDesvios(HTTPRedirectHandler):
    """La contraseña no se manda a otra dirección aunque el servidor lo pida."""
    def redirect_request(self, *a, **k):
        return None


def abridor(config):
    # Con una CA propia sólo se confía en ella; si no hay, en las del sistema. Nunca se pasa por un proxy.
    try:
        seguro = ssl.create_default_context(cafile=config["ca"] or None)
    except OSError:
        raise Falla("clave", f"No pude leer el certificado {config['ca']}. En una terminal, ejecutá: bash instalar.sh configurar")
    return build_opener(ProxyHandler({}), SinDesvios, HTTPSHandler(context=seguro))


def cabeceras(config, clave):
    credencial = base64.b64encode(f"{config['usuario']}:{clave}".encode()).decode()
    return {"Content-Type": "application/json", "Authorization": "Basic " + credencial}


def pedir(web, config, clave, consultas, desde, hasta):
    cuerpo = json.dumps({"queries": consultas, "from": str(desde), "to": str(hasta)}).encode()
    pedido = Request(config["direccion"] + "/api/ds/query", cuerpo, cabeceras(config, clave))
    try:
        with web.open(pedido, timeout=12) as r:
            return json.load(r)["results"]
    except HTTPError as e:
        if e.code in (401, 403):
            raise Falla("rechazo", "Grafana rechazó el usuario o la contraseña. En una terminal, ejecutá: bash instalar.sh configurar")
        try:  # 400 y 207 traen resultados parciales: un panel con error no debe tapar a los demás
            return json.load(e)["results"]
        except (ValueError, KeyError):
            raise Falla("red", f"Grafana respondió con error {e.code}.")
    except (URLError, OSError) as e:
        if isinstance(getattr(e, "reason", e), ssl.SSLError):
            raise Falla("certificado", "El certificado del sitio no es de confianza. Revisá la CA con: bash instalar.sh configurar")
        raise Falla("red", f"No hay conexión con Grafana en {config['direccion']}.")


# ---------- formato ----------
def color(c):
    if not c or c == "text":
        return TEXTO
    m = re.fullmatch(r"rgba\((\d+), ?(\d+), ?(\d+), ?([\d.]+)\)", c)
    if m:  # QML usa #AARRGGBB
        return "#%02x%02x%02x%02x" % (round(float(m[4]) * 255), int(m[1]), int(m[2]), int(m[3]))
    return c


def numero(v, decimales=None):
    if decimales is None:
        return f"{v:.2f}".rstrip("0").rstrip(".") if v % 1 else str(int(v))
    # Medio hacia arriba, como el sitio: round() de Python lleva 228,5 a 228.
    paso = 10 ** decimales
    return f"{math.floor(v * paso + .5) / paso:.{decimales}f}"


def fecha(ms, formato, zona):
    d = datetime.fromtimestamp(ms / 1000, zona)
    piezas = {"ddd": DIAS[d.weekday()], "D": str(d.day), "M": str(d.month), "HH": f"{d.hour:02}", "mm": f"{d.minute:02}", "ss": f"{d.second:02}"}
    return re.sub(r"ddd|D|M|HH|mm|ss", lambda m: piezas[m[0]], formato)


def con_unidad(v, unidad, decimales, zona):
    """Devuelve (texto, unidad) por separado, porque la unidad se dibuja más chica."""
    unidad = unidad or ""
    if unidad.startswith("time:"):
        return fecha(v, unidad[5:], zona), ""
    if unidad == "bytes":
        for u in ("B", "KiB", "MiB", "GiB", "TiB"):
            if abs(v) < 1024 or u == "TiB":
                return numero(v, decimales), u
            v /= 1024
    sufijo = unidad[7:] if unidad.startswith("suffix:") else {"volt": "V", "percent": "%"}.get(unidad, "")
    return numero(v, decimales), sufijo


def buscar_nombre(campo, v):
    """Traduce un código con los «mappings» del tablero: (texto, color) o None."""
    clave = str(int(v)) if isinstance(v, float) and v.is_integer() else str(v)
    for m in campo.get("mappings", []):
        if m["type"] == "value" and clave in m["options"]:
            o = m["options"][clave]
            return o.get("text", clave), color(o.get("color"))
    return None


def por_umbral(pasos, v):
    elegido = TEXTO
    for p in pasos:
        if p["value"] is None or v >= p["value"]:
            elegido = color(p["color"])
    return elegido


def presentar(campo, v, zona):
    """Aplica nombres, umbrales y unidad de un campo a un valor."""
    if v is None:
        return {"texto": campo.get("noValue", "Sin datos"), "unidad": "", "color": GRIS, "vacio": True}
    nombre = buscar_nombre(campo, v)
    if nombre:
        return {"texto": nombre[0], "unidad": "", "color": nombre[1]}
    if isinstance(v, str):
        return {"texto": v, "unidad": "", "color": TEXTO}
    texto, unidad = con_unidad(v, campo.get("unit"), campo.get("decimals"), zona)
    modo = campo.get("color", {})
    tono = por_umbral(campo["thresholds"]["steps"], v) if modo.get("mode") == "thresholds" and "thresholds" in campo else color(modo.get("fixedColor"))
    return {"texto": texto, "unidad": unidad, "color": tono}


# ---------- lectura de respuestas ----------
def series(resultado):
    """Convierte las tablas de Grafana en [(nombre, etiquetas, tiempos, valores, paso_ms)]."""
    salida = []
    for marco in (resultado or {}).get("frames", []):
        campos, columnas = marco["schema"].get("fields", []), marco["data"].get("values", [])
        t = next((i for i, c in enumerate(campos) if c["type"] == "time"), None)
        tiempos = columnas[t] if t is not None and columnas else []
        paso = campos[t].get("config", {}).get("interval") if t is not None else None
        for i, c in enumerate(campos):
            if i != t and columnas:
                salida.append((c.get("config", {}).get("displayNameFromDS") or c["name"], c.get("labels") or {}, tiempos, columnas[i], paso))
    return salida


def ultimo(valores):
    return next((v for v in reversed(valores) if v is not None), None)


def campo_para(viz, nombre):
    """Opciones generales del panel más las específicas de ese campo."""
    conf = viz["spec"]["fieldConfig"]
    campo = dict(conf["defaults"], custom=dict(conf["defaults"].get("custom", {})))
    for r in conf["overrides"]:
        if r["matcher"]["options"] == nombre:
            for p in r["properties"]:
                if p["id"].startswith("custom."):
                    campo["custom"][p["id"][7:]] = p["value"]
                else:
                    campo[p["id"]] = p["value"]
    return campo


# ---------- un modelo por tipo de panel ----------
def m_stat(viz, res, ctx):
    opc, valores = viz["spec"]["options"], []
    for r in res:
        for nombre, _, _, v, _ in series(r):
            campo = campo_para(viz, nombre)
            if opc.get("textMode") == "name":
                valores.append({"texto": nombre, "unidad": "", "color": TEXTO, "nombre": ""})
            else:
                valores.append(presentar(campo, ultimo(v), ctx["zona"]) | {"nombre": nombre if opc.get("textMode") == "value_and_name" else ""})
    if not valores:
        valores = [presentar(campo_para(viz, ""), None, ctx["zona"]) | {"nombre": ""}]
    return {"tipo": "cifra", "valores": valores, "fondo": opc.get("colorMode") == "background_solid"}


def m_gauge(viz, res, ctx):
    campo, s = campo_para(viz, ""), series(res[0])
    v = ultimo(s[0][3]) if s else None
    pasos, minimo, maximo = campo["thresholds"]["steps"], campo["min"], campo["max"]
    bordes = [minimo if p["value"] is None else p["value"] for p in pasos] + [maximo]
    frac = lambda x: max(0, min(1, (x - minimo) / (maximo - minimo)))
    return {"tipo": "medidor", "valor": presentar(campo, v, ctx["zona"]), "fraccion": frac(v) if v is not None else 0,
            "franjas": [{"a": frac(bordes[i]), "b": frac(bordes[i + 1]), "color": color(p["color"])} for i, p in enumerate(pasos)]}


def m_canvas(viz, res, ctx):
    v = {n: ultimo(x) for r in res for n, _, _, x, _ in series(r)}
    ver = lambda n: presentar(campo_para(viz, n), v.get(n), ctx["zona"])
    def nodo(rotulo, icono, valor, estado, flujo=None, tono=None):
        d, s = ver(valor), ver(estado)
        return {"rotulo": rotulo, "icono": icono, "valor": d["texto"] + (" " if d["unidad"] == "V" else "") + d["unidad"], "situacion": s["texto"],
                "color": s["color"], "fluye": bool(v.get(flujo)) if flujo else False, "colorFlujo": ver(tono)["color"] if tono else GRIS}
    return {"tipo": "camino", "nodos": [nodo("Calle", "calle", "Tensión", "Calle", "Entra", "Calle"),
                                       nodo("UPS", "ups", "Carga", "Batería", "Sale", "Equipos"), nodo("Equipos", "equipos", "Salida", "Equipos")]}


def m_timeline(viz, res, ctx):
    renglones = []
    for nombre, _, t, v, paso in series(res[0]):
        campo, tramos, paso = campo_para(viz, nombre), [], paso or ctx["paso"]
        for ti, vi in zip(t, v):
            if vi is None:
                continue
            fin = min(ti + paso, ctx["hasta"])
            if tramos and tramos[-1]["v"] == vi and ti - tramos[-1]["b"] < paso * .6:
                tramos[-1]["b"] = fin
            else:
                if tramos and ti - tramos[-1]["b"] < paso * .6:
                    tramos[-1]["b"] = ti
                p = presentar(campo, vi, ctx["zona"])
                tramos.append({"a": ti, "b": fin, "v": vi, "texto": p["texto"], "color": p["color"]})
        renglones.append({"nombre": nombre, "tramos": tramos})
    opc, general = viz["spec"]["options"], campo_para(viz, "")
    leyenda = [{"texto": o["text"], "color": color(o["color"])} for m in general.get("mappings", []) for o in m["options"].values()]
    renglones.sort(key=lambda r: r["nombre"])
    return {"tipo": "franja", "renglones": renglones, "rotulos": opc.get("showValue") != "never", "eje": general["custom"].get("axisPlacement") != "hidden",
            "leyenda": leyenda if opc["legend"]["showLegend"] else [], "vacio": general.get("noValue", "Sin datos")}


def escala_y(minimo, maximo, partes=5):
    if maximo <= minimo:
        maximo = minimo + 1
    bruto = (maximo - minimo) / partes
    base = 10 ** math.floor(math.log10(bruto))
    paso = next(m * base for m in (1, 2, 2.5, 5, 10) if m * base >= bruto * .999)
    return math.floor(minimo / paso + 1e-9) * paso, math.ceil(maximo / paso - 1e-9) * paso, paso


def m_series(viz, res, ctx):
    lineas, todos = [], []
    for r in res:
        for nombre, _, t, v, paso in series(r):
            campo, puntos, antes, paso = campo_para(viz, nombre), [], None, paso or ctx["paso"]
            for ti, vi in zip(t, v):
                if antes is not None and ti - antes > paso * 1.6:
                    puntos.append([antes + paso, None])
                puntos.append([ti, vi])
                antes = ti
                if vi is not None:
                    todos.append(vi)
            lineas.append({"nombre": nombre, "color": color(campo["color"]["fixedColor"]), "puntos": puntos})
    g = campo_para(viz, "")
    trazo = g["custom"]
    bajo = [x for x in (g.get("min"), trazo.get("axisSoftMin")) if x is not None]
    alto = [x for x in (g.get("max"), trazo.get("axisSoftMax")) if x is not None]
    y0, y1, paso_y = escala_y(min(todos + bajo, default=0), max(todos + alto, default=1))
    marcas, y = [], y0
    decimales = g.get("decimals") if g.get("decimals") is not None else (0 if paso_y >= 1 else 1)
    while y <= y1 + paso_y / 100:
        texto, unidad = con_unidad(y, g.get("unit"), decimales if paso_y >= 1 or decimales else 1, ctx["zona"])
        marcas.append({"y": y, "texto": texto + ("" if unidad == "%" else " ") + unidad})
        y += paso_y
    areas = []
    if trazo.get("thresholdsStyle", {}).get("mode") == "area":
        pasos = g["thresholds"]["steps"]
        for i, p in enumerate(pasos):
            areas.append({"a": y0 if p["value"] is None else p["value"], "b": pasos[i + 1]["value"] if i + 1 < len(pasos) else y1, "color": color(p["color"])})
    sufijo = con_unidad(0, g.get("unit"), 0, ctx["zona"])[1]
    return {"tipo": "lineas", "lineas": lineas, "y0": y0, "y1": y1, "marcas": marcas, "areas": areas, "relleno": trazo.get("fillOpacity", 0) / 100,
            "unidad": sufijo, "decimales": 1 if g.get("decimals") is None else g["decimals"], "leyenda": viz["spec"]["options"]["legend"]["showLegend"],
            "vacio": "" if todos else g.get("noValue", "Sin datos")}


def m_barras(viz, res, ctx):
    campo, marcos = campo_para(viz, ""), (res[0] or {}).get("frames", [])
    col = marcos[0]["data"]["values"] if marcos and marcos[0]["data"]["values"] else [[], []]
    y0, y1, paso = escala_y(0, max([x or 0 for x in col[1]] + [1]))
    unir = lambda v: " ".join(con_unidad(v, campo["unit"], campo["decimals"], ctx["zona"]))
    return {"tipo": "barras", "color": color(campo["color"]["fixedColor"]), "y1": y1, "marcas": [{"y": i * paso, "texto": unir(i * paso)} for i in range(round(y1 / paso) + 1)],
            "barras": [{"nombre": n, "v": v or 0, "texto": unir(v or 0)} for n, v in zip(*col)], "vacio": "" if col[0] else "Sin datos"}


def m_tabla(viz, res, ctx):
    marcos = (res[0] or {}).get("frames", [])
    columnas, filas = [], []
    # La lista de avisos llega como etiquetas de Prometheus; el resto, como columnas de SQLite.
    if marcos and any(c.get("labels") for m in marcos for c in m["schema"]["fields"]):
        columnas = [("Importancia", "severity"), ("Aviso", "alertname")]
        crudas = [[et.get(k, "") for _, k in columnas] for _, et, _, _, _ in series(res[0])]
        nombres, tipos = [c for c, _ in columnas], ["string"] * 2
    elif marcos:
        campos = marcos[0]["schema"]["fields"]
        nombres, tipos = [c["name"] for c in campos], [c["type"] for c in campos]
        crudas = [list(f) for f in zip(*marcos[0]["data"]["values"])]
        if "alertname" in nombres:
            i, j = nombres.index("severity"), nombres.index("alertname")
            crudas, nombres, tipos = [[f[i], f[j]] for f in crudas], ["Importancia", "Aviso"], ["string"] * 2
    else:
        nombres, tipos, crudas = [], [], []
    conf = [campo_para(viz, n) for n in nombres]
    for f in crudas:
        fila = []
        for c, tipo, v in zip(conf, tipos, f):
            if v is None:
                p = {"texto": "—", "color": TEXTO}
            elif tipo == "time" and not str(c.get("unit", "")).startswith("time:"):
                p = {"texto": fecha(v, "D/M HH:mm:ss", ctx["zona"]), "color": TEXTO}
            else:
                p = presentar(c, v, ctx["zona"])
            fila.append({"texto": p["texto"], "color": p["color"], "fondo": c["custom"].get("cellOptions", {}).get("type") == "color-background"})
        filas.append(fila)
    return {"tipo": "tabla", "cabecera": viz["spec"]["options"].get("showHeader", True), "vacio": "" if filas else "Sin datos", "filas": filas,
            "columnas": [{"nombre": n, "ancho": c["custom"].get("width", 0)} for n, c in zip(nombres, conf)]}


MODELOS = {"stat": m_stat, "gauge": m_gauge, "canvas": m_canvas, "state-timeline": m_timeline, "timeseries": m_series, "barchart": m_barras, "table": m_tabla}


# ---------- armado ----------
def preparar(tablero, pestana, desde, hasta):
    """Lista los paneles visibles de la pestaña y las consultas que necesitan."""
    spec = tablero["spec"]
    filas = next(t["spec"]["layout"]["spec"]["rows"] for t in spec["layout"]["spec"]["tabs"] if t["spec"]["title"] == pestana)
    claves = RESUMEN + [i["spec"]["element"]["name"] for f in filas for i in f["spec"]["layout"]["spec"]["items"]]
    paso = 1000 * next(p for p in PASOS if p * 1000 * 720 >= hasta - desde)
    consultas, refs, banda = [], {}, limites(tablero)
    for clave in dict.fromkeys(claves):
        refs[clave] = []
        for q in spec["elements"][clave]["spec"]["data"]["spec"]["queries"]:
            pedido, ref = q["spec"]["query"], f"q{len(consultas)}"
            s = dict(pedido["spec"])
            for k in ("rawQueryText", "queryText"):
                if k in s:
                    s[k] = s[k].replace("$__from", str(desde)).replace("$__to", str(hasta))
            if "expr" in s and clave != "s_alertas":
                s["expr"] = s["expr"].replace(f"max({fuera(*banda)})", f"max({sostenida(*banda)})").replace(FIRMES, avisos(*banda))
            consultas.append(s | {"refId": ref, "datasource": {"uid": pedido["datasource"]["name"], "type": pedido["group"]}, "intervalMs": paso, "maxDataPoints": 720})
            refs[clave].append(ref)
    # Los cortes marcados en los gráficos salen del registro de eventos, que tiene la hora exacta aunque se mire un mes entero.
    texto = f"SELECT inicio, ultimo FROM eventos WHERE tipo='OB' AND ultimo >= {desde / 1000} AND inicio <= {hasta / 1000} ORDER BY inicio"
    consultas.append({"refId": "cortes", "datasource": {"uid": "ups-eventos", "type": "frser-sqlite-datasource"}, "rawQueryText": texto, "queryText": texto,
                      "timeColumns": [], "queryType": "table", "intervalMs": paso, "maxDataPoints": 720})
    return filas, refs, consultas, paso


def resumir(tablero, refs, resultados, ctx):
    """Estado, tensión, carga y minutos: lo que se ve en la barra sin abrir nada."""
    def leer(clave):
        viz = tablero["spec"]["elements"][clave]["spec"]["vizConfig"]
        lista = [x for r in refs[clave] for x in series(resultados.get(r))]
        v = ultimo(lista[0][3]) if lista else None
        return v, presentar(campo_para(viz, ""), v, ctx["zona"])
    codigo, estado = leer("estado")
    v, tension = leer("tension")
    nivel = "" if v is None else "sin" if v < 10 else "normal" if codigo != 3 else "alta" if v > sum(limites(tablero)) / 2 else "baja"
    return {"codigo": int(codigo or 0), "estado": estado["texto"], "color": estado["color"], "tension": tension, "nivel": nivel,
            "carga": leer("bateria")[1], "minutos": leer("aguanta")[1]}


def armar(tablero, pestana, filas, refs, resultados, ctx):
    elementos = tablero["spec"]["elements"]
    def hacer(clave):
        e = elementos[clave]["spec"]
        viz = e["vizConfig"]
        base = {"clave": clave, "titulo": e["title"], "bajada": e["subtitle"], "ayuda": e["description"]}
        if viz["group"] == "text":
            return base | {"tipo": "texto", "contenido": viz["spec"]["options"]["content"]}
        res = [resultados.get(r) for r in refs[clave]]
        fallo = next((r["error"] for r in res if r and r.get("error")), "")
        try:
            return base | MODELOS[viz["group"]](viz, res, ctx) | {"error": fallo}
        except (KeyError, IndexError, TypeError, ValueError) as ex:
            return base | {"tipo": "error", "error": fallo or f"No pude leer la respuesta ({type(ex).__name__})"}
    salida = []
    for f in filas:
        g, paneles = f["spec"]["layout"]["spec"], []
        for i in g["items"]:
            m = hacer(i["spec"]["element"]["name"])
            if "conditionalRendering" in i["spec"] and not m.get("filas") and not m.get("error"):
                continue
            paneles.append(m)
        if paneles:
            salida.append({"titulo": f["spec"]["title"], "columnas": g["maxColumnCount"], "ancho": g["columnWidth"], "alto": g["rowHeight"], "paneles": paneles})
    cortes = []
    for m in (resultados.get("cortes") or {}).get("frames", []):
        if m["data"]["values"]:
            cortes = [[a * 1000, b * 1000] for a, b in zip(*m["data"]["values"])]
    estado = hacer("estado")["valores"][0]
    return {"ok": True, "titulo": tablero["spec"]["title"], "pestana": pestana, "desde": ctx["desde"], "hasta": ctx["hasta"], "huso": ctx["huso"], "cortes": cortes,
            "estado": estado, "resumen": resumir(tablero, refs, resultados, ctx), "filas": salida}


def configurar():
    """Pregunta los datos de Grafana en la terminal, los prueba y recién entonces los guarda."""
    import getpass
    try:
        antes = leer_config()
    except Falla:
        antes = {"direccion": "http://localhost:3000", "usuario": "ups-viewer", "ca": ""}
    def preguntar(que, valor):
        return input(f"{que} [{valor or 'ninguno'}]: ").strip() or valor
    direccion = preguntar("Dirección de Grafana", antes["direccion"]).rstrip("/")
    if "://" not in direccion:
        direccion = "http://" + direccion
    partes = urlsplit(direccion)
    if partes.scheme not in ("http", "https") or not partes.hostname or partes.username:
        print("Esa dirección no sirve. Tiene que ser como http://192.168.1.50:3000")
        return 1
    config = {"direccion": direccion, "usuario": preguntar("Usuario de Grafana", antes["usuario"]), "ca": ""}
    if partes.scheme == "https":
        ca = preguntar("Archivo de tu CA, sólo si el certificado es propio («-» para ninguno)", antes["ca"])
        config["ca"] = "" if ca in ("", "-") else str(Path(ca).expanduser().resolve())
    clave = getpass.getpass("Contraseña (no se ve al escribir): ")
    try:
        with abridor(config).open(Request(direccion + "/api/user", headers=cabeceras(config, clave)), timeout=12) as r:
            admin = json.load(r).get("isGrafanaAdmin")
    except (Falla, OSError, ValueError, AttributeError) as e:   # HTTPError y URLError son OSError
        print("No se guardó nada:", "Grafana rechazó el usuario o la contraseña." if getattr(e, "code", 0) in (401, 403) else e)
        return 1
    # Va por la entrada estándar: en la línea de órdenes la vería cualquier programa.
    if subprocess.run(["secret-tool", "store", "--label=Widget de la UPS (Grafana)", *LLAVERO], input=clave, text=True).returncode:
        print("KWallet no guardó la contraseña. Abrí la cartera y probá de nuevo.")
        return 1
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n")
    CONFIG.chmod(0o600)
    print(f"Listo. La contraseña quedó en KWallet y lo demás en {CONFIG}")
    if admin:
        print("Atención: ese usuario administra Grafana. Conviene crear uno con el rol Viewer, que sólo puede mirar.")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--pestana", default="Ahora")
    p.add_argument("--rango", choices=RANGOS, default="24h")
    p.add_argument("--configurar", action="store_true")
    a = p.parse_args()
    if a.configurar:
        return configurar()
    sitio = ""
    try:
        config = leer_config()
        sitio = config["direccion"]
        tablero = json.loads((AQUI / "tablero.json").read_text())
        huso = tablero["spec"]["timeSettings"].get("timezone") or "browser"
        zona = None if huso == "browser" else ZoneInfo("UTC" if huso == "utc" else huso)   # None: la hora de esta PC
        hasta = int(time.time() * 1000)
        desde = hasta - RANGOS[a.rango] * 1000
        filas, refs, consultas, paso = preparar(tablero, a.pestana, desde, hasta)
        clave, web = leer_clave(), abridor(config)
        grupos = {}
        for c in consultas:
            grupos.setdefault(c["datasource"]["uid"], []).append(c)
        resultados = {}
        with ThreadPoolExecutor(4) as hilos:
            for r in hilos.map(lambda g: pedir(web, config, clave, g, desde, hasta), grupos.values()):
                resultados.update(r)
        momento = datetime.fromtimestamp(hasta / 1000, zona)
        huso = int((momento if zona else momento.astimezone()).utcoffset().total_seconds() * 1000)
        salida = armar(tablero, a.pestana, filas, refs, resultados, {"zona": zona, "desde": desde, "hasta": hasta, "paso": paso, "huso": huso})
    except Falla as e:
        salida = {"ok": False, "clase": e.clase, "mensaje": str(e)}
    json.dump(salida | {"sitio": sitio}, sys.stdout, ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    sys.exit(main())
