import QtQuick
import org.kde.kirigami as Kirigami
import "Tabla.js" as Tabla

// Lo que se ve en la barra: cuántos equipos andan y cómo están las copias, con el color de la situación.
Item {
    id: p
    property var equipos: []
    property var falla: null
    property bool viejo: true
    property bool vertical: false
    property bool abierto: false
    property bool encima: false

    readonly property bool hay: equipos.length > 0 && !viejo
    readonly property var r: Tabla.resumen(equipos)
    readonly property bool faltaClave: !!falla && (falla.clase === "clave" || falla.clase === "rechazo")
    readonly property bool copiando: hay && r.copiando.length > 0
    readonly property string nivel: faltaClave ? "alerta" : !hay ? "gris" : r.fallo.length || r.falta.length ? "mal" : copiando ? "acento" : r.detenidos.length ? "alerta" : "bien"
    readonly property color color: nivel === "mal" ? Kirigami.Theme.negativeTextColor : nivel === "alerta" ? Kirigami.Theme.neutralTextColor
        : nivel === "acento" ? Kirigami.Theme.focusColor : nivel === "bien" ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.disabledTextColor
    readonly property string principal: hay ? r.andan + "/" + r.total : "PVE"
    readonly property string detalle: {
        if (faltaClave) return "Configurar"
        if (!hay) return equipos.length || falla ? "Sin conexión" : "Leyendo…"
        if (r.fallo.length) return "Falló copia " + r.fallo[0].id
        if (r.copiando.length) return "Copiando " + r.copiando[0].id
        if (r.falta.length) return "Falta copia"
        if (r.detenidos.length) return r.detenidos.length === 1 ? "1 detenido" : r.detenidos.length + " detenidos"
        return "En marcha"
    }

    readonly property real grueso: vertical ? width : height
    readonly property bool dosLineas: grueso >= 34
    readonly property real letra: Math.max(10, Math.min(17, grueso * (dosLineas ? 0.36 : 0.55)))
    implicitWidth: vertical ? 0 : Math.ceil(icono.width + textos.width + 25)
    implicitHeight: vertical ? Math.ceil(icono.height + textos.height + 14) : 0
    Behavior on implicitWidth { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }

    Rectangle {
        id: fondo
        anchors { fill: parent; topMargin: p.vertical ? 1 : 3; bottomMargin: p.vertical ? 1 : 3; leftMargin: p.vertical ? 3 : 1; rightMargin: p.vertical ? 3 : 1 }
        radius: Math.min(10, height / 2)
        clip: true
        color: Qt.alpha(p.color, p.abierto ? 0.32 : p.encima ? 0.26 : 0.16)
        border { width: 1; color: Qt.alpha(p.color, 0.5) }
        Behavior on color { ColorAnimation { duration: 400 } }
        // Mientras hay una copia en curso, una línea recorre el pie de la pastilla.
        Rectangle {
            visible: p.copiando
            y: parent.height - 3; height: 2; radius: 1; width: parent.width * 0.35; color: p.color
            NumberAnimation on x { running: p.copiando && p.visible; loops: Animation.Infinite; from: 6; to: Math.max(6, fondo.width * 0.65 - 6); duration: 1100; easing.type: Easing.InOutSine }
        }
    }
    Icono {
        id: icono
        width: Math.round(Math.max(14, Math.min(28, p.grueso * 0.5))); height: width
        x: p.vertical ? (p.width - width) / 2 : 9
        y: p.vertical ? 5 : (p.height - height) / 2
        nombre: p.nivel === "mal" ? "alerta" : p.copiando ? "copia" : "equipos"
        tono: p.color
    }
    Column {
        id: textos
        x: p.vertical ? (p.width - width) / 2 : icono.x + icono.width + 6
        y: p.vertical ? icono.y + icono.height + 2 : (p.height - height) / 2
        spacing: -2
        Text {
            text: p.principal
            color: Kirigami.Theme.textColor
            anchors.horizontalCenter: p.vertical ? parent.horizontalCenter : undefined
            font { pixelSize: p.vertical ? Math.max(9, p.width * 0.27) : p.letra; weight: Font.DemiBold; features: { "tnum": 1 } }
        }
        Text {
            visible: p.dosLineas && !p.vertical
            text: p.detalle
            color: p.color
            font { pixelSize: Math.max(9, p.letra * 0.72); weight: Font.Medium }
        }
    }
}
