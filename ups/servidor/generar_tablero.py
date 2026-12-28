#!/usr/bin/env python3
"""Genera el tablero de la UPS (esquema v2 de Grafana 13: pestañas y grilla adaptable).

Pestañas: Ahora, Cortes de luz, Gráficos, Técnico y Ayuda. Lo primero que se ve es una respuesta
en palabras; las siglas de NUT quedan en Técnico.
Los valores propios de cada instalación están en ajustes.json.
"""
import json
from pathlib import Path

from ajustes import A, HZ, V_MAX, V_MIN, V_NOM, autonomia

DESTINO = Path(__file__).resolve().parent / "grafana/dashboards/ups.json"
UID = "ups-tablero"
PROM, SQL = ("prometheus", "ups-prom"), ("frser-sqlite-datasource", "ups-eventos")

# Colores de estado. Siempre van acompañados de una palabra: el color nunca informa solo.
VERDE, AZUL, AMBAR, NARANJA, ROJO, GRIS = "#1a8a35", "#2370cd", "#fbb315", "#d95f14", "#d03334", "#6e7480"
SERIE = "#338ced"

AGUANTA, MEDIDA, APAGA = autonomia(), bool(A["autonomia_medida"]), A["apagado_automatico"]

elementos = {}


# ---------- piezas ----------
def consulta(origen, spec, ref, oculta=False):
    return {"kind": "PanelQuery", "spec": {"refId": ref, "hidden": oculta, "query": {
        "kind": "DataQuery", "group": origen[0], "version": "v0", "datasource": {"name": origen[1]}, "spec": spec}}}


def prom(expr, leyenda="", instante=True, ref="A", **mas):
    return consulta(PROM, dict(expr=expr, legendFormat=leyenda or "__auto", instant=instante, range=not instante, **mas), ref)


def sql(texto, tiempos=(), ref="A"):
    return consulta(SQL, dict(rawQueryText=texto, queryText=texto, timeColumns=list(tiempos), queryType="table"), ref)


def panel(clave, titulo, tipo, consultas=(), opciones=None, campo=None, reemplazos=(), bajada="", ayuda="",
          transformar=(), transparente=False):
    assert clave not in elementos, clave
    elementos[clave] = {"kind": "Panel", "spec": {
        "id": len(elementos) + 1, "title": titulo, "subtitle": bajada, "description": ayuda, "links": [],
        "transparent": transparente,
        "data": {"kind": "QueryGroup", "spec": {"queries": list(consultas), "queryOptions": {}, "transformations": [
            {"kind": "Transformation", "group": g, "spec": {"options": o}} for g, o in transformar]}},
        "vizConfig": {"kind": "VizConfig", "group": tipo, "version": "", "spec": {
            "options": opciones or {}, "fieldConfig": {"defaults": campo or {}, "overrides": list(reemplazos)}}}}}
    return clave


def umbrales(*pasos):
    return {"mode": "absolute", "steps": [{"value": v, "color": c} for v, c in pasos]}


def nombres(valores):
    """Traduce códigos a palabras: {código: (texto, color)}."""
    return [{"type": "value", "options": {str(k): {"text": t, "color": c, "index": i} for i, (k, (t, c)) in enumerate(valores.items())}}]


def por_nombre(nombre, **props):
    return {"matcher": {"id": "byName", "options": nombre}, "properties": [{"id": k.replace("__", "."), "value": v} for k, v in props.items()]}


ULTIMO = {"calcs": ["lastNotNull"], "values": False, "fields": ""}


def cifra(clave, titulo, expr, unidad="short", color=None, opciones=None, **mas):
    campo = {"unit": unidad, "noValue": "Sin datos", "color": {"mode": "fixed", "fixedColor": "text"}} | (color or {})
    consultas = expr if isinstance(expr, list) else [prom(expr)]
    return panel(clave, titulo, "stat", consultas, {"reduceOptions": ULTIMO, "graphMode": "none", "colorMode": "value",
                 "justifyMode": "auto", "textMode": "value", "wideLayout": True} | (opciones or {}), campo, **mas)


def medidor(clave, titulo, expr, unidad, minimo, maximo, pasos, **mas):
    return panel(clave, titulo, "gauge", [prom(expr)],
                 {"reduceOptions": ULTIMO, "showThresholdLabels": False, "showThresholdMarkers": True, "sizing": "auto"},
                 {"unit": unidad, "min": minimo, "max": maximo, "decimals": 0, "noValue": "Sin datos",
                  "color": {"mode": "thresholds"}, "thresholds": umbrales(*pasos)}, **mas)


def linea(clave, titulo, series, unidad, campo=None, trazo=None, leyenda=False, reemplazos=(), **mas):
    trazo = {"lineWidth": 2, "fillOpacity": 12, "showPoints": "never", "spanNulls": False, "lineInterpolation": "linear",
             "axisBorderShow": False, "axisColorMode": "text"} | (trazo or {})
    consultas = [prom(e, n, False, chr(65 + i)) for i, (n, e) in enumerate(series)]
    return panel(clave, titulo, "timeseries", consultas,
                 {"legend": {"showLegend": leyenda, "displayMode": "list", "placement": "bottom", "calcs": []},
                  "tooltip": {"mode": "multi", "sort": "none"}},
                 {"unit": unidad, "noValue": "Sin datos", "color": {"mode": "fixed", "fixedColor": SERIE}, "custom": trazo} | (campo or {}),
                 reemplazos, **mas)


def tabla(clave, titulo, texto, tiempos=(), reemplazos=(), **mas):
    return panel(clave, titulo, "table", [sql(texto, tiempos)], {"showHeader": True, "cellHeight": "md"},
                 {"noValue": "—", "custom": {"align": "left", "wrapText": True}}, reemplazos, **mas)


