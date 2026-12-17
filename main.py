import json
import os
import re
import signal
import subprocess
import sys

from PySide6 import QtGui
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

import RadialMenu
from modules import ipc
from modules import utility as u
from modules import variables as v
from modules.backends import backend
from restart_app import restart_application

ACTION_TYPES = {
    "shortcut": lambda a: backend.send_shortcut(a["keys"]),
    "launch": lambda a: backend.launch(a["target"]),
    "url": lambda a: backend.open_url(a["target"]),
    "type": lambda a: backend.type_text(a["text"]),
}

DEFAULT_PROFILE = "apps"

profile_path = v.BASE_DIR / "config/profiles.json"
profile_mtime = 0.0
profiles = {}  # nom -> {"match": re.Pattern, "buttons": [dict]}
current_profile_name = DEFAULT_PROFILE


def make_callback(handler, action, w):
    def callback(*_):
        handler(action)
        toggleWindowVisibility(w)

    return callback


def closeWindow(w: RadialMenu.RadialMenu, app):
    w.fade_out(ms=120, on_finished=app.quit)


def goto_cursor(w: RadialMenu.RadialMenu):
    backend.place_window(w)


def toggleWindowVisibility(w: RadialMenu.RadialMenu, src: str = ""):

    if src == "hide":
        if w.is_open():
            w.fade_out()
        return

    if not w.is_open():
        # Mémoriser la fenêtre active AVANT d'afficher le menu
        w.target_window = backend.get_active_window()
        backend.target_window = w.target_window
        goto_cursor(w)
        updateButtonsOnWheel(w)
        w.fade_in()
    else:
        w.fade_out()


def load_profiles(w: RadialMenu.RadialMenu, path=profile_path) -> bool:
    """Recharge profiles.json s'il a changé. Retourne True si les profils ont été rechargés."""
    global profile_mtime, profiles

    try:
        mtime = os.path.getmtime(path)
    except OSError as e:
        print(f"Error : {e}")
        return False

    if mtime == profile_mtime and profiles:
        return False

    profile_mtime = mtime  # évite de relire (et de r-afficher l'erreur) tant que le fichier ne change pas

    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        print(f"Error : profiles.json illisible ({e}) : ancienne version conservée")
        return False

    new_profiles = {}
    for name, value in raw.items():
        # Ancien format (une simple liste de boutons) toujours accepté
        if isinstance(value, list):
            value = {"buttons": value}

        # Sans "match" : le nom du profil, en sous-chaîne et sans tenir compte de la casse
        pattern = value.get("match") or re.escape(name)
        try:
            regex = re.compile(pattern, re.IGNORECASE)
        except re.error as e:
            print(f"Error : regex invalide pour le profil {name!r} ({e})")
            regex = re.compile(re.escape(name), re.IGNORECASE)

        buttons = []
        for item in value.get("buttons", []):
            action = item.get("action", {})
            handler = ACTION_TYPES.get(action.get("type"))
            if handler is None:
                print(f"Error : action inconnue dans {name}/{item.get('name')}")
                continue
            item["onClick"] = make_callback(handler=handler, action=action, w=w)
            buttons.append(item)

        new_profiles[name] = {"match": regex, "buttons": buttons}

    if DEFAULT_PROFILE not in new_profiles:
        print(f"Error : profil par défaut {DEFAULT_PROFILE!r} absent de profiles.json")
        new_profiles[DEFAULT_PROFILE] = {
            "match": re.compile(re.escape(DEFAULT_PROFILE)),
            "buttons": [],
        }

    profiles = new_profiles
    return True


def detect_profile(window_class: str) -> str:
    """Premier profil (hors défaut) dont le match correspond à la classe de la fenêtre."""
    if window_class:
        for name, profile in profiles.items():
            if name == DEFAULT_PROFILE or not profile["buttons"]:
                continue
            if profile["match"].search(window_class):
                return name
    return DEFAULT_PROFILE


