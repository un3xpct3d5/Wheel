import re
import shlex
import shutil
import subprocess
import sys
import webbrowser
from abc import ABC, abstractmethod

from PySide6.QtGui import QCursor

from modules import variables as v

# ---------------------------------
# Format neutre des raccourcis : "ctrl+shift+e", "alt+left", "f5", "ctrl+plus"
# ---------------------------------

MOD_ALIASES = {
    "ctrl": "ctrl",
    "control": "ctrl",
    "shift": "shift",
    "alt": "alt",
    "super": "super",
    "win": "super",
    "meta": "super",
    "logo": "super",
    "cmd": "super",
}

# Noms de keysyms (X11/XKB) partagés par Hyprland, xdotool et wtype
KEY_ALIASES = {
    "enter": "Return",
    "return": "Return",
    "esc": "Escape",
    "escape": "Escape",
    "backspace": "BackSpace",
    "del": "Delete",
    "delete": "Delete",
    "tab": "Tab",
    "space": "space",
    "up": "Up",
    "down": "Down",
    "left": "Left",
    "right": "Right",
    "home": "Home",
    "end": "End",
    "pageup": "Prior",
    "pagedown": "Next",
    "plus": "plus",
    "minus": "minus",
}


def parse_shortcut(keys: str):
    """"ctrl+shift+E" -> (["ctrl", "shift"], "e"). Lève ValueError si invalide."""
    parts = [p.strip().lower() for p in keys.split("+") if p.strip()]
    if not parts:
        raise ValueError(f"raccourci vide : {keys!r}")

    *mod_parts, key = parts

    mods = []
    for m in mod_parts:
        if m not in MOD_ALIASES:
            raise ValueError(f"modificateur inconnu {m!r} dans {keys!r}")
        norm = MOD_ALIASES[m]
        if norm not in mods:
            mods.append(norm)

    if re.fullmatch(r"f\d{1,2}", key):
        key = key.upper()  # f5 -> F5
    else:
        key = KEY_ALIASES.get(key, key)

    return mods, key


# ---------------------------------
# Cibles de lancement : str | list | {"windows": ..., "linux": ..., "default": ...}
# Placeholders : {python} (interpréteur courant) et {base} (dossier du projet)
# ---------------------------------


def resolve_target(target, os_key: str):
    if isinstance(target, dict):
        target = target.get(os_key, target.get("default"))
        if target is None:
            return None

    def fill(s: str) -> str:
        return s.replace("{python}", sys.executable).replace("{base}", str(v.BASE_DIR))

    if isinstance(target, str):
        target = fill(target)
        # Sous Windows, Popen accepte une chaîne telle quelle (antislashs compris)
        return target if os_key == "windows" else shlex.split(target)

    return [fill(str(t)) for t in target]


# ---------------------------------
# wtype : repli Wayland (protocole virtual-keyboard : wlroots, Hyprland...)
# ---------------------------------

WTYPE_MODS = {"ctrl": "ctrl", "shift": "shift", "alt": "alt", "super": "logo"}


def wtype_shortcut_cmd(mods, key):
    cmd = ["wtype"]
    for m in mods:
        cmd += ["-M", WTYPE_MODS[m]]
    cmd += ["-k", key]
    for m in reversed(mods):
        cmd += ["-m", WTYPE_MODS[m]]
    return cmd


class Backend(ABC):
    name = "base"

    # Clé utilisée dans les cibles par OS de profiles.json
    os_key = "linux"

    # True si pynput peut écouter clavier/souris globalement (Windows, X11)
    global_input = False

    # True si le compositeur anime lui-même l'ouverture/fermeture (pas de fade Qt)
    native_fade = False

    # Fenêtre qui avait le focus avant le menu (renseignée par main.py à chaque ouverture)
    target_window = {"class": "", "title": "", "address": ""}

    @abstractmethod
    def get_active_window(self) -> dict:
        """Retourne toujours {"class": str, "title": str, "address": str}."""

    @abstractmethod
    def send_shortcut(self, keys: str) -> None:
        """Envoie un raccourci au format neutre ("ctrl+shift+e")."""

    def type_text(self, text: str) -> None:
        print(f"[{self.name}] type_text non supporté")

    def place_window(self, w) -> None:
        """Centre la fenêtre sur le curseur (méthode Qt : Windows et X11)."""
        pos = QCursor.pos()
        w.move(int(pos.x() - w.width() / 2), int(pos.y() - w.height() / 2))

    def launch(self, target) -> None:
        """Lance une application, détachée du processus courant."""
        args = resolve_target(target, self.os_key)
        if not args:
            print(f"[{self.name}] aucune cible de lancement pour cet OS : {target!r}")
            return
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

    def open_url(self, url: str) -> None:
        if shutil.which("xdg-open"):
            self.launch(["xdg-open", url])
        else:
            webbrowser.open(url)

    # Utilitaire : exécute une commande courte, retourne (ok, sortie)
    def _run(self, args, timeout=5):
        try:
            r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.SubprocessError) as e:
            print(f"Error : {args[0]} : {e}")
            return False, ""
        out = (r.stdout or "").strip()
        if r.returncode != 0:
            print(f"Error : {args[0]} : {(r.stderr or out).strip()}")
            return False, out
        return True, out


class GenericBackend(Backend):
    """Environnement non reconnu : fonctionne, mais sans détection ni raccourcis."""

    name = "generic"

    def get_active_window(self) -> dict:
        return {"class": "", "title": "", "address": ""}

    def send_shortcut(self, keys: str) -> None:
        print(f"[generic] send_shortcut({keys!r}) non supporté")