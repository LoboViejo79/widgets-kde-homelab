import QtQuick
import QtQuick.Controls as QQC2

Rectangle {
    id: b
    property string texto
    property string ayuda
    property real tam: 12
    property bool activo: false
    signal tocado()
    implicitWidth: Math.max(26, letra.implicitWidth + 14); implicitHeight: 26; radius: 7
    color: activo ? Tema.activo : zona.containsMouse || activeFocus ? Tema.encima : "transparent"
    border { width: activo ? 1 : 0; color: Tema.acento }
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: ayuda
    Keys.onReturnPressed: tocado()
    Keys.onSpacePressed: tocado()
    Text { id: letra; anchors.centerIn: parent; text: b.texto; color: b.activo ? (Tema.pleno ? "#ffffff" : Tema.fuerte) : Tema.eje; font.pixelSize: b.tam }
    MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: b.tocado() }
    QQC2.ToolTip.visible: zona.containsMouse
    QQC2.ToolTip.text: ayuda
    QQC2.ToolTip.delay: 600
}
