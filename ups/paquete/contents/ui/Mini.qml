import QtQuick

// Tarjeta para cuando el widget es muy chico: estado, carga y minutos.
Rectangle {
    id: m
    property var datos: null
    property bool viejo: true
    readonly property bool hay: datos !== null && !viejo
    readonly property color letra: hay && datos.estado.color === "#fbb315" ? "#1b1b1f" : "#ffffff"
    function buscar(clave) {
        if (!datos) return ""
        for (const f of datos.filas) for (const p of f.paneles) if (p.clave === clave) {
            const v = p.valor || p.valores[0]
            return v.texto + (v.unidad === "%" ? "" : " ") + v.unidad
        }
        return ""
    }
    radius: 10
    color: hay ? datos.estado.color : Tema.tono("#6e7480")
    Column {
        anchors.centerIn: parent
        width: parent.width - 16
        spacing: 2
        Icono {
            anchors.horizontalCenter: parent.horizontalCenter
            visible: m.height > 110
            width: Math.min(56, m.height * 0.3); height: width
            nombre: "ups"; tono: m.letra
        }
        Text {
            width: parent.width; horizontalAlignment: Text.AlignHCenter
            text: m.hay ? m.datos.estado.texto : "Sin datos"
            color: m.letra; wrapMode: Text.WordWrap; maximumLineCount: 2; elide: Text.ElideRight
            font { pixelSize: Math.max(13, Math.min(m.width / 9, m.height / 4)); weight: Font.DemiBold }
        }
        Text {
            width: parent.width; horizontalAlignment: Text.AlignHCenter
            visible: text !== ""
            text: m.hay ? [m.buscar("bateria"), m.buscar("aguanta"), m.buscar("tension")].filter(x => x).join(" · ") : ""
            color: m.letra; elide: Text.ElideRight
            font.pixelSize: Math.max(11, Math.min(m.width / 14, m.height / 7))
        }
    }
}
