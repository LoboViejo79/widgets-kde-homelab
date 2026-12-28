import QtQuick
import org.kde.plasma.plasma5support as P5Support

// Pide los datos cada 10 segundos y guarda la última respuesta buena de cada pestaña.
Item {
    id: lector

    property var cache: ({})          // última respuesta buena de cada pestaña y período
    property var datos: null
    property var resumen: null        // lo indispensable, venga de la pestaña que venga
    property var falla: null
    property double ultimaBuena: 0
    property double pedidoEn: 0
    property double ahora: Date.now()
    property string enVuelo: ""
    // Sin una lectura reciente no se afirma que todo está bien: el estado pasa a gris.
    readonly property bool viejo: ultimaBuena === 0 || ahora - ultimaBuena > 35000
    property string pestana: "Ahora"
    property string rango: "24h"
    readonly property string programa: decodeURIComponent(Qt.resolvedUrl("../code/ups_datos.py").toString().replace(/^file:\/\//, ""))

    function comillas(t) { return "'" + String(t).replace(/'/g, "'\\''") + "'" }

    function pedir() {
        const orden = "timeout 20 python3 -I " + comillas(programa) + " --pestana " + comillas(pestana) + " --rango " + comillas(rango)
        if (enVuelo === orden && Date.now() - pedidoEn < 25000) return
        if (enVuelo) ejecutor.disconnectSource(enVuelo)
        enVuelo = orden
        pedidoEn = Date.now()
        ejecutor.connectSource(orden)
    }
    function cambiar() {
        const g = cache[pestana + rango]
        datos = g && Date.now() - g.hasta < 60000 ? g : null   // algo más viejo no se muestra como actual
        if (!falla || falla.clase !== "rechazo") pedir()
    }
    onPestanaChanged: cambiar()
    onRangoChanged: cambiar()
    Component.onCompleted: pedir()

    P5Support.DataSource {
        id: ejecutor
        engine: "executable"
        onNewData: (orden, r) => {
            disconnectSource(orden)
            if (orden !== lector.enVuelo) return
            lector.enVuelo = ""
            lector.ahora = Date.now()
            let d
            try { d = JSON.parse(r.stdout) } catch (e) { d = { ok: false, clase: "programa", mensaje: "El lector de datos falló: " + String(r.stderr).trim().split("\n").pop() } }
            if (!d.ok) { lector.falla = d; return }
            lector.falla = null
            lector.ultimaBuena = Date.now()
            lector.cache[lector.pestana + lector.rango] = d
            lector.datos = d
            lector.resumen = d.resumen
        }
    }
    Timer {
        interval: 1000; running: true; repeat: true
        onTriggered: {
            lector.ahora = Date.now()
            const clase = lector.falla ? lector.falla.clase : ""
            // Con la clave rechazada no se insiste: Grafana bloquea la cuenta tras varios intentos.
            if (clase === "rechazo") return
            if (lector.ahora - lector.pedidoEn >= (clase === "clave" ? 120000 : 10000)) lector.pedir()
        }
    }
}
