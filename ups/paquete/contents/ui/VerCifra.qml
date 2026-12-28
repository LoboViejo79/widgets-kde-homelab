import QtQuick

Rectangle {
    id: v
    property var p
    property var datos
    color: p.fondo ? (Tema.pleno ? p.valores[0].color : Qt.alpha(Tema.tono(p.valores[0].color), 0.2)) : "transparent"
    Behavior on color { ColorAnimation { duration: 300 } }
    topLeftRadius: 0; topRightRadius: 0; bottomLeftRadius: 10; bottomRightRadius: 10
    Row {
        anchors { fill: parent; leftMargin: 10; rightMargin: 10 }
        Repeater {
            model: v.p.valores.length
            Column {
                id: uno
                required property int index
                readonly property var dato: v.p.valores[index] || ({ texto: "", unidad: "", color: Tema.texto, nombre: "" })
                width: parent.width / v.p.valores.length
                anchors.verticalCenter: parent.verticalCenter
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    visible: text !== ""
                    text: uno.dato.nombre; color: Tema.tenue; font.pixelSize: 11
                }
                Cifra {
                    x: 4; width: parent.width - 8
                    tope: Math.min(v.height * (uno.dato.nombre ? 0.42 : 0.62), 64)
                    texto: uno.dato.texto; unidad: uno.dato.unidad
                    tono: v.p.fondo && Tema.pleno ? (uno.dato.color === "#fbb315" ? "#1b1b1f" : "#ffffff") : Tema.tono(uno.dato.color)
                }
            }
        }
    }
}
