import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PC3
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: raiz

    Lector {
        id: lector
        // Cerrado sólo hace falta el resumen; las pestañas pesadas se piden al abrirlas.
        pestana: raiz.expanded ? Plasmoid.configuration.pestana : "Ahora"
        rango: Plasmoid.configuration.rango
    }

    Plasmoid.icon: "battery-ups"
    Plasmoid.status: pastillaEnBateria ? PlasmaCore.Types.NeedsAttentionStatus : PlasmaCore.Types.ActiveStatus
    readonly property bool pastillaEnBateria: lector.resumen !== null && !lector.viejo && lector.resumen.codigo >= 5
    Plasmoid.constraintHints: Plasmoid.CanFillArea   // usa todo el alto de la barra: así entran los dos renglones
    preferredRepresentation: compactRepresentation
    hideOnWindowDeactivate: !Plasmoid.configuration.fijo
    toolTipMainText: lector.viejo || !lector.resumen ? "UPS: sin datos recientes" : lector.resumen.estado
    toolTipSubText: {
        if (lector.falla) return lector.falla.mensaje
        const r = lector.resumen
        if (!r) return "Leyendo la UPS…"
        const u = v => v.texto + (v.unidad === "%" ? "" : " ") + v.unidad
        return "Tensión: " + u(r.tension) + "\nBatería: " + u(r.carga) + "\nSin luz alcanza para: " + u(r.minutos)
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
        Accessible.name: "UPS: " + pastilla.principal + ", " + pastilla.detalle
        property bool estaba: false
        onPressed: estaba = raiz.expanded
        onClicked: raiz.expanded = !estaba
        Keys.onReturnPressed: raiz.expanded = !raiz.expanded
        Keys.onSpacePressed: raiz.expanded = !raiz.expanded
        Colores { id: colores }
        Pastilla {
            id: pastilla
            anchors.fill: parent
            resumen: lector.resumen
            viejo: lector.viejo
            vertical: zona.vertical
            abierto: raiz.expanded
            encima: zona.containsMouse
            tono: c => colores.estados[c] || c
        }
    }

    onExpandedChanged: () => { if (raiz.expanded && raiz.fullRepresentationItem) raiz.fullRepresentationItem.entrar() }

    fullRepresentation: Tablero {
        id: menu
        integrado: true
        Colores { paleta: true }
        // Fondo sólido del propio tema: con el translúcido, el fondo de pantalla tapa los datos.
        readonly property var ventana: Window.window
        onVentanaChanged: if (ventana && "backgroundHints" in ventana) ventana.backgroundHints = PlasmaCore.AppletPopup.SolidBackground
        Layout.minimumWidth: 340
        Layout.minimumHeight: 320
        Layout.preferredWidth: Kirigami.Units.gridUnit * 38
        Layout.preferredHeight: Kirigami.Units.gridUnit * 41
        datos: lector.datos
        falla: lector.falla
        viejo: lector.viejo
        ultimaBuena: lector.ultimaBuena
        pestana: Plasmoid.configuration.pestana
        rango: lector.rango
        onElegirPestana: p => Plasmoid.configuration.pestana = p
        onElegirRango: r => Plasmoid.configuration.rango = r
        onActualizar: lector.pedir()
        extra: PC3.ToolButton {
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
