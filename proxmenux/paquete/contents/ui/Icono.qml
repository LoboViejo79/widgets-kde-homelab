import QtQuick

// Íconos propios, pintados con el color del estado.
Image {
    id: i
    property string nombre: "equipos"
    property color tono: "white"
    readonly property var trazos: ({
        equipos: "<rect x='3' y='2.5' width='18' height='6' rx='1.5'/><rect x='3' y='9' width='18' height='6' rx='1.5'/><rect x='3' y='15.5' width='18' height='6' rx='1.5'/><path d='M17.5 5.5v.01M17.5 12v.01M17.5 18.5v.01'/>",
        copia: "<path d='M12 3v11M7.5 9.5L12 14l4.5-4.5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4'/>",
        alerta: "<path d='M12 3.5L22 20.5H2z'/><path d='M12 10v4.5M12 17.4v.01'/>"
    })
    sourceSize { width: Math.max(16, Math.round(width)); height: Math.max(16, Math.round(width)) }
    fillMode: Image.PreserveAspectFit
    source: "data:image/svg+xml;utf8," + encodeURIComponent("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><g fill='none' stroke='#" + tono.toString().slice(-6) + "' stroke-width='2' stroke-linejoin='round' stroke-linecap='round'>" + (trazos[nombre] || "") + "</g></svg>")
}
