import QtQuick
import QtQuick.Controls

Column {
    id: root
    required property string label
    required property string settingKey
    required property real settingValue
    required property real fromValue
    required property real toValue
    property int precision: 0
    spacing: 3

    Row {
        width: root.width
        spacing: 8
        Text {
            width: parent.width - currentValue.implicitWidth - 8
            text: root.label
            color: "#263548"
            font.pixelSize: 13
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
        Text {
            id: currentValue
            text: Number(slider.value).toFixed(root.precision)
            color: "#172b42"
            font.pixelSize: 13
            font.bold: true
            horizontalAlignment: Text.AlignRight
            verticalAlignment: Text.AlignVCenter
        }
    }

    Slider {
        id: slider
        width: root.width
        from: root.fromValue
        to: root.toValue
        value: root.settingValue
        stepSize: root.precision === 0 ? 1 : 0.1
        onMoved: buddy.updateSetting(root.settingKey, root.precision === 0 ? Math.round(value) : Number(value.toFixed(root.precision)))
        Binding {
            target: slider
            property: "value"
            value: root.settingValue
            when: !slider.pressed
        }
        background: Rectangle {
            x: slider.leftPadding
            y: slider.topPadding + (slider.availableHeight - height) / 2
            width: slider.availableWidth
            height: 5
            radius: 3
            color: "#d8e1eb"
            Rectangle {
                width: slider.visualPosition * parent.width
                height: parent.height
                radius: parent.radius
                color: "#477dbb"
            }
        }
        handle: Rectangle {
            x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
            y: slider.topPadding + (slider.availableHeight - height) / 2
            width: 18
            height: 18
            radius: 9
            color: "#ffffff"
            border.width: 2
            border.color: "#3268ad"
        }
    }
}
