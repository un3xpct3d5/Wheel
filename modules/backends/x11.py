import subprocess

from .base import Backend


def _xdotool(*args) -> str:
    try:
        result = subprocess.run(
            ["xdotool", *args], capture_output=True, text=True, timeout=1
        )
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


class X11Backend(Backend):
    name = "x11"
    global_input = True

    def get_active_window(self) -> dict:
        return {
            "class": _xdotool("getactivewindow", "getwindowclassname"),
            "title": _xdotool("getactivewindow", "getwindowname"),
            "address": _xdotool("getactivewindow"),
        }

    def send_shortcut(self, keys: str) -> None:
        _xdotool("key", keys)
