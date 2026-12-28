pragma Singleton
import QtQuick

// Única paleta del widget. De fábrica trae los colores del sitio; el widget de la barra la reemplaza
// por los del tema de Plasma (ver barra/contents/ui/Colores.qml).
QtObject {
    property color fondo: "#111217"
    property color panel: "#181b1f"
    property color borde: "#2a2d35"
    property color texto: "#ccccdc"
    property color titulo: "#d5d5e2"
    property color fuerte: "#e4e4ee"
    property color tenue: "#9599a6"
    property color eje: "#b4b7c3"
    property color pista: "#2a2c33"
    property color guia: "#8b919d"
    property color globo: "#22252b"
    property color bordeGlobo: "#3a3e48"
    property color activo: "#2f3440"
    property color encima: "#23262e"
    property color acento: "#ff8833"
    property color acento2: "#f55f3e"
    // Los estados en bloque de color pleno, como el sitio, o en un tinte suave.
    property bool pleno: true
    // Animaciones completas. En el escritorio, siempre a la vista, se usan las livianas.
    property bool fluido: false
    property real entrada: 1   // 0 a 1 mientras el tablero aparece
    // Traduce los colores de estado del sitio a los del tema. Vacío: se usan tal cual.
    property var equivalencias: ({})
    function tono(c) { return equivalencias[c] || c }
}