def texto(clave, titulo, contenido, **mas):
    return panel(clave, titulo, "text", (), {"mode": "markdown", "content": contenido}, **mas)


# ---------- diseño ----------
def con_datos():
    return {"kind": "ConditionalRenderingGroup", "spec": {"visibility": "show", "condition": "and", "items": [
        {"kind": "ConditionalRenderingData", "spec": {"value": True}}]}}


def grilla(claves, columnas, ancho, alto, ocultables=()):
    """Reparte los paneles en hasta `columnas`; si no entran a `ancho` px, bajan solos a la fila siguiente."""
    return {"kind": "AutoGridLayout", "spec": {
        "maxColumnCount": columnas, "columnWidthMode": "custom", "columnWidth": ancho, "rowHeightMode": "custom", "rowHeight": alto,
        "fillScreen": False, "items": [{"kind": "AutoGridLayoutItem", "spec": {
            "element": {"kind": "ElementReference", "name": c}} | ({"conditionalRendering": con_datos()} if c in ocultables else {})}
            for c in claves]}}


def fila(diseno, titulo="", plegada=False):
    return {"kind": "RowsLayoutRow", "spec": {"title": titulo, "collapse": plegada, "hideHeader": not titulo, "fillScreen": False, "layout": diseno}}


def filas(*lista):
    return {"kind": "RowsLayout", "spec": {"rows": list(lista)}}


def pestana(titulo, diseno):
    return {"kind": "TabsLayoutTab", "spec": {"title": titulo, "layout": diseno}}


# ---------- 1. Ahora ----------
OB = 'max(ups:ups_status{flag="OB"}) == 1'
AGOTADA = f'(max(ups:ups_status{{flag=~"LB|FSD"}}) == 1 and {OB})'
ESTADO = (f'6 * {AGOTADA} or 5 * ({OB}) or 4 * (max(ups:ups_status{{flag=~"RB|OVER|OFF|BYPASS"}}) == 1) '
          f'or 3 + 0 * max(ups:input_voltage < {V_MIN} or ups:input_voltage > {V_MAX}) '
          'or 2 + 0 * max(ups:battery_charge < 95) or (max(ups:ups_status{flag="OL"}) == 1) or vector(0)')
FONDO = {"colorMode": "background_solid", "justifyMode": "center"}

cifra("estado", "¿Cómo está todo?", ESTADO, color={"mappings": nombres({
    1: ("Todo en orden", VERDE), 2: ("Cargando batería", AZUL), 3: ("Tensión anormal", AMBAR), 4: ("La UPS avisa algo", AMBAR),
    5: ("Sin luz: con batería", NARANJA), 6: ("Batería agotándose", ROJO), 0: ("Sin datos de la UPS", GRIS)})}, opciones=FONDO,
    ayuda="Resume en una frase lo que informa la UPS. Se actualiza cada 10 segundos.")
cifra("accion", "¿Tengo que hacer algo?", ESTADO, color={"mappings": nombres({
    1: ("No, nada", VERDE), 2: ("No, esperar", AZUL), 3: ("Vigilar la tensión", AMBAR), 4: ("Revisar la UPS", AMBAR),
    5: ("Guardar el trabajo", NARANJA), 6: ("Se apaga en instantes" if APAGA else "Apagar todo ya", ROJO), 0: ("Revisar la conexión", GRIS)})}, opciones=FONDO,
    ayuda="Con la batería agotándose, el servidor se apaga solo y en orden para no perder datos." if APAGA else
    "Con la batería agotándose, apagá los equipos en orden antes de que se queden sin energía.")


def en(x, y, ancho, alto):
    """Ubicación en porcentaje, para que el dibujo se estire con la pantalla."""
    return {"constraint": {"horizontal": "scale", "vertical": "scale"},
            "placement": {"left": x, "right": 100 - x - ancho, "top": y, "bottom": 100 - y - alto}}


def nodo(nombre, icono, rotulo, campo_color, campo_valor, x, hacia=None, campo_flujo=None, grosor=None):
    ancho = 24
    caja = {"name": nombre, "type": "rectangle", **en(x, 6, ancho, 88), "background": {"color": {"fixed": "transparent"}},
            "border": {"color": {"field": campo_color, "fixed": GRIS}, "width": 2, "radius": 14},
            "config": {"align": "center", "valign": "middle", "color": {"fixed": "text"}, "size": 14, "text": {"mode": "fixed", "fixed": ""}}}
    if hacia:
        caja["connections"] = [{"source": {"x": 1, "y": 0}, "target": {"x": -1, "y": 0}, "targetName": hacia, "path": "straight",
                                "color": {"field": campo_flujo, "fixed": GRIS}, "size": {"field": grosor, "fixed": 2.5, "min": 0, "max": 2.5},
                                "direction": {"mode": "fixed", "fixed": "forward"}, "lineStyle": {"style": "dashed", "animate": True}}]
    letra = lambda n, tipo, y, alto, tam, txt, color: {"name": f"{nombre} {n}", "type": tipo, **en(x, y, ancho, alto),
        "background": {"color": {"fixed": "transparent"}}, "border": {"color": {"fixed": "transparent"}},
        "config": {"align": "center", "valign": "middle", "color": color, "size": tam, "text": txt}}
    return [caja,
            {"name": f"{nombre} ícono", "type": "icon", **en(x + 4, 13, ancho - 8, 27), "background": {"color": {"fixed": "transparent"}},
             "border": {"color": {"fixed": "transparent"}},
             "config": {"fill": {"field": campo_color, "fixed": GRIS}, "path": {"mode": "fixed", "fixed": f"img/icons/unicons/{icono}.svg"}}},
            letra("rótulo", "text", 43, 14, 14, {"mode": "fixed", "fixed": rotulo}, {"fixed": "text"}),
            letra("valor", "metric-value", 57, 18, 24, {"mode": "field", "field": campo_valor, "fixed": ""}, {"fixed": "text"}),
            letra("situación", "metric-value", 75, 13, 12, {"mode": "field", "field": campo_color, "fixed": ""}, {"fixed": "text"})]


