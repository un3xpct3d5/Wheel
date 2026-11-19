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
        
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(30)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 150))

        self.setGraphicsEffect(shadow)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QPointF(self.width() / 2, self.height() / 2)
        r = self.width() / 2 - 2

        #p.setBrush(QColor(22, 22, 28, 215))
        #p.setPen(QPen(QColor(255, 255, 255, 35), 1.5))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(c, r, r)

    def fade_in(self, ms=120):
        self.setWindowOpacity(0)
        self.show()
        self.anim = QPropertyAnimation(self, b"windowOpacity")
        self.anim.setDuration(ms)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.setHidden(False)
        self.anim.start()

    def fade_out(self, ms=120, on_finished=None):
        self.anim = QPropertyAnimation(self, b"windowOpacity")
        self.anim.setDuration(ms)
        self.anim.setStartValue(1.0)
        self.anim.setEndValue(0.0)
        self.anim.finished.connect(self.hide)
        if on_finished:
            self.anim.finished.connect(on_finished)
        self.setHidden(True)
        self.anim.start()