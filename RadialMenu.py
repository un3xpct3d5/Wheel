import math

from PySide6.QtWidgets import QWidget, QPushButton
from PySide6.QtCore import Qt, QPointF, QPropertyAnimation, Signal
from PySide6.QtGui import QPainter, QColor, QPixmap, QRadialGradient, QBrush

from main import updateButtonsOnWheel

# Shadow settings
SHADOW_BLUR = 14        # Gradient distance beyond the edge of the button (px)
SHADOW_OFFSET_Y = 2     # Offset down (px)
SHADOW_ALPHA = 100      # max opacity (0-255) at the knob edge
SHADOW_STEPS = 32       # Number of gradient levels (more = softer)


class RadialMenu(QWidget):

    scroll_signal = Signal(str)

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

        # Shadow cache : {(diameter, dpr): (pixmap, side)}
        self._shadow_cache = {}

        self.scroll_signal.connect(self.handle_scroll)


    # ---------------------------------
    # Scroll handler
    # ---------------------------------
    def handle_scroll(self, source):
        updateButtonsOnWheel(self, source=source)

    # ---------------------------------
    # Shadow
    # ---------------------------------

    def _build_shadow(self, diameter, dpr):
        """Creates the shadow of a round button (called once per size)."""
        radius = diameter / 2
        total = radius + SHADOW_BLUR
        side = int(math.ceil(total * 2))
        center = QPointF(side / 2, side / 2)

        pixmap = QPixmap(int(side * dpr), int(side * dpr))
        pixmap.setDevicePixelRatio(dpr)
        pixmap.fill(Qt.GlobalColor.transparent)

        # Radial gradient: solid under the button, then gentle drop to 0
        gradient = QRadialGradient(center, total)
        edge = radius / total
        gradient.setColorAt(0.0, QColor(0, 0, 0, SHADOW_ALPHA))
        for i in range(SHADOW_STEPS + 1):
            s = i / SHADOW_STEPS
            alpha = int(SHADOW_ALPHA * (1 - s) ** 2)
            gradient.setColorAt(edge + (1 - edge) * s, QColor(0, 0, 0, alpha))

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(gradient))
        painter.drawEllipse(center, total, total)
        painter.end()

        return pixmap, side

    def _get_shadow(self, diameter, dpr):
        key = (diameter, dpr)
        if key not in self._shadow_cache:
            self._shadow_cache[key] = self._build_shadow(diameter, dpr)
        return self._shadow_cache[key]

    def paintEvent(self, event):
        p = QPainter(self)
        dpr = self.devicePixelRatioF()

        for btn in self.findChildren(QPushButton):
            if btn.isHidden():
                continue

            pixmap, side = self._get_shadow(btn.width(), dpr)
            cx = btn.x() + btn.width() / 2
            cy = btn.y() + btn.height() / 2

            p.drawPixmap(
                round(cx - side / 2),
                round(cy - side / 2 + SHADOW_OFFSET_Y),
                pixmap
            )

    # ---------------------------------
    # Animations
    # ---------------------------------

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