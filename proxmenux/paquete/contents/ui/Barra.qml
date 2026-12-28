import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    id: b
    property real parte: 0
    property color tono: Kirigami.Theme.focusColor
    height: 3; radius: 1.5
    color: Qt.alpha(Kirigami.Theme.textColor, 0.16)
    Rectangle {
        height: parent.height; radius: parent.radius; color: b.tono
        width: b.parte <= 0 ? 0 : Math.max(2, parent.width * Math.min(1, b.parte))
        Behavior on width { NumberAnimation { duration: 500; easing.type: Easing.OutCubic } }
    }
}
