import json
import subprocess

from .base import Backend, parse_shortcut, wtype_shortcut_cmd

HYPR_MODS = {"ctrl": "CTRL", "shift": "SHIFT", "alt": "ALT", "super": "SUPER"}


class HyprlandBackend(Backend):
    name = "hyprland"
    os_key = "linux"
    global_input = False  # le raccourci passe par le compositeur (bind + wheelctl)
    native_fade = True

    # ---------------------------------
    # hyprctl
    # ---------------------------------

    def _hyprctl(self, *args):
        """Sortie (stdout + stderr) de hyprctl, ou None si hyprctl est inutilisable."""
        try:
            r = subprocess.run(
                ["hyprctl", *args], capture_output=True, text=True, timeout=1
            )
        except (OSError, subprocess.SubprocessError):
            return None
        return ((r.stdout or "") + (r.stderr or "")).strip()

    def _dispatch(self, lua_expr: str, legacy: str):
        """Exécute un dispatcher. Essaie la syntaxe Lua (0.55+), puis l'ancienne.

        Retourne (succès, détail de l'échec).
        """
        out = self._hyprctl("dispatch", lua_expr)
        if out in ("ok", ""):
            return True, ""
        details = [f"lua: {out!r}"]

        out = self._hyprctl("dispatch", *legacy.split(" ", 1))
        if out == "ok":
            return True, ""
        details.append(f"legacy: {out!r}")

        return False, " ; ".join(details)

    def get_active_window(self) -> dict:
        try:
            window = json.loads(self._hyprctl("-j", "activewindow") or "{}") or {}
        except json.JSONDecodeError:
            window = {}

        return {
            "class": window.get("class") or "",
            "title": window.get("title") or "",
            "address": window.get("address") or "",
        }

    def place_window(self, w) -> None:
        # Wayland : le client ne peut pas se positionner. C'est la règle de fenêtre
        # Hyprland (move = cursor_x/cursor_y) qui place le menu à l'ouverture.
        pass

    # ---------------------------------
    # Envoi de touches
    # ---------------------------------

    def _refocus_target(self) -> None:
        """Si le menu a pris le focus, le rend à la fenêtre d'origine (avant wtype)."""
        address = self.target_window.get("address")
        if address and self.get_active_window()["class"].lower() == "wheel":
            self._dispatch(
                f'hl.dsp.focus({{ window = "address:{address}" }})',
                f"focuswindow address:{address}",
            )

    def send_shortcut(self, keys: str) -> None:
        try:
            mods, key = parse_shortcut(keys)
        except ValueError as e:
            print(f"Error : {e}")
            return

        address = self.target_window.get("address")
        window = f"address:{address}" if address else "activewindow"
        mod_str = "_".join(HYPR_MODS[m] for m in mods)

        # Cible la fenêtre par son address : indépendant du focus
        ok, details = self._dispatch(
            f'hl.dsp.send_shortcut({{ mods = "{mod_str}", key = "{key}", window = "{window}" }})',
            f"sendshortcut {mod_str},{key},{window}",
        )
        if ok:
            return

        # Repli : wtype envoie à la fenêtre qui a le focus
        print(f"[hyprland] sendshortcut a échoué pour {keys!r} ({details}) : repli sur wtype")
        self._refocus_target()
        self._run(wtype_shortcut_cmd(mods, key))

    def type_text(self, text: str) -> None:
        self._refocus_target()
        self._run(["wtype", text], timeout=30)