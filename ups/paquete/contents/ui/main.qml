import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: raiz

    Lector {
        id: lector
        pestana: Plasmoid.configuration.pestana
        rango: Plasmoid.configuration.rango
    }

    Plasmoid.icon: "battery-ups"
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    toolTipMainText: lector.viejo || !lector.datos ? "UPS: sin datos recientes" : "UPS: " + lector.datos.estado.texto
    toolTipSubText: lector.falla ? lector.falla.mensaje : "Monitoreo de la UPS"

    switchWidth: Kirigami.Units.gridUnit * 7
    switchHeight: Kirigami.Units.gridUnit * 5

    compactRepresentation: MouseArea {
        onClicked: raiz.expanded = !raiz.expanded
        Icono {
            anchors.fill: parent
            nombre: "ups"
            tono: lector.viejo || !lector.datos ? "#8b919d" : lector.datos.estado.color === "#1a8a35" ? "#2fae4c" : lector.datos.estado.color
        }
    }
    fullRepresentation: Tablero {
        Layout.preferredWidth: 960
        Layout.preferredHeight: 900
        datos: lector.datos
        falla: lector.falla
        viejo: lector.viejo
        ultimaBuena: lector.ultimaBuena
        pestana: lector.pestana
        rango: lector.rango
        opacidad: Plasmoid.configuration.opacidad / 100
        onElegirPestana: p => Plasmoid.configuration.pestana = p
        onElegirRango: r => Plasmoid.configuration.rango = r
        onActualizar: lector.pedir()
    }
}
