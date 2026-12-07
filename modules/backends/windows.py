import subprocess
import webbrowser

import keyboard
import pygetwindow as gw

from .base import Backend, resolve_target


class WindowsBackend(Backend):
    name = "windows"
    os_key = "windows"
    global_input = True

    def get_active_window(self) -> dict:
        # Sous Windows on matche sur le titre (comportement d'origine)
        title = gw.getActiveWindowTitle() or ""
        return {"class": title, "title": title, "address": ""}

    def send_shortcut(self, keys: str) -> None:
        keyboard.press_and_release(keys)

    def type_text(self, text: str) -> None:
        keyboard.write(text)

    def launch(self, target) -> None:
        args = resolve_target(target, self.os_key)
        if not args:
            print(f"[windows] aucune cible de lancement pour cet OS : {target!r}")
            return
        try:
            subprocess.Popen(args)
        except Exception as e:
            print(f"Error : {e}")

    def open_url(self, url: str) -> None:
        webbrowser.open(url)