def updateButtonsOnWheel(w: RadialMenu.RadialMenu, source="default"):
    global current_profile_name

    reloaded = load_profiles(w)

    if source == "default":
        target = detect_profile(w.target_window.get("class") or "")

        # Rien à reconstruire : même profil, fichier inchangé, boutons déjà affichés
        if target == current_profile_name and not reloaded and w.radial_buttons:
            return

        current_profile_name = target

    else:  # "scroll_up" / "scroll_down"
        direction = 1 if source == "scroll_up" else -1 if source == "scroll_down" else 0
        if direction == 0:
            return

        names = list(profiles.keys())
        try:
            index = names.index(current_profile_name)
        except ValueError:  # profil supprimé du fichier pendant que le menu tournait
            index = names.index(DEFAULT_PROFILE)

        current_profile_name = names[(index + direction) % len(names)]

    buttons = profiles[current_profile_name]["buttons"]

    # delete buttons from previous display
    for b in w.radial_buttons:
        b.hide()
        b.deleteLater()

    w.radial_buttons = u.createRadialBtns(
        parent=w, buttons=buttons, radius=95, start_angle=-90
    )

    w.update()


# ---------------------------------
# Shortcut functions
# ---------------------------------


# when scroll is detected, change profile
"""def on_scroll(x, y, dx, dy, w):
    if w.is_open():
        if dy == 1:
            w.scroll_signal.emit("scroll_up")

        elif dy == -1:
            w.scroll_signal.emit("scroll_down")
"""


