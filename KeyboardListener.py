import keyboard
from modules import variables as v
from PyQt6.QtCore import QObject, pyqtSignal

class KeyboardListener(QObject):
    hotkey_pressed = pyqtSignal(str)

    def format_shortcut(shortcut):
        pass

    def __init__(self):
        super().__init__()

    def start(self):
        keyboard.add_hotkey(
            v.shortcut,
            lambda: self.hotkey_pressed.emit(v.shortcut)
        )

    def stop(self):
        keyboard.unhook_all_hotkeys()