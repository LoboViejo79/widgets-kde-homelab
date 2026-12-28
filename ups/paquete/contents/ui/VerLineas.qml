import QtQuick
import "Tiempo.js" as Tiempo

Item {
    id: v
    property var p
    property var datos
    readonly property real x0: 10 + Math.max(0, ...p.marcas.map(m => m.texto.length)) * 6.6 + 6
    readonly property real ancho: Math.max(10, width - x0 - 14)
    readonly property real alto: Math.max(10, height - 26 - (ley.visible ? ley.height + 6 : 0))
    onPChanged: lienzo.requestPaint()
    onDatosChanged: lienzo.requestPaint()
    function px(t) { return x0 + ancho * (t - datos.desde) / (datos.hasta - datos.desde) }
    function py(y) { return 4 + (alto - 4) * (1 - (y - p.y0) / (p.y1 - p.y0)) }

    Canvas {
        id: lienzo
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            const c = getContext("2d"), p = v.p, d = v.datos
            c.reset()
            if (!p || !d) return
            for (const a of p.areas) {
                const y1 = v.py(Math.min(a.b, p.y1)), y0 = v.py(Math.max(a.a, p.y0))
                if (y0 > y1) { c.fillStyle = a.color; c.fillRect(v.x0, y1, v.ancho, y0 - y1) }
            }
            c.font = "11px sans-serif"; c.lineWidth = 1; c.strokeStyle = Tema.borde; c.fillStyle = Tema.eje
            const salto = Math.ceil(p.marcas.length / Math.max(2, v.alto / 22))
            c.textAlign = "right"; c.textBaseline = "middle"
            p.marcas.forEach((m, i) => {
                if (i % salto) return
                const y = Math.round(v.py(m.y)) + .5
                c.beginPath(); c.moveTo(v.x0, y); c.lineTo(v.x0 + v.ancho, y); c.stroke()
                c.fillText(m.texto, v.x0 - 6, y)
            })
            c.textAlign = "center"; c.textBaseline = "top"
            for (const m of Tiempo.marcas(d.desde, d.hasta, d.huso, v.ancho)) {
                const x = Math.round(v.px(m.t)) + .5
                c.beginPath(); c.moveTo(x, 4); c.lineTo(x, v.alto); c.stroke()
                c.fillText(m.texto, Math.min(x, v.width - 18), v.alto + 6)
            }
            for (const [a, b] of d.cortes) {
                const xa = Math.max(v.x0, v.px(a)), xb = Math.max(xa + 1, v.px(b))
                c.fillStyle = "rgba(217,95,20,0.18)"; c.fillRect(xa, 4, xb - xa, v.alto - 4)
                c.fillStyle = Tema.tono("#d95f14"); c.fillRect(xa, v.alto - 1, Math.max(3, xb - xa), 4)
            }
            c.save(); c.beginPath(); c.rect(v.x0, 0, v.ancho, v.alto + 2); c.clip()
            for (const l of p.lineas) {
                let tramo = []
                const cerrar = () => {
                    if (tramo.length) {
                        const trazar = () => { c.beginPath(); tramo.forEach((q, i) => i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1])) }
                        if (p.relleno > 0) {
                            trazar(); c.lineTo(tramo[tramo.length - 1][0], v.alto); c.lineTo(tramo[0][0], v.alto); c.closePath()
                            c.globalAlpha = p.relleno; c.fillStyle = Tema.tono(l.color); c.fill(); c.globalAlpha = 1
                        }
                        trazar(); c.strokeStyle = Tema.tono(l.color); c.lineWidth = 2; c.lineJoin = "round"; c.stroke()
                    }
                    tramo = []
                }
                for (const q of l.puntos) q[1] === null ? cerrar() : tramo.push([v.px(q[0]), v.py(q[1])])
                cerrar()
            }
            c.restore()
        }
    }
    Leyenda { id: ley; visible: v.p.leyenda; items: v.p.lineas.map(l => ({ texto: l.nombre, color: l.color })); x: 12; width: v.width - 24; anchors { bottom: parent.bottom; bottomMargin: 6 } }
    MouseArea { id: raton; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton }
    readonly property double tSobre: raton.containsMouse && raton.mouseX >= x0 && raton.mouseX <= x0 + ancho ? datos.desde + (raton.mouseX - x0) / ancho * (datos.hasta - datos.desde) : 0
    Rectangle { visible: v.tSobre > 0; x: raton.mouseX; y: 4; width: 1; height: v.alto - 4; color: Tema.guia }
    Globo {
        mx: raton.mouseX
        texto: {
            if (!v.tSobre) return ""
            const renglones = [Tiempo.dia(v.tSobre, v.datos.huso) + " " + Tiempo.hora(v.tSobre, v.datos.huso)]
            for (const l of v.p.lineas) {
                let mejor = null
                for (const q of l.puntos) if (!mejor || Math.abs(q[0] - v.tSobre) < Math.abs(mejor[0] - v.tSobre)) mejor = q
                renglones.push(l.nombre + ": " + (mejor && mejor[1] !== null ? mejor[1].toFixed(v.p.decimales) + (v.p.unidad === "%" ? "" : " ") + v.p.unidad : "sin dato"))
            }
            return renglones.join("\n")
        }
    }
}
