""""
import keyboard

keyboard.add_abbreviation("@email", "name@example.com")
keyboard.add_abbreviation("@addr", "221B Baker Street, London")

print("Type @email or @addr followed by Space. Press Esc to quit.")
keyboard.wait("esc")
keyboard.unhook_all()
"""
################################################################################################################

"""
# Source - https://stackoverflow.com/a/68341801
# Posted by Pedro, modified by community. See post 'Timeline' for change history
# Retrieved 2026-11-26, License - CC BY-SA 4.0

import sys
from PySide6.QtWidgets import *
from PySide6.QtCore import *

from BlurWindow.blurWindow import blur



class MainWindow(QWidget):
    def __init__(self):
        super(MainWindow, self).__init__()
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(500, 400)

        blur(self.winId())

        self.setStyleSheet("background-color: rgba(0, 0, 0, 0)")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    mw = MainWindow()
    mw.show()
    sys.exit(app.exec_())

if source == "scroll_down":
    if i - 1 != -1:
        current_profile_name = profile_name[i - 1]
        buttons = profiles[profile_name[i - 1]]
        break
    else:
        current_profile_name = profile_name[0]
        buttons = profiles[current_profile_name]
        break

elif source == "scroll_up":
    if i + 1 != len(profile_name):
        current_profile_name = profile_name[i + 1]
        buttons = profiles[current_profile_name]
        break
    else:
        current_profile_name = profile_name[len(profile_name) - 1]
        buttons = profiles[current_profile_name]
        break
"""

import subprocess
import json

def get_active_window():
    result = subprocess.run(
        ["hyprctl", "-j", "activewindow"],
        capture_output=True,
        text=True
    )

    window = json.loads(result.stdout)

    return window

window = get_active_window()

print("Titre :", window.get("title"))
print("Classe :", window.get("class"))
print("PID :", window.get("pid"))
print("Adresse :", window.get("address"))
# Get active window class and name
#window.get_wm_class()
#window.get_wm_name()