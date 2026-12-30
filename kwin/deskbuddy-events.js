// KWin 6 script. KWin owns placement and performs the movement; no Wayland
// client-side setPosition calls are used. Only coarse app lifecycle events leave KWin.
var pet = null;
var activeState = "idle";
var destinationX = 0;
var destinationY = 0;
var destinationArea = null;
var direction = 1;
var actionTimer = null;
var moveTimer = null;
var pausedByPointer = false;
var wasPausedByPointer = false;
var options = {walk: 40, run: 90, frequency: 1.0, sleep: true, autonomy: true, paused: false, wake: 0};

function send(name) {
    callDBus("org.deskbuddy.DeskBuddy", "/DeskBuddy", "org.deskbuddy.DeskBuddy", "notifyEvent", name);
}

function isPet(window) {
    if (!window) return false;
    var cls = String(window.resourceClass || "").toLowerCase();
    var desktop = String(window.desktopFileName || "").toLowerCase();
    return cls.indexOf("deskbuddy") >= 0 || desktop.indexOf("deskbuddy") >= 0;
}

function setState(state) {
    if (activeState === state) return;
    activeState = state;
    send("behavior_" + state);
    if (state === "walk" || state === "run") {
        if (!moveTimer) moveTimer = setTimeout(movePet, 16);
    } else if (moveTimer) {
        clearTimeout(moveTimer);
        moveTimer = null;
    }
}

function readOptions() {
    if (!pet) return;
    var title = String(pet.caption || "");
    var fields = title.split("|");
    for (var i = 1; i < fields.length; i++) {
        var pair = fields[i].split("=");
        if (pair.length !== 2) continue;
        if (pair[0] === "walk") options.walk = Math.max(10, Math.min(140, Number(pair[1]) || 40));
        if (pair[0] === "run") options.run = Math.max(30, Math.min(260, Number(pair[1]) || 90));
        if (pair[0] === "frequency") options.frequency = Math.max(0.3, Math.min(2.5, Number(pair[1]) || 1));
        if (pair[0] === "sleep") options.sleep = pair[1] === "1";
        if (pair[0] === "autonomy") options.autonomy = pair[1] === "1";
        if (pair[0] === "pause") options.paused = pair[1] === "1";
        if (pair[0] === "wake") {
            var value = Number(pair[1]) || 0;
            if (value !== options.wake) {
                options.wake = value;
                if (activeState === "sleep") {
                    if (actionTimer) clearTimeout(actionTimer);
                    setState("idle");
                    actionTimer = setTimeout(planAction, 900);
                }
            }
        }
    }
}

function workArea() {
    try { return workspace.clientArea(KWin.PlacementArea, pet, workspace.currentDesktop); }
    catch (e) { return workspace.virtualScreenGeometry; }
}

function planAction() {
    if (!pet) return;
    actionTimer = null;
    readOptions();
    if (options.paused || !options.autonomy) { setState("idle"); return; }
    var roll = Math.random() * 100;
    var duration;
    if (roll < 31) {
        setState("walk"); duration = 3500 + Math.random() * 6000;
        chooseDestination();
    } else if (roll < 39) {
        setState("run"); duration = 1400 + Math.random() * 2200;
        chooseDestination();
    } else if (roll < 56) {
        setState("sit"); duration = 2500 + Math.random() * 6500;
    } else if (roll < 65 && options.sleep) {
        setState("sleep"); duration = 16000 + Math.random() * 18000;
    } else if (roll < 75) {
        setState("curious"); duration = 2800 + Math.random() * 4000;
    } else {
        setState("idle"); duration = 2000 + Math.random() * 4500;
    }
    actionTimer = setTimeout(planAction, duration / options.frequency);
}

function chooseDestination() {
    var outputs = workspace.screens;
    var output = outputs && outputs.length ? outputs[Math.floor(Math.random() * outputs.length)] : workspace.activeScreen;
    try { destinationArea = workspace.clientArea(KWin.PlacementArea, output, workspace.currentDesktop); }
    catch (e) { destinationArea = workArea(); }
    var g = pet.frameGeometry;
    destinationX = destinationArea.x + Math.random() * Math.max(1, destinationArea.width - g.width);
    destinationY = destinationArea.y + Math.max(0, destinationArea.height - g.height);
}

