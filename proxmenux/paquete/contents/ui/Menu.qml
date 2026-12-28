import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3
import "Tabla.js" as Tabla

// Lo que se abre al hacer clic: la lista de equipos y, en la otra solapa, las copias y sus avisos.
Item {
    id: m
    property var datos: null
    property var equipos: []
    property var prefs: ({ columnas: ["nombre"], orden: { columna: "", sentido: "asc" }, avisos: {} })
    property var falla: null
    property bool viejo: true
    property bool ocupado: false
    property double leido: 0
    property double ahora: Date.now()
    property bool casillas: true
    property bool suelto: false          // en el escritorio lleva su propio fondo
    property string solapa: "equipos"
    property string tipo: ""
    property string estado: ""
    property Component extra: null
    signal preferir(var cambios)
    signal actualizar()
    signal configurar()
    signal probarAviso()
    signal alternarCasillas()

    property real entrada: 1
    function entrar() { aparecer.restart() }
    NumberAnimation { id: aparecer; target: m; property: "entrada"; from: 0; to: 1; duration: 600; easing.type: Easing.OutCubic }
    onSolapaChanged: entrar()

    readonly property var r: Tabla.resumen(equipos)
    readonly property bool angosto: width < 620
    readonly property bool faltaClave: !!falla && (falla.clase === "clave" || falla.clase === "rechazo")
    readonly property int diasDeToken: datos && datos.vence ? Math.floor((datos.vence - ahora / 1000) / 86400) : 999
    readonly property color letra: Kirigami.Theme.textColor
    clip: true

    Rectangle {
        anchors.fill: parent
        radius: m.suelto ? 14 : 6
        color: Qt.alpha(Kirigami.Theme.backgroundColor, m.suelto ? 0.94 : 1)
        border { width: m.suelto ? 1 : 0; color: Qt.alpha(m.letra, 0.14) }
    }

    ColumnLayout {
        anchors { fill: parent; margins: m.suelto ? 14 : 8 }
        spacing: 8

        RowLayout {
            Layout.fillWidth: true
            spacing: 6
            Icono { Layout.preferredWidth: 20; Layout.preferredHeight: 20; tono: m.viejo ? Kirigami.Theme.disabledTextColor : Kirigami.Theme.positiveTextColor }
            Text {
                Layout.fillWidth: !busqueda.visible
                text: m.angosto || !m.datos ? "ProxMenux" : "ProxMenux · " + m.datos.nodo
                color: m.letra; elide: Text.ElideRight; font { pixelSize: 15; weight: Font.DemiBold }
            }
            PC3.TextField {
                id: busqueda
                Layout.fillWidth: true
                Layout.leftMargin: 6
                font.pixelSize: 13
                visible: m.solapa === "equipos" && m.equipos.length > 0
                placeholderText: m.angosto ? "Buscar…" : "Buscar por nombre, ID, IP, etiqueta o nota…"
                clearButtonShown: true
                Keys.onEscapePressed: ev => { if (text) text = ""; else ev.accepted = false }
            }
            PC3.ToolButton { icon.name: "view-refresh"; enabled: !m.ocupado; onClicked: m.actualizar(); text: "Actualizar ahora"; display: PC3.AbstractButton.IconOnly; PC3.ToolTip { text: parent.text } }
            PC3.ToolButton { icon.name: "internet-web-browser"; enabled: !!m.datos; onClicked: Qt.openUrlExternally(m.datos.panel); text: "Abrir ProxMenux en el navegador"; display: PC3.AbstractButton.IconOnly; PC3.ToolTip { text: parent.text } }
            Loader { visible: m.extra !== null; sourceComponent: m.extra }
        }

        // Avisos del propio widget
        Rectangle {
            Layout.fillWidth: true
            visible: !!m.falla || (m.viejo && m.leido > 0) || m.diasDeToken < 15
            implicitHeight: Math.max(franja.implicitHeight, boton.visible ? boton.implicitHeight : 0) + 14
            radius: 8; color: Qt.alpha(Kirigami.Theme.neutralTextColor, 0.14); border { width: 1; color: Qt.alpha(Kirigami.Theme.neutralTextColor, 0.6) }
            Text {
                id: franja
                anchors { left: parent.left; right: boton.visible ? boton.left : parent.right; verticalCenter: parent.verticalCenter; margins: 10 }
                wrapMode: Text.WordWrap; color: m.letra; font.pixelSize: 13
                text: (m.falla ? m.falla.mensaje : m.viejo && m.leido > 0 ? "Esperando una lectura nueva." : m.diasDeToken < 0 ? "El token de ProxMenux venció." : "El token de ProxMenux vence en " + m.diasDeToken + " días. Generá otro y cargalo.")
                    + (m.falla && m.leido > 0 ? " Lo que ves es de las " + Qt.formatTime(new Date(m.leido), "HH:mm") + "." : "")
            }
            PC3.Button {
                id: boton
                visible: m.faltaClave || m.diasDeToken < 15
                anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
                icon.name: "configure"; text: "Configurar"
                onClicked: m.configurar()
            }
        }

        // Solapas
        Item {
            Layout.fillWidth: true
            implicitHeight: 32
            Rectangle { width: parent.width; height: 1; y: 31; color: Qt.alpha(m.letra, 0.14) }
            Row {
                Repeater {
                    model: [{ clave: "equipos", texto: "VM y LXC" }, { clave: "copias", texto: "Copias y avisos" }]
                    Item {
                        id: solapa
                        required property var modelData
                        readonly property bool activa: m.solapa === modelData.clave
                        width: rotulo.implicitWidth + 28; height: 32
                        activeFocusOnTab: true
                        Accessible.role: Accessible.PageTab
                        Accessible.name: modelData.texto
                        Keys.onReturnPressed: m.solapa = modelData.clave
                        Keys.onSpacePressed: m.solapa = modelData.clave
                        Text { id: rotulo; anchors.centerIn: parent; text: solapa.modelData.texto; color: m.letra; opacity: solapa.activa || zona.containsMouse || solapa.activeFocus ? 1 : 0.7; font { pixelSize: 14; weight: solapa.activa ? Font.Medium : Font.Normal } }
                        Rectangle { anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter; height: 2; color: Kirigami.Theme.focusColor; width: solapa.activa ? parent.width : 0; Behavior on width { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } } }
                        MouseArea { id: zona; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: m.solapa = solapa.modelData.clave }
                    }
                }
            }
            Text {
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                visible: m.width > 560 && !!m.r.proxima
                text: m.r.copiando.length ? "Copiando " + m.r.copiando.map(e => e.nombre).join(", ") : m.r.proxima ? "Próxima copia: " + m.r.proxima.nombre + ", " + Tabla.fecha(m.r.proxima.copia.proxima) : ""
                color: m.letra; opacity: 0.7; font.pixelSize: 12
            }
        }

        // ---------- VM y LXC ----------
        Flow {
            Layout.fillWidth: true
            visible: m.solapa === "equipos" && m.equipos.length > 0
            spacing: 6
            Segmentos {
                elegida: m.tipo
                opciones: [{ clave: "", texto: m.angosto ? "Todos" : "Todos los tipos" }, { clave: "lxc", texto: "LXC" }, { clave: "oci", texto: "OCI" }, { clave: "vm", texto: "VM" }]
                onElegir: c => m.tipo = c
            }
            Segmentos {
                elegida: m.estado
                opciones: [
                    { clave: "", texto: "Todos", cantidad: m.r.total }, { clave: "anda", texto: m.angosto ? "Andan" : "En ejecución", cantidad: m.r.andan },
                    { clave: "detenido", texto: m.angosto ? "Det." : "Detenido", cantidad: m.r.total - m.r.andan }, { clave: "nuevas", texto: m.angosto ? "Act." : "Actualizaciones", cantidad: m.equipos.filter(e => e.actualizaciones > 0).length }]
                onElegir: c => m.estado = c
            }
            PC3.ToolButton { height: 32; icon.name: "view-table-of-contents-ltr"; text: "Columnas"; font.pixelSize: 13; checkable: true; checked: m.casillas; onToggled: { m.alternarCasillas(); checked = Qt.binding(() => m.casillas) } }
        }
        Casillas {
            Layout.fillWidth: true
            visible: m.solapa === "equipos" && m.casillas && m.equipos.length > 0
            titulo: "Columnas visibles"
            nota: "Deja visible el nombre o el tipo · ID. Lo que tildes vale para todas las pantallas."
            opciones: Tabla.columnas.map(c => {
                const si = m.prefs.columnas.includes(c.clave), otra = c.clave === "nombre" ? "tipo" : c.clave === "tipo" ? "nombre" : ""
                return { clave: c.clave, texto: c.titulo, tildada: si, fija: si && otra !== "" && !m.prefs.columnas.includes(otra) }
            })
            onCambiar: (clave, si) => m.preferir({ columnas: Tabla.columnas.map(c => c.clave).filter(c => c === clave ? si : m.prefs.columnas.includes(c)) })
        }
        Equipos {
            Layout.fillWidth: true; Layout.fillHeight: true
            visible: m.solapa === "equipos"
            opacity: m.viejo && m.equipos.length ? 0.5 : 1
            equipos: m.equipos; columnas: m.prefs.columnas; orden: m.prefs.orden; ahora: m.ahora; entrada: m.entrada
            texto: busqueda.text; tipo: m.tipo; estado: m.estado
            // Primer clic ordena, el segundo invierte y el tercero vuelve al orden por ID.
            onOrdenar: c => {
                const o = m.prefs.orden, primero = ["nombre", "tipo", "estado", "etiquetas", "ip"].includes(c) ? "asc" : "desc"
                m.preferir({ orden: o.columna !== c ? { columna: c, sentido: primero } : o.sentido === primero ? { columna: c, sentido: primero === "asc" ? "desc" : "asc" } : { columna: "", sentido: "asc" } })
            }
        }

        // ---------- Copias y avisos ----------
        Casillas {
            Layout.fillWidth: true
            visible: m.solapa === "copias"
            titulo: "Avisarme"
            nota: "Los avisos salen como notificaciones de Plasma. Si la PC estaba apagada, llegan al volver a entrar."
            opciones: [
                { clave: "fin", texto: "Cuando termina una copia programada" }, { clave: "fallo", texto: "Si una copia falla", ayuda: "También las hechas a mano. Queda en pantalla hasta que la cierres." },
                { clave: "falta", texto: "Si no se hizo a horario", ayuda: "Pasó una hora y media del horario y no hay archivo de copia." },
                { clave: "inicio", texto: "Cuando empieza" }, { clave: "manuales", texto: "También las hechas a mano" }].map(o => Object.assign(o, { tildada: !!m.prefs.avisos[o.clave] }))
            onCambiar: (clave, si) => { const a = {}; a[clave] = si; m.preferir({ avisos: a }) }
            extra: PC3.Button { icon.name: "notifications"; text: "Probar aviso"; font.pixelSize: 13; onClicked: m.probarAviso() }
        }
        Copias {
            Layout.fillWidth: true; Layout.fillHeight: true
            visible: m.solapa === "copias"
            opacity: m.viejo && m.equipos.length ? 0.5 : 1
            equipos: m.equipos; ahora: m.ahora; entrada: m.entrada
        }
    }

    Text {
        anchors.centerIn: parent
        visible: !m.equipos.length
        width: Math.min(parent.width - 40, 420); horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
        color: m.letra; opacity: 0.8; font.pixelSize: 14; lineHeight: 1.25
        text: m.faltaClave ? "Para leer ProxMenux hacen falta su dirección y un token.\n\nEn el panel, entrá a Administración → Seguridad → Tokens API y generá uno con el permiso «Solo lectura». Después tocá «Configurar»." : m.falla ? "" : "Leyendo ProxMenux…"
    }
}
