import QtQuick

Flickable {
    id: v
    property var p
    property var datos
    contentHeight: letra.height + 12
    clip: true; boundsBehavior: Flickable.StopAtBounds
    interactive: contentHeight > height
    Text {
        id: letra
        x: 12; width: v.width - 24
        textFormat: Text.MarkdownText; wrapMode: Text.WordWrap
        color: Tema.texto; font.pixelSize: 14; lineHeight: 1.12
        text: v.p.clave === "a_uso" ? "- **Cambiar el tamaño:** entrá en modo edición del escritorio y estirá el widget. El contenido se acomoda solo.\n- **Ver otro período:** elegí arriba 1h, 6h, 24h, 7d o 30d.\n- **Ver el detalle:** pasá el mouse sobre un gráfico.\n- **Ampliar un gráfico:** tocá **⤢**. Para volver, **✕**.\n- **Más explicación:** pasá el mouse sobre la **ⓘ** junto al título.\n- **Abrir el sitio:** tocá **↗**.\n\nSe guardan los últimos **30 días**." : v.p.contenido
    }
}
