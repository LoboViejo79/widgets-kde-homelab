import QtQuick
import "Tiempo.js" as Tiempo

Item {
    id: v
    property var p
    property var datos
    readonly property real nombres: p.eje ? Math.min(width * 0.3, 6 + Math.max(0, ...p.renglones.map(r => r.nombre.trim().length)) * 7.4) : 0
    readonly property real x0: 10 + nombres + (nombres ? 8 : 0)
    readonly property real ancho: width - x0 - 10
    readonly property real pie: ley.visible ? ley.height + 12 : 8
    readonly property bool conEje: p.eje && height > 90
    readonly property real alto: Math.max(8, height - pie - (conEje ? 20 : 0))
    function px(t) { return x0 + ancho * Math.max(0, Math.min(1, (t - datos.desde) / (datos.hasta - datos.desde))) }

    Repeater {
        model: v.conEje && v.p.renglones.length ? Tiempo.marcas(v.datos.desde, v.datos.hasta, v.datos.huso, v.ancho) : []
        Item {
            id: marca
            required property var modelData
            x: v.px(modelData.t); height: v.alto + 20
            Rectangle { width: 1; height: v.alto; color: Tema.borde }
            Text { x: Math.min(-width / 2, v.width - marca.x - width - 2); y: v.alto + 4; text: marca.modelData.texto; color: Tema.eje; font.pixelSize: 11 }
        }
    }
    Repeater {
        model: v.p.renglones.length
        Item {
            id: r
            required property int index
            readonly property var fila: v.p.renglones[index] || ({ nombre: "", tramos: [] })
            readonly property real paso: v.alto / v.p.renglones.length
            y: index * paso; width: v.width; height: paso
            Text { visible: v.p.eje; x: 10; width: v.nombres; anchors.verticalCenter: parent.verticalCenter; horizontalAlignment: Text.AlignRight; text: r.fila.nombre; color: Tema.texto; elide: Text.ElideRight; font.pixelSize: Math.min(12, r.paso * 0.75) }
            Repeater {
                model: r.fila.tramos
                Rectangle {
                    required property var modelData
                    x: v.px(modelData.a); width: Math.max(1.5, v.px(modelData.b) - x)
                    height: v.p.eje ? Math.min(r.paso * 0.75, 46) : r.paso; anchors.verticalCenter: parent.verticalCenter
                    color: Tema.tono(modelData.color)
                    Text { anchors.centerIn: parent; visible: v.p.rotulos && implicitWidth + 8 < parent.width; text: parent.modelData.texto; color: "white"; font { pixelSize: 12; weight: Font.Medium } }
                }
            }
        }
    }
    Repeater {
        model: v.p.eje ? v.datos.cortes : []
        Rectangle { required property var modelData; x: v.px(modelData[0]); width: Math.max(1, v.px(modelData[1]) - x); height: v.alto; color: Qt.alpha(Tema.tono("#d95f14"), 0.2) }
    }
    Leyenda { id: ley; visible: v.p.leyenda.length > 0 && v.height > 60; items: v.p.leyenda; x: 12; width: v.width - 24; anchors { bottom: parent.bottom; bottomMargin: 6 } }
    MouseArea {
        id: raton
        anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton
    }
    Globo {
        mx: raton.mouseX
        texto: {
            if (!raton.containsMouse || raton.mouseX < v.x0 || raton.mouseY > v.alto || !v.p.renglones.length) return ""
            const t = v.datos.desde + (raton.mouseX - v.x0) / v.ancho * (v.datos.hasta - v.datos.desde)
            const r = v.p.renglones[Math.min(v.p.renglones.length - 1, Math.floor(raton.mouseY / v.alto * v.p.renglones.length))]
            const s = r.tramos.find(s => t >= s.a && t <= s.b)
            if (!s) return ""
            const f = x => Tiempo.dia(x, v.datos.huso) + " " + Tiempo.hora(x, v.datos.huso)
            return (v.p.eje ? r.nombre.trim() + ": " : "") + s.texto + "\n" + f(s.a) + " a " + f(s.b)
        }
    }
}
