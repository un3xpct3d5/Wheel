import subprocess

import keyboard
import pygetwindow as gw

from .base import Backend


class WindowsBackend(Backend):
    name = "windows"
    global_input = True

    def get_active_window(self) -> dict:
        # On Windows, match title of current windows
        title = gw.getActiveWindowTitle() or ""
        return {"class": title, "title": title, "address": ""}

    def send_shortcut(self, keys: str) -> None:
        keyboard.press_and_release(keys)

    def launch(self, target) -> None:
        try:
            subprocess.Popen(target)
        except Exception as e:
            print(f"Error : {e}")
