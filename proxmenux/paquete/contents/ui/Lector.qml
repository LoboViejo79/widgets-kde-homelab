import QtQuick
import org.kde.plasma.plasma5support as P5Support

// Pide los datos cada 10 segundos y guarda las opciones elegidas. Los widgets de todas las pantallas comparten la lectura.
Item {
    id: lector
    property var datos: null
    property var equipos: datos ? datos.equipos : []
    property var falla: null
    property var prefs: ({ columnas: ["nombre"], orden: { columna: "", sentido: "asc" }, avisos: {} })
    property double leido: 0
    property double ahora: Date.now()
    property double pedidoEn: 0
    property double cambioEn: 0
    property bool ocupado: enVuelo !== ""
    property string enVuelo: ""
    // Sin una lectura reciente no se afirma que todo está bien: la pastilla pasa a gris.
    readonly property bool viejo: leido === 0 || ahora - leido > 60000
    readonly property string programa: decodeURIComponent(Qt.resolvedUrl("../code/proxmenux_datos.py").toString().replace(/^file:\/\//, ""))

    function comillas(t) { return "'" + String(t).replace(/'/g, "'\\''") + "'" }
    function orden(resto, limite) { return "timeout " + limite + " python3 -I " + comillas(programa) + " " + resto }

    function pedir(forzar) {
        if (enVuelo && Date.now() - pedidoEn < 65000) return
        if (enVuelo) ejecutor.disconnectSource(enVuelo)
        enVuelo = orden("leer" + (forzar ? " --forzar" : ""), 60)
        pedidoEn = Date.now()
        ejecutor.connectSource(enVuelo)
    }
    // Se ve al instante acá y, en la próxima lectura, en las otras pantallas.
    function preferir(cambios) {
        const p = Object.assign({}, prefs)
        for (const k in cambios) p[k] = k === "avisos" ? Object.assign({}, p.avisos, cambios.avisos) : cambios[k]
        prefs = p
        cambioEn = Date.now()
        ejecutor.connectSource(orden("preferir " + comillas(JSON.stringify(cambios)), 10))
    }
    function configurar() { ejecutor.connectSource(orden("configurar", 600)) }
    function probarAviso() { ejecutor.connectSource(orden("probar-aviso", 10)) }
    Component.onCompleted: pedir(false)

    P5Support.DataSource {
        id: ejecutor
        engine: "executable"
        onNewData: (orden, r) => {
            disconnectSource(orden)
            if (orden.endsWith(" configurar")) { if (r["exit code"] === 0) lector.pedir(true); return }
            if (orden !== lector.enVuelo) return
            lector.enVuelo = ""
            lector.ahora = Date.now()
            let d
            try { d = JSON.parse(r.stdout) } catch (e) {
                lector.falla = { clase: "programa", mensaje: "El lector de datos falló: " + String(r.stderr).trim().split("\n").pop() }
                return
            }
            lector.falla = d.falla
            lector.leido = d.leido
            if (d.equipos.length) lector.datos = d
            // Una lectura pedida antes de tildar algo traería la opción anterior.
            if (lector.pedidoEn > lector.cambioEn + 500) lector.prefs = d.preferencias
        }
    }
    Timer {
        interval: 1000; running: true; repeat: true
        onTriggered: {
            lector.ahora = Date.now()
            const clase = lector.falla ? lector.falla.clase : ""
            // Con la cartera cerrada no se la pide a cada rato.
            if (lector.ahora - lector.pedidoEn >= (clase === "espera" || clase === "clave" ? 60000 : 10000)) lector.pedir(false)
        }
    }
}
