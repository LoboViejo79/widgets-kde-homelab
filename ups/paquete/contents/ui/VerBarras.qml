import QtQuick

Item {
    id: v
    property var p
    property var datos
    readonly property real x0: 14 + Math.max(0, ...p.marcas.map(m => m.texto.length)) * 6.6
    readonly property real alto: Math.max(10, height - 28)
    readonly property real paso: (width - x0 - 12) / Math.max(1, p.barras.length)
    function py(y) { return 18 + (alto - 18) * (1 - y / p.y1) }
    Repeater {
        model: v.p.marcas
        Item {
            required property var modelData
            y: v.py(modelData.y)
            Rectangle { x: v.x0; width: v.width - v.x0 - 12; height: 1; color: Tema.borde }
            Text { width: v.x0 - 6; y: -height / 2; horizontalAlignment: Text.AlignRight; text: parent.modelData.texto; color: Tema.eje; font.pixelSize: 11 }
        }
    }
    Repeater {
        model: v.p.barras.length
        Item {
            id: b
            required property int index
            readonly property var d: v.p.barras[index] || ({ v: 0, texto: "", nombre: "" })
            // Con muchas barras se rotula una de cada tantas, para que no se encimen.
            readonly property int cada: Math.ceil(40 / v.paso)
            x: v.x0 + index * v.paso; width: v.paso; height: v.height
            Rectangle { id: cuerpo; width: Math.min(120, v.paso * 0.55); anchors.horizontalCenter: parent.horizontalCenter; y: v.py(b.d.v); height: v.alto - y; color: Tema.tono(v.p.color); opacity: 0.92; topLeftRadius: Math.min(10, height); topRightRadius: Math.min(10, height) }
            Text { anchors.horizontalCenter: parent.horizontalCenter; y: cuerpo.y - height - 2; visible: v.paso > 44 || b.d.v > 0; text: v.paso > 44 ? b.d.texto : b.d.texto.split(" ")[0]; color: Tema.texto; font.pixelSize: 12 }
            Text { anchors.horizontalCenter: parent.horizontalCenter; y: v.alto + 6; visible: b.index % b.cada === 0; text: b.d.nombre; color: Tema.eje; font.pixelSize: 11 }
        }
    }
}