SITUACION = {
    "Calle": {1: ("Hay luz", VERDE), 2: ("Anormal", AMBAR), 3: ("Sin luz", ROJO), 0: ("Sin datos", GRIS)},
    "Batería": {1: ("Cargada", VERDE), 2: ("Cargando", AZUL), 3: ("En uso", NARANJA), 4: ("Agotándose", ROJO), 0: ("Sin datos", GRIS)},
    "Equipos": {1: ("Encendidos", VERDE), 2: ("Con batería", NARANJA), 3: ("Se apagan", ROJO), 0: ("Sin datos", GRIS)}}
# Muchas UPS no informan tensión de salida: en ese caso alcanza con que la lectura sea válida.
panel("flujo", "El camino de la energía", "canvas", [
    prom("max(ups:input_voltage) or vector(-1)", "Tensión", ref="A"), prom("max(ups:battery_charge) or vector(-1)", "Carga", ref="B"),
    prom("max(ups:output_voltage) or vector(-1)", "Salida", ref="C"),
    # Con la calle cortada el grosor es 0: la línea desaparece porque no entra energía.
    prom("max(ups:input_voltage >= bool 10) or vector(0)", "Entra", ref="G"), prom("max(ups:output_voltage >= bool 10) or max(ups:valida) or vector(0)", "Sale", ref="H"),
    prom(f"3 * ({OB}) or 2 + 0 * max(ups:input_voltage < {V_MIN} or ups:input_voltage > {V_MAX}) or 1 + 0 * max(ups:input_voltage) or vector(0)", "Calle", ref="D"),
    prom(f"4 * {AGOTADA} or 3 * ({OB}) or 2 + 0 * max(ups:battery_charge < 95) or 1 + 0 * max(ups:battery_charge) or vector(0)", "Batería", ref="E"),
    prom(f"3 * {AGOTADA} or 2 * ({OB}) or 1 + 0 * max(ups:valida == 1) or vector(0)", "Equipos", ref="F")],
    {"inlineEditing": False, "showAdvancedTypes": False, "panZoom": False, "zoomToContent": False, "tooltip": {"mode": "none"},
     "root": {"name": "Camino", "type": "frame", "background": {"color": {"fixed": "transparent"}},
              "border": {"color": {"fixed": "transparent"}}, "constraint": {"horizontal": "left", "vertical": "top"},
              "placement": {"width": 100, "height": 100, "left": 0, "top": 0},
              "elements": nodo("calle", "bolt", "Calle", "Calle", "Tensión", 1, "ups", "Calle", "Entra")
              + nodo("ups", "battery-bolt", "UPS", "Batería", "Carga", 38, "equipos", "Equipos", "Sale")
              + nodo("equipos", "server", "Equipos", "Equipos", "Salida", 75)}},
    {"noValue": "—", "decimals": 0}, [por_nombre(n, unit=u, mappings=nombres({-1: ("—", GRIS)})) for n, u in (("Tensión", "volt"), ("Carga", "percent"), ("Salida", "volt"))]
    + [por_nombre(n, min=0, max=1) for n in ("Entra", "Sale")]
    + [por_nombre(k, mappings=nombres(v)) for k, v in SITUACION.items()],
    bajada="La luz entra por la calle, pasa por la UPS y llega a tus equipos",
    ayuda="Si se corta la luz, la calle se pone roja, su línea desaparece y los equipos pasan a alimentarse de la batería.")

medidor("bateria", "Batería", "ups:battery_charge", "percent", 0, 100, [(None, ROJO), (30, NARANJA), (50, VERDE)],
        bajada="Llena es 100 %", ayuda="Carga que informa la UPS.")
cifra("aguanta", "Alcanza para", AGUANTA, "suffix:min", {"decimals": 0, "color": {"mode": "thresholds"},
      "thresholds": umbrales((None, "text"), (0, ROJO), (5, NARANJA), (10, "text"))}, bajada="Estimado, si no hay luz" if MEDIDA else "Según la UPS, si no hay luz",
      ayuda="Minutos hasta que se agote la batería. " + ("Estimación hecha con cortes medidos. Si cambiás la batería o conectás más equipos, hay que volver a medir."
            if MEDIDA else "Es el valor que declara la UPS y puede ser muy optimista. Medí un corte y cargalo en ajustes.json para tener un número propio."))
medidor("tension", "Tensión actual", "ups:input_voltage", "volt", round(V_NOM * 0.73), round(V_NOM * 1.27), [(None, NARANJA), (V_MIN, VERDE), (V_MAX + .001, NARANJA)],
        bajada=f"Lo normal: entre {V_MIN} y {V_MAX} V", ayuda=f"Es la «fuerza» con la que llega la electricidad. Lo ideal son {V_NOM} V. Muy alta o muy baja puede dañar equipos.")
medidor("carga", "Uso de la UPS", "ups:ups_load", "percent", 0, 100, [(None, VERDE), (70, NARANJA), (90, ROJO)],
        bajada="Parte de su capacidad en uso", ayuda="Cuanto más bajo, más holgada está. Cerca de 100 % la UPS estaría al límite.")

