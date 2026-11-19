################################
######### COLOR PICKER ######### 
################################

import fast_pixel
from pynput import mouse
import sys
import subprocess

from PySide6.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout
from PySide6.QtCore import Qt, QTimer, QObject, Signal
from PySide6.QtGui import QCursor

from modules import utility as u


class Communicator(QObject):
    toggle_requested = Signal()
    pick_requested = Signal()
    quit_requested = Signal()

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
window.setObjectName("bg-color-widget")

label = QLabel("", window)
label.setAlignment(Qt.AlignCenter)
label.setObjectName("color-label")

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
        print("Error :", e)
        return

    color_hex = rgb_to_hex(r, g, b)
    text_color = 'white' if (r + g + b) < 380 else 'black'

    window.setStyleSheet(f"""
        QWidget#bg-color-widget {{
            background-color: {color_hex};
        }}
        QLabel#color-label {{
            color: {text_color};
            background: transparent;
            font-weight: bold;
        }}
    """)
    label.setText(color_hex)


def follow_mouse():
    # Suit la souris et rafraîchit la couleur tant que la fenêtre est active.
    pos = QCursor.pos()
    window.move(pos.x() + 15, pos.y() + 15)
    update_color()

timer = QTimer()
timer.timeout.connect(follow_mouse)  # démarré seulement quand actif


#####################################
####### COMMUNICATOR FUNCTION #######
#####################################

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


def pick_and_quit():
    """Exécuté dans le thread Qt."""
    color = label.text()
    QApplication.clipboard().setText(color)
    u.send_notification(title="Color Picker", message=f"Color {color} copied to clipboard")
    application.quit()

communicator.pick_requested.connect(pick_and_quit)
communicator.quit_requested.connect(application.quit)
communicator.toggle_requested.connect(toggle)

# Clic souris (thread pynput -> signal vers le thread Qt)
def on_click(x, y, button, pressed):
    if not pressed:          # ignore le relâchement
        return

    if button == mouse.Button.left:
        communicator.pick_requested.emit()
    else:
        communicator.quit_requested.emit()


listener = mouse.Listener(on_click=on_click)
listener.start()
toggle() # first toggle when launching the app
try:
    sys.exit(application.exec())
finally:
    listener.stop()
