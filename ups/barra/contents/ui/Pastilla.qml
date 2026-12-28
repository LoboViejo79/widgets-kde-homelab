import QtQuick
import org.kde.kirigami as Kirigami

// Lo que se ve en la barra: ícono, tensión y estado, con el color de la situación.
Item {
    id: p
    property var resumen: null
    property bool viejo: true
    property bool vertical: false
    property bool abierto: false
    property bool encima: false
    property var tono: c => c

    readonly property bool hay: resumen !== null && !viejo
    readonly property int codigo: hay ? resumen.codigo : 0
    readonly property bool enBateria: codigo === 5 || codigo === 6
    readonly property color color: tono(hay ? resumen.color : "#6e7480")
    // Con luz importa la tensión; sin luz, cuánta batería queda y para cuánto alcanza.
    readonly property string principal: !hay || codigo === 0 ? "UPS" : enBateria ? unir(resumen.carga) : unir(resumen.tension)
    readonly property string detalle: {
        if (viejo) return "Sin conexión"
        if (codigo === 0) return "Sin datos"
        if (codigo === 6) return "Agotándose"
        if (enBateria) return resumen.minutos.vacio ? "Sin luz" : "Sin luz · " + unir(resumen.minutos)
        if (codigo === 4) return "Revisar"
        if (resumen.nivel === "alta") return "▲ Alta"
        if (resumen.nivel === "baja") return "▼ Baja"
        return codigo === 2 ? "Carga " + unir(resumen.carga) : "Normal"
    }
    function unir(v) { return v.texto + (v.unidad === "%" ? "" : " ") + v.unidad }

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
        property real fuerza: p.abierto ? 0.32 : p.encima ? 0.26 : 0.16
        color: Qt.alpha(p.color, fuerza)
        border { width: 1; color: Qt.alpha(p.color, 0.5) }
        Behavior on color { ColorAnimation { duration: 400 } }
        // Late despacio sólo si no hay luz, para que se note sin molestar.
        SequentialAnimation on opacity {
            running: p.enBateria
            loops: Animation.Infinite
            onStopped: fondo.opacity = 1
            NumberAnimation { to: 0.45; duration: 900; easing.type: Easing.InOutSine }
            NumberAnimation { to: 1; duration: 900; easing.type: Easing.InOutSine }
        }
    }
    Icono {
        id: icono
        width: Math.round(Math.max(14, Math.min(30, p.grueso * (p.vertical ? 0.5 : 0.52)))); height: width
        x: p.vertical ? (p.width - width) / 2 : 9
        y: p.vertical ? 5 : (p.height - height) / 2
        nombre: p.enBateria ? "ups" : "calle"
        tono: p.color
    }
    Column {
        id: textos
        x: p.vertical ? (p.width - width) / 2 : icono.x + icono.width + 6
        y: p.vertical ? icono.y + icono.height + 2 : (p.height - height) / 2
        spacing: -2
        Text {
            text: p.vertical ? p.principal.replace(" ", "") : p.principal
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
