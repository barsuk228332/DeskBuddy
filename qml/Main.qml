import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Window

Window {
    id: overlay
    flags: Qt.FramelessWindowHint | Qt.Tool | Qt.WindowDoesNotAcceptFocus
    color: "transparent"
    title: "DeskBuddy|walk=" + buddy.walkSpeed + "|run=" + buddy.runSpeed
           + "|frequency=" + buddy.frequency + "|sleep=" + (buddy.allowSleep ? 1 : 0)
           + "|autonomy=" + (buddy.autonomy ? 1 : 0) + "|pause=" + (buddy.paused ? 1 : 0)
           + "|visible=" + (buddy.visible ? 1 : 0)
           + "|wake=" + buddy.wakeSignal + "|display=" + buddy.displayMode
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
            id: interaction
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            hoverEnabled: true
            onEntered: buddy.hoverPet()
            onPressed: function(mouse) {
                if (mouse.button === Qt.RightButton) {
                    petMenu.popup()
                }
            }
            onClicked: function(mouse) {
                if (mouse.button === Qt.LeftButton) buddy.petClicked()
            }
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
        function onAnimationChanged() {
            sprite.opacity = 0.72
            fadeIn.restart()
        }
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
        width: 500
        height: 550
        visible: false
        title: "DeskBuddy · Настройки"
        color: "#f3f5f8"
        flags: Qt.Window | Qt.WindowStaysOnTopHint
        Column {
            anchors.fill: parent
            anchors.margins: 20
            spacing: 9
            Text { text: "Поведение питомца"; font.pixelSize: 22; font.bold: true; color: "#182130" }
            Text { text: "Активный питомец: " + buddy.name + " · " + buddy.state; color: "#596579" }
            Row {
                spacing: 10
                Button { text: "Скрыть"; onClicked: buddy.toggle() }
                Button { text: buddy.paused ? "Продолжить" : "Пауза"; onClicked: buddy.togglePause() }
                Button { text: "Следующий питомец"; onClicked: buddy.nextPet() }
            }
            Row {
                spacing: 8
                Text { text: "Размер: " + Math.round(sizeSlider.value); width: 150; color: "#263246" }
                Slider { id: sizeSlider; from: 48; to: 192; value: buddy.size; onMoved: buddy.updateSetting("size", Math.round(value)) }
            }
            Row {
                spacing: 8
                Text { text: "Ходьба: " + Math.round(walkSlider.value); width: 150; color: "#263246" }
                Slider { id: walkSlider; from: 10; to: 140; value: buddy.walkSpeed; onMoved: buddy.updateSetting("walk_speed", value) }
            }
            Row {
                spacing: 8
                Text { text: "Бег: " + Math.round(runSlider.value); width: 150; color: "#263246" }
                Slider { id: runSlider; from: 30; to: 260; value: buddy.runSpeed; onMoved: buddy.updateSetting("run_speed", value) }
            }
            Row {
                spacing: 8
                Text { text: "Частота действий: " + frequencySlider.value.toFixed(1); width: 150; color: "#263246" }
                Slider { id: frequencySlider; from: 0.3; to: 2.5; value: buddy.frequency; onMoved: buddy.updateSetting("action_frequency", value) }
            }
            CheckBox { text: "Автономное поведение"; checked: buddy.autonomy; onToggled: buddy.updateSetting("autonomy", checked) }
            CheckBox { text: "Разрешить сон"; checked: buddy.allowSleep; onToggled: buddy.updateSetting("allow_sleep", checked) }
            CheckBox { text: "Реакции на окна"; checked: buddy.windowReactions; onToggled: buddy.updateSetting("window_reactions", checked) }
            CheckBox { text: "Реакции на мышь"; checked: buddy.mouseReactions; onToggled: buddy.updateSetting("mouse_reactions", checked) }
            CheckBox { text: "Отладка (имя и состояние)"; checked: buddy.debug; onToggled: buddy.updateSetting("debug", checked) }
            Row {
                spacing: 10
                Text { text: "Отображение"; width: 150; anchors.verticalCenter: parent.verticalCenter; color: "#263246" }
                ComboBox {
                    enabled: buddy.kwinAvailable
                    model: ["Обычный", "Поверх окон", "Только рабочий стол"]
                    currentIndex: buddy.displayMode === "normal" ? 0 : buddy.displayMode === "desktop" ? 2 : 1
                    onActivated: function(index) { buddy.setDisplayMode(index === 0 ? "normal" : index === 2 ? "desktop" : "above") }
                }
            }
            Row {
                spacing: 8
                Button { text: "Импорт .deskpet"; onClicked: importDialog.open() }
                Button { text: "Экспорт .deskpet"; onClicked: exportDialog.open() }
            }
            Text {
                width: parent.width
                wrapMode: Text.WordWrap
                color: "#596579"
                text: "KWin управляет перемещением окна и учитывает рабочую область панелей. Проверка оконных сигналов, нескольких мониторов и системного перетаскивания требует KDE Plasma 6 Wayland."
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
