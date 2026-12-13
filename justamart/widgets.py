"""Custom controls: an animated switch, a skin picker card and a live skin preview."""
from __future__ import annotations

from PySide6.QtCore import Property, QEasingCurve, QPropertyAnimation, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QAbstractButton, QWidget

from . import theme
from .skins import SkinSource


def _mix(a: str, b: str, t: float) -> QColor:
    ca, cb = QColor(a), QColor(b)
    return QColor(
        round(ca.red() + (cb.red() - ca.red()) * t),
        round(ca.green() + (cb.green() - ca.green()) * t),
        round(ca.blue() + (cb.blue() - ca.blue()) * t),
    )


def _draw_centered(painter: QPainter, pixmap: QPixmap, area: QRectF, fill: float) -> None:
    if pixmap.isNull():
        return
    side = min(area.width(), area.height()) * fill
    cx, cy = area.center().x(), area.center().y()
    painter.drawPixmap(
        QRectF(cx - side / 2, cy - side / 2, side, side),
        pixmap,
        QRectF(pixmap.rect()),
    )


class Switch(QAbstractButton):
    """A pill switch whose knob slides between states."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._knob = 0.0
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setFixedSize(44, 24)
        self._anim = QPropertyAnimation(self, b"knob", self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._animate)

    def _get_knob(self) -> float:
        return self._knob

    def _set_knob(self, value: float) -> None:
        self._knob = value
        self.update()

    knob = Property(float, _get_knob, _set_knob)

    def sync(self, on: bool) -> None:
        """Set the state without animating or emitting toggled."""
        self.blockSignals(True)
        self.setChecked(on)
        self.blockSignals(False)
        self._anim.stop()
        self._knob = 1.0 if on else 0.0
        self.update()

    def _animate(self, on: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._knob)
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        radius = rect.height() / 2
        painter.setPen(Qt.NoPen)
        painter.setBrush(_mix(theme.LINE, theme.ACCENT, self._knob))
        painter.drawRoundedRect(rect, radius, radius)

        diameter = rect.height() - 6
        x = rect.x() + 3 + (rect.width() - diameter - 6) * self._knob
        painter.setBrush(QColor(theme.TEXT))
        painter.drawEllipse(QRectF(x, rect.y() + 3, diameter, diameter))
        painter.end()


class SkinCard(QAbstractButton):
    """A selectable tile showing a live skin preview and its name."""

    def __init__(self, source: SkinSource, title: str, parent=None) -> None:
        super().__init__(parent)
        self._source = source
        self._title = title
        self.setCheckable(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.setFixedSize(212, 188)
        source.frameChanged.connect(self.update)

    def setTitle(self, title: str) -> None:
        self._title = title
        self.update()

    def enterEvent(self, event) -> None:
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)

        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        selected = self.isChecked()
        if selected:
            border = QColor(theme.ACCENT)
        elif self.underMouse():
            border = QColor(theme.MUTED)
        else:
            border = QColor(theme.LINE)
        painter.setPen(QPen(border, 1.5 if selected else 1.0))
        painter.setBrush(QColor(theme.SURFACE))
        painter.drawRoundedRect(rect, 14, 14)

        tile = QRectF(rect.x() + 12, rect.y() + 12, rect.width() - 24, rect.height() - 64)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(theme.BG))
        painter.drawRoundedRect(tile, 10, 10)
        _draw_centered(painter, self._source.pixmap(), tile, 0.86)

        font = QFont(self.font())
        font.setPointSize(round(10 * theme.UI_SCALE))
        font.setBold(selected)
        painter.setFont(font)
        painter.setPen(QColor(theme.TEXT))
        painter.drawText(
            QRectF(rect.x() + 14, tile.bottom() + 4, rect.width() - 28, 40),
            Qt.AlignLeft | Qt.AlignVCenter,
            self._title,
        )
        painter.end()


class SkinPreview(QWidget):
    """A square tile that shows whichever skin source it is given, animated if the skin is."""

    def __init__(self, side: int, parent=None) -> None:
        super().__init__(parent)
        self._source: SkinSource | None = None
        self.setFixedSize(side, side)

    def set_source(self, source: SkinSource) -> None:
        if self._source is not None:
            try:
                self._source.frameChanged.disconnect(self.update)
            except (RuntimeError, TypeError):
                pass
        self._source = source
        source.frameChanged.connect(self.update)
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(QColor(theme.LINE), 1.0))
        painter.setBrush(QColor(theme.BG))
        painter.drawRoundedRect(rect, 18, 18)
        if self._source is not None:
            _draw_centered(painter, self._source.pixmap(), rect.adjusted(8, 8, -8, -8), 0.92)
        painter.end()
