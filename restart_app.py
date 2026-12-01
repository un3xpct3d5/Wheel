import sys

from PySide6.QtCore import QProcess


def restart_application(app):
    # Launch a new app instance
    QProcess.startDetached(sys.executable, sys.argv)

    # Close current app
    app.quit()
