import os
import sys
import tempfile
from typing import Optional

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket


def socket_name() -> str:
    """Chemin du socket (Unix) ou nom de pipe (Windows)."""
    if sys.platform == "win32":
        return "wheel"
    # $XDG_RUNTIME_DIR (/run/user/1000) est en 0700 : seul ton utilisateur peut écrire dedans
    runtime = os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir()
    return os.path.join(runtime, "wheel.sock")


def send_command(cmd: str, timeout_ms: int = 300) -> Optional[str]:
    """Envoie une commande à l'instance qui tourne.

    Retourne la réponse ("ok"), ou None si aucune instance ne répond.
    """
    sock = QLocalSocket()
    sock.connectToServer(socket_name())
    if not sock.waitForConnected(timeout_ms):
        return None

    sock.write(f"{cmd}\n".encode("utf-8"))
    sock.flush()
    sock.waitForReadyRead(timeout_ms)
    reply = bytes(sock.readAll()).decode("utf-8", "replace").strip()
    sock.disconnectFromServer()
    return reply


class IpcServer(QObject):
    """Serveur : une commande par ligne, réponse "ok", puis fermeture."""

    command_received = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._server = QLocalServer(self)
        self._server.newConnection.connect(self._on_new_connection)

    def listen(self) -> bool:
        name = socket_name()
        if self._server.listen(name):
            return True

        # Échec : socket "stale" laissé par un crash (kill -9...). Comme main() a déjà
        # vérifié qu'aucune instance ne répond, on peut le supprimer sans risque.
        QLocalServer.removeServer(name)
        if self._server.listen(name):
            return True

        print(f"IPC : impossible d'écouter sur {name} : {self._server.errorString()}")
        return False

    def close(self):
        # Supprime aussi le fichier socket sous Unix
        self._server.close()

    def _on_new_connection(self):
        while self._server.hasPendingConnections():
            conn = self._server.nextPendingConnection()
            conn.readyRead.connect(lambda c=conn: self._on_ready_read(c))
            conn.disconnected.connect(conn.deleteLater)

    def _on_ready_read(self, conn: QLocalSocket):
        handled = False
        while conn.canReadLine():
            cmd = bytes(conn.readLine()).decode("utf-8", "replace").strip()
            if cmd:
                self.command_received.emit(cmd)
                conn.write(b"ok\n")
                handled = True

        if handled:
            conn.flush()
            conn.disconnectFromServer()