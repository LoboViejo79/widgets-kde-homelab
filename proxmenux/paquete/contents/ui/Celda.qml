import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3
import "Tabla.js" as Tabla

// El dato de una columna para un equipo.
Item {
    id: c
    property string clave
    property var e: null
    property double ahora: Date.now()
    readonly property color texto: Kirigami.Theme.textColor
    readonly property color tenue: Qt.alpha(texto, 0.72)
    // Plasma no trae un violeta: entrega gris. Estos se leen bien sobre oscuro y sobre claro.
    readonly property color violeta: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark ? "#bd93f9" : "#8e44ad"
    readonly property bool medidor: clave === "cpu" || clave === "memoria" || clave === "disco"
    readonly property bool doble: clave === "red" || clave === "es"
    function deUso(p, base) { return p >= 95 ? Kirigami.Theme.negativeTextColor : p >= 86 ? Kirigami.Theme.neutralTextColor : base }
    function deNivel(n) {
        return n === "bien" ? Kirigami.Theme.positiveTextColor : n === "mal" ? Kirigami.Theme.negativeTextColor : n === "alerta" ? Kirigami.Theme.neutralTextColor : n === "acento" ? Kirigami.Theme.focusColor : tenue
    }
    readonly property var situacion: e ? Tabla.situaciones[e.copia.situacion] || Tabla.situaciones.espera : Tabla.situaciones.espera
    implicitHeight: 28

    readonly property string dicho: {
        if (!e) return ""
        switch (clave) {
        case "nombre": return e.nombre
        case "tipo": return (e.clase === "vm" ? "VM" : e.clase.toUpperCase()) + " · " + e.id
        case "estado": return e.anda ? "En ejecución" : e.estado === "stopped" ? "Detenido" : e.estado === "paused" ? "En pausa" : e.estado
        case "etiquetas": return e.etiquetas.join(", ") || "—"
        case "ip": return e.ip || "—"
        case "encendido": return e.encendido_texto
        case "actualizaciones": return e.actualizaciones ? "↑ " + e.actualizaciones : "—"
        case "copia": return e.copia.situacion === "copiando" ? "Copiando…" : e.copia.ultima ? (e.copia.situacion === "fallo" || e.copia.situacion === "atrasada" ? "⚠ " : "") + Tabla.fecha(e.copia.ultima) : situacion.texto
        }
        return ""
    }
    readonly property string ayuda: {
        if (!e) return ""
        switch (clave) {
        case "nombre": return e.nombre + (e.etiquetas.length ? "\nEtiquetas: " + e.etiquetas.join(", ") : "")
        case "ip": return e.ips.join("\n")
        case "cpu": return "CPU: " + e.cpu + " %"
        case "memoria": return "Memoria: " + e.memoria_texto
        case "disco": return e.clase === "vm" && !e.disco ? "Proxmox no puede ver cuánto disco usa esta VM por dentro." : "Disco: " + e.disco_texto
        case "red": return "Recibido " + e.red_texto[0] + ", enviado " + e.red_texto[1] + " desde que arrancó"
        case "es": return "Leído " + e.es_texto[0] + ", escrito " + e.es_texto[1] + " desde que arrancó"
        case "actualizaciones": return e.actualizaciones ? e.actualizaciones + " actualizaciones pendientes" + (e.seguridad ? ", " + e.seguridad + " de seguridad" : "") : ""
        case "copia": return situacion.texto + (e.copia.ultima ? "\nÚltima: " + Tabla.fecha(e.copia.ultima) + ", " + e.copia.ultima_tamano : "") + (e.copia.proxima ? "\nPróxima: " + Tabla.fecha(e.copia.proxima) : "")
        }
        return ""
    }

    // Texto solo
    Rectangle {
        visible: c.clave === "estado"
        anchors.verticalCenter: parent.verticalCenter
        width: Math.min(parent.width, letra.implicitWidth + 12); height: 20; radius: 5
        color: Qt.alpha(letra.color, 0.14)
    }
    Text {
        id: letra
        visible: !c.medidor && !c.doble
        x: c.clave === "estado" ? 6 : 0
        width: parent.width - x; anchors.verticalCenter: parent.verticalCenter
        elide: Text.ElideRight
        text: c.dicho
        color: {
            if (!c.e) return c.texto
            switch (c.clave) {
            case "nombre": case "encendido": return c.texto
            case "tipo": return c.e.clase === "vm" ? c.violeta : c.e.clase === "oci" ? Kirigami.Theme.neutralTextColor : Kirigami.Theme.linkColor
            case "estado": return c.e.anda ? Kirigami.Theme.positiveTextColor : c.e.estado === "stopped" ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.neutralTextColor
            case "actualizaciones": return c.e.actualizaciones ? c.violeta : c.tenue
            case "copia": return c.e.copia.situacion === "al_dia" ? c.texto : c.deNivel(c.situacion.color)
            }
            return c.tenue
        }
        font { pixelSize: 13; weight: c.clave === "nombre" ? Font.DemiBold : Font.Normal; features: { "tnum": 1 } }
    }
    // Porcentaje con su barra
    Column {
        visible: c.medidor
        anchors.verticalCenter: parent.verticalCenter
        width: parent.width - 6; spacing: 3
        readonly property real v: c.e && c.medidor ? c.e[c.clave] : 0
        Text { text: parent.v.toFixed(1) + "%"; color: c.deUso(parent.v, c.texto); font { pixelSize: 13; features: { "tnum": 1 } } }
        Barra { width: parent.width; parte: parent.v / 100; tono: c.deUso(parent.v, Kirigami.Theme.focusColor) }
    }
    // Entrada y salida
    Row {
        visible: c.doble
        anchors.verticalCenter: parent.verticalCenter
        width: parent.width - 6; spacing: 8
        Repeater {
            model: 2
            Column {
                required property int index
                width: (parent.width - 8) / 2; spacing: 4
                Text { width: parent.width; elide: Text.ElideRight; text: (index ? "↑ " : "↓ ") + (c.doble && c.e ? c.e[c.clave + "_texto"][index] : ""); color: c.texto; font { pixelSize: 11; features: { "tnum": 1 } } }
                Barra { width: parent.width; parte: c.doble && c.e ? c.e[c.clave + "_barra"][index] : 0; tono: index ? Kirigami.Theme.focusColor : Kirigami.Theme.positiveTextColor }
            }
        }
    }
    HoverHandler { id: sobre }
    PC3.ToolTip.visible: sobre.hovered && c.ayuda !== ""
    PC3.ToolTip.text: c.ayuda
    PC3.ToolTip.delay: 500
}
