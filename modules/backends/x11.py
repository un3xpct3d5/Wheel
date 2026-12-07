import subprocess

from .base import Backend, parse_shortcut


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
    os_key = "linux"
    global_input = True

    def get_active_window(self) -> dict:
        return {
            "class": _xdotool("getactivewindow", "getwindowclassname"),
            "title": _xdotool("getactivewindow", "getwindowname"),
            "address": _xdotool("getactivewindow"),
        }

    def send_shortcut(self, keys: str) -> None:
        try:
            mods, key = parse_shortcut(keys)
        except ValueError as e:
            print(f"Error : {e}")
            return
        _xdotool("key", "+".join([*mods, key]))

    def type_text(self, text: str) -> None:
        try:
            subprocess.run(
                ["xdotool", "type", "--delay", "0", "--", text],
                timeout=30,
                capture_output=True,
            )
        except (OSError, subprocess.SubprocessError) as e:
            print(f"Error : xdotool : {e}")