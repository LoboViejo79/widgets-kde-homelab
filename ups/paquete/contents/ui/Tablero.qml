import QtQuick
import QtQuick.Layouts
import QtQuick.Controls as QQC2

// El tablero completo. Se reacomoda solo según el tamaño:
//   mini (muy chico): sólo el estado · angosto: una o dos columnas · ancho: igual que el sitio
Item {
    id: t
    property var datos: null
    property var falla: null
    property bool viejo: true
    property double ultimaBuena: 0
    property string pestana: "Ahora"
    property string rango: "24h"
    property real opacidad: 0.92
    property bool integrado: false     // dentro del menú de la barra: sin fondo ni tarjeta mini propios
    property Component extra: null     // botones que agrega quien lo usa
    signal elegirPestana(string p)
    signal elegirRango(string r)
    signal actualizar()

    readonly property string sitio: datos && datos.sitio || falla && falla.sitio || ""
    readonly property var pestanas: ["Ahora", "Cortes de luz", "Gráficos", "Técnico", "Ayuda"]
    readonly property bool mini: !integrado && (width < 300 || height < 250)
    readonly property bool angosto: width < 620
    readonly property real margen: mini ? 6 : integrado || angosto ? 8 : 14
    readonly property bool usaRango: pestana === "Ahora" || pestana === "Gráficos" || pestana === "Técnico"
    readonly property color grisTexto: Tema.tenue
    property string ampliado: ""
    readonly property var panelAmpliado: {
        if (!ampliado || !datos) return null
        for (const f of datos.filas) for (const p of f.paneles) if (p.clave === ampliado) return p
        return null
    }
    property string mostrada: ""
    function entrar() { if (Tema.fluido) aparecer.restart(); else Tema.entrada = 1 }
    onDatosChanged: {
        const c = datos ? datos.pestana + rango : ""
        if (integrado && c && c !== mostrada) entrar()
        if (c) mostrada = c
    }
    NumberAnimation { id: aparecer; target: Tema; property: "entrada"; from: 0; to: 1; duration: 650; easing.type: Easing.OutCubic }
    onPestanaChanged: { ampliado = ""; rueda.contentY = 0 }
    function hora(ms) { return Qt.formatTime(new Date(ms), "HH:mm:ss") }

    Layout.minimumWidth: 130
    Layout.minimumHeight: 80
    clip: true

    Rectangle {
        anchors.fill: parent
        // En el menú tapa también el margen de la ventana, por si el tema no trae fondo sólido.
        radius: t.integrado ? 6 : 14
        color: Qt.alpha(Tema.fondo, t.integrado ? 1 : t.opacidad)
        border { width: t.integrado ? 0 : 1; color: Tema.borde }
    }

    // ---------- tamaño mini ----------
    Mini {
        anchors { fill: parent; margins: t.margen }
        visible: t.mini
        datos: t.datos
        viejo: t.viejo
    }

    // ---------- tablero ----------
    ColumnLayout {
        anchors { fill: parent; margins: t.margen }
        visible: !t.mini
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            Rectangle {
                implicitWidth: 10; implicitHeight: 10; radius: 5
                color: t.viejo || !t.datos ? Tema.tono("#6e7480") : Tema.tono(t.datos.estado.color)
            }
            Text {
                Layout.fillWidth: true
                text: t.width < 420 || !t.datos ? "UPS" : t.datos.titulo
                color: Tema.fuerte; elide: Text.ElideRight
                font { pixelSize: 15; weight: Font.DemiBold }
            }
            Row {
                visible: t.usaRango
                spacing: 2
                Repeater {
                    model: ["1h", "6h", "24h", "7d", "30d"]
                    Boton { required property string modelData; texto: modelData; activo: t.rango === modelData; ayuda: "Ver los últimos " + modelData.replace("h", " h").replace("d", " días"); onTocado: t.elegirRango(modelData) }
                }
            }
            Boton { texto: "⟳"; tam: 17; ayuda: "Actualizar ahora"; onTocado: t.actualizar() }
            Boton { texto: "↗"; tam: 17; visible: t.sitio !== ""; ayuda: "Abrir el sitio en el navegador"; onTocado: Qt.openUrlExternally(t.sitio) }
            Loader { visible: t.extra !== null; sourceComponent: t.extra }
        }

        // Si no entran todas, las pestañas se deslizan a lo ancho.
        Flickable {
            Layout.fillWidth: true
            implicitHeight: 32
            contentWidth: solapas.width; contentHeight: height
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            Rectangle { width: Math.max(t.width, solapas.width); height: 1; y: 31; color: Tema.borde }
            Row {
                id: solapas
                Repeater {
                    model: t.pestanas
                    Item {
                        id: solapa
                        required property string modelData
                        readonly property bool activa: t.pestana === modelData
                        width: rotulo.implicitWidth + (t.angosto ? 18 : 30); height: 32
                        activeFocusOnTab: true
                        Accessible.role: Accessible.PageTab
                        Accessible.name: modelData
                        Keys.onReturnPressed: t.elegirPestana(modelData)
                        Keys.onSpacePressed: t.elegirPestana(modelData)
                        Text {
                            id: rotulo
                            anchors.centerIn: parent
                            text: solapa.modelData
                            color: solapa.activa || zona.containsMouse || solapa.activeFocus ? Tema.fuerte : t.grisTexto
                            font.pixelSize: t.angosto ? 13 : 14
                        }
                        Rectangle {
                            anchors.bottom: parent.bottom
                            width: parent.width; height: 2; visible: solapa.activa
                            gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: Tema.acento2 } GradientStop { position: 1; color: Tema.acento } }
                        }
                        MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: t.elegirPestana(solapa.modelData) }
                    }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            visible: !!t.falla || (t.viejo && t.ultimaBuena > 0)
            implicitHeight: aviso.implicitHeight + 14
            radius: 8; color: "#3a2417"; border { width: 1; color: "#d95f14" }
            Text {
                id: aviso
                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 10 }
                wrapMode: Text.WordWrap; color: "#ffd9bf"; font.pixelSize: 13
                text: (t.falla ? t.falla.mensaje : "Esperando una lectura nueva.") + (t.ultimaBuena > 0 ? " Lo que ves es de las " + t.hora(t.ultimaBuena) + "." : "")
            }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: t.actualizar() }
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            Text {
                anchors.centerIn: parent
                visible: !t.datos && !t.falla
                text: "Leyendo la UPS…"; color: t.grisTexto; font.pixelSize: 15
            }

            Flickable {
                id: rueda
                anchors.fill: parent
                visible: !t.panelAmpliado
                clip: true
                contentWidth: width; contentHeight: pila.height
                boundsBehavior: Flickable.StopAtBounds
                opacity: t.viejo && t.datos ? 0.45 : 1
                // Va en el margen, para no tapar los paneles.
                QQC2.ScrollBar.vertical: Barrita { parent: rueda.parent; x: parent.width + (t.margen - width) / 2; height: parent.height }

                Column {
                    id: pila
                    width: rueda.width
                    spacing: 8
                    readonly property var filas: t.datos ? t.datos.filas : []
                    // Alto natural de toda la pestaña y cuánto es estirable: sirve para llenar justo el espacio.
                    readonly property var medida: {
                        let fijo = -8, movil = 0
                        for (const f of filas) {
                            const c = columnas(f), r = Math.ceil(f.paneles.length / c)
                            fijo += 8 * r + (f.titulo ? 34 : 0)
                            movil += r * alto(f, c)
                        }
                        return { fijo: fijo, movil: movil }
                    }
                    // «Ahora» y «Cortes» se achican o agrandan para verse enteras; el resto se desplaza.
                    readonly property real ajuste: {
                        if (medida.movil <= 0) return 1
                        const k = (rueda.height - medida.fijo) / medida.movil
                        const minimo = t.pestana === "Ahora" ? 0.57 : t.pestana === "Cortes de luz" || t.pestana === "Gráficos" ? 0.75 : 1
                        if (t.pestana === "Técnico" || t.pestana === "Ayuda") return 1
                        return k < minimo ? Math.max(minimo, 0.85) : Math.min(k, 2.2)
                    }
                    function columnas(f) {
                        const minimo = f.ancho >= 400 ? 380 : f.ancho >= 300 ? 270 : 145
                        const c = Math.max(1, Math.min(f.columnas, f.paneles.length, Math.floor((width + 8) / (minimo + 8))))
                        return f.columnas === 4 && f.paneles.length % 4 === 0 && c === 3 ? 2 : c
                    }
                    function alto(f, c) {
                        const ancho = (width - 8 * (c - 1)) / c, tipo = f.paneles[0].tipo
                        if (tipo === "texto") {
                            const largo = Math.max(...f.paneles.map(p => p.contenido.length))
                            return Math.max(f.paneles[0].clave === "e_nota" ? 90 : 290, 90 + largo * 170 / ancho + (ancho < 420 ? 90 : 0))
                        }
                        if (tipo === "camino") return width < 480 ? 190 : f.alto
                        if (f.paneles[0].fondo) return width < 480 ? 96 : f.alto
                        return f.alto
                    }

                    Repeater {
                        // Con un número como modelo, los paneles se actualizan sin destruirse en cada lectura.
                        model: pila.filas.length
                        Column {
                            id: renglon
                            required property int index
                            readonly property var fila: pila.filas[index] || ({ titulo: "", paneles: [], columnas: 1, ancho: 300, alto: 0 })
                            readonly property int cols: fila.paneles.length ? pila.columnas(fila) : 1
                            property bool plegada: false
                            width: pila.width
                            spacing: 8
                            // Las filas entran una detrás de otra, subiendo apenas.
                            readonly property real paso: Math.max(0, Math.min(1, Tema.entrada * 2.2 - Math.min(index, 5) * 0.24))
                            opacity: paso
                            transform: Translate { y: (1 - renglon.paso) * 16 }
                            Item {
                                width: parent.width; height: 26
                                visible: renglon.fila.titulo !== ""
                                Text { anchors.verticalCenter: parent.verticalCenter; text: (renglon.plegada ? "▸  " : "▾  ") + renglon.fila.titulo; color: Tema.texto; font { pixelSize: 14; weight: Font.Medium } }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: renglon.plegada = !renglon.plegada }
                            }
                            Grid {
                                width: parent.width
                                visible: !renglon.plegada
                                columns: renglon.cols
                                spacing: 8
                                Repeater {
                                    model: renglon.fila.paneles.length
                                    Panel {
                                        required property int index
                                        width: Math.floor((renglon.width - 8 * (renglon.cols - 1)) / renglon.cols)
                                        height: Math.floor(pila.alto(renglon.fila, renglon.cols) * pila.ajuste)
                                        p: renglon.fila.paneles[index] || null
                                        datos: t.datos
                                        onAmpliar: t.ampliado = p.clave
                                    }
                                }
                            }
                        }
                    }
                }
            }

            Panel {
                anchors.fill: parent
                visible: !!t.panelAmpliado
                p: t.panelAmpliado
                datos: t.datos
                grande: true
                onAmpliar: t.ampliado = ""
            }
        }
    }
}
