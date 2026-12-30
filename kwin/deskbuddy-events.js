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
var options = {walk: 40, run: 90, frequency: 1.0, sleep: true, autonomy: true, paused: false, visible: true, wake: 0, display: "above"};
var needs = {energy: 72, mood: 66, curiosity: 48, boredom: 24, fatigue: 18};
var lastNeedsUpdate = Date.now();
var actionCooldown = {};
var cooldownSeconds = {run: 18, sleep: 32, explore: 12, walk: 5, sit: 3, rest: 5};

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
    if (state === "walk" || state === "run" || state === "explore") {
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
        if (pair[0] === "visible") options.visible = pair[1] === "1";
        if (pair[0] === "display" && ["normal", "above", "desktop"].indexOf(pair[1]) >= 0) options.display = pair[1];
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

function applyDisplayMode() {
    if (!pet) return;
    try {
        pet.keepAbove = options.display === "above";
        pet.keepBelow = options.display === "desktop";
    } catch (e) {
        send("display_mode_unsupported");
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
    if (options.paused || !options.autonomy || !options.visible) { setState("idle"); return; }
    var action = chooseUtilityAction();
    var duration;
    if (action === "walk") {
        setState("walk"); duration = 3500 + Math.random() * 6000;
        chooseDestination();
    } else if (action === "run") {
        setState("run"); duration = 1400 + Math.random() * 2200;
        chooseDestination();
    } else if (action === "explore") {
        setState("explore"); duration = 4000 + Math.random() * 6000;
        chooseDestination();
    } else if (action === "sit") {
        setState("sit"); duration = 2500 + Math.random() * 6500;
    } else if (action === "rest") {
        setState("rest"); duration = 3500 + Math.random() * 6500;
    } else if (action === "sleep") {
        setState("sleep"); duration = 16000 + Math.random() * 18000;
    } else {
        setState("idle"); duration = 2000 + Math.random() * 4500;
    }
    actionTimer = setTimeout(planAction, duration / options.frequency);
}

function clampNeeds() {
    Object.keys(needs).forEach(function (key) { needs[key] = Math.max(0, Math.min(100, needs[key])); });
}

function updateNeeds(action) {
    var now = Date.now();
    var elapsed = Math.max(0, Math.min(60, (now - lastNeedsUpdate) / 1000));
    lastNeedsUpdate = now;
    needs.energy -= elapsed * 0.10;
    needs.fatigue += elapsed * 0.11;
    needs.boredom += elapsed * 0.09;
    needs.curiosity -= elapsed * 0.025;
    needs.mood -= elapsed * 0.015;
    var effects = {
        walk: [-8, 5, 8, -18, 8], explore: [-8, 8, -18, -22, 6],
        run: [-20, 10, 8, -24, 14], sit: [5, -8, 5, 7, 0],
        rest: [11, -16, 2, 5, 0], sleep: [27, -34, -4, 8, 4], idle: [0, 0, 1, 2, 0]
    }[action] || [0, 0, 0, 0, 0];
    needs.energy += effects[0]; needs.fatigue += effects[1]; needs.curiosity += effects[2];
    needs.boredom += effects[3]; needs.mood += effects[4];
    clampNeeds();
    send("needs:" + Math.round(needs.energy) + "," + Math.round(needs.mood) + "," + Math.round(needs.curiosity) + "," + Math.round(needs.boredom) + "," + Math.round(needs.fatigue));
}

function utilityScores() {
    var n = needs;
    var scores = {
        idle: 8 + n.boredom * 0.035 + n.fatigue * 0.025,
        walk: 8 + n.boredom * 0.28 + n.curiosity * 0.15 + n.energy * 0.08 - n.fatigue * 0.18,
        run: 2 + n.energy * 0.23 + n.mood * 0.10 - n.fatigue * 0.42,
        sit: 5 + n.fatigue * 0.23 + (100 - n.energy) * 0.14,
        rest: 4 + (100 - n.energy) * 0.35 + n.fatigue * 0.28,
        sleep: options.sleep ? 2 + n.fatigue * 0.54 + (100 - n.energy) * 0.34 : 0,
        explore: 2 + n.curiosity * 0.40 + n.boredom * 0.22 - n.fatigue * 0.16
    };
    Object.keys(scores).forEach(function (name) {
        if (scores[name] <= 0) { scores[name] = 0; return; }
        var remaining = (cooldownSeconds[name] || 0) - (Date.now() - (actionCooldown[name] || 0)) / 1000;
        if (remaining > 0) scores[name] *= 0.12;
        scores[name] = Math.max(0.1, scores[name]);
    });
    if (options.sleep && (n.fatigue > 88 || (n.energy < 12 && n.fatigue > 58))) scores.sleep = Math.max(scores.sleep, 85);
    return scores;
}

function chooseUtilityAction() {
    var scores = utilityScores();
    var total = 0;
    Object.keys(scores).forEach(function (name) { total += Math.pow(scores[name], 1.25); });
    var roll = Math.random() * total;
    var selected = "idle";
    Object.keys(scores).some(function (name) {
        roll -= Math.pow(scores[name], 1.25);
        if (roll <= 0) { selected = name; return true; }
        return false;
    });
    actionCooldown[selected] = Date.now();
    updateNeeds(selected);
    return selected;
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
    if (pausedByPointer || (activeState !== "walk" && activeState !== "run" && activeState !== "explore")) return;
    var dx = destinationX - rect.x;
    var dy = destinationY - rect.y;
    var distance = Math.sqrt(dx * dx + dy * dy);
    if (distance < 3) { setState("idle"); return; }
    var sign = dx < 0 ? -1 : dx > 0 ? 1 : direction;
    var speed = activeState === "run" ? 3.2 : 1.15;
    if (activeState === "explore") speed = 0.82;
    speed = activeState === "run" ? speed * options.run / 90 : speed * options.walk / 40;
    if (sign !== direction) { direction = sign; send(sign < 0 ? "direction_left" : "direction_right"); }
    // Keep the entire overlay inside KWin's placement area, which excludes panels.
    var step = Math.min(speed, distance);
    var x = rect.x + dx / distance * step;
    var y = rect.y + dy / distance * step;
    pet.frameGeometry = Qt.rect(x, y, rect.width, rect.height);
    if (activeState === "walk" || activeState === "run" || activeState === "explore") moveTimer = setTimeout(movePet, 16);
}

function trackWindow(window) {
    if (!window) return;
    if (isPet(window)) {
        pet = window;
        readOptions();
        applyDisplayMode();
        if (pet.captionChanged) pet.captionChanged.connect(function () {
            readOptions();
            applyDisplayMode();
            if (options.paused || !options.autonomy || !options.visible) {
                if (actionTimer) clearTimeout(actionTimer);
                actionTimer = null;
                setState("idle");
            } else if (!options.sleep && activeState === "sleep") {
                if (actionTimer) clearTimeout(actionTimer);
                setState("idle");
                actionTimer = setTimeout(planAction, 700);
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
    if (!pausedByPointer && !moveTimer && (activeState === "walk" || activeState === "run" || activeState === "explore"))
        moveTimer = setTimeout(movePet, 16);
});
workspace.stackingOrder.forEach(trackWindow);
