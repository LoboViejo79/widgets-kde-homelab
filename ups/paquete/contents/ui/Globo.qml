import QtQuick

// Detalle que sigue al mouse dentro de un gráfico.
Rectangle {
    id: g
    property string texto
    property real mx
    visible: texto !== ""
    z: 5
    x: Math.max(4, Math.min(parent.width - width - 4, mx + (mx > parent.width / 2 ? -width - 12 : 12)))
    y: 6
    width: t.implicitWidth + 16; height: t.implicitHeight + 10
    radius: 6; color: Qt.alpha(Tema.globo, 0.94); border { width: 1; color: Tema.bordeGlobo }
    Text { id: t; anchors.centerIn: parent; text: g.texto; color: Tema.fuerte; font.pixelSize: 12 }
}
