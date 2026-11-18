import sys
import json
import webbrowser
import subprocess
import re

from PySide6 import QtGui
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QAction

import keyboard as k
import pygetwindow as gw

from modules import utility as u, variables as v
from RadialMenu import *
from KeyboardListener import *
from restart_app import restart_application

ACTION_TYPES = {
    "shortcut": lambda a: press(key=a["keys"]),
    "launch": lambda a: launch(app=a["target"]),
    "url": lambda a: open_url(url=a["target"]),
}

def make_callback(handler, action, w):
    def callback(*_):
        handler(action)
        toggleWindowVisibility(w)

    return callback


def closeWindow(w: RadialMenu, app):
    w.fade_out(ms=120, on_finished=app.quit)


def toggleWindowVisibility(w: RadialMenu):
    cursor_pos = QtGui.QCursor.pos()

    w.move(
        int(cursor_pos.x() - v.WINDOW_W / 2),
        int(cursor_pos.y() - v.WINDOW_H / 2)
    )

    if w.isHidden():
        updateButtonsOnWheel(w)
        w.fade_in()
    else:
        w.fade_out()


def load_profiles(w: RadialMenu, path=v.BASE_DIR / "config/profiles.json"):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    for profile in data.values():
        for item in profile:
            action = item["action"]
            handler = ACTION_TYPES[action["type"]]

            item["onClick"] = make_callback(
                handler=handler,
                action=action,
                w=w
            )

            item["iconPath"] = item["icon"]

    print(data)
    return data


def updateButtonsOnWheel(w: RadialMenu):
    currentWindowTitle = gw.getActiveWindowTitle() or ""

    print(currentWindowTitle)

    profiles = load_profiles(w)

    if re.search(r"fusion", currentWindowTitle, re.IGNORECASE):
        buttons = profiles["fusion360"]
    else:
        buttons = profiles["apps"]

    u.createRadialBtns(
        parent=w,
        buttons=buttons,
        radius=95,
        start_angle=-90
    )


# ---------------------------------
# Shortcut functions
# ---------------------------------

def altTab():
    k.press("alt")
    k.press_and_release("tab")
    k.release("alt")


def press(key):
    altTab()
    k.press_and_release(key)


def launch(app):
    subprocess.Popen(app)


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
        lambda: w.show()
    )

    action_hide.triggered.connect(
        lambda: w.hide()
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
    w = RadialMenu(v.WINDOW_W)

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
    listener = KeyboardListener()

    listener.hotkey_pressed.connect(
        lambda shortcut: (
            toggleWindowVisibility(w)
            if shortcut == v.shortcut
            else None
        )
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
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {v.backgroundButtonsGradient_start}, stop:1 {v.backgroundButtonsGradient_stop});
            border: {v.borderButtons};
            border-radius: {int(v.buttonSize) / 2}px;
        }}

        QPushButton:hover {{
            background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {v.backgroundButtonsGradient_hov_start}, stop:1 {v.backgroundButtonsGradient_hov_stop});
            border: {v.borderButtons_hov};
        }}

        QPushButton:pressed {{
            background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {v.backgroundButtonsGradient_pressed_start}, stop:1 {v.backgroundButtonsGradient_pressed_stop});
        }}
    """)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
