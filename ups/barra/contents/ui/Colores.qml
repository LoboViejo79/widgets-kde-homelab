import QtQuick
import org.kde.kirigami as Kirigami

// Lleva los colores del tema de Plasma a la paleta del widget. Si cambiás de tema, cambia solo.
// Tiene que ir DENTRO de lo que se ve (la pastilla o el menú): fuera de una ventana, Plasma entrega negro.
Item {
    id: c
    property bool paleta: false   // true: además pinta el tablero
    readonly property bool lista: f.a > 0 && !Qt.colorEqual(t, f)
    readonly property color t: Kirigami.Theme.textColor
    readonly property color f: Kirigami.Theme.backgroundColor
    // focusColor es el acento pleno; highlightColor se apaga cuando la ventana no tiene el foco.
    readonly property color a: Kirigami.Theme.focusColor
    // Breeze no tiene un amarillo de estado; este se lee bien sobre claro y sobre oscuro.
    readonly property color amarillo: Kirigami.ColorUtils.brightnessForColor(f) === Kirigami.ColorUtils.Dark ? "#fdbc4b" : "#b07c00"
    readonly property var estados: ({
        "#1a8a35": Kirigami.Theme.positiveTextColor, "#2fae4c": Kirigami.Theme.positiveTextColor,
        "#2370cd": a, "#338ced": a, "#fbb315": amarillo,
        "#d95f14": Kirigami.Theme.neutralTextColor, "#e76624": Kirigami.Theme.neutralTextColor,
        "#d03334": Kirigami.Theme.negativeTextColor, "#f0605f": Kirigami.Theme.negativeTextColor,
        "#6e7480": Kirigami.Theme.disabledTextColor, "#ccccdc": t
    })
    function mezcla(x) { return Kirigami.ColorUtils.linearInterpolation(f, t, x) }
    function aplicar() {
        if (!paleta || !lista) return
        Tema.fluido = true   // a propósito: anima aunque Plasma tenga las animaciones en «Instantáneo»
        Tema.pleno = false
        Tema.fondo = f
        Tema.panel = Qt.alpha(t, 0.045)
        Tema.borde = Qt.alpha(t, 0.11)
        Tema.texto = t; Tema.titulo = t; Tema.fuerte = t
        Tema.tenue = Qt.alpha(t, 0.68); Tema.eje = Qt.alpha(t, 0.72)
        Tema.pista = Qt.alpha(t, 0.1)
        Tema.guia = Qt.alpha(t, 0.5)
        Tema.globo = mezcla(0.06); Tema.bordeGlobo = mezcla(0.22)
        Tema.activo = Qt.alpha(a, 0.22); Tema.encima = Qt.alpha(t, 0.09)
        Tema.acento = a; Tema.acento2 = a
        Tema.equivalencias = estados
    }
    onTChanged: aplicar()
    onFChanged: aplicar()
    onEstadosChanged: aplicar()
    Component.onCompleted: aplicar()
}
