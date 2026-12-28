import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    property alias cfg_opacidad: opacidad.value
    property int cfg_opacidadDefault: 92
    property string cfg_pestana
    property string cfg_pestanaDefault
    property string cfg_rango
    property string cfg_rangoDefault
    Kirigami.FormLayout {
        QQC2.Slider {
            id: opacidad
            Kirigami.FormData.label: "Opacidad del fondo: " + Math.round(value) + " %"
            from: 20; to: 100; stepSize: 1
        }
    }
}
