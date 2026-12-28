import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3
import "Tabla.js" as Tabla

// La lista de VM y LXC. Con lugar es una tabla; si no entran las columnas tildadas, pasa a tarjetas.
Item {
    id: q
    property var equipos: []
    property var columnas: ["nombre"]
    property var orden: ({ columna: "", sentido: "asc" })
    property string texto: ""
    property string tipo: ""
    property string estado: ""
    property double ahora: Date.now()
    property real entrada: 1
    signal ordenar(string columna)

    readonly property var filas: Tabla.elegir(equipos, texto, tipo, estado, orden)
    readonly property var visibles: Tabla.columnas.filter(c => columnas.includes(c.clave))
    readonly property real hueco: 10
    readonly property real minimo: visibles.reduce((t, c) => t + c.minimo + hueco, 14)
    readonly property bool tarjetas: width < minimo
    // Ancho de cada columna: su mínimo más la parte que le toca de lo que sobra.
    readonly property var anchos: {
        const sobra = Math.max(0, width - 8 - minimo), partes = visibles.reduce((t, c) => t + c.estira, 0) || 1
        return visibles.map(c => Math.floor(c.minimo + sobra * c.estira / partes))
    }
    readonly property var posiciones: { let x = 14; return anchos.map(a => { const p = x; x += a + hueco; return p }) }

    Item {
        id: titulos
        width: parent.width; height: q.tarjetas ? 0 : 26; visible: !q.tarjetas
        Repeater {
            model: q.tarjetas ? 0 : q.visibles.length
            Item {
                id: titulo
                required property int index
                readonly property var col: q.visibles[index] || Tabla.columnas[0]
                readonly property bool manda: q.orden.columna === col.clave
                x: q.posiciones[index] || 0; width: q.anchos[index] || 0; height: 26
                activeFocusOnTab: true
                Accessible.role: Accessible.Button
                Accessible.name: "Ordenar por " + col.titulo
                Keys.onReturnPressed: q.ordenar(col.clave)
                Keys.onSpacePressed: q.ordenar(col.clave)
                Text {
                    anchors.verticalCenter: parent.verticalCenter; width: parent.width; elide: Text.ElideRight
                    readonly property bool entra: medida.advanceWidth + 14 <= titulo.width
                    text: (entra ? titulo.col.titulo : titulo.col.corto || titulo.col.titulo) + (titulo.manda ? (q.orden.sentido === "desc" ? " ↓" : " ↑") : "")
                    color: titulo.manda || sobre.containsMouse || titulo.activeFocus ? Kirigami.Theme.textColor : Qt.alpha(Kirigami.Theme.textColor, 0.7)
                    font { pixelSize: 12; weight: titulo.manda ? Font.DemiBold : Font.Normal }
                    TextMetrics { id: medida; font.pixelSize: 12; text: titulo.col.titulo }
                }
                MouseArea { id: sobre; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: q.ordenar(titulo.col.clave) }
            }
        }
    }

    Flickable {
        id: rueda
        anchors { top: titulos.bottom; left: parent.left; right: parent.right; bottom: parent.bottom }
        clip: true
        contentWidth: width; contentHeight: pila.height
        boundsBehavior: Flickable.StopAtBounds
        PC3.ScrollBar.vertical: PC3.ScrollBar { policy: rueda.contentHeight > rueda.height + 1 ? PC3.ScrollBar.AlwaysOn : PC3.ScrollBar.AlwaysOff }
        Grid {
            id: pila
            readonly property real util: rueda.width - (rueda.contentHeight > rueda.height + 1 ? 12 : 0)
            width: util
            columns: q.tarjetas ? Math.max(1, Math.floor((util + 6) / 326)) : 1
            spacing: q.tarjetas ? 6 : 4
            Repeater {
                // Con un número como modelo, las filas se actualizan sin destruirse en cada lectura.
                model: q.filas.length
                Rectangle {
                    id: fila
                    required property int index
                    readonly property var e: q.filas[index] || null
                    readonly property real paso: Math.max(0, Math.min(1, q.entrada * 2 - Math.min(index, 14) * 0.07))
                    width: Math.floor((pila.util - pila.spacing * (pila.columns - 1)) / pila.columns)
                    // En una tabla con lugar de sobra las filas se separan un poco más.
                    height: q.tarjetas ? tarjeta.height + 18 : Math.max(32, Math.min(42, (rueda.height - pila.spacing * (q.filas.length - 1)) / Math.max(1, q.filas.length)))
                    radius: 6
                    color: Qt.alpha(Kirigami.Theme.textColor, sobreFila.hovered ? 0.1 : 0.05)
                    opacity: paso
                    transform: Translate { y: (1 - fila.paso) * 14 }
                    HoverHandler { id: sobreFila }
                    Rectangle {
                        x: 2; y: 5; width: 3; height: parent.height - 10; radius: 1.5
                        color: !fila.e ? "transparent" : fila.e.copia.situacion === "copiando" ? Kirigami.Theme.focusColor : fila.e.anda ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.negativeTextColor
                        SequentialAnimation on opacity {
                            running: !!fila.e && fila.e.copia.situacion === "copiando"; loops: Animation.Infinite; alwaysRunToEnd: true
                            NumberAnimation { to: 0.3; duration: 700; easing.type: Easing.InOutSine }
                            NumberAnimation { to: 1; duration: 700; easing.type: Easing.InOutSine }
                        }
                    }
                    // Tabla
                    Repeater {
                        model: q.tarjetas ? 0 : q.visibles.length
                        Celda {
                            required property int index
                            x: q.posiciones[index] || 0; width: q.anchos[index] || 0; height: fila.height
                            clave: q.visibles[index] ? q.visibles[index].clave : ""
                            e: fila.e; ahora: q.ahora
                        }
                    }
                    // Tarjeta
                    Column {
                        id: tarjeta
                        visible: q.tarjetas
                        x: 14; y: 8; width: parent.width - 24; spacing: 4
                        readonly property var arriba: q.visibles.filter(c => ["nombre", "tipo", "estado"].includes(c.clave))
                        readonly property var resto: q.visibles.filter(c => !["nombre", "tipo", "estado"].includes(c.clave))
                        readonly property int porFila: Math.max(2, Math.floor(width / 128))
                        Row {
                            width: parent.width; spacing: 8
                            Repeater {
                                model: q.tarjetas ? tarjeta.arriba.length : 0
                                Celda {
                                    required property int index
                                    readonly property var col: tarjeta.arriba[index] || Tabla.columnas[0]
                                    readonly property real otras: tarjeta.arriba.reduce((t, c) => t + (c.clave === "nombre" ? 0 : c.minimo + 8), 0)
                                    clave: col.clave; e: fila.e
                                    width: col.clave === "nombre" ? tarjeta.width - otras : col.minimo; height: 22
                                }
                            }
                        }
                        Grid {
                            width: parent.width; columns: tarjeta.porFila; columnSpacing: 10; rowSpacing: 5
                            Repeater {
                                model: q.tarjetas ? tarjeta.resto.length : 0
                                Column {
                                    id: dato
                                    required property int index
                                    readonly property var col: tarjeta.resto[index] || Tabla.columnas[0]
                                    width: Math.floor((tarjeta.width - 10 * (tarjeta.porFila - 1)) / tarjeta.porFila)
                                    Text { width: parent.width; elide: Text.ElideRight; text: dato.col.corto || dato.col.titulo; color: Kirigami.Theme.textColor; opacity: 0.62; font.pixelSize: 11 }
                                    Celda { width: parent.width; height: 26; clave: dato.col.clave; e: fila.e; ahora: q.ahora }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    Text {
        anchors.centerIn: rueda
        visible: q.equipos.length > 0 && q.filas.length === 0
        text: "Ningún equipo coincide con lo que buscás."
        color: Kirigami.Theme.textColor; opacity: 0.7; font.pixelSize: 14
    }
}
