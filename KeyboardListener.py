
from pynput import keyboard
from modules import variables as v
from PySide6.QtCore import QObject, Signal


class KeyboardListener(QObject):
    hotkey_pressed = Signal(str)

    def __init__(self, window):
        super().__init__()

        self.window = window
        self.listener = None
        self.hotkeys = []

    def start(self):
        hotkey = keyboard.HotKey(
            keyboard.HotKey.parse(v.shortcut),
            lambda s=v.shortcut: self.hotkey_pressed.emit(s)
        )
        self.hotkeys.append(hotkey)
        print("Shortcut added")

        def on_press(key):
            key = self.listener.canonical(key)
            for hotkey in self.hotkeys:
                hotkey.press(key)
                print("shortcut detected")

        def on_release(key):
            key = self.listener.canonical(key)
            for hotkey in self.hotkeys:
                hotkey.release(key)

        self.listener = keyboard.Listener(
            on_press=on_press,
            on_release=on_release
        )

        self.listener.start()

    def stop(self):
        if self.listener:
            self.listener.stop()
            self.listener = None

        self.hotkeys.clear()
