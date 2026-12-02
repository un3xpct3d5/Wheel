import os
import platform

from .base import Backend, GenericBackend


def detect() -> str:
    if platform.system() == "Windows":
        return "windows"
    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
        return "hyprland"
    session = os.environ.get("XDG_SESSION_TYPE", "")
    if session == "x11" or (
        os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY")
    ):
        return "x11"
    return "generic"


def _load() -> Backend:
    kind = detect()
    if kind == "windows":
        from .windows import WindowsBackend

        return WindowsBackend()
    if kind == "hyprland":
        from .hyprland import HyprlandBackend

        return HyprlandBackend()
    if kind == "x11":
        from .x11 import X11Backend

        return X11Backend()
    return GenericBackend()


backend: Backend = _load()