def notify_waybar():
    """Demande à Waybar de rafraîchir le module custom/wheel (signal 8)."""
    if not sys.platform.startswith("linux"):
        return
    try:
        subprocess.run(
            ["pkill", "-RTMIN+8", "waybar"],
            timeout=1,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        pass


# ---------------------------------
# IPC COMMANDS
# ---------------------------------


def handle_command(cmd: str, w: RadialMenu.RadialMenu, app):
    """Commandes reçues via wheelctl (ou une 2e instance)."""
    if cmd == "toggle":
        toggleWindowVisibility(w)
    elif cmd == "show":
        if not w.is_open():
            toggleWindowVisibility(w)
    elif cmd == "hide":
        toggleWindowVisibility(w, "hide")
    elif cmd == "quit":
        closeWindow(w, app)
    elif cmd == "ping":
        pass  # la réponse "ok" suffit
    else:
        print(f"IPC : commande inconnue : {cmd!r}")


# ---------------------------------
# GLOBAL LISTENERS (pynput : Windows et X11 uniquement)
# ---------------------------------


def start_global_listeners(w: RadialMenu.RadialMenu):
    # Imports ici : pynput plante à l'import sans serveur X (Wayland pur)
    import KeyboardListener

    klistener = KeyboardListener.KeyboardListener(window=w)

    klistener.hotkey_pressed.connect(
        lambda shortcut: toggleWindowVisibility(w) if shortcut == v.shortcut else None,
        Qt.ConnectionType.QueuedConnection,
    )

    klistener.start()

    return klistener


# ---------------------------------
# QMENU INIT
# ---------------------------------


def init_qmenu(w: RadialMenu.RadialMenu, app, server):
    menu = QMenu()

    action_display = QAction("Display", menu)
    action_hide = QAction("Hide", menu)
    action_close = QAction("Close", menu)
    action_reload = QAction("Reload", menu)

    action_display.triggered.connect(lambda: toggleWindowVisibility(w))

    action_hide.triggered.connect(lambda: toggleWindowVisibility(w, "hide"))

    action_close.triggered.connect(lambda: closeWindow(w, app))

    action_reload.triggered.connect(lambda: restart_application(app, server))

    menu.addAction(action_display)  #    Display
    menu.addAction(action_hide)  #       Hide
    menu.addSeparator()  #               -------
    menu.addAction(action_reload)  #      Reload
    menu.addAction(action_close)  #       Close

    return menu


# ---------------------------------
# APPLICATION
# ---------------------------------


def main():

    app = QApplication(sys.argv)

    # À faire AVANT de créer la moindre fenêtre : l'app_id est fixé au premier show
    # Todo before creating a new window : app_id is fixed to first show
    app.setApplicationName("Wheel")
    app.setApplicationDisplayName("Wheel")
    app.setDesktopFileName("wheel")  # = wheel.desktop without .desktop

    app.setQuitOnLastWindowClosed(False)

    print("Qt platform:", app.platformName())

    # ---------------------------------
    # Only instance
    # ---------------------------------
    command = "show" if "--show" in sys.argv else "toggle"
    reply = ipc.send_command(command)
    if reply is not None:
        if reply == "":
            print("Une instance existe mais ne répond pas (suspendue).")
            print("Tue-la : pkill -9 -f main.py")
            sys.exit(1)
        print(f"Wheel tourne déjà : commande {command!r} envoyée.")
        sys.exit(0)

    server = ipc.IpcServer(app)
    server.listen()
    app.aboutToQuit.connect(server.close)
    app.aboutToQuit.connect(notify_waybar)  # après server.close : le socket a disparu
    notify_waybar()

    # Ctrl+C / SIGTERM : quit cleanly (delete the socket).
    # Timer let Python interpretor use signals during Qt loop
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    signal.signal(signal.SIGTERM, lambda *_: app.quit())
    signal_timer = QTimer(app)
    signal_timer.timeout.connect(lambda: None)
    signal_timer.start(250)

    # Radial menu
    w = RadialMenu.RadialMenu(v.WINDOW_W, native_fade=backend.native_fade)

    # Radial menu does not take keyboard and mouse focus
    w.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    w.setWindowFlag(Qt.WindowType.WindowDoesNotAcceptFocus)

    w.scroll_signal.connect(
        lambda source: updateButtonsOnWheel(w, source=source),
        Qt.ConnectionType.QueuedConnection,
    )

    # IPC commands (wheelctl)
    server.command_received.connect(lambda cmd: handle_command(cmd, w, app))

    if QSystemTrayIcon.isSystemTrayAvailable():
        # System tray menu
        tbMenu = init_qmenu(w, app, server)

        # System tray icon
        trayIcon = QSystemTrayIcon(QIcon(str(v.ICONS_DIR / "icon.svg")), app)

        trayIcon.setToolTip("Wheel")
        trayIcon.setContextMenu(tbMenu)
        trayIcon.show()
    else:  # QSystem is not available
        print("QSystemTrayIcon is not available")

    # Global listeners (keep a reference, otherwise they get garbage collected)
    if backend.global_input:
        listeners = start_global_listeners(w)
    else:
        listeners = None
        print(
            f"[{backend.name}] Pas d'écoute globale : raccourci via wheelctl (bind du compositeur)"
        )

    # Center hide button
    hideBtn = u.createBtn(
        name="hide",
        parent=w,
        onClick=lambda: toggleWindowVisibility(w),
        iconPath=str(v.ICONS_DIR / "x.svg"),
    )

    # Stylesheet
    app.setStyleSheet(f"""
        QPushButton {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {v.backgroundButtonsGradient_start}, stop:1 {v.backgroundButtonsGradient_stop});
            border: 1px solid {v.borderButtons};
            border-radius: {int(v.buttonSize) / 2}px;
        }}

        QPushButton#hide-btn {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {v.backgroundButtonsMutedGradient_start}, stop:1 {v.backgroundButtonsMutedGradient_stop});
            border: 1px solid {v.borderButtons};
            border-radius: {int(v.buttonSize) / 2}px;
        }}

        QPushButton:hover {{
            background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {v.backgroundButtonsGradient_hov_start}, stop:1 {v.backgroundButtonsGradient_hov_stop});
            border: 2px solid {v.borderButtons_hov};
        }}

        QPushButton#hide-btn:hover {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {v.backgroundButtonsMutedGradient_hov_start}, stop:1 {v.backgroundButtonsMutedGradient_hov_stop});
            border: 2px solid {v.borderButtons_hov};
        }}

        QPushButton:pressed {{
            background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {v.backgroundButtonsGradient_pressed_start}, stop:1 {v.backgroundButtonsGradient_pressed_stop});
        }}

        QPushButton#hide-btn:pressed {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {v.backgroundButtonsMutedGradient_pressed_start}, stop:1 {v.backgroundButtonsMutedGradient_pressed_stop});
        }}
    """)

    # DEBUG : afficher le menu au démarrage avec --show
    if "--show" in sys.argv:
        QTimer.singleShot(300, lambda: toggleWindowVisibility(w))

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
