import math
import time

from PySide6.QtCore import QPointF, QPropertyAnimation, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QPainter, QPixmap, QRadialGradient
from PySide6.QtWidgets import QPushButton, QWidget

# Shadow settings
SHADOW_BLUR = 14  # Gradient distance beyond the edge of the button (px)
SHADOW_OFFSET_Y = 2  # Offset down (px)
SHADOW_ALPHA = 100  # max opacity (0-255) at the knob edge
SHADOW_STEPS = 32  # Number of gradient levels (more = softer)


class RadialMenu(QWidget):
    # Émis quand l'utilisateur change de profil ("scroll_up" / "scroll_down").
    # C'est main.py qui le connecte : RadialMenu ne connaît plus main.
    scroll_signal = Signal(str)

    def __init__(self, size=300, native_fade=False):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(size, size)

        self.radial_buttons = []

        # Fenêtre qui avait le focus avant l'ouverture du menu (renseignée par main.py)
        self.target_window = {"class": "", "title": "", "address": ""}

        # Shadow cache : {(diameter, dpr): (pixmap, side)}
        self._shadow_cache = {}

        # Fade : natif (compositeur) ou via windowOpacity (Windows/X11)
        self.native_fade = native_fade
        self._fading_out = False
        self._on_fade_out_finished = None
        self._anim = QPropertyAnimation(self, b"windowOpacity", self)
        self._anim.finished.connect(self._on_anim_finished)
        self._wheel_acc = 0
        self._wheel_last_event = 0.0
        self._wheel_last_step = 0.0

    # ---------------------------------
    # State
    # ---------------------------------

    def is_open(self):
        """Visible et pas en train de se fermer."""
        return self.isVisible() and not self._fading_out

    # ---------------------------------
    # Shadow
    # ---------------------------------

    def _build_shadow(self, diameter, dpr):
        """Creates the shadow of a round button (called once per size)."""
        radius = diameter / 2
        total = radius + SHADOW_BLUR
        side = math.ceil(total * 2)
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
                round(cx - side / 2), round(cy - side / 2 + SHADOW_OFFSET_Y), pixmap
            )
            
    WHEEL_STEP = 120  # un cran de molette = 120 unités (1/8 de degré)
    WHEEL_RESET_S = 0.30  # sans événement pendant ce délai, on repart de zéro
    WHEEL_COOLDOWN_S = 0.12  # délai minimal entre deux changements de profil

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta == 0:  # molette horizontale
            event.ignore()
            return

        now = time.monotonic()

        # Geste terminé depuis un moment : on oublie le reste d'accumulation
        if now - self._wheel_last_event > self.WHEEL_RESET_S:
            self._wheel_acc = 0
        self._wheel_last_event = now

        # Changement de sens : on repart de zéro
        if self._wheel_acc * delta < 0:
            self._wheel_acc = 0

        self._wheel_acc += delta

        if (
            abs(self._wheel_acc) >= self.WHEEL_STEP
            and now - self._wheel_last_step >= self.WHEEL_COOLDOWN_S
        ):
            # Même convention qu'avant : molette vers le haut = "scroll_up"
            self.scroll_signal.emit("scroll_up" if self._wheel_acc > 0 else "scroll_down")
            self._wheel_acc = 0
            self._wheel_last_step = now

        event.accept()

    # ---------------------------------
    # Animations
    # ---------------------------------

    def fade_in(self, ms=120):
        # Interrompt un éventuel fade-out en cours (stop() n'émet pas finished)
        self._anim.stop()
        self._fading_out = False
        self._on_fade_out_finished = None

        if self.native_fade:
            # Le compositeur anime l'ouverture : on affiche simplement
            self.setWindowOpacity(1.0)
            self.show()
            return

        self.setWindowOpacity(0.0)
        self.show()
        self._anim.setDuration(ms)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def fade_out(self, ms=120, on_finished=None):
        if not self.isVisible():
            if on_finished:
                on_finished()
            return

        self._anim.stop()
        self._fading_out = True
        self._on_fade_out_finished = on_finished

        if self.native_fade:
            # Le compositeur anime la fermeture : on masque tout de suite
            self._finish_fade_out()
            return

        self._anim.setDuration(ms)
        self._anim.setStartValue(self.windowOpacity())  # reprend là où on en était
        self._anim.setEndValue(0.0)
        self._anim.start()

    def _on_anim_finished(self):
        # Appelé à la fin de n'importe quelle animation : seul le fade-out nous intéresse
        if self._fading_out:
            self._finish_fade_out()

    def _finish_fade_out(self):
        self._fading_out = False
        self.hide()

        callback, self._on_fade_out_finished = self._on_fade_out_finished, None
        if callback:
            callback()