PASO = "$__rate_interval"
OB_T = f'max(max_over_time(ups:ups_status{{flag="OB"}}[{PASO}])) == 1'
LUZ = f'3 * (max(max_over_time(ups:ups_status{{flag=~"LB|FSD"}}[{PASO}])) == 1 and {OB_T}) or 2 * ({OB_T}) or (max(max_over_time(ups:ups_status{{flag="OL"}}[{PASO}])) == 1) or vector(0)'
panel("linea_luz", "¿Hubo luz?", "state-timeline", [prom(LUZ, "Luz", False)],
      {"mergeValues": True, "showValue": "auto", "alignValue": "center", "rowHeight": 0.9, "perPage": 20,
       "legend": {"showLegend": True, "displayMode": "list", "placement": "bottom"}, "tooltip": {"mode": "single", "sort": "none"}},
      {"custom": {"fillOpacity": 90, "lineWidth": 0, "spanNulls": False, "axisPlacement": "hidden"}, "color": {"mode": "fixed", "fixedColor": GRIS},
       "mappings": nombres({1: ("Con luz", VERDE), 2: ("Con batería", NARANJA), 3: ("Batería agotándose", ROJO), 0: ("Sin registro", GRIS)})},
      bajada="En el período elegido arriba",
      ayuda="«Sin registro» quiere decir que el servidor estaba apagado o que no llegó información de la UPS: no se sabe si había luz.")
panel("avisos", "Avisos activos", "table", [prom('max by(alertname, severity) (ALERTS{alertstate="firing"})', format="table")],
      {"showHeader": False, "cellHeight": "md"}, {"custom": {"align": "left", "wrapText": True}},
      [por_nombre("Aviso", mappings=nombres({
          "UPSOB": ("Los equipos están funcionando con batería", None), "UPSLB": ("La batería está baja", None),
          "UPSOVER": ("La UPS está sobrecargada: desconectá algún equipo", None), "UPSBOOST": ("La UPS está subiendo una tensión baja", None),
          "UPSTRIM": ("La UPS está bajando una tensión alta", None), "UPSTension": ("La tensión de la calle está fuera de lo normal", None),
          "UPSFrecuencia": ("La frecuencia de la red está fuera de lo normal", None), "UPSSinDatos": ("No llegan datos de la UPS", None),
          "UPSBateriaUmbral": ("La batería llegó a su nivel mínimo", None), "UPSAutonomia": ("Quedan menos de diez minutos de batería", None),
          "UPSDisco75": ("El disco del historial se está llenando", None), "UPSDisco85": ("El disco del historial está casi lleno", None),
          "UPSRegistroAtrasado": ("El registro de cortes está atrasado", None)})),
       por_nombre("Importancia", custom__width=88, custom__cellOptions={"type": "color-background", "mode": "basic"},
                  mappings=nombres({"critica": ("Urgente", ROJO), "aviso": ("Atención", AMBAR)}))],
      transformar=[("organize", {"excludeByName": {"Time": True, "Value": True}, "indexByName": {"severity": 0, "alertname": 1},
                                 "renameByName": {"alertname": "Aviso", "severity": "Importancia"}})])

ahora = filas(
    fila(grilla(["estado", "accion"], 2, 300, 132)),
    fila(grilla(["flujo"], 1, 300, 270)),
    fila(grilla(["bateria", "aguanta", "tension", "carga"], 4, 200, 190)),
    fila(grilla(["linea_luz"], 1, 300, 200)),
    # Va al final porque una fila oculta deja un hueco en blanco.
    fila(grilla(["avisos"], 1, 300, 210, ["avisos"])))

# ---------- 2. Cortes de luz ----------
DIAS30 = "unixepoch() - 2592000"
CORTES = f"SELECT inicio, ultimo, ultimo - inicio AS dura, cierre FROM eventos WHERE tipo = 'OB' AND ultimo >= {DIAS30}"


def en_palabras(s):
    return (f"CASE WHEN {s} >= 3600 THEN printf('%d h %d min', {s} / 3600, ({s} % 3600) / 60) "
            f"WHEN {s} >= 60 THEN printf('%d min', round({s} / 60.0)) ELSE printf('%d s', {s}) END")


def cifra_sql(clave, titulo, texto_sql, **mas):
    return cifra(clave, titulo, [sql(texto_sql)], "none", opciones={"reduceOptions": {"calcs": ["lastNotNull"], "values": False, "fields": "/.*/"}}, **mas)


cifra_sql("n_cortes", "Cortes", f"SELECT count(*) AS n FROM ({CORTES})", bajada="Últimos 30 días")
cifra_sql("t_cortes", "Tiempo sin luz", f"SELECT {en_palabras('t')} AS t FROM (SELECT cast(coalesce(sum(dura), 0) AS INTEGER) AS t FROM ({CORTES}))",
          bajada="Suma de los cortes medidos",
          ayuda="Suma sólo el tiempo que la UPS estuvo con batería y encendida. Si se agotó y todo se apagó, el resto del corte no se pudo medir.")
cifra_sql("max_corte", "El más largo", f"SELECT {en_palabras('t')} AS t FROM (SELECT cast(coalesce(max(dura), 0) AS INTEGER) AS t FROM ({CORTES}))",
          bajada="Últimos 30 días")
cifra_sql("ult_corte", "Último corte", f"SELECT CASE WHEN m IS NULL THEN 'Ninguno' WHEN s < 90 THEN 'Recién' WHEN s < 5400 THEN printf('Hace %d min', round(s / 60.0)) "
          f"WHEN s < 129600 THEN printf('Hace %d h', round(s / 3600.0)) ELSE printf('Hace %d días', round(s / 86400.0)) END AS t "
          f"FROM (SELECT max(ultimo) AS m, unixepoch() - max(ultimo) AS s FROM ({CORTES}))", bajada="Desde que terminó")
