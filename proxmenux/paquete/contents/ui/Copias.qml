import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3
import "Tabla.js" as Tabla

// Copias de cada equipo, de la próxima en hacerse a la más lejana.
Item {
    id: q
    property var equipos: []
    property double ahora: Date.now()
    property real entrada: 1
    readonly property var filas: equipos.slice().sort((a, b) => urgencia(a) - urgencia(b) || (a.copia.proxima || 9e12) - (b.copia.proxima || 9e12) || a.id - b.id)
    readonly property bool angosto: width < 620
    function urgencia(e) { const s = e.copia.situacion; return s === "copiando" ? 0 : s === "fallo" || s === "atrasada" || s === "sin_copia" ? 1 : 2 }
    function tono(n) { return n === "bien" ? Kirigami.Theme.positiveTextColor : n === "mal" ? Kirigami.Theme.negativeTextColor : n === "alerta" ? Kirigami.Theme.neutralTextColor : n === "acento" ? Kirigami.Theme.focusColor : Kirigami.Theme.disabledTextColor }

    Flickable {
        id: rueda
        anchors.fill: parent
        clip: true
        contentWidth: width; contentHeight: pila.height
        boundsBehavior: Flickable.StopAtBounds
        PC3.ScrollBar.vertical: PC3.ScrollBar { policy: rueda.contentHeight > rueda.height + 1 ? PC3.ScrollBar.AlwaysOn : PC3.ScrollBar.AlwaysOff }
        Column {
            id: pila
            width: rueda.width - (rueda.contentHeight > rueda.height + 1 ? 12 : 0)
            spacing: 4
            Repeater {
                model: q.filas.length
                Rectangle {
                    id: f
                    required property int index
                    readonly property var e: q.filas[index]
                    readonly property var c: e ? e.copia : ({})
                    readonly property var s: Tabla.situaciones[c.situacion] || Tabla.situaciones.espera
                    readonly property color color2: q.tono(s.color)
                    readonly property real paso: Math.max(0, Math.min(1, q.entrada * 2 - Math.min(index, 14) * 0.07))
                    width: pila.width; height: q.angosto ? 62 : 44; radius: 6
                    color: Qt.alpha(Kirigami.Theme.textColor, sobre.hovered ? 0.1 : 0.05)
                    opacity: paso
                    transform: Translate { y: (1 - f.paso) * 14 }
                    HoverHandler { id: sobre }
                    Rectangle { x: 2; y: 5; width: 3; height: parent.height - 10; radius: 1.5; color: f.color2 }

                    component Dato: Column {
                        property string arriba
                        property string abajo
                        property bool fuerte: false
                        y: q.angosto ? 5 : (f.height - height) / 2
                        Text { width: parent.width; elide: Text.ElideRight; text: parent.arriba; color: Kirigami.Theme.textColor; font { pixelSize: 13; weight: parent.fuerte ? Font.DemiBold : Font.Normal; features: { "tnum": 1 } } }
                        Text { width: parent.width; elide: Text.ElideRight; text: parent.abajo; color: Kirigami.Theme.textColor; opacity: 0.66; font { pixelSize: 11; features: { "tnum": 1 } } }
                    }
                    readonly property real u: (width - 28 - 112) / (q.angosto ? 2 : 10)
                    Dato {
                        x: 14; width: q.angosto ? f.width - 148 : f.u * 3 - 8; fuerte: true
                        arriba: f.e ? f.e.nombre : ""
                        abajo: f.e ? (f.e.clase === "vm" ? "VM" : f.e.clase.toUpperCase()) + " · " + f.e.id + (f.c.horario ? " · " + f.c.horario + ", con " + f.c.quien : "") : ""
                    }
                    Dato {
                        x: q.angosto ? 14 : 14 + f.u * 3; width: q.angosto ? f.width - 28 : f.u * 3.6 - 8
                        y: q.angosto ? 39 : (f.height - height) / 2
                        arriba: q.angosto ? "" : f.c.ultima ? "Última: " + Tabla.fecha(f.c.ultima) : "Todavía no tiene copias"
                        abajo: !f.c.ultima ? (q.angosto ? "Todavía no tiene copias" : "") : (q.angosto ? "Última " + Tabla.fecha(f.c.ultima) : "hace " + Tabla.lapso(q.ahora / 1000 - f.c.ultima)) + " · " + f.c.ultima_tamano + (q.angosto ? "" : " · " + f.c.cantidad + (f.c.cantidad === 1 ? " guardada" : " guardadas"))
                        Component.onCompleted: children[0].visible = Qt.binding(() => !q.angosto)
                    }
                    Dato {
                        visible: !q.angosto
                        x: 14 + f.u * 6.6; width: f.u * 3.4 - 8
                        arriba: f.c.proxima ? "Próxima: " + Tabla.fecha(f.c.proxima) : "Sin próxima copia"
                        abajo: f.c.proxima ? "en " + Tabla.lapso(f.c.proxima - q.ahora / 1000) + " · " + f.c.donde : ""
                    }
                    Rectangle {
                        anchors { right: parent.right; rightMargin: 10 }
                        y: q.angosto ? 9 : (f.height - height) / 2
                        width: 112; height: 24; radius: 6; color: Qt.alpha(f.color2, 0.15)
                        Text { anchors.centerIn: parent; text: f.c.situacion === "copiando" ? "Copiando " + Tabla.lapso(q.ahora / 1000 - f.c.desde) : f.s.texto; color: f.color2; font { pixelSize: 12; weight: Font.Medium } }
                        SequentialAnimation on opacity {
                            running: f.c.situacion === "copiando"; loops: Animation.Infinite; alwaysRunToEnd: true
                            NumberAnimation { to: 0.45; duration: 700; easing.type: Easing.InOutSine }
                            NumberAnimation { to: 1; duration: 700; easing.type: Easing.InOutSine }
                        }
                    }
                }
            }
        }
    }
}
