import shlex
import subprocess
from abc import ABC, abstractmethod


class Backend(ABC):
    name = "base"

    # True if pyinput can listen to keyboard and mouse globally (on Windows and X11)
    global_input = False

    @abstractmethod
    def get_active_window(self) -> dict:
        """Always returns {"class":str, "title": str, "address": str}"""

    @abstractmethod
    def send_shortcut(self, keys: str) -> None:
        """Send shortcut keyboard to active window"""

    def launch(self, target) -> None:
        """Starts an app detached from current process"""
        args = shlex.split(target) if isinstance(target, str) else list(target)
        try:
            subprocess.Popen(
                args,
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError as e:
            print(f"Error : {e}")


class GenericBackend(Backend):
    """Environment unknown : works, but no detection nor shortcuts"""

    name = "generic"

    def get_active_window(self) -> dict:
        return {"class": "", "title": "", "address": ""}

    def send_shortcut(self, keys: str) -> None:
        print(f"[generic] send_shortcut({keys!r}) unsupported")
