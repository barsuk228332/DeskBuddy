import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Window
import QtQuick.Layouts

Window {
    id: overlay
    flags: Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
    color: "transparent"
    title: "DeskBuddy|walk=" + buddy.walkSpeed + "|run=" + buddy.runSpeed
           + "|frequency=" + buddy.frequency + "|sleep=" + (buddy.allowSleep ? 1 : 0)
           + "|autonomy=" + (buddy.autonomy ? 1 : 0) + "|pause=" + (buddy.paused ? 1 : 0)
           + "|visible=" + (buddy.visible ? 1 : 0) + "|wake=" + buddy.wakeSignal
           + "|display=" + buddy.displayMode
    width: buddy.size
    height: buddy.size
    visible: buddy.visible
    x: Screen.width - width - 48
    y: Screen.height - height - 90

    Image {
        id: sprite
        anchors.fill: parent
        source: buddy.source
        fillMode: Image.PreserveAspectFit
        smooth: false
        mipmap: false
        cache: true
        mirror: buddy.direction < 0
        sourceClipRect: Qt.rect(buddy.frame * buddy.frameWidth, 0, buddy.frameWidth, buddy.frameHeight)
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            hoverEnabled: true
            onEntered: buddy.hoverPet()
            onPressed: function(mouse) { if (mouse.button === Qt.RightButton) petMenu.popup() }
            onClicked: function(mouse) { if (mouse.button === Qt.LeftButton) buddy.petClicked() }
        }
        DragHandler {
            target: null
            acceptedButtons: Qt.LeftButton
            onActiveChanged: if (active) {
                buddy.petDragged()
                overlay.startSystemMove()
            }
        }
    }
    Connections {
        target: buddy
        function onAnimationChanged() { sprite.opacity = 0.72; fadeIn.restart() }
    }
    NumberAnimation {
        id: fadeIn
        target: sprite
        property: "opacity"
        to: 1.0
        duration: 120
        easing.type: Easing.OutQuad
    }

    Rectangle {
        visible: buddy.debug
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        radius: 5
        color: "#dc18212d"
        width: debugLabel.implicitWidth + 12
        height: 20
        Text { id: debugLabel; anchors.centerIn: parent; text: buddy.name + " · " + buddy.state + " · " + buddy.personalitySummary; color: "white"; font.pixelSize: 10 }
    }

    Menu {
        id: petMenu
        MenuItem { text: "Настройки"; onTriggered: { settingsWindow.visible = true; settingsWindow.raise() } }
        MenuItem { text: buddy.visible ? "Скрыть питомца" : "Показать питомца"; onTriggered: buddy.toggle() }
        MenuItem { text: buddy.paused ? "Продолжить" : "Пауза"; onTriggered: buddy.togglePause() }
        Menu {
            title: "Режим отображения"
            MenuItem { text: "Обычный"; enabled: buddy.kwinAvailable; checkable: true; checked: buddy.displayMode === "normal"; onTriggered: buddy.setDisplayMode("normal") }
            MenuItem { text: "Поверх окон"; enabled: buddy.kwinAvailable; checkable: true; checked: buddy.displayMode === "above"; onTriggered: buddy.setDisplayMode("above") }
            MenuItem { text: "Только рабочий стол"; enabled: buddy.kwinAvailable; checkable: true; checked: buddy.displayMode === "desktop"; onTriggered: buddy.setDisplayMode("desktop") }
        }
        MenuSeparator { }
        MenuItem { text: "Завершить DeskBuddy"; onTriggered: Qt.quit() }
    }

    Window {
        id: settingsWindow
        objectName: "settingsWindow"
        width: Math.max(320, Math.min(760, Screen.width - 24))
        height: Math.max(320, Math.min(560, Screen.height - 24))
        x: Math.max(0, Math.round((Screen.width - width) / 2))
        y: Math.max(0, Math.round((Screen.height - height) / 2))
        visible: false
        title: "DeskBuddy · Настройки"
        color: "#f3f6fa"
        flags: Qt.Window | Qt.WindowStaysOnTopHint
        property int activePage: 0
        property color ink: "#1c2938"
        property color mutedInk: "#536477"
        property color accent: "#3268ad"
        property color border: "#d8e1eb"

        Column {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 10

            Rectangle {
                id: topArea
                width: parent.width
                height: 62
                color: "transparent"
                Row {
                    anchors.fill: parent
                    spacing: settingsWindow.width < 500 ? 8 : 12
                    Image {
                        id: petIcon
                        source: buddy.iconSource
                        width: settingsWindow.width < 500 ? 36 : 48
                        height: width
                        anchors.verticalCenter: parent.verticalCenter
                        fillMode: Image.PreserveAspectFit
                        smooth: false
                    }
                    Column {
                        width: Math.max(80, parent.width - petIcon.width - switchPet.width - closeSettings.width - parent.spacing * 3)
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 2
                        Text { text: "DeskBuddy"; color: settingsWindow.ink; font.pixelSize: 21; font.bold: true }
                        Text { text: buddy.name + " · " + buddy.state; color: settingsWindow.mutedInk; font.pixelSize: 13; elide: Text.ElideRight; width: parent.width }
                    }
                    Button {
                        id: switchPet
                        text: settingsWindow.width < 500 ? "Сменить" : "Другой питомец"
                        width: settingsWindow.width < 500 ? 76 : 128
                        height: 38
                        anchors.verticalCenter: parent.verticalCenter
                        onClicked: buddy.nextPet()
                        contentItem: Text { text: parent.text; color: settingsWindow.ink; font.pixelSize: 12; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                        background: Rectangle { radius: 9; color: parent.down ? "#e3ebf5" : "#ffffff"; border.color: settingsWindow.border }
                    }
                    ToolButton {
                        id: closeSettings
                        text: "×"
                        width: 30; height: 34
                        anchors.verticalCenter: parent.verticalCenter
                        onClicked: settingsWindow.visible = false
                        contentItem: Text { text: parent.text; color: settingsWindow.mutedInk; font.pixelSize: 22; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                    }
                }
            }

            Row {
                id: tabs
                width: parent.width
                height: 42
                spacing: 6
                Repeater {
                    model: ["Питомец", "Поведение", "Отображение"]
                    delegate: Button {
                        required property int index
                        required property string modelData
                        width: (tabs.width - 12) / 3
                        height: 40
                        checkable: true
                        checked: settingsWindow.activePage === index
                        text: modelData
                        onClicked: settingsWindow.activePage = index
                        contentItem: Text {
                            text: parent.text
                            color: parent.checked ? "#183b68" : settingsWindow.mutedInk
                            font.pixelSize: 13
                            font.weight: parent.checked ? Font.DemiBold : Font.Normal
                            horizontalAlignment: Text.AlignHCenter
                            verticalAlignment: Text.AlignVCenter
                        }
                        background: Rectangle {
                            radius: 9
                            color: parent.checked ? "#dce9f8" : "#e9eef4"
                            border.color: parent.checked ? "#a9c5e5" : "#d7e0e9"
                        }
                    }
                }
            }

            StackLayout {
                id: pages
                width: parent.width
                height: parent.height - topArea.height - tabs.height - 20
                currentIndex: settingsWindow.activePage

                ScrollView {
                    clip: true
                    ScrollBar.vertical.policy: ScrollBar.AsNeeded
                    Column {
                        width: pages.width
                        spacing: 12
                        Rectangle {
                            width: parent.width
                            height: petCard.implicitHeight + 32
                            color: "#ffffff"
                            radius: 14
                            border.color: settingsWindow.border
                            Column {
                                id: petCard
                                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                                anchors.margins: 16
                                spacing: 10
                                Text { text: "Ваш питомец"; color: settingsWindow.ink; font.pixelSize: 17; font.bold: true }
                                Row {
                                    width: parent.width
                                    spacing: 16
                                    Rectangle {
                                        id: previewFrame
                                        width: settingsWindow.width < 500 ? 120 : 176
                                        height: width
                                        radius: 12
                                        color: "#edf2f8"
                                        border.color: "#dfe7f0"
                                        Image {
                                            anchors.centerIn: parent
                                            width: previewFrame.width - 24
                                            height: width
                                            source: buddy.source
                                            fillMode: Image.PreserveAspectFit
                                            smooth: false; mipmap: false
                                            mirror: buddy.direction < 0
                                            sourceClipRect: Qt.rect(buddy.frame * buddy.frameWidth, 0, buddy.frameWidth, buddy.frameHeight)
                                        }
                                    }
                                    Column {
                                        width: parent.width - previewFrame.width - parent.spacing
                                        spacing: 8
                                        Text { text: buddy.name; color: settingsWindow.ink; font.pixelSize: 20; font.bold: true; width: parent.width; wrapMode: Text.Wrap }
                                        Text { text: "Состояние: " + buddy.state; color: settingsWindow.mutedInk; font.pixelSize: 13 }
                                        Flow {
                                            width: parent.width
                                            spacing: 7
                                            Button {
                                                text: buddy.visible ? "Скрыть" : "Показать"
                                                onClicked: buddy.toggle()
                                                contentItem: Text { text: parent.text; color: settingsWindow.ink; font.pixelSize: 12; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                                background: Rectangle { radius: 8; color: "#f4f7fb"; border.color: settingsWindow.border }
                                            }
                                            Button {
                                                text: buddy.paused ? "Продолжить" : "Пауза"
                                                onClicked: buddy.togglePause()
                                                contentItem: Text { text: parent.text; color: settingsWindow.ink; font.pixelSize: 12; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                                background: Rectangle { radius: 8; color: "#f4f7fb"; border.color: settingsWindow.border }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                        Rectangle {
                            width: parent.width
                            height: packageCard.implicitHeight + 32
                            color: "#ffffff"
                            radius: 14
                            border.color: settingsWindow.border
                            Column {
                                id: packageCard
                                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                                anchors.margins: 16
                                spacing: 8
                                Text { text: "Пакет питомца"; color: settingsWindow.ink; font.pixelSize: 16; font.bold: true }
                                Text { text: "Импортируйте питомца или сохраните текущий в файл .deskpet."; color: settingsWindow.mutedInk; font.pixelSize: 13; wrapMode: Text.WordWrap; width: parent.width }
                                Row {
                                    spacing: 8
                                    Button {
                                        text: "Импорт .deskpet"
                                        onClicked: importDialog.open()
                                        contentItem: Text { text: parent.text; color: "white"; font.pixelSize: 13; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                        background: Rectangle { radius: 8; color: parent.down ? "#24568f" : "#3268ad" }
                                    }
                                    Button {
                                        text: "Экспорт .deskpet"
                                        onClicked: exportDialog.open()
                                        contentItem: Text { text: parent.text; color: settingsWindow.ink; font.pixelSize: 13; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
                                        background: Rectangle { radius: 8; color: "#f4f7fb"; border.color: settingsWindow.border }
                                    }
                                }
                            }
                        }
                    }
                }

                ScrollView {
                    clip: true
                    ScrollBar.vertical.policy: ScrollBar.AsNeeded
                    Column {
                        width: pages.width
                        spacing: 12
                        Rectangle {
                            width: parent.width
                            height: movementCard.implicitHeight + 32
                            color: "#ffffff"
                            radius: 14
                            border.color: settingsWindow.border
                            Column {
                                id: movementCard
                                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                                anchors.margins: 16
                                spacing: 13
                                Text { text: "Движение"; color: settingsWindow.ink; font.pixelSize: 17; font.bold: true }
                                SettingSlider { width: parent.width; label: "Размер питомца"; settingKey: "size"; settingValue: buddy.size; fromValue: 48; toValue: 192; precision: 0 }
                                SettingSlider { width: parent.width; label: "Скорость ходьбы"; settingKey: "walk_speed"; settingValue: buddy.walkSpeed; fromValue: 10; toValue: 140; precision: 0 }
                                SettingSlider { width: parent.width; label: "Скорость бега"; settingKey: "run_speed"; settingValue: buddy.runSpeed; fromValue: 30; toValue: 260; precision: 0 }
                                SettingSlider { width: parent.width; label: "Частота действий"; settingKey: "action_frequency"; settingValue: buddy.frequency; fromValue: 0.3; toValue: 2.5; precision: 1 }
                                Text { text: "Скорости применяются сразу; темп кадров ходьбы и бега следует за скоростью."; color: settingsWindow.mutedInk; font.pixelSize: 12; wrapMode: Text.WordWrap; width: parent.width }
                            }
                        }
                        Rectangle {
                            width: parent.width
                            height: optionsCard.implicitHeight + 32
                            color: "#ffffff"
                            radius: 14
                            border.color: settingsWindow.border
                            Column {
                                id: optionsCard
                                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                                anchors.margins: 16
                                spacing: 7
                                Text { text: "Реакции и автономность"; color: settingsWindow.ink; font.pixelSize: 17; font.bold: true }
                                SettingCheckBox { width: parent.width; text: "Автономное поведение"; settingKey: "autonomy"; checked: buddy.autonomy }
                                SettingCheckBox { width: parent.width; text: "Разрешить сон"; settingKey: "allow_sleep"; checked: buddy.allowSleep }
                                SettingCheckBox { width: parent.width; text: "Реакции на окна"; settingKey: "window_reactions"; checked: buddy.windowReactions }
                                SettingCheckBox { width: parent.width; text: "Реакции на мышь"; settingKey: "mouse_reactions"; checked: buddy.mouseReactions }
                            }
                        }
                    }
                }

                ScrollView {
                    clip: true
                    ScrollBar.vertical.policy: ScrollBar.AsNeeded
                    Column {
                        width: pages.width
                        spacing: 12
                        Rectangle {
                            width: parent.width
                            height: displayCard.implicitHeight + 32
                            color: "#ffffff"
                            radius: 14
                            border.color: settingsWindow.border
                            Column {
                                id: displayCard
                                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                                anchors.margins: 16
                                spacing: 12
                                Text { text: "Режим отображения"; color: settingsWindow.ink; font.pixelSize: 17; font.bold: true }
                                Text { text: "Выберите, как питомец располагается относительно окон."; color: settingsWindow.mutedInk; font.pixelSize: 13; wrapMode: Text.WordWrap; width: parent.width }
                                ComboBox {
                                    width: Math.min(parent.width, 340)
                                    enabled: buddy.kwinAvailable
                                    model: ["Обычный", "Поверх окон", "Только рабочий стол"]
                                    currentIndex: buddy.displayMode === "normal" ? 0 : buddy.displayMode === "desktop" ? 2 : 1
                                    onActivated: function(index) { buddy.setDisplayMode(index === 0 ? "normal" : index === 2 ? "desktop" : "above") }
                                    contentItem: Text { leftPadding: 8; rightPadding: 28; text: parent.displayText; color: parent.enabled ? settingsWindow.ink : "#768394"; font.pixelSize: 13; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
                                    background: Rectangle { radius: 8; color: "#ffffff"; border.color: settingsWindow.border }
                                }
                                Text { text: "Обычный — стандартное положение. Поверх окон — KWin keepAbove. Только рабочий стол — KWin keepBelow."; color: settingsWindow.mutedInk; font.pixelSize: 12; wrapMode: Text.WordWrap; width: parent.width }
                                SettingCheckBox { width: parent.width; text: "Показывать отладочную подпись"; settingKey: "debug"; checked: buddy.debug }
                            }
                        }
                        Rectangle {
                            width: parent.width
                            visible: !buddy.kwinAvailable
                            height: unavailableCard.implicitHeight + 32
                            color: "#fff8e8"
                            radius: 14
                            border.color: "#e7d5a5"
                            Column {
                                id: unavailableCard
                                anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                                anchors.margins: 16
                                spacing: 6
                                Text { text: "KWin недоступен"; color: "#654c16"; font.pixelSize: 15; font.bold: true }
                                Text { text: "Режимы размещения настраиваются только при подключённом KWin. Проверьте сессию KDE Plasma и соединение с D-Bus."; color: "#574a2d"; font.pixelSize: 13; wrapMode: Text.WordWrap; width: parent.width }
                            }
                        }
                    }
                }
            }
        }

        FileDialog {
            id: importDialog
            title: "Импортировать питомца"
            nameFilters: ["DeskBuddy pets (*.deskpet)"]
            onAccepted: buddy.importPackage(selectedFile.toString())
        }
        FileDialog {
            id: exportDialog
            title: "Экспортировать питомца"
            fileMode: FileDialog.SaveFile
            nameFilters: ["DeskBuddy pets (*.deskpet)"]
            onAccepted: buddy.exportPackage(selectedFile.toString())
        }
    }

    Connections {
        target: buddy
        function onSettingsRequested() { settingsWindow.visible = true; settingsWindow.raise() }
    }
}
