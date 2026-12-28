import QtQuick

Item {
    id: v
    property var p
    property var datos
    readonly property real ancho: (width - 20) * (width < 480 ? 0.27 : 0.245)
    readonly property real hueco: (width - 20 - 3 * ancho) / 2
    property int fase: 0
    Timer { interval: 120; repeat: true; running: !Tema.fluido && v.visible && v.p.nodos.some(n => n.fluye); onTriggered: v.fase = (v.fase + 2) % 14 }

    property real avance: 0
    NumberAnimation on avance { running: Tema.fluido && v.visible && v.p.nodos.some(n => n.fluye); from: 0; to: 1; duration: 2600; loops: Animation.Infinite }

    Repeater {
        model: v.p.nodos.length
        Item {
            id: nodo
            required property int index
            readonly property var n: v.p.nodos[index] || ({ color: "#6e7480", rotulo: "", valor: "", situacion: "", icono: "ups", fluye: false })
            readonly property color tono: Tema.tono(n.color)
            readonly property color tonoFlujo: n.colorFlujo ? Tema.tono(n.colorFlujo) : "transparent"
            x: 10 + index * (v.ancho + v.hueco); y: 2
            width: v.ancho; height: v.height - 14
            readonly property real k: Math.min(height / 180, width / 150)
            Rectangle {
                anchors.fill: parent
                radius: 14; color: Qt.alpha(nodo.tono, 0.07); border { width: 2; color: nodo.tono }
                Behavior on border.color { ColorAnimation { duration: 300 } }
            }
            Column {
                anchors.centerIn: parent
                spacing: 7 * nodo.k
                Icono {
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: Math.max(18, 50 * nodo.k); height: width
                    nombre: nodo.n.icono; tono: nodo.tono
                }
                Text { anchors.horizontalCenter: parent.horizontalCenter; text: nodo.n.rotulo; color: Tema.texto; font.pixelSize: Math.max(11, Math.min(20, 14 * nodo.k)) }
                Text { anchors.horizontalCenter: parent.horizontalCenter; text: nodo.n.valor; color: Tema.fuerte; font.pixelSize: Math.max(14, Math.min(36, 25 * nodo.k)) }
                Text { anchors.horizontalCenter: parent.horizontalCenter; text: nodo.n.situacion; color: Tema.texto; font.pixelSize: Math.max(10, Math.min(18, 12.5 * nodo.k)) }
            }
            // La línea desaparece si no pasa energía, igual que en el sitio.
            Item {
                visible: nodo.index < 2 && nodo.n.fluye
                x: parent.width; width: v.hueco; height: 16
                anchors.verticalCenter: parent.verticalCenter
                // Pulsos de energía: tres estelas que recorren la línea sin saltos.
                Item {
                    id: via
                    visible: Tema.fluido
                    clip: true
                    x: 5; width: parent.width - 19; height: 8; anchors.verticalCenter: parent.verticalCenter
                    Rectangle { width: parent.width; height: 3; radius: 1.5; anchors.verticalCenter: parent.verticalCenter; color: Qt.alpha(nodo.tonoFlujo, 0.28) }
                    Repeater {
                        model: Tema.fluido ? 3 : 0
                        Item {
                            required property int index
                            readonly property real largo: Math.max(16, via.width * 0.3)
                            x: ((v.avance + index / 3) % 1) * (via.width + largo) - largo
                            width: largo; height: 8
                            Rectangle {
                                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter }
                                height: 4; radius: 2
                                gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: Qt.alpha(nodo.tonoFlujo, 0) } GradientStop { position: 1; color: nodo.tonoFlujo } }
                            }
                            Rectangle { anchors { right: parent.right; verticalCenter: parent.verticalCenter } width: 8; height: 8; radius: 4; color: Qt.lighter(nodo.tonoFlujo, 1.35) }
                        }
                    }
                }
                Item {
                    visible: !Tema.fluido
                    clip: true
                    width: parent.width - 12; height: 3; anchors.verticalCenter: parent.verticalCenter
                    Repeater {
                        model: Math.ceil(v.hueco / 14) + 1
                        Rectangle { required property int index; x: index * 14 - 14 + v.fase; width: 8; height: 3; radius: 1.5; color: nodo.tonoFlujo }
                    }
                }
                Text { anchors { right: parent.right; rightMargin: 1; verticalCenter: parent.verticalCenter } text: "▶"; color: nodo.tonoFlujo; font.pixelSize: 14 }
            }
        }
    }
}
