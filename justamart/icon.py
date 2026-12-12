"""App icon: Mart on a night-ink rounded tile with a soft blue glow. Drawn at runtime, no binary asset."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)

from .theme import ACCENT, BG, LINE

ICON_SIZES = (16, 24, 32, 48, 64, 128, 256)


def build_app_icon(sprite: QPixmap) -> QIcon:
    icon = QIcon()
    for size in ICON_SIZES:
        icon.addPixmap(_render(sprite, size))
    return icon


def _render(sprite: QPixmap, size: int) -> QPixmap:
    canvas = QPixmap(size, size)
    canvas.fill(Qt.transparent)

    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.Antialiasing, True)
    painter.setRenderHint(QPainter.SmoothPixmapTransform, True)

    s = float(size)
    tile = QRectF(0.0, 0.0, s, s)
    radius = s * 0.22

    clip = QPainterPath()
    clip.addRoundedRect(tile, radius, radius)
    painter.setClipPath(clip)

    painter.fillRect(tile, QColor(BG))

    glow = QRadialGradient(QPointF(s * 0.5, s * 0.58), s * 0.62)
    inner = QColor(ACCENT)
    inner.setAlpha(88)
    outer = QColor(ACCENT)
    outer.setAlpha(0)
    glow.setColorAt(0.0, inner)
    glow.setColorAt(1.0, outer)
    painter.fillRect(tile, QBrush(glow))

    side = s * 0.74
    origin = QPointF((s - side) / 2, (s - side) / 2 + s * 0.03)
    painter.drawPixmap(
        QRectF(origin.x(), origin.y(), side, side),
        sprite,
        QRectF(sprite.rect()),
    )

    painter.setClipping(False)
    if size >= 32:
        pen = QPen(QColor(LINE))
        pen.setWidthF(max(1.0, s * 0.025))
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        inset = pen.widthF() / 2
        painter.drawRoundedRect(
            QRectF(inset, inset, s - inset * 2, s - inset * 2),
            radius - inset,
            radius - inset,
        )

    painter.end()
    return canvas
