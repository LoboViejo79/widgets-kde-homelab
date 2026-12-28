#!/usr/bin/env python3
"""Dibuja el widget de la barra fuera de pantalla: la pastilla en cada situación y el menú, con el tema de Plasma actual.

Uso: ver_barra.py PAQUETE DATOS SALIDA     (PAQUETE: carpeta creada con «instalar.sh armar CARPETA»)
"""
import json, os, sys, tempfile
from pathlib import Path
os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software", QT_QUICK_CONTROLS_STYLE="org.kde.desktop", QT_QPA_PLATFORMTHEME="kde")
from PySide6.QtCore import QEventLoop, QTimer, QUrl
from PySide6.QtQuick import QQuickView
from PySide6.QtWidgets import QApplication
ui, datos, salida = Path(sys.argv[1], "contents/ui").resolve(), Path(sys.argv[2]), Path(sys.argv[3])
# Los avisos salen directo por stderr: atraparlos desde Python traba el hilo que carga el QML.
app = QApplication([])
casos = [json.loads((datos / f"sim-{n}.json").read_text())["resumen"] for n in ("normal", "anormal", "corte", "agotada", "sindatos")]
cargando = dict(casos[0], codigo=2, estado="Cargando batería", color="#2370cd", carga=dict(casos[0]["carga"], texto="80"))
baja = dict(casos[1], nivel="baja", tension=dict(casos[1]["tension"], texto="189"))
casos = [casos[0], casos[1], baja, cargando, casos[2], casos[3], casos[4], None]
QML = '''import QtQuick
import org.kde.kirigami as Kirigami
import "file://%s"
Rectangle { id: v; width: %d; height: %d; color: Kirigami.Theme.backgroundColor; property var casos: []; property var d: null; property string pest: "Ahora"
  Colores { id: col; paleta: true }
  %s
}'''
barra = '''Column { x: 8; y: 8; spacing: 10
    Repeater { model: [46, 30]; Row { id: fila; required property int modelData; spacing: 6; height: modelData
      Repeater { model: v.casos.length; Pastilla { required property int index; height: fila.modelData; width: implicitWidth; resumen: v.casos[index]; viejo: !v.casos[index]; tono: c => col.estados[c] || c } } } }
    Row { spacing: 6; Repeater { model: v.casos.length; Pastilla { required property int index; vertical: true; width: 46; height: implicitHeight; resumen: v.casos[index]; viejo: !v.casos[index]; tono: c => col.estados[c] || c } } } }'''
menu = 'Tablero { anchors.fill: parent; integrado: true; datos: v.d; viejo: false; ultimaBuena: Date.now(); pestana: v.pest }'
hechas, tmp = [], Path(tempfile.mkdtemp())
def abrir(archivo, w, h, cuerpo, **props):
    f = tmp / (archivo + ".qml"); f.write_text(QML % (ui, w, h, cuerpo))
    m = QQuickView(); m.setInitialProperties(props); m.setSource(QUrl.fromLocalFile(str(f)))
    for e in m.errors(): print(e.toString())
    m.show(); hechas.append((m, archivo))
abrir("barra.png", 1010, 180, barra, casos=casos)
for n, w, h in [("Ahora", 684, 738), ("Gráficos", 684, 738), ("Cortes de luz", 684, 738), ("Técnico", 684, 738), ("Ayuda", 684, 738), ("sim-corte", 684, 738), ("Ahora", 360, 600)]:
    d = json.loads((datos / f"{n}.json").read_text()); abrir(f"menu-{n.replace(' ', '_')}-{w}.png", w, h, menu, d=d, pest=d["pestana"])
def esperar(ms):
    lazo = QEventLoop(); QTimer.singleShot(ms, lazo.quit); lazo.exec()
esperar(2500)
# Cuatro cuadros seguidos del corte simulado, para ver que la energía avanza y la pastilla late.
for i in range(4):
    for m, archivo in hechas:
        if archivo in ("barra.png", "menu-sim-corte-684.png"): m.grabWindow().save(str(salida / f"cuadro{i}-{archivo}"))
    esperar(230)
for m, archivo in hechas: m.grabWindow().save(str(salida / archivo))
print(len(hechas), "imágenes")
for f in tmp.iterdir(): f.unlink()
tmp.rmdir()
