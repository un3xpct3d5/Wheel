import sys

from PySide6.QtCore import QProcess


def restart_application(app, ipc=None):
    # Libère le socket AVANT de lancer la nouvelle instance, sinon elle croirait
    # otherwise it will think an instance will already be running and will just send a toggle
    if ipc is not None:
        ipc.close()

    # Launch a new app instance
    QProcess.startDetached(sys.executable, sys.argv)

    # Close current app
    app.quit()