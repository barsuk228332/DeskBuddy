import QtQuick
import QtQuick.Controls
import QtQuick.Window
import QtQuick.Dialogs

Window {
    id: overlay
    flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
    color: "transparent"
    width: 120; height: 128
    visible: buddy.visible
    x: Screen.width - width - 48
    y: Screen.height - height - 90
    property real dragX: 0
    property real dragY: 0

    Image {
        id: sprite
        anchors.fill: parent
        source: buddy.source
        fillMode: Image.PreserveAspectFit
        smooth: false
        mipmap: false
        cache: true
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton
            hoverEnabled: true
            onClicked: buddy.petClicked()
            onPressed: { overlay.dragX = mouse.x; overlay.dragY = mouse.y }
            onPositionChanged: if (pressed) {
                overlay.x += mouse.x - overlay.dragX
                overlay.y += mouse.y - overlay.dragY
            }
        }
    }
    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        radius: 8; color: "#dd18212d"
        width: label.implicitWidth + 18; height: 23
        Text { id: label; anchors.centerIn: parent; text: buddy.name + " · " + buddy.state; color: "white"; font.pixelSize: 11 }
    }

    Window {
        id: settingsWindow
        width: 520; height: 420; visible: false
        title: "DeskBuddy · Настройки"
        color: "#f3f5f8"
        flags: Qt.Window | Qt.WindowStaysOnTopHint
        Column {
            anchors.fill: parent; anchors.margins: 20; spacing: 10
            Text { text: "DeskBuddy"; font.pixelSize: 24; font.bold: true; color: "#182130" }
            Text { text: "Your desktop. Your little friend."; color: "#596579" }
            Row {
                spacing: 8
                Button { text: "Скрыть питомца"; onClicked: buddy.toggle() }
                Button { text: "Следующий питомец"; onClicked: buddy.nextPet() }
                Button { text: "Создать питомца"; onClicked: createDialog.open() }
            }
            Text { text: "Активный питомец: " + buddy.name + " · состояние: " + buddy.state; color: "#263246" }
            Text { text: "Поведение"; font.bold: true; color: "#182130" }
            Row {
                spacing: 10
                Text { text: "Скорость прогулок"; anchors.verticalCenter: parent.verticalCenter; color: "#263246" }
                Slider { id: speed; from: 20; to: 140; value: 40; onMoved: buddy.setPreference("movement/walk_speed") }
            }
            CheckBox { text: "Скрывать питомца в полноэкранных приложениях"; checked: true; onToggled: buddy.setPreference("behavior/hide_fullscreen") }
            CheckBox { text: "Экономный режим"; checked: false; onToggled: buddy.setPreference("behavior/eco") }
            Text { width: parent.width; wrapMode: Text.WordWrap; color: "#596579"; text: "На Wayland KWin управляет позиционированием поверх окон. Сквозные клики и произвольная геометрия чужих окон ограничены протоколом; DeskBuddy не заявляет неподдерживаемые функции." }
            Row {
                spacing: 8
                Button { text: "Импорт .deskpet"; onClicked: importDialog.open() }
                Button { text: "Экспорт .deskpet"; onClicked: exportDialog.open() }
            }
        }
        FileDialog { id: importDialog; title: "Импортировать питомца"; nameFilters: ["DeskBuddy pets (*.deskpet)"]; onAccepted: buddy.importPackage(selectedFile.toLocalFile()) }
        FileDialog { id: exportDialog; title: "Экспортировать питомца"; fileMode: FileDialog.SaveFile; nameFilters: ["DeskBuddy pets (*.deskpet)"]; onAccepted: buddy.exportPackage(selectedFile.toLocalFile()) }
        Dialog {
            id: createDialog; title: "Новый питомец"; modal: true; standardButtons: Dialog.Ok | Dialog.Cancel; anchors.centerIn: parent
            Column {
                spacing: 8
                TextField { id: petName; placeholderText: "Имя" }
                TextField { id: petAuthor; placeholderText: "Автор" }
            }
            onAccepted: buddy.createPet(petName.text, petAuthor.text)
        }
    }
    Shortcut { sequence: "Ctrl+,"; onActivated: { settingsWindow.visible = true; settingsWindow.raise() } }
}
