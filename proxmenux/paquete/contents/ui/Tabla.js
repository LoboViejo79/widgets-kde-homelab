.pragma library
// Las columnas de ProxMenux, con los mismos nombres. `minimo` es el ancho que necesitan sus datos; `estira` reparte lo que sobra.
var columnas = [
    { clave: "nombre", titulo: "Nombre", minimo: 104, estira: 3 },
    { clave: "tipo", titulo: "Tipo · ID", minimo: 72, estira: 0 },
    { clave: "estado", titulo: "Estado", minimo: 88, estira: 0 },
    { clave: "etiquetas", titulo: "Etiquetas", minimo: 84, estira: 1 },
    { clave: "ip", titulo: "Dirección IP", minimo: 106, estira: 1 },
    { clave: "encendido", titulo: "Tiempo encendido", corto: "Encendido", minimo: 78, estira: 0 },
    { clave: "cpu", titulo: "CPU", minimo: 54, estira: 1 },
    { clave: "memoria", titulo: "Memoria", minimo: 62, estira: 1 },
    { clave: "disco", titulo: "Disco", minimo: 54, estira: 1 },
    { clave: "red", titulo: "E/S de red", minimo: 158, estira: 1 },
    { clave: "es", titulo: "E/S de disco", minimo: 158, estira: 1 },
    { clave: "actualizaciones", titulo: "Actualizaciones", corto: "Actualiz.", minimo: 66, estira: 0 },
    { clave: "copia", titulo: "Última copia", minimo: 112, estira: 1 }
]
function deClave(c) { return columnas.find(x => x.clave === c) }

var situaciones = {
    copiando: { texto: "Copiando…", color: "acento" }, al_dia: { texto: "Al día", color: "bien" }, espera: { texto: "Espera la primera", color: "tenue" },
    fallo: { texto: "Falló", color: "mal" }, atrasada: { texto: "No se hizo", color: "mal" }, sin_copia: { texto: "Sin copia", color: "mal" },
    sin_programar: { texto: "Sin programar", color: "alerta" }
}

var dias = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"]
function dos(n) { return (n < 10 ? "0" : "") + n }
function fecha(s) { const d = new Date(s * 1000); return dias[d.getDay()] + " " + dos(d.getDate()) + "/" + dos(d.getMonth() + 1) + " " + dos(d.getHours()) + ":" + dos(d.getMinutes()) }
function lapso(s) {
    s = Math.abs(s)
    if (s < 3600) return Math.max(1, Math.round(s / 60)) + " min"
    if (s < 86400) return Math.round(s / 3600) + " h"
    const d = Math.round(s / 86400); return d + (d === 1 ? " día" : " días")
}

function valor(e, c) {
    switch (c) {
    case "nombre": return e.nombre.toLowerCase()
    case "tipo": return e.id
    case "estado": return e.anda ? 0 : 1
    case "etiquetas": return e.etiquetas.join(" ")
    case "ip": return e.ip ? e.ip.split(".").map(x => ("00" + x).slice(-3)).join(".") : undefined
    case "encendido": return e.anda ? e.encendido : undefined
    case "red": return e.red[0] + e.red[1]
    case "es": return e.es[0] + e.es[1]
    case "copia": return e.copia.ultima || undefined
    default: return e[c]
    }
}
function sinTildes(t) { return String(t).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "") }

function elegir(equipos, texto, tipo, estado, orden) {
    const palabras = sinTildes(texto).split(/\s+/).filter(Boolean)
    const r = equipos.filter(e => {
        if (tipo && e.clase !== tipo) return false
        if (estado === "anda" && !e.anda || estado === "detenido" && e.anda || estado === "nuevas" && !e.actualizaciones) return false
        const donde = sinTildes([e.nombre, e.id, e.clase, e.etiquetas.join(" "), e.notas, e.ips.join(" ")].join(" "))
        return palabras.every(p => donde.includes(p))
    })
    if (!orden || !orden.columna) return r
    const s = orden.sentido === "desc" ? -1 : 1
    return r.map(e => ({ e: e, v: valor(e, orden.columna) })).sort((a, b) => {
        if (a.v === undefined || b.v === undefined) return (a.v === undefined) - (b.v === undefined)
        return (a.v < b.v ? -1 : a.v > b.v ? 1 : 0) * s || a.e.id - b.e.id
    }).map(x => x.e)
}

// Lo que resume la pastilla de la barra.
function resumen(equipos) {
    const r = { total: equipos.length, andan: 0, copiando: [], fallo: [], falta: [], detenidos: [], proxima: null }
    for (const e of equipos) {
        if (e.anda) r.andan++; else r.detenidos.push(e)
        const s = e.copia.situacion
        if (s === "copiando") r.copiando.push(e); else if (s === "fallo") r.fallo.push(e); else if (s === "atrasada" || s === "sin_copia") r.falta.push(e)
        if (e.copia.proxima && (!r.proxima || e.copia.proxima < r.proxima.copia.proxima)) r.proxima = e
    }
    return r
}