# El historial empieza el primer día con lecturas: antes de eso no se inventan días sin cortes.
panel("por_dia", "Minutos sin luz por día", "barchart", [sql(
    "WITH RECURSIVE dias(d) AS (SELECT max(date(min(inicio), 'unixepoch', 'localtime'), date('now', 'localtime', '-13 days')) FROM eventos WHERE tipo = 'VALIDA' "
    "UNION ALL SELECT date(d, '+1 day') FROM dias WHERE d < date('now', 'localtime')) "
    "SELECT strftime('%d/%m', d) AS [Día], round(coalesce((SELECT sum(ultimo - inicio) FROM eventos WHERE tipo = 'OB' "
    "AND date(inicio, 'unixepoch', 'localtime') = d), 0) / 60.0, 1) AS [Sin luz] FROM dias WHERE d IS NOT NULL")],
    {"xField": "Día", "orientation": "auto", "showValue": "always", "barWidth": 0.55, "barRadius": 0.12, "groupWidth": 0.7, "stacking": "none", "xTickLabelRotation": 0,
     "legend": {"showLegend": False, "displayMode": "list", "placement": "bottom"}, "tooltip": {"mode": "single", "sort": "none"}, "text": {"valueSize": 14}},
    {"unit": "suffix:min", "decimals": 0, "min": 0, "color": {"mode": "fixed", "fixedColor": NARANJA},
     "custom": {"fillOpacity": 90, "lineWidth": 0, "axisBorderShow": False, "axisPlacement": "auto"}},
    bajada="Últimas dos semanas, o desde que existe el registro")
tabla("lista", "Lista de cortes",
      f"SELECT inicio AS [Empezó], {en_palabras('cast(dura AS INTEGER)')} AS [Duró], "
      "CASE WHEN cierre = 'abierto' THEN 'En curso' WHEN cierre = 'fin observado' THEN 'Volvió la luz' "
      "WHEN EXISTS (SELECT 1 FROM eventos e WHERE e.tipo IN ('LB', 'FSD') AND e.inicio BETWEEN c.inicio AND c.ultimo) THEN 'Se agotó la batería' "
      f"ELSE 'Sin registro del final' END AS [Cómo terminó], CASE WHEN cierre = 'fin observado' THEN ultimo END AS [Volvió] FROM ({CORTES}) c ORDER BY inicio DESC", ["Empezó", "Volvió"],
      [por_nombre("Empezó", unit="time:ddd D/M HH:mm", custom__width=124), por_nombre("Volvió", unit="time:HH:mm", custom__width=72),
       por_nombre("Duró", custom__width=66),
       por_nombre("Cómo terminó", custom__minWidth=150, custom__cellOptions={"type": "color-text"}, color={"mode": "fixed", "fixedColor": "text"},
                  mappings=nombres({"En curso": ("● En curso", NARANJA), "Se agotó la batería": ("▼ Se agotó la batería", "#f0605f"),
                                    "Volvió la luz": ("✓ Volvió la luz", "#2fae4c")}))],
      bajada="Del más reciente al más antiguo, últimos 30 días",
      ayuda="Cada fila es una vez que la UPS pasó a batería. Si se agotó, el corte real siguió después, pero ya no había quién lo midiera.")
cortes = filas(fila(grilla(["n_cortes", "t_cortes", "max_corte", "ult_corte"], 4, 200, 135)),
               fila(grilla(["por_dia", "lista"], 2, 480, 410)))

# ---------- 3. Gráficos ----------
# La UPS refresca la tensión cada 30 s y las banderas cada 2: en los bordes de un corte quedan valores que no
# son de la red (172 V al empezar, 0 V al volver). Para el mínimo se exige un minuto seguido en línea.
con_luz = 'ups:input_voltage > 60 and on(job,instance) (ups:ups_status{flag="OL"} == 1)'
asentada = 'ups:input_voltage and on(job,instance) (min_over_time(ups:ups_status{flag="OL"}[1m]) == 1)'
cifra("v_max", "Tensión más alta", "max_over_time(ups:input_voltage[$__range])", "volt", {"decimals": 0, "color": {"mode": "thresholds"},
      "thresholds": umbrales((None, "text"), (V_MAX + .001, NARANJA))}, bajada="En el período elegido")
cifra("v_min", "Tensión más baja", f"min_over_time(({asentada})[$__range:5s])", "volt", {"decimals": 0, "color": {"mode": "thresholds"},
      "thresholds": umbrales((None, NARANJA), (V_MIN, "text"))}, bajada="Sin contar los cortes")
cifra("b_min", "Batería más baja", "min_over_time(ups:battery_charge[$__range])", "percent", {"decimals": 0}, bajada="En el período elegido")
cifra("c_max", "Uso máximo de la UPS", "max_over_time(ups:ups_load[$__range])", "percent", {"decimals": 0}, bajada="En el período elegido")
linea("g_tension", "Tensión de la calle", [("Tensión", con_luz)], "volt",
      {"thresholds": umbrales((None, "rgba(217,95,20,0.16)"), (V_MIN, "rgba(26,138,53,0.10)"), (V_MAX, "rgba(217,95,20,0.16)")), "decimals": 0},
      {"thresholdsStyle": {"mode": "area"}, "fillOpacity": 0, "axisSoftMin": round(V_NOM * 0.86), "axisSoftMax": round(V_NOM * 1.14)},
      bajada="Franja verde: normal. Franja naranja: demasiado alta o baja",
      ayuda="Los huecos son momentos sin luz o sin registro.")
linea("g_bateria", "Carga de la batería", [("Batería", "ups:battery_charge")], "percent", {"min": 0, "max": 100},
      bajada="Baja cuando se corta la luz y sube cuando vuelve")
