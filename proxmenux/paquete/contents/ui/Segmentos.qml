import QtQuick
import org.kde.kirigami as Kirigami

// Botones de filtro pegados, como los de ProxMenux. `opciones`: [{ clave, texto, cantidad }]
Rectangle {
    id: s
    property var opciones: []
    property string elegida: ""
    signal elegir(string clave)
    implicitWidth: fila.width + 6; implicitHeight: 32; radius: 8
    color: "transparent"; border { width: 1; color: Qt.alpha(Kirigami.Theme.textColor, 0.16) }
    Row {
        id: fila
        x: 3; y: 3; spacing: 2
        Repeater {
            model: s.opciones.length
            Rectangle {
                id: b
                required property int index
                readonly property var o: s.opciones[index] || ({ clave: "", texto: "" })
                readonly property bool activa: s.elegida === o.clave
                width: rotulo.width + 18; height: 26; radius: 6
                color: activa ? Kirigami.Theme.focusColor : zona.containsMouse || activeFocus ? Qt.alpha(Kirigami.Theme.textColor, 0.1) : "transparent"
                Behavior on color { ColorAnimation { duration: 160 } }
                activeFocusOnTab: true
                Accessible.role: Accessible.RadioButton
                Accessible.name: o.texto
                Accessible.checked: activa
                Keys.onReturnPressed: s.elegir(o.clave)
                Keys.onSpacePressed: s.elegir(o.clave)
                Row {
                    id: rotulo
                    anchors.centerIn: parent
                    spacing: 5
                    Text { id: letra; text: b.o.texto; color: b.activa ? Kirigami.Theme.highlightedTextColor : Kirigami.Theme.textColor; font { pixelSize: 13; weight: b.activa ? Font.DemiBold : Font.Normal } }
                    Text { visible: b.o.cantidad !== undefined; anchors.baseline: letra.baseline; text: b.o.cantidad ?? ""; color: letra.color; opacity: 0.75; font.pixelSize: 11 }
                }
                MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: s.elegir(b.o.clave) }
            }
        }
    }
}
