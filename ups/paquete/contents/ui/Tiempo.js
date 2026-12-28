.pragma library
// Marcas del eje horizontal en horas redondas, en el huso del sitio.
function marcas(desde, hasta, huso, ancho) {
    const M = 60000, H = 60 * M, D = 24 * H
    const pasos = [5 * M, 10 * M, 15 * M, 30 * M, H, 2 * H, 3 * H, 6 * H, 12 * H, D, 2 * D, 5 * D, 10 * D]
    const cabe = Math.max(2, Math.floor(ancho / 75))
    const paso = pasos.find(p => (hasta - desde) / p <= cabe) || 10 * D
    const salida = []
    for (let t = Math.ceil((desde + huso) / paso) * paso - huso; t <= hasta; t += paso) salida.push({ t: t, texto: paso >= D ? dia(t, huso) : hora(t, huso) })
    return salida
}
function dos(n) { return (n < 10 ? "0" : "") + n }
function hora(t, huso) { const d = new Date(t + huso); return dos(d.getUTCHours()) + ":" + dos(d.getUTCMinutes()) }
function dia(t, huso) { const d = new Date(t + huso); return dos(d.getUTCDate()) + "/" + dos(d.getUTCMonth() + 1) }