linea("g_carga", "Uso de la UPS", [("Uso", "ups:ups_load")], "percent", {"min": 0, "max": 100},
      bajada="Cuánto de su capacidad usan tus equipos")
linea("g_aguanta", "Minutos que aguantaría", [("Aguantaría", AGUANTA)], "suffix:min", {"min": 0, "decimals": 0},
      bajada="Estimación según cortes medidos" if MEDIDA else "Según la UPS: puede ser muy optimista")
graficos = filas(fila(grilla(["v_max", "v_min", "b_min", "c_max"], 4, 200, 120)), fila(grilla(["g_tension"], 1, 300, 330)),
                 fila(grilla(["g_bateria", "g_aguanta", "g_carga"], 3, 300, 260)))

# ---------- 4. Técnico ----------
PLANO = {"color": {"mode": "fixed", "fixedColor": "text"}}
cifra("t_calidad", "Calidad de lectura", "ups:valida", color={"mappings": nombres({0: ("Desconocida", GRIS), 1: ("Válida", "#2fae4c")})},
      ayuda="Válida si el scrape y la lectura de estado coinciden.")
cifra("t_flags", "Estados NUT activos", [prom("ups:ups_status == 1", "{{flag}}")], opciones={"textMode": "name"},
      ayuda="OL en línea, OB en batería, LB batería baja, CHRG cargando, DISCHRG descargando, RB reemplazar batería, OVER sobrecarga, FSD apagado forzado.")
cifra("t_ultima", "Última lectura válida", 'timestamp(network_ups_tools_ups_status{flag="OL"}) * 1000 and on(job,instance) (ups:valida == 1)', "time:D/M HH:mm:ss")
cifra("t_scrape", "Antigüedad del scrape", 'time() - timestamp(up{job="nut-ups"})', "suffix:s", {"decimals": 1})
cifra("t_salida", "Tensión de salida", "ups:output_voltage", "volt", {"decimals": 1})
cifra("t_frec", "Frecuencia de entrada", "ups:input_frequency", "suffix:Hz", {"decimals": 1})
cifra("t_umbral", "Umbral mínimo", "ups:battery_charge_low", "percent", bajada="Informado por la UPS",
      ayuda="battery.charge.low. Algunos equipos avisan batería baja (LB) bastante antes de este valor.")
cifra("t_runtime", "Autonomía declarada", "ups:battery_runtime / 60", "suffix:min", {"decimals": 0}, bajada="Suele ser optimista",
      ayuda="battery.runtime, tal como lo calcula la UPS.")
cifra("t_outlet", "Salida conmutada 1", "ups:outlet_1_status", color={"mappings": nombres({1: ("Encendida", "#2fae4c"), 0: ("Apagada", GRIS)})})
linea("t_g_tension", "Tensión de entrada y salida", [("Entrada", "ups:input_voltage"), ("Salida", "ups:output_voltage")], "volt", trazo={"fillOpacity": 0}, leyenda=True,
      reemplazos=[por_nombre("Salida", color={"mode": "fixed", "fixedColor": "#e76624"})], ayuda="Incluye los cortes, donde la entrada cae a 0 V.")
linea("t_g_frec", "Frecuencia", [("Frecuencia", "ups:input_frequency")], "suffix:Hz", {"decimals": 1}, {"fillOpacity": 0, "axisSoftMin": HZ - 1, "axisSoftMax": HZ + 1})
linea("t_g_runtime", "Autonomía declarada", [("Autonomía", "ups:battery_runtime / 60")], "suffix:min", {"min": 0, "decimals": 0})
panel("t_estados", "Estados NUT en el tiempo", "state-timeline", [prom("ups:ups_status", "{{flag}}", False)],
      {"mergeValues": True, "showValue": "never", "rowHeight": 0.75, "perPage": 20, "legend": {"showLegend": True, "displayMode": "list", "placement": "bottom"},
       "tooltip": {"mode": "single", "sort": "none"}},
      {"custom": {"fillOpacity": 85, "lineWidth": 0}, "color": {"mode": "fixed", "fixedColor": GRIS},
       "mappings": nombres({0: ("Inactivo", "rgba(128,134,148,0.18)"), 1: ("Activo", SERIE)})},
      ayuda="Una misma muestra puede activar varios estados. Un hueco significa sin lectura.")
for corto, nombre, metrica, unidad in [("vin", "Entrada", "input_voltage", "volt"), ("vout", "Salida", "output_voltage", "volt"), ("hz", "Frecuencia", "input_frequency", "suffix:Hz")]:
    cifra("t_r_" + corto, nombre + ": mín., medio y máx.", [prom(f"{o}_over_time(ups:{metrica}[$__range])", n, ref=r) for r, o, n in
          [("A", "min", "Mínimo"), ("B", "avg", "Medio"), ("C", "max", "Máximo")]], unidad, {"decimals": 1}, {"textMode": "value_and_name"})