function movePet() {
    moveTimer = null;
    if (!pet) return;
    var cursor = workspace.cursorPos;
    var rect = pet.frameGeometry;
    pausedByPointer = cursor.x >= rect.x && cursor.x <= rect.x + rect.width && cursor.y >= rect.y && cursor.y <= rect.y + rect.height;
    if (pausedByPointer && !wasPausedByPointer) destinationX = rect.x;
    if (!pausedByPointer && wasPausedByPointer) {
        destinationX = rect.x;
        setState("idle");
        if (actionTimer) clearTimeout(actionTimer);
        actionTimer = setTimeout(planAction, 900 + Math.random() * 1800);
    }
    wasPausedByPointer = pausedByPointer;
    if (pausedByPointer || (activeState !== "walk" && activeState !== "run")) return;
    var dx = destinationX - rect.x;
    var dy = destinationY - rect.y;
    var distance = Math.sqrt(dx * dx + dy * dy);
    if (distance < 3) { setState("idle"); return; }
    var sign = dx < 0 ? -1 : dx > 0 ? 1 : direction;
    var speed = activeState === "run" ? 3.2 : 1.15;
    speed = activeState === "run" ? speed * options.run / 90 : speed * options.walk / 40;
    if (sign !== direction) { direction = sign; send(sign < 0 ? "direction_left" : "direction_right"); }
    // Keep the entire overlay inside KWin's placement area, which excludes panels.
    var step = Math.min(speed, distance);
    var x = rect.x + dx / distance * step;
    var y = rect.y + dy / distance * step;
    pet.frameGeometry = Qt.rect(x, y, rect.width, rect.height);
    if (activeState === "walk" || activeState === "run") moveTimer = setTimeout(movePet, 16);
}

function trackWindow(window) {
    if (!window) return;
    if (isPet(window)) {
        pet = window;
        try { pet.keepAbove = true; } catch (e) { }
        if (pet.captionChanged) pet.captionChanged.connect(function () {
            readOptions();
            if (options.paused || !options.autonomy) {
                if (actionTimer) clearTimeout(actionTimer);
                actionTimer = null;
                setState("idle");
            } else if (!actionTimer) {
                actionTimer = setTimeout(planAction, 500);
            }
        });
        var area = workArea();
        var g = pet.frameGeometry;
        destinationX = Math.max(area.x, Math.min(area.x + area.width - g.width, g.x));
        destinationY = Math.max(area.y, Math.min(area.y + area.height - g.height, g.y));
        destinationArea = area;
        actionTimer = setTimeout(planAction, 1800);
        return;
    }
    var cls = String(window.resourceClass || "").toLowerCase();
    if (cls.match(/konsole|yakuake|terminal|kitty|alacritty|foot/)) send("terminal_opened");
    else if (cls.match(/firefox|chrom|brave|vivaldi|opera/)) send("browser_opened");
    if (window.minimizedChanged) window.minimizedChanged.connect(function () {
        if (window.minimized) send("window_minimized");
    });
    if (window.fullScreenChanged) window.fullScreenChanged.connect(function () {
        if (window.fullScreen) send("window_fullscreen");
    });
}

workspace.windowAdded.connect(function (window) {
    trackWindow(window);
    if (!isPet(window)) send("window_opened");
});
workspace.windowRemoved.connect(function (window) {
    if (window === pet) {
        pet = null;
        if (actionTimer) clearTimeout(actionTimer);
        if (moveTimer) clearTimeout(moveTimer);
    } else send("window_closed");
});
workspace.activeWindowChanged.connect(function (window) {
    if (window && !isPet(window)) send("active_window_changed");
});
workspace.cursorPosChanged.connect(function () {
    if (pet) {
        var pos = workspace.cursorPos;
        var g = pet.frameGeometry;
        pausedByPointer = pos.x >= g.x && pos.x <= g.x + g.width && pos.y >= g.y && pos.y <= g.y + g.height;
    }
    if (!pausedByPointer && !moveTimer && (activeState === "walk" || activeState === "run"))
        moveTimer = setTimeout(movePet, 16);
});
workspace.stackingOrder.forEach(trackWindow);
