import sys
import json
import webbrowser
import subprocess
import re
import os

from PySide6 import QtGui
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QAction

import keyboard as k
import pygetwindow as gw

from modules import utility as u, variables as v
import RadialMenu
import KeyboardListener
from restart_app import restart_application

ACTION_TYPES = {
    "shortcut": lambda a: press(key=a["keys"]),
    "launch": lambda a: launch(app=a["target"]),
    "url": lambda a: open_url(url=a["target"]),
}

profile_path = v.BASE_DIR / "config/profiles.json"
profile_last_modified_date = os.path.getmtime(profile_path)
is_first_launch = True
json_profile_data = ""
previous_window_title = "placeholder"

def make_callback(handler, action, w):
    def callback(*_):
        handler(action)
        toggleWindowVisibility(w)

    return callback


def closeWindow(w: RadialMenu, app):
    w.fade_out(ms=120, on_finished=app.quit)


def goto_cursor(w: RadialMenu):
    cursor_pos = QtGui.QCursor.pos()
    
    w.move(
        int(cursor_pos.x() - w.width() / 2),
        int(cursor_pos.y() - w.height() / 2)
    )

def toggleWindowVisibility(w: RadialMenu, src:str=""):

    if src == "hide":
        if not w.isHidden():
            w.fade_out()
        return
    
    if w.isHidden():
        goto_cursor(w)
        updateButtonsOnWheel(w)
        w.fade_in()
    else:
        w.fade_out()


def load_profiles(w: RadialMenu, path=profile_path):

    global profile_last_modified_date
    global is_first_launch
    global json_profile_data

    # Check whether the json have been modified since last time it was opened.
    if profile_last_modified_date != os.path.getmtime(path) or is_first_launch:
        profile_last_modified_date = os.path.getmtime(path)

        # Keep json data in memory thanks to a global variable
        with open(path, "r", encoding="utf-8") as f:
            json_profile_data = json.load(f)
        
        if is_first_launch:
            is_first_launch = False
    try:
        for profile in json_profile_data.values():
            for item in profile:
                action = item["action"]
                handler = ACTION_TYPES[action["type"]]

                item["onClick"] = make_callback(
                    handler=handler,
                    action=action,
                    w=w
                )

    except Exception as e:
        print(f"Error : {e}")

    return json_profile_data


def updateButtonsOnWheel(w: RadialMenu):
    global previous_window_title

    current_window_title = gw.getActiveWindowTitle() or ""
    print(current_window_title)

    # doesn't update buttons if window title didn't change
    if previous_window_title == current_window_title:
        print("je suis dans la condition")
        return

    previous_window_title = current_window_title
    profiles = load_profiles(w)
    profile_name = [list(profiles.keys())[i] for i in range(len(profiles))]

    buttons = []

    if len(current_window_title) == 0:
        buttons = profiles["apps"]
        
    else:
        for profile in profile_name:
            
            if profile == "apps": # Skip "apps" profile because it's the default one
                continue

            if u.is_process_running(targetted_process=profile.lower()) and profile.lower() in current_window_title.lower():
                buttons = profiles[profile]
                break

            # else: profile not found. Continuing processes research

    # Default case
    if len(buttons) == 0:
        buttons = profiles["apps"]

    # delete buttons from previous display
    for b in w.radial_buttons:
        b.deleteLater()

    w.radial_buttons = u.createRadialBtns(
        parent=w,
        buttons=buttons,
        radius=95,
        start_angle=-90
    )


# ---------------------------------
# Shortcut functions
# ---------------------------------

def press(key):
    k.press_and_release(key)


def launch(app):
    try:
        subprocess.Popen(app)
    except Exception as e:
        print(f"Error : {e}")


def open_url(url):
    webbrowser.open(url)


# ---------------------------------
# QMENU INIT
# ---------------------------------

def init_qmenu(w: RadialMenu, app):
    menu = QMenu()

    action_display = QAction("Display", menu)
    action_hide = QAction("Hide", menu)
    action_close = QAction("Close", menu)
    action_reload = QAction("Reload", menu)

    action_display.triggered.connect(
        lambda: toggleWindowVisibility(w)
    )

    action_hide.triggered.connect(
        lambda: toggleWindowVisibility(w, "hide")
    )

    action_close.triggered.connect(
        lambda: closeWindow(w, app)
    )

    action_reload.triggered.connect(
        lambda: restart_application(app)
    )

    menu.addAction(action_display) #    Display
    menu.addAction(action_hide) #       Hide
    menu.addSeparator() #               -------
    menu.addAction(action_reload)#      Reload
    menu.addAction(action_close)#       Close

    return menu


# ---------------------------------
# APPLICATION
# ---------------------------------

def main():

    app = QApplication(sys.argv)

    # Radial menu
    w = RadialMenu.RadialMenu(v.WINDOW_W)

    # Radial menu does not take keyboard and mouse focus
    w.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    w.setWindowFlag(Qt.WindowType.WindowDoesNotAcceptFocus)

    # System tray menu
    tbMenu = init_qmenu(w, app)

    # System tray icon
    trayIcon = QSystemTrayIcon(
        QIcon(str(v.ICONS_DIR / "icon.svg")),
        app
    )

    trayIcon.setToolTip("Wheel")
    trayIcon.setContextMenu(tbMenu)
    trayIcon.show()

    # Keyboard listener
    listener = KeyboardListener.KeyboardListener(window=w)

    listener.hotkey_pressed.connect(
        lambda shortcut: toggleWindowVisibility(w)
        if shortcut == v.shortcut else None,
            Qt.ConnectionType.QueuedConnection
    )

    listener.start()

    # Center hide button
    hideBtn = u.createBtn(
        name="hide",
        parent=w,
        x="center",
        y="middle",
        onClick=lambda: toggleWindowVisibility(w),
        iconPath=str(v.ICONS_DIR / "x.svg")
    )

    # Stylesheet
    app.setStyleSheet(f"""
        QPushButton {{
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {v.backgroundButtonsGradient_start}, stop:1 {v.backgroundButtonsGradient_stop});
            border: {v.borderButtons};
            border-radius: {int(v.buttonSize) / 2}px;
        }}

        QPushButton:hover {{
            background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {v.backgroundButtonsGradient_hov_start}, stop:1 {v.backgroundButtonsGradient_hov_stop});
            border: {v.borderButtons_hov};
        }}

        QPushButton:pressed {{
            background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {v.backgroundButtonsGradient_pressed_start}, stop:1 {v.backgroundButtonsGradient_pressed_stop});
        }}
    """)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