DESDE, HASTA = "max(1.0*$__from/1000,unixepoch()-2592000)", "min(1.0*$__to/1000,unixepoch())"
VENTANA = f"ultimo >= {DESDE} AND inicio <= {HASTA}"
DURACION = f"max(0,min(ultimo,{HASTA})-max(inicio,{DESDE}))"
HORA = "time:D/M HH:mm:ss"
tabla("t_eventos", "Eventos", f"SELECT tipo AS Estado, max(inicio,{DESDE}) AS [Desde], min(ultimo,{HASTA}) AS [Hasta observado], round({DURACION},1) AS Segundos, "
      f"CASE WHEN conocido=0 OR inicio<{DESDE} THEN 'inicio parcial' ELSE 'inicio observado' END AS Inicio, CASE WHEN ultimo>{HASTA} THEN 'continúa fuera de rango' ELSE cierre END AS Fin, "
      f"evidencia AS Evidencia FROM eventos WHERE {VENTANA} AND tipo!='VALIDA' ORDER BY eventos.inicio DESC", ["Desde", "Hasta observado"],
      [por_nombre("Desde", unit=HORA), por_nombre("Hasta observado", unit=HORA), por_nombre("Evidencia", custom__minWidth=220)],
      ayuda="Cada fila es un tramo observado. Un hueco divide la evidencia y deja extremos desconocidos. CORTE_PROBABLE exige OB más entrada medida entre 0 y 10 V. ALTA y BAJA: fuera de " f"{V_MIN}–{V_MAX} V.")
tabla("t_totales", "Totales por estado", f"SELECT tipo AS Estado, sum(CASE WHEN conocido=1 AND inicio>={DESDE} THEN 1 ELSE 0 END) AS Inicios, round(sum({DURACION}),1) AS [Segundos cubiertos], "
      f"round(max({DURACION}),1) AS [Mayor tramo (s)], max(max(inicio, CASE WHEN cierre='fin observado' AND ultimo<={HASTA} THEN ultimo ELSE inicio END)) AS [Último cambio] "
      f"FROM eventos WHERE {VENTANA} AND tipo!='VALIDA' GROUP BY tipo", ["Último cambio"], [por_nombre("Último cambio", unit=HORA)],
      ayuda="Los tramos parciales suman en duración; sus comienzos inciertos no se cuentan.")
tabla("t_cobertura", "Cobertura de lectura", f"SELECT round(coalesce(sum({DURACION}),0)/3600,2) AS [Horas válidas], round(100.0*coalesce(sum({DURACION}),0)/nullif({HASTA}-{DESDE},0),1) AS [% del período] "
      f"FROM eventos WHERE {VENTANA} AND tipo='VALIDA'")
cifra("s_scrape", "Conexión con NUT", 'up{job="nut-ups"}', color={"mappings": nombres({1: ("Conectado", "#2fae4c"), 0: ("Caído", "#f0605f")})})
cifra("s_libre", "Espacio libre", "ups_disco_libre_bytes", "bytes", {"decimals": 1})
cifra("s_usado", "Disco ocupado", "ups_disco_usado_pct", "percent", {"decimals": 2})
cifra("s_ret", "Días de historial", "prometheus_tsdb_retention_limit_seconds / 86400", "suffix:días", {"decimals": 0})
cifra("s_version", "Prometheus", [prom("prometheus_build_info", "{{version}}")], opciones={"textMode": "name"})
cifra("s_series", "Series en memoria", "prometheus_tsdb_head_series", "none")
cifra("s_bloques", "Espacio de bloques", "prometheus_tsdb_storage_blocks_bytes", "bytes", {"decimals": 1})
cifra("s_atraso", "Atraso del registro", "time() - ups_registro_cursor_segundos", "suffix:s", {"decimals": 0})
panel("s_alertas", "Alertas en el tiempo", "state-timeline", [prom('ALERTS or (label_replace(vector(0), "alertname", "Sin alertas", "", "") unless on() ALERTS)', "{{alertname}} {{alertstate}}", False)],
      {"mergeValues": True, "showValue": "never", "rowHeight": 0.7, "legend": {"showLegend": False}, "tooltip": {"mode": "single", "sort": "none"}},
      {"noValue": "Sin alertas en el período", "custom": {"fillOpacity": 85, "lineWidth": 0}, "color": {"mode": "fixed", "fixedColor": NARANJA}, "mappings": nombres({0: ("Ninguna", "rgba(128,134,148,0.18)"), 1: ("Activa", NARANJA)})})
texto("e_nota", "Consumo en kWh", "**No disponible.** La UPS informa porcentaje de uso y voltios, y con eso no se puede calcular el consumo real. "
      "Hace falta un medidor de energía; al incorporarlo, aparecen acá los kWh medidos.")
for clave, titulo, a, b in [("e_30", "Consumo real, últimos 30 días", "unixepoch()-2592000", "unixepoch()"), ("e_rango", "Consumo real, período elegido", DESDE, HASTA)]:
    # Interpola la potencia en los extremos recortados; el contador se prorratea dentro de cada intervalo validado.
    tabla(clave, titulo, f"WITH tr AS (SELECT *,max(desde,{a}) a,min(hasta,{b}) b FROM energia WHERE hasta>{a} AND desde<{b}), s AS (SELECT *, inicial+(final-inicial)*(a-desde)/(hasta-desde) p, "
          "inicial+(final-inicial)*(b-desde)/(hasta-desde) q FROM tr) SELECT fuente AS Fuente, min(a) AS Desde, sum(CASE modo WHEN 'W' THEN (p+q)/2*(b-a)/3600000 ELSE kwh*(b-a)/(hasta-desde) END) AS kWh, "
          f"round(sum(b-a)/3600,3) AS Horas, round(100*sum(b-a)/({b}-({a})),2) AS [Cobertura %], CASE WHEN sum(b-a)>=({b}-({a})) THEN 'completo' ELSE 'medido parcial' END AS Calidad, "
          "round(sum(CASE WHEN modo='W' THEN (p+q)/2*(b-a) END)/sum(CASE WHEN modo='W' THEN b-a END),2) AS [W medios], max(CASE WHEN modo='W' THEN max(p,q) END) AS [W máx] FROM s GROUP BY fuente",
          ["Desde"], [por_nombre("Desde", unit=HORA)], ayuda="Nunca extrapola a días no observados.")
