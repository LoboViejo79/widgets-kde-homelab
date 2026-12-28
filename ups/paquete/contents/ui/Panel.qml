import QtQuick
import QtQuick.Controls as QQC2

// Marco común de todos los paneles: título, bajada, ⓘ y el dibujo que corresponda.
Rectangle {
    id: marco
    property var p: null
    property var datos: null
    property bool grande: false
    signal ampliar()
    readonly property var dibujos: ({ cifra: "VerCifra", medidor: "VerMedidor", camino: "VerCamino", franja: "VerFranja", lineas: "VerLineas", barras: "VerBarras", tabla: "VerTabla", texto: "VerTexto" })
    readonly property bool ampliable: !!p && ["franja", "lineas", "barras", "tabla"].includes(p.tipo)
    readonly property bool compacto: height < 125 || width < 190

    radius: 10; color: Tema.panel; border { width: 1; color: Tema.borde }
    clip: true

    Column {
        id: cabeza
        x: 12; y: marco.compacto ? 6 : 10
        width: parent.width - 24
        Row {
            width: parent.width
            spacing: 6
            Text {
                text: marco.p ? marco.p.titulo : ""
                width: Math.min(implicitWidth, parent.width - 22 - (marco.ampliable ? 24 : 0))
                color: Tema.titulo; elide: Text.ElideRight
                font { pixelSize: marco.compacto ? 12.5 : 14; weight: Font.Medium }
            }
            Text {
                visible: !!marco.p && marco.p.ayuda !== ""
                text: "ⓘ"; color: info.containsMouse ? "#ffffff" : Tema.tenue; font.pixelSize: 14
                Accessible.role: Accessible.StaticText
                Accessible.name: marco.p ? marco.p.ayuda : ""
                MouseArea { id: info; anchors { fill: parent; margins: -5 } hoverEnabled: true }
                QQC2.ToolTip {
                    visible: info.containsMouse
                    width: Math.min(320, implicitWidth)
                    contentItem: Text { text: marco.p ? marco.p.ayuda : ""; wrapMode: Text.WordWrap; color: Tema.fuerte; font.pixelSize: 13 }
                    background: Rectangle { color: Tema.globo; radius: 6; border { width: 1; color: Tema.bordeGlobo } }
                }
            }
        }
        Text {
            width: parent.width
            visible: text !== "" && marco.height > 105
            text: marco.p ? marco.p.bajada : ""
            color: Tema.tenue; elide: Text.ElideRight; font.pixelSize: 12
        }
    }
    Boton {
        anchors { right: parent.right; top: parent.top; margins: 5 }
        visible: marco.ampliable
        texto: marco.grande ? "✕" : "⤢"
        tam: 16
        ayuda: marco.grande ? "Volver" : "Ampliar"
        onTocado: marco.ampliar()
    }
    Loader {
        id: dibujo
        anchors { left: parent.left; right: parent.right; top: cabeza.bottom; bottom: parent.bottom; topMargin: marco.compacto ? 2 : 6 }
        readonly property string archivo: marco.p && marco.dibujos[marco.p.tipo] && !marco.p.error ? marco.dibujos[marco.p.tipo] + ".qml" : ""
        onArchivoChanged: cargar()
        Component.onCompleted: cargar()
        function cargar() {
            if (archivo) setSource(archivo, { p: marco.p, datos: marco.datos })
            else source = ""
        }
        Connections {
            target: marco
            function onPChanged() { dibujo.pasar() }
            function onDatosChanged() { dibujo.pasar() }
        }
        function pasar() { if (item && marco.p && marco.dibujos[marco.p.tipo] + ".qml" === archivo) { item.datos = marco.datos; item.p = marco.p } }
    }
    Text {
        anchors.centerIn: dibujo
        width: parent.width - 24
        horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
        visible: text !== ""
        text: !marco.p ? "" : marco.p.error ? "No se pudo leer: " + marco.p.error : (marco.p.vacio && !(marco.p.renglones || []).length ? marco.p.vacio : "")
        color: Tema.tenue; font.pixelSize: 13; maximumLineCount: 4; elide: Text.ElideRight
    }
}
