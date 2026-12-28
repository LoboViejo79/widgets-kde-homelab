import QtQuick

// Íconos propios, pintados con el color del estado.
Image {
    id: i
    property string nombre: "ups"
    property color tono: "white"
    readonly property var trazos: ({
        calle: "<path d='M9.5 3h8l-3 6H19L8.5 21l2-8H6.5z'/>",
        ups: "<path d='M7 7H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2M13 7h3a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2h-4M22 11v2M11 7l-3 5h4l-3 5'/>",
        equipos: "<rect x='3' y='2.5' width='18' height='6' rx='1.5'/><rect x='3' y='8.5' width='18' height='6' rx='1.5'/><rect x='3' y='14.5' width='18' height='6' rx='1.5'/><path d='M7 5.5h4M7 11.5h4M7 17.5h4M17.5 5.5v.01M17.5 11.5v.01M17.5 17.5v.01'/>"
    })
    sourceSize { width: Math.max(16, Math.round(width)); height: Math.max(16, Math.round(width)) }
    fillMode: Image.PreserveAspectFit
    source: "data:image/svg+xml;utf8," + encodeURIComponent("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'><g fill='none' stroke='" + tono.toString().slice(-6).replace(/^/, "#") + "' stroke-width='2' stroke-linejoin='round' stroke-linecap='round'>" + (trazos[nombre] || "") + "</g></svg>")
}
