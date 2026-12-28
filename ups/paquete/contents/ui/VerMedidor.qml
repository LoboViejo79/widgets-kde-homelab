import QtQuick
import QtQuick.Shapes

Item {
    id: v
    property var p
    property var datos
    readonly property real radio: Math.max(10, Math.min(width / 2 - 14, (height - 14) / 1.36))
    readonly property real cx: width / 2
    readonly property real cy: 6 + radio + Math.max(0, (height - 14 - radio * 1.36) / 2)
    readonly property real grosor: radio * 0.17
    property real f: p.fraccion
    Behavior on f { NumberAnimation { duration: 500; easing.type: Easing.OutCubic } }

    component Arco: Shape {
        id: a
        property real desde: 0
        property real hasta: 1
        property real r
        property real ancho
        property color tono
        anchors.fill: parent
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: a.tono; strokeWidth: a.ancho; fillColor: "transparent"; capStyle: ShapePath.FlatCap
            PathAngleArc { centerX: v.cx; centerY: v.cy; radiusX: a.r; radiusY: a.r; startAngle: 160 + 220 * a.desde; sweepAngle: 220 * (a.hasta - a.desde) }
        }
    }
    Repeater {
        model: v.p.franjas.length
        Arco { required property int index; readonly property var fr: v.p.franjas[index]; desde: fr ? fr.a : 0; hasta: fr ? fr.b : 0; r: v.radio; ancho: Math.max(2, v.radio * 0.035); tono: fr ? Tema.tono(fr.color) : "transparent" }
    }
    Arco { r: v.radio - v.grosor / 2 - v.radio * 0.05; ancho: v.grosor; tono: Tema.pista }
    Arco { r: v.radio - v.grosor / 2 - v.radio * 0.05; ancho: v.grosor; tono: Tema.tono(v.p.valor.color); hasta: v.f * Tema.entrada; visible: v.f > 0 }
    Cifra {
        width: v.radio * 1.3; x: v.cx - width / 2; y: v.cy - height * 0.62
        texto: v.p.valor.texto; unidad: v.p.valor.unidad; tono: Tema.titulo
        tope: v.radio * 0.42
    }
}
