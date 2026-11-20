from PySide6.QtWidgets import QWidget, QGraphicsDropShadowEffect
from PySide6.QtCore import Qt, QPointF, QPropertyAnimation
from PySide6.QtGui import QPainter, QColor, QPen

class RadialMenu(QWidget):
    def __init__(self, size=300):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(size, size)
        
        self.radial_buttons = []

    def fade_in(self, ms=120):
        # Creating animation before starting it
        self.setWindowOpacity(0)
        self.show()
        self.anim = QPropertyAnimation(self, b"windowOpacity")
        self.anim.setDuration(ms)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        # Starting animation
        self.anim.start()

    def fade_out(self, ms=120, on_finished=None):
        # Creating animation before starting it
        self.anim = QPropertyAnimation(self, b"windowOpacity")
        self.anim.setDuration(ms)
        self.anim.setStartValue(1.0)
        self.anim.setEndValue(0.0)
        self.anim.finished.connect(self.hide)
        if on_finished:
            self.anim.finished.connect(on_finished)
        # Starting animation
        self.anim.start()