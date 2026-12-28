import QtQuick
import QtQuick.Controls as QQC2

Item {
    id: v
    property var p
    property var datos
    // Ancho de cada columna según su contenido; lo que sobra se reparte y, si falta, la tabla se desliza.
    readonly property var pesos: p.columnas.map((c, i) => c.ancho && !p.cabecera ? c.ancho : 18 + 7.3 * Math.max(p.cabecera ? c.nombre.length : 0, ...p.filas.map(f => f[i].texto.length)))
    readonly property real suma: pesos.reduce((a, b) => a + b, 0)
    readonly property real extra: Math.max(0, (width - 16 - suma) / Math.max(1, pesos.length - (p.cabecera ? 0 : 1)))
    Flickable {
        id: hoja
        anchors { fill: parent; leftMargin: 8; rightMargin: 8; bottomMargin: 6 }
        contentWidth: Math.max(width, v.suma); contentHeight: col.height
        clip: true; boundsBehavior: Flickable.StopAtBounds
        QQC2.ScrollBar.vertical: Barrita {}
        QQC2.ScrollBar.horizontal: Barrita {}
        Column {
            id: col
            width: hoja.contentWidth
            Repeater {
                model: (v.p.cabecera ? 1 : 0) + v.p.filas.length
                Item {
                    id: f
                    required property int index
                    readonly property bool titulo: v.p.cabecera && index === 0
                    readonly property var celdas: titulo ? v.p.columnas.map(c => ({ texto: c.nombre, color: Tema.tenue, fondo: false })) : v.p.filas[index - (v.p.cabecera ? 1 : 0)] || []
                    width: col.width; height: titulo ? 28 : 34
                    Row {
                        Repeater {
                            model: f.celdas.length
                            Item {
                                id: celda
                                required property int index
                                readonly property var c: f.celdas[index] || ({ texto: "", color: Tema.texto, fondo: false })
                                width: (v.pesos[index] || 0) + (v.p.cabecera || !v.p.columnas[index].ancho ? v.extra : 0); height: f.height
                                Rectangle { visible: celda.c.fondo; anchors { fill: parent; margins: 3 } radius: 5; color: Tema.tono(celda.c.color) }
                                Text { x: 8; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 12; elide: Text.ElideRight; text: celda.c.texto; color: celda.c.fondo ? (celda.c.color === "#fbb315" ? "#1b1b1f" : "white") : Tema.tono(celda.c.color); font { pixelSize: 13; weight: f.titulo ? Font.Medium : Font.Normal } }
                            }
                        }
                    }
                    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Tema.borde }
                }
            }
        }
    }
}