tecnico = filas(
    fila(grilla(["t_calidad", "t_flags", "t_ultima", "t_scrape", "t_salida", "t_frec", "t_umbral", "t_runtime", "t_outlet"], 3, 215, 110), "Lectura de la UPS"),
    fila(grilla(["t_g_tension", "t_g_frec", "t_g_runtime"], 3, 300, 260), "Mediciones"),
    fila(grilla(["t_r_vin", "t_r_vout", "t_r_hz"], 3, 300, 120), "Resumen del período"),
    fila(grilla(["t_estados"], 1, 300, 430), "Estados NUT"),
    fila(grilla(["t_eventos"], 1, 300, 380), "Eventos registrados"),
    fila(grilla(["t_totales", "t_cobertura"], 2, 480, 260), "Totales y cobertura"),
    fila(grilla(["s_scrape", "s_libre", "s_usado", "s_ret", "s_version", "s_series", "s_bloques", "s_atraso"], 4, 210, 110), "Salud del sistema"),
    fila(grilla(["s_alertas"], 1, 300, 240), "Alertas"),
    fila(grilla(["e_nota", "e_30", "e_rango"], 1, 300, 130, ["e_30", "e_rango"]), "Energía"))

# ---------- 5. Ayuda ----------
texto("a_colores", "Qué significa cada color", """
| Color | Significa |
|---|---|
| 🟢 **Verde** | Todo normal |
| 🔵 **Azul** | Volvió la luz y la batería se está cargando |
| 🟡 **Amarillo** | Conviene prestar atención |
| 🟠 **Naranja** | No hay luz: los equipos usan la batería |
| 🔴 **Rojo** | La batería se agota y todo se va a apagar |
| ⚪ **Gris** | No llegan datos, no se sabe |
""")
PASO_4 = ("4. No hace falta apagar el servidor a mano: cuando la batería avisa que está baja, se apaga solo y en orden." if APAGA else
          "4. Si la batería avisa que se agota, apagá el servidor en orden.")
texto("a_corte", "Qué hacer si se corta la luz", f"""
1. Guardá lo que estés haciendo.
2. Mirá en **Ahora** cuántos minutos aguanta.
3. Apagá lo que no necesites.
{PASO_4}

Cuando vuelve la luz, la batería tarda **varias horas** en llenarse. Si hay otro corte antes, va a durar menos.
""")
texto("a_uso", "Cómo usar este panel", """
- **Ver otro período:** tocá el reloj de arriba y elegí 1 hora, 24 horas, 7 días o 30 días.
- **Ver el detalle:** pasá el dedo o el mouse sobre un gráfico.
- **Ampliar un gráfico:** dejá el mouse encima y apretá la tecla `v`. Para salir, `Esc`.
- **Más explicación:** tocá la **ⓘ** junto al título.

Se guardan los últimos **30 días**.
""")
texto("a_palabras", "Palabras que aparecen", f"""
- **UPS:** aparato con batería que mantiene los equipos encendidos cuando se corta la luz.
- **Tensión (voltios, V):** la fuerza con la que llega la electricidad. Lo normal es entre {V_MIN} y {V_MAX} V.
- **Uso de la UPS (%):** cuánto de su capacidad están pidiendo los equipos.
- **Sin registro:** el servidor estaba apagado o no llegó información. No significa que hubo un corte, ni que no lo hubo.
""")
ayuda = filas(fila(grilla(["a_colores", "a_corte", "a_uso", "a_palabras"], 2, 400, 330)))

# ---------- tablero ----------
cortes_marcados = {"kind": "AnnotationQuery", "spec": {"name": "Cortes de luz", "enable": True, "hide": True, "iconColor": NARANJA,
    "query": {"kind": "DataQuery", "group": PROM[0], "version": "v0", "datasource": {"name": PROM[1]}, "spec": {
        "expr": 'max(ups:ups_status{flag="OB"}) == 1', "refId": "Anno"}},
    "legacyOptions": {"expr": 'max(ups:ups_status{flag="OB"}) == 1', "titleFormat": "Corte de luz", "step": "15s"}}}
tablero = {"apiVersion": "dashboard.grafana.app/v2", "kind": "Dashboard", "metadata": {"name": UID}, "spec": {
    "title": A["titulo"], "description": "Estado de la luz y de la UPS, explicado para cualquier persona.",
    "tags": ["UPS", "NUT"], "editable": True, "preload": False, "liveNow": False, "cursorSync": "Crosshair", "links": [], "variables": [],
    "annotations": [cortes_marcados],
    "timeSettings": {"timezone": "browser", "from": "now-24h", "to": "now", "autoRefresh": "10s", "autoRefreshIntervals": ["10s", "30s", "1m", "5m"],
                     "hideTimepicker": False, "fiscalYearStartMonth": 0, "weekStart": "monday", "quickRanges": [
                         {"display": d, "from": f"now-{r}", "to": "now"} for d, r in
                         [("Última hora", "1h"), ("Últimas 6 horas", "6h"), ("Últimas 24 horas", "24h"), ("Últimos 7 días", "7d"), ("Últimos 30 días", "30d")]]},
    "elements": elementos,
    "layout": {"kind": "TabsLayout", "spec": {"tabs": [pestana("Ahora", ahora), pestana("Cortes de luz", cortes), pestana("Gráficos", graficos),
                                                       pestana("Técnico", tecnico), pestana("Ayuda", ayuda)]}}}}

usados = json.dumps(tablero["spec"]["layout"], ensure_ascii=False)
sueltos = [c for c in elementos if f'"name": "{c}"' not in usados]
assert not sueltos, f"paneles sin ubicar: {sueltos}"
DESTINO.write_text(json.dumps(tablero, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(len(elementos), "paneles en", DESTINO.name)
