
import keyboard
from modules import variables as v
from PySide6.QtCore import QObject, Qt, Signal


class KeyboardListener(QObject):
    hotkey_pressed = Signal(str)

    def __init__(self, window):
        super().__init__()

        self.window = window
        
    def start(self):
        keyboard.add_hotkey(
            hotkey=v.shortcut,
            callback=lambda: self.hotkey_pressed.emit(v.shortcut)
        )

    def stop(self):
        keyboard.unhook_all_hotkeys()
