#!/usr/bin/env python3
"""Dibuja el widget fuera de pantalla con el tema de Plasma actual: la pastilla en cada situación y el menú en varios tamaños.
Uso: ver_widget.py SALIDA      Necesita python3-pyside6. Usa el servidor de mentira, no el tuyo."""
import importlib.util, json, os, sys, tempfile, threading
from pathlib import Path
sys.dont_write_bytecode = True
os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software", QT_QUICK_CONTROLS_STYLE="org.kde.desktop", QT_QPA_PLATFORMTHEME="kde")
AQUI = Path(__file__).resolve().parent; sys.path.insert(0, str(AQUI))
import servidor_falso as sf
from PySide6.QtCore import QEventLoop, QTimer, QUrl
from PySide6.QtQuick import QQuickView
from PySide6.QtWidgets import QApplication
paquete, salida = AQUI.parent / "paquete", Path(sys.argv[1]); ui = paquete / "contents/ui"
spec = importlib.util.spec_from_file_location("datos", paquete / "contents/code/proxmenux_datos.py"); d = importlib.util.module_from_spec(spec); spec.loader.exec_module(d)
tmp = tempfile.TemporaryDirectory(); casos = {}
d.leer_token, d.notificar = lambda: sf.VALIDOS[0], lambda *a: True
for caso in ("normal", "copiando", "fallo", "falta", "detenido"):
    s = sf.arrancar(sf.mundo_del_caso(caso, d.Horario)); threading.Thread(target=s.serve_forever, daemon=True).start()
    lugar = Path(tmp.name, caso); d.PANEL, d.MARCHA, d.PREFERENCIAS, d.MEMORIA = f"http://127.0.0.1:{s.server_port}", lugar / "m", lugar / "p", lugar / "e"
    casos[caso] = d.leer(); s.shutdown()
app = QApplication([]); hechas = []
QML = 'import QtQuick\nimport org.kde.kirigami as Kirigami\nimport "file://%s"\nRectangle { width: %d; height: %d; color: Kirigami.Theme.backgroundColor; property var d: null\n%s }'
def abrir(archivo, w, h, cuerpo, dato):
    f = Path(tmp.name, archivo + ".qml"); f.write_text(QML % (ui, w, h, cuerpo)); v = QQuickView(); v.setInitialProperties({"d": dato}); v.setSource(QUrl.fromLocalFile(str(f)))
    for e in v.errors(): print("ERROR", e.toString())
    v.show(); hechas.append((v, archivo))
abrir("barra.png", 900, 170, '''Column { x: 8; y: 8; spacing: 10; Repeater { model: [46, 30]; Row { id: f; required property int modelData; spacing: 6; Repeater { model: d.length; Pastilla { required property int index; height: f.modelData; width: implicitWidth; equipos: d[index].equipos; falla: d[index].falla; viejo: d[index].viejo } } } }
  Row { spacing: 6; Repeater { model: d.length; Pastilla { required property int index; vertical: true; width: 46; height: implicitHeight; equipos: d[index].equipos; falla: d[index].falla; viejo: d[index].viejo } } } }''',
  [dict(c, viejo=False) for c in casos.values()] + [{"equipos": [], "viejo": True, "falla": {"clase": "clave", "mensaje": ""}}, {"equipos": casos["normal"]["equipos"], "viejo": True, "falla": {"clase": "red", "mensaje": ""}}])
MENU = 'Menu { anchors.fill: parent; datos: d; equipos: d.equipos; prefs: d.preferencias; falla: d.falla; viejo: %s; leido: d.equipos.length ? Date.now() : 0; solapa: "%s"; casillas: %s }'
def con(caso, **p): return dict(casos[caso], preferencias=dict(casos[caso]["preferencias"], **p))
abrir("equipos.png", 1116, 720, MENU % ("false", "equipos", "true"), con("copiando"))
abrir("equipos-todas.png", 1500, 720, MENU % ("false", "equipos", "true"), con("detenido", columnas=d.COLUMNAS, orden={"columna": "memoria", "sentido": "desc"}))
abrir("equipos-mediano.png", 760, 720, MENU % ("false", "equipos", "true"), con("normal"))
abrir("equipos-angosto.png", 380, 720, MENU % ("false", "equipos", "false"), con("normal"))
abrir("copias.png", 1116, 720, MENU % ("false", "copias", "true"), con("copiando"))
abrir("copias-angosto.png", 380, 720, MENU % ("false", "copias", "true"), con("fallo"))
abrir("sin-token.png", 900, 420, MENU % ("true", "equipos", "true"), dict(casos["normal"], equipos=[], falla={"clase": "clave", "mensaje": "Falta la dirección de ProxMenux."}))
lazo = QEventLoop(); QTimer.singleShot(2500, lazo.quit); lazo.exec()
for v, archivo in hechas: v.grabWindow().save(str(salida / archivo))
print(len(hechas), "imágenes"); os._exit(0)
