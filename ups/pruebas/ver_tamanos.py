#!/usr/bin/env python3
"""Dibuja el widget fuera de pantalla en varios tamaños y guarda las imágenes. Requiere python3-pyside6.

Uso: ver_tamanos.py DATOS SALIDA     (DATOS: carpeta con un JSON de ups_datos.py por pestaña)
"""
import json, os, sys
from pathlib import Path
os.environ.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software", QT_QUICK_CONTROLS_STYLE="Basic")
from PySide6.QtCore import QEventLoop, QTimer, QUrl, qInstallMessageHandler
from PySide6.QtGui import QGuiApplication
from PySide6.QtQuick import QQuickView
datos, salida = Path(sys.argv[1]), Path(sys.argv[2])
ui = Path(__file__).resolve().parents[1] / "paquete/contents/ui/Tablero.qml"
avisos = []
qInstallMessageHandler(lambda tipo, ctx, m: avisos.append(m))
app = QGuiApplication([])
CASOS = [("Ahora", 960, 900), ("Ahora", 1300, 800), ("Ahora", 620, 640), ("Ahora", 380, 700), ("Ahora", 240, 150), ("Ahora", 140, 90),
         ("Cortes de luz", 960, 900), ("Cortes de luz", 420, 700), ("Gráficos", 960, 900), ("Gráficos", 400, 700), ("Técnico", 960, 2700), ("Técnico", 400, 900), ("Ayuda", 960, 760)]
CASOS += [(p.stem, 960, 900) for p in sorted(datos.glob("sim*.json"))]
vistas = []
for nombre, w, h in CASOS:
    v = QQuickView(); v.setResizeMode(QQuickView.SizeRootObjectToView); v.setColor("#345")
    d = json.loads((datos / f"{nombre}.json").read_text())
    v.setInitialProperties({"datos": d if d["ok"] else None, "falla": None if d["ok"] else d, "viejo": not d["ok"], "ultimaBuena": 1.8e12 if d["ok"] else 0, "pestana": d.get("pestana", "Ahora")})
    v.setSource(QUrl.fromLocalFile(str(ui)))
    for e in v.errors(): print(e.toString())
    v.resize(w, h); v.show()
    vistas.append((v, f"{nombre.replace(' ', '_')}-{w}x{h}.png"))
# Se dibujan todas a la vez: una sola espera alcanza para que terminen las animaciones.
lazo = QEventLoop(); QTimer.singleShot(2500, lazo.quit); lazo.exec()
for v, archivo in vistas:
    v.grabWindow().save(str(salida / archivo))
for a in sorted(set(avisos)): print("AVISO", a[:300])
print(len(CASOS), "imágenes,", len(set(avisos)), "avisos")
