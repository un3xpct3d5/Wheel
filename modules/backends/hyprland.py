import json
import subprocess

from .base import Backend


class HyprlandBackend(Backend):
    name = "hyprland"
    global_input = False  # Shortcut goes through compositor (hyprland.lua)

    def get_active_window(self) -> dict:
        try:
            result = subprocess.run(
                ["hyprctl", "-j", "activewindow"],
                capture_output=True,
                text=True,
                timeout=1,
            )
            window = json.loads(result.stdout) or {}
        except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
            window = {}

        return {
            "class": window.get("class") or "",
            "title": window.get("title") or "",
            "address": window.get("address") or "",
        }

    def send_shortcut(self, keys: str) -> None:
        print(f"[hyprland] send_shortcut({keys!r}) : to implement (step 8)")
