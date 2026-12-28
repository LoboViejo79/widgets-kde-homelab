import QtQuick

Flow {
    id: l
    property var items: []
    spacing: 12
    Repeater {
        model: l.items
        Row {
            required property var modelData
            spacing: 6
            Rectangle { width: 14; height: 4; radius: 2; color: Tema.tono(parent.modelData.color); anchors.verticalCenter: parent.verticalCenter }
            Text { text: parent.modelData.texto; color: Tema.texto; font.pixelSize: 12 }
        }
    }
}
