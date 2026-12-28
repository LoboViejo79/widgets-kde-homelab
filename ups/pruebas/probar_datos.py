#!/usr/bin/env python3
"""Prueba el lector de datos sin red: simula cada situación de la UPS y comprueba lo que diría el widget.

Uso: probar_datos.py [CARPETA]     (con CARPETA, guarda los JSON para verlos con ver_tamanos.py)
"""
import json, sys
from pathlib import Path
from zoneinfo import ZoneInfo
raiz = Path(__file__).resolve().parents[1] / "paquete/contents/code"
sys.path.insert(0, str(raiz)); sys.dont_write_bytecode = True
import ups_datos as u
tablero = json.loads((Path(__file__).resolve().parents[1] / "servidor/grafana/dashboards/ups.json").read_text())
BANDA = u.limites(tablero)
HASTA = 1798400000000; DESDE = HASTA - 86400000

def marco(valores, nombre="Value", t=(HASTA,), etiquetas=None):
    return {"frames": [{"schema": {"fields": [{"name": "Time", "type": "time", "config": {"interval": 120000}}, {"name": "Value", "type": "number", "labels": etiquetas or {}, "config": {"displayNameFromDS": nombre}}]}, "data": {"values": [list(t), list(valores)]}}]}

# código de estado, tensión, carga, entra, calle, batería, equipos, minutos, códigos de la franja
CASOS = {"normal": (1, 229, 100, 1, 1, 1, 1, 17.4, [1] * 6), "corte": (5, 0, 62, 0, 3, 3, 2, 6.8, [1, 1, 1, 0, 1, 2]), "agotada": (6, 0, 27, 0, 3, 4, 3, 0, [1, 1, 2, 2, 2, 3]),
         "anormal": (3, 247, 100, 1, 2, 1, 1, 17.4, [1] * 6), "sindatos": (0, -1, -1, 0, 0, 0, 0, None, [0] * 6)}
ESPERADO = {"normal": ("Todo en orden", "No, nada"), "corte": ("Sin luz: con batería", "Guardar el trabajo"), "agotada": ("Batería agotándose", "Apagar todo ya"),
            "anormal": ("Tensión anormal", "Vigilar la tensión"), "sindatos": ("Sin datos de la UPS", "Revisar la conexión")}
fallas = 0
def ver(que, real, esperado):
    global fallas
    bien = real == esperado; fallas += not bien
    print("PASS" if bien else "FAIL", que, "" if bien else f"{real!r} en vez de {esperado!r}")

for caso, (est, vin, carga, entra, calle, bat, equ, minutos, franja) in CASOS.items():
    filas, refs, consultas, paso = u.preparar(tablero, "Ahora", DESDE, HASTA)
    r = {}
    un = lambda clave, v: r.update({refs[clave][0]: marco([v]) if v is not None else {"frames": []}})
    un("estado", est); un("accion", est); un("aguanta", minutos)
    un("bateria", carga if carga >= 0 else None); un("tension", vin if vin >= 0 else None); un("carga", 9 if est else None)
    for ref, (n, v) in zip(refs["flujo"], [("Tensión", vin), ("Carga", carga), ("Salida", 229 if est else -1), ("Entra", entra), ("Sale", int(est > 0)), ("Calle", calle), ("Batería", bat), ("Equipos", equ)]):
        r[ref] = marco([v], n)
    t = [DESDE + i * 120000 for i in range(720)]
    r[refs["linea_luz"][0]] = marco([franja[i * 6 // 720] for i in range(720)], "Luz", t)
    r[refs["avisos"][0]] = marco([1], "x", etiquetas={"alertname": "UPSOB", "severity": "aviso"}) if est in (5, 6) else {"frames": []}
    d = json.loads(json.dumps(u.armar(tablero, "Ahora", filas, refs, r, {"zona": ZoneInfo("America/Argentina/Buenos_Aires"), "desde": DESDE, "hasta": HASTA, "paso": paso, "huso": -10800000})))
    p = {x["clave"]: x for f in d["filas"] for x in f["paneles"]}
    ver(caso + ": estado y acción", (p["estado"]["valores"][0]["texto"], p["accion"]["valores"][0]["texto"]), ESPERADO[caso])
    ver(caso + ": la línea de la calle se corta sin luz", p["flujo"]["nodos"][0]["fluye"], bool(entra))
    ver(caso + ": tramos de la franja", len(p["linea_luz"]["renglones"][0]["tramos"]), 1 + sum(a != b for a, b in zip(franja, franja[1:])))
    ver(caso + ": avisos sólo si hay alertas", "avisos" in p, est in (5, 6))
    ver(caso + ": resumen para la barra", (d["resumen"]["codigo"], d["resumen"]["nivel"]), (est, {"normal": "normal", "corte": "sin", "agotada": "sin", "anormal": "alta", "sindatos": ""}[caso]))
    ver(caso + ": sin panel con error", [k for k, x in p.items() if x.get("error")], [])
    if len(sys.argv) > 1: Path(sys.argv[1], f"sim-{caso}.json").write_text(json.dumps(d, ensure_ascii=False))

filas, refs, consultas, _ = u.preparar(tablero, "Ahora", DESDE, HASTA)
expr = {c["refId"]: c.get("expr", "") for c in consultas}
for clave in ("estado", "accion", "flujo"):
    ver(clave + ": usa la tensión sostenida", any(u.sostenida(*BANDA) in expr[r] for r in refs[clave]) and not any(f"max({u.fuera(*BANDA)})" in expr[r] for r in refs[clave]), True)
ver("avisos: la tensión sólo si se sostiene", u.avisos(*BANDA) in expr[refs["avisos"][0]], True)

for rango, s in u.RANGOS.items():
    paso = u.preparar(tablero, "Ahora", HASTA - s * 1000, HASTA)[3]
    ver(f"{rango}: paso redondo", paso % 5000, 0)
    ver(f"{rango}: no supera 720 puntos", s * 1000 / paso <= 720, True)
ver("redondeo como el sitio", u.numero(228.5, 0), "229")
ver("límites del tablero de fábrica", BANDA, (198, 242))
otro = json.loads(json.dumps(tablero).replace("ups:input_voltage < 198", "ups:input_voltage < 108").replace("ups:input_voltage > 242", "ups:input_voltage > 132"))
q = u.preparar(otro, "Ahora", DESDE, HASTA); e = {c["refId"]: c.get("expr", "") for c in q[2]}
ver("con 120 V usa los límites de 120 V", any("> 132" in e[r] and "< 108" in e[r] and "> 54" in e[r] for r in q[1]["estado"]) and "242" not in "".join(e.values()), True)
nivel = lambda v: u.resumir(otro, q[1], {q[1]["estado"][0]: marco([3]), q[1]["tension"][0]: marco([v])}, {"zona": None})["nivel"]
ver("y distingue alta de baja", (nivel(140), nivel(100), nivel(0)), ("alta", "baja", "sin"))
ver("la hora de la PC también sirve", u.fecha(HASTA, "D/M HH:mm", None), u.fecha(HASTA, "D/M HH:mm", __import__("datetime").datetime.now().astimezone().tzinfo))
ver("bytes", u.con_unidad(12.9 * 2**30, "bytes", 1, None), ("12.9", "GiB"))
if len(sys.argv) > 1: Path(sys.argv[1], "sim-sinconexion.json").write_text(json.dumps({"ok": False, "clase": "red", "mensaje": "No hay conexión con Grafana en http://192.0.2.10:3000."}))
print("Fallas:", fallas); sys.exit(fallas > 0)
