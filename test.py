""""
import keyboard

keyboard.add_abbreviation("@email", "name@example.com")
keyboard.add_abbreviation("@addr", "221B Baker Street, London")

print("Type @email or @addr followed by Space. Press Esc to quit.")
keyboard.wait("esc")
keyboard.unhook_all()
"""
################################################################################################################
"""
################################
######### NOTIFICATION ######### 
################################
from notifypy import Notify
from modules import variables as v

notification = Notify()
notification._notification_application_name = "Wheel"
notification.title = "TITLE BLBLBL"
notification.message = "SUBTITLE BLBLBL"
notification.icon = v.ICONS_DIR / "icon.png"
notification.send()
"""
################################################################################################################

################################
######### COLOR PICKER ######### 
################################

import fast_pixel
from pynput import mouse
import sys

from PySide6.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout
from PySide6.QtCore import Qt, QTimer, QObject, Signal
from PySide6.QtGui import QCursor


class Communicator(QObject):
    toggle_requested = Signal()


application = QApplication(sys.argv)
communicator = Communicator()

active = False

# Fenêtre flottante
window = QWidget()
window.setWindowFlags(
    Qt.Tool |
    Qt.FramelessWindowHint |
    Qt.WindowStaysOnTopHint
)
window.setAttribute(Qt.WA_TransparentForMouseEvents)
window.setFixedSize(110, 35)

label = QLabel("", window)
label.setAlignment(Qt.AlignCenter)

layout = QVBoxLayout(window)
layout.setContentsMargins(0, 0, 0, 0)
layout.addWidget(label)


def rgb_to_hex(r, g, b):
    return '#{:02x}{:02x}{:02x}'.format(r, g, b)


def update_color():
    """Lit la couleur sous le curseur et met à jour la fenêtre."""
    try:
        r, g, b = fast_pixel.get_color(fast_pixel.get_position())
    except Exception as e:
        print("Erreur :", e)
        return

    color_hex = rgb_to_hex(r, g, b)
    text_color = 'white' if (r + g + b) < 380 else 'black'

    window.setStyleSheet(f"""
        QWidget {{
            background-color: {color_hex};
        }}
        QLabel {{
            color: {text_color};
            background: transparent;
            font-weight: bold;
        }}
    """)
    label.setText(color_hex)


def follow_mouse():
    """Suit la souris et rafraîchit la couleur tant que la fenêtre est active."""
    pos = QCursor.pos()
    window.move(pos.x() + 15, pos.y() + 15)
    update_color()


timer = QTimer()
timer.timeout.connect(follow_mouse)  # démarré seulement quand actif


def toggle():
    """Premier clic : affiche. Deuxième clic : ferme."""
    global active
    active = not active

    if active:
        follow_mouse()
        window.show()
        window.raise_()
        timer.start(30)
    else:
        timer.stop()
        window.hide()


communicator.toggle_requested.connect(toggle)


# Clic souris (thread pynput -> signal vers le thread Qt)
def on_click(x, y, button, pressed):
    if pressed:
        communicator.toggle_requested.emit()


listener = mouse.Listener(on_click=on_click)
listener.start()

try:
    sys.exit(application.exec())
finally:
    listener.stop()