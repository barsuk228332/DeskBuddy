// KWin script API 6. Installed by `kwin --replace` integration only when supported.
// KWin keeps ownership of window geometry; only coarse event names are emitted.
workspace.windowAdded.connect(function () {
    callDBus("org.deskbuddy.DeskBuddy", "/DeskBuddy", "org.deskbuddy.DeskBuddy", "notifyEvent", "window_opened");
});
workspace.windowRemoved.connect(function () {
    callDBus("org.deskbuddy.DeskBuddy", "/DeskBuddy", "org.deskbuddy.DeskBuddy", "notifyEvent", "window_closed");
});
workspace.activeWindowChanged.connect(function () {
    callDBus("org.deskbuddy.DeskBuddy", "/DeskBuddy", "org.deskbuddy.DeskBuddy", "notifyEvent", "active_window_changed");
});
