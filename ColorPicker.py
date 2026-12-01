################################
######### COLOR PICKER #########
################################

import sys

import fast_pixel
from pynput import mouse
from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

from modules import utility as u


class Communicator(QObject):
    pick_requested = Signal()
    quit_requested = Signal()


application = QApplication(sys.argv)
communicator = Communicator()

active = False
previous_color = ""

overlays = []

for screen in application.screens():
    # Screen that will prevent mouse events
    overlay = QWidget()
    overlay.setWindowOpacity(1 / 100)

    overlay.setScreen(screen)
    overlay.showFullScreen()
    overlay.setGeometry(
        screen.geometry()
    )  # If in first screen, move to second or more screen

    overlays.append(overlay)  # Used because the GarbageCollector erase each overlay

# Fenêtre flottante
window = QWidget()
window.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
window.setAttribute(Qt.WA_TransparentForMouseEvents)
window.setFixedSize(110, 35)
window.setObjectName("bg-color-widget")

label = QLabel("", window)
label.setAlignment(Qt.AlignCenter)
label.setObjectName("color-label")

layout = QVBoxLayout(window)
layout.setContentsMargins(0, 0, 0, 0)
layout.addWidget(label)

cursor = QCursor()
application.setOverrideCursor(Qt.CursorShape.PointingHandCursor)


def rgb_to_hex(r, g, b):
    return "#{:02x}{:02x}{:02x}".format(r, g, b)


def update_color():
    global previous_color
    """Lit la couleur sous le curseur et met à jour la fenêtre."""
    try:
        r, g, b = fast_pixel.get_color(
            cursor.pos().toTuple()
        )  # QCursor.pos() returns a QPoint so we need to convert it to a tuple
    except Exception as e:
        print("Error :", e)
        return

    color_hex = rgb_to_hex(r, g, b)

    # If mouse hover the same color as it does the previous frame, don't change anything
    if color_hex == previous_color:
        return

    previous_color = color_hex  # Mouse doesn't hover the same color anymore
    text_color = "white" if (r + g + b) < 300 else "black"
    border_color = rgb_to_hex(255 - r, 255 - g, 255 - b)

    window.setStyleSheet(f"""
        QWidget#bg-color-widget {{
            background-color: {color_hex};
            border: 1px solid {border_color};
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
    pos = cursor.pos()
    paddingx = 15
    paddingy = 15

    if pos.x() + window.width() >= application.screens()[0].size().toTuple()[0]:
        paddingx = -window.width() - paddingx
    if pos.y() + window.height() >= application.screens()[0].size().toTuple()[1]:
        paddingy = -window.height() - paddingy

    window.move(pos.x() + paddingx, pos.y() + paddingy)
    update_color()


timer = QTimer()
timer.timeout.connect(follow_mouse)  # démarré seulement quand actif


#####################################
####### COMMUNICATOR FUNCTION #######
#####################################


def pick_and_quit():
    """Exécuté dans le thread Qt."""
    color = label.text()
    QApplication.clipboard().setText(color)

    for overlay in overlays:
        overlay.hide()

    window.hide()

    u.send_notification(
        title="Color Picker", message=f"Color {color} copied to clipboard"
    )
    print("notification envoyée")
    application.quit()


communicator.pick_requested.connect(pick_and_quit)
communicator.quit_requested.connect(application.quit)


# Clic souris (thread pynput -> signal vers le thread Qt)
def on_click(x, y, button, pressed):
    if not pressed:  # ignore le relâchement
        return

    if button == mouse.Button.left:
        communicator.pick_requested.emit()
    else:
        communicator.quit_requested.emit()


listener = mouse.Listener(on_click=on_click)
listener.start()

# Start application
follow_mouse()
window.show()
window.raise_()
timer.start(10)

try:
    sys.exit(application.exec())
finally:
    listener.stop()
