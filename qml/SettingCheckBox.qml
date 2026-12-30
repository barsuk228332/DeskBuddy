import QtQuick
import QtQuick.Controls

CheckBox {
    id: control
    required property string settingKey
    spacing: 9
    implicitHeight: Math.max(26, contentItem.implicitHeight)
    onToggled: buddy.updateSetting(settingKey, checked)

    indicator: Rectangle {
        x: control.leftPadding
        y: (control.height - height) / 2
        width: 20
        height: 20
        radius: 5
        color: control.checked ? "#3268ad" : "#ffffff"
        border.width: 1
        border.color: control.checked ? "#28588f" : "#8797a9"
        Text {
            anchors.centerIn: parent
            visible: control.checked
            text: "✓"
            color: "#ffffff"
            font.pixelSize: 14
            font.bold: true
        }
    }
    contentItem: Item {
        implicitWidth: label.implicitWidth + control.indicator.width + control.spacing
        implicitHeight: label.implicitHeight
        Text {
            id: label
            anchors.left: parent.left
            anchors.leftMargin: control.indicator.width + control.spacing
            anchors.right: parent.right
            text: control.text
            color: control.enabled ? "#263548" : "#6e7c8b"
            font.pixelSize: 13
            wrapMode: Text.WordWrap
            verticalAlignment: Text.AlignVCenter
        }
    }
}
