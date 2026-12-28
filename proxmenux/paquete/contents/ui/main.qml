import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import "Tabla.js" as Tabla

PlasmoidItem {
    id: raiz
    Lector { id: lector }

    readonly property bool enBarra: Plasmoid.formFactor === PlasmaCore.Types.Horizontal || Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property var resumen: Tabla.resumen(lector.equipos)
    Plasmoid.icon: "network-server-symbolic"
    Plasmoid.status: !lector.viejo && (resumen.fallo.length || resumen.falta.length) ? PlasmaCore.Types.NeedsAttentionStatus : PlasmaCore.Types.ActiveStatus
    Plasmoid.constraintHints: Plasmoid.CanFillArea   // usa todo el alto de la barra: así entran los dos renglones
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: enBarra ? compactRepresentation : fullRepresentation
    hideOnWindowDeactivate: !Plasmoid.configuration.fijo
    toolTipMainText: lector.viejo ? "ProxMenux: sin datos recientes" : "ProxMenux: " + resumen.andan + " de " + resumen.total + " en marcha"
    toolTipSubText: {
        if (lector.falla) return lector.falla.mensaje
        if (!lector.equipos.length) return "Leyendo ProxMenux…"
        const r = resumen, t = []
        if (r.copiando.length) t.push("Copiando: " + r.copiando.map(e => e.nombre).join(", "))
        if (r.fallo.length) t.push("Falló la copia de " + r.fallo.map(e => e.nombre).join(", "))
        if (r.falta.length) t.push("No se hizo la copia de " + r.falta.map(e => e.nombre).join(", "))
        if (r.detenidos.length) t.push("Detenidos: " + r.detenidos.map(e => e.nombre).join(", "))
        if (r.proxima) t.push("Próxima copia: " + r.proxima.nombre + ", " + Tabla.fecha(r.proxima.copia.proxima))
        return t.join("\n")
    }

    compactRepresentation: MouseArea {
        id: zona
        readonly property bool vertical: Plasmoid.formFactor === PlasmaCore.Types.Vertical
        Layout.minimumWidth: vertical ? 0 : pastilla.implicitWidth
        Layout.maximumWidth: vertical ? Infinity : pastilla.implicitWidth
        Layout.minimumHeight: vertical ? pastilla.implicitHeight : 0
        Layout.maximumHeight: vertical ? pastilla.implicitHeight : Infinity
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: "ProxMenux: " + pastilla.principal + ", " + pastilla.detalle
        property bool estaba: false
        onPressed: estaba = raiz.expanded
        onClicked: raiz.expanded = !estaba
        Keys.onReturnPressed: raiz.expanded = !raiz.expanded
        Keys.onSpacePressed: raiz.expanded = !raiz.expanded
        Pastilla {
            id: pastilla
            anchors.fill: parent
            equipos: lector.equipos
            falla: lector.falla
            viejo: lector.viejo
            vertical: zona.vertical
            abierto: raiz.expanded
            encima: zona.containsMouse
        }
    }

    onExpandedChanged: () => { if (raiz.expanded && raiz.fullRepresentationItem) raiz.fullRepresentationItem.entrar() }

    fullRepresentation: Menu {
        suelto: !raiz.enBarra
        // Fondo sólido del propio tema: con el translúcido, el fondo de pantalla tapa los datos.
        readonly property var ventana: Window.window
        onVentanaChanged: if (raiz.enBarra && ventana && "backgroundHints" in ventana) ventana.backgroundHints = PlasmaCore.AppletPopup.SolidBackground
        Layout.minimumWidth: 340
        Layout.minimumHeight: 320
        Layout.preferredWidth: Kirigami.Units.gridUnit * 62
        Layout.preferredHeight: Kirigami.Units.gridUnit * 40
        datos: lector.datos
        equipos: lector.equipos
        prefs: lector.prefs
        falla: lector.falla
        viejo: lector.viejo
        ocupado: lector.ocupado
        leido: lector.leido
        ahora: lector.ahora
        casillas: Plasmoid.configuration.casillas
        onPreferir: c => lector.preferir(c)
        onActualizar: lector.pedir(true)
        onConfigurar: lector.configurar()
        onProbarAviso: lector.probarAviso()
        onAlternarCasillas: Plasmoid.configuration.casillas = !Plasmoid.configuration.casillas
        extra: raiz.enBarra ? pin : null
        Component {
            id: pin
            PC3.ToolButton {
                icon.name: "window-pin"
                checkable: true
                checked: Plasmoid.configuration.fijo
                onToggled: Plasmoid.configuration.fijo = checked
                text: "Mantener abierto"
                display: PC3.AbstractButton.IconOnly
                PC3.ToolTip { text: parent.text }
            }
        }
    }
}
