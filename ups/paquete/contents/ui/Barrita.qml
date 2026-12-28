import QtQuick
import QtQuick.Controls as QQC2

// Barra de desplazamiento fina, igual en cualquier estilo.
QQC2.ScrollBar {
    id: b
    padding: 0
    implicitWidth: 5; implicitHeight: 5
    minimumSize: 0.08
    background: null
    contentItem: Rectangle {
        implicitWidth: 5; implicitHeight: 5; radius: 2.5
        visible: b.size < 0.999
        color: Qt.alpha(Tema.texto, b.pressed ? 0.7 : b.hovered ? 0.5 : 0.28)
    }
}
