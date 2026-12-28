import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3

// Recuadro con título y casillas para tildar. `opciones`: [{ clave, texto, ayuda, tildada, fija }]
Item {
    id: c
    property string titulo
    property string nota
    property var opciones: []
    property alias extra: lugar.data
    signal cambiar(string clave, bool tildada)
    implicitHeight: marco.height
    Rectangle {
        id: marco
        width: parent.width; height: cuerpo.height + 16; radius: 8
        color: "transparent"; border { width: 1; color: Qt.alpha(Kirigami.Theme.textColor, 0.16) }
        Column {
            id: cuerpo
            x: 12; y: 8; width: parent.width - 24; spacing: 5
            Text { text: c.titulo; color: Kirigami.Theme.textColor; font { pixelSize: 12; weight: Font.DemiBold } }
            Flow {
                width: parent.width; spacing: 4
                Repeater {
                    model: c.opciones.length
                    PC3.CheckBox {
                        required property int index
                        readonly property var o: c.opciones[index] || ({ clave: "", texto: "", tildada: false })
                        text: o.texto
                        rightPadding: 10
                        font.pixelSize: 13
                        enabled: !o.fija
                        checked: o.tildada
                        onToggled: { c.cambiar(o.clave, checked); checked = Qt.binding(() => o.tildada) }
                        PC3.ToolTip.text: o.ayuda || ""
                        PC3.ToolTip.visible: hovered && !!o.ayuda
                        PC3.ToolTip.delay: 600
                    }
                }
                Row { id: lugar }
            }
            Text { visible: c.nota !== ""; width: parent.width; wrapMode: Text.WordWrap; text: c.nota; color: Kirigami.Theme.textColor; opacity: 0.65; font.pixelSize: 11 }
        }
    }
}
