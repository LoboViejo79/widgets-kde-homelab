import QtQuick

// Número con su unidad más chica. Ocupa el mayor tamaño que entra, sin cortarse.
Item {
    id: c
    property string texto
    property string unidad
    property color tono: Tema.texto
    property real tope: 64
    readonly property real tam: Math.max(9, Math.min(tope, 100 * width / Math.max(1, medida.advanceWidth + medidaU.advanceWidth * 0.62 + separa * 22)))
    readonly property int separa: unidad !== "" && unidad !== "%" ? 1 : 0
    implicitHeight: numero.implicitHeight
    TextMetrics { id: medida; font { pixelSize: 100; weight: Font.Medium } text: c.texto }
    TextMetrics { id: medidaU; font { pixelSize: 100; weight: Font.Medium } text: c.unidad }
    Row {
        anchors.centerIn: parent
        spacing: c.separa * c.tam * 0.2
        Text { id: numero; text: c.texto; color: c.tono; font { pixelSize: c.tam; weight: Font.Medium } }
        Text { visible: c.unidad !== ""; anchors.baseline: numero.baseline; text: c.unidad; color: c.tono; font { pixelSize: Math.max(8, c.tam * 0.6); weight: Font.Medium } }
    }
}
