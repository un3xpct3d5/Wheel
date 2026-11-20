import keyboard
from modules import variables as v
from PySide6.QtCore import QObject, Signal

class KeyboardListener(QObject):
    hotkey_pressed = Signal(str)

    def format_shortcut(shortcut):
        pass

    def __init__(self):
        super().__init__()

    def start(self):
        keyboard.add_hotkey(
            hotkey=v.shortcut,
            callback=lambda: self.hotkey_pressed.emit(v.shortcut)
        )

    def stop(self):
        keyboard.unhook_all_hotkeys()