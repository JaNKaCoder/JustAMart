"""Mart: a frameless, translucent, always-on-top sprite that drifts toward the cursor."""
from __future__ import annotations

import math
import random
import time
from functools import partial
from pathlib import Path

from PySide6.QtCore import QObject, QPoint, QPointF, QRect, QRectF, QTimer, QUrl, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QPainter, QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import QHBoxLayout, QMenu, QPushButton, QWidget

from . import i18n, theme
from .config import DANCE_SOUND, MART_SOUND, PetConfig, Settings
from .phrases import idle_phrases, reactions_for
from .skins import DANCE_SKIN_ID, SkinSource, find_skin
from .theme import PINK, bar_qss

BAR_TOP = 4
BAR_HEIGHT = 32
TOP_GAP = 40          # space above the sprite reserved for the control bar
MARGIN = 28           # room around the sprite for hops
HOP_SECONDS = 0.6
HOP_HEIGHT = 0.3      # fraction of pet size
DRAG_PX = 4           # movement below this counts as a click
BAR_IDLE_SECONDS = 0.6      # the pointer must rest this long on Mart before the bar appears
MOVING_GRACE_SECONDS = 0.5  # keep the moving track going this long after Mart stops
SOUND_FADE_SECONDS = 1.5    # time to fade a track in or out
MOVE_EPSILON_PX = 0.2       # a frame with less movement than this counts as standing still
NEAR_PX = 30                # Mart counts as "at the cursor" within this distance of the stop point
NEAR_HYSTERESIS_PX = 30     # he stays dancing until he drifts this much farther away
PET_STROKE_PX = 140         # pointer movement over Mart that counts as one stroke
PET_SECONDS = 0.6           # how long one petting wiggle lasts
PET_SWAY_DEG = 6.0          # wiggle amplitude in degrees
HEART_SECONDS = 1.2         # a heart floats up and fades in this time
HEART_MAX = 6               # hearts shown at once
PET_SPACING_PX = 120        # horizontal gap between Marts placed side by side
NAME_OFFSET_PX = 6          # shift of the name from the window centre; positive is right


SPEECH_FADE_SECONDS = 0.4        # the bubble fades out over its last moments
SPEECH_BASE_SECONDS = 3.0        # how long a line stays up, plus a little per character
SPEECH_PER_CHAR = 0.05
SPEECH_MAX_SECONDS = 7.0
REACTION_COOLDOWN_SECONDS = 4.0  # reactions do not fire more often than this
SPEECH_FONT_PT = 9.5
BUBBLE_PAD_PX = 7
BUBBLE_GAP_PX = 6                # space between the bubble and Mart's head


class TrackFader:
    """One looping track with its own fade in and out."""

    def __init__(self, parent: QObject, path: Path) -> None:
        self.audio = QAudioOutput(parent)
        self.player = QMediaPlayer(parent)
        self.player.setAudioOutput(self.audio)
        if path.exists():
            self.player.setSource(QUrl.fromLocalFile(str(path)))
        self.player.setLoops(-1)  # -1 loops forever while the track is active
        self.level = 0.0

    def update(self, dt: float, active: bool, volume: float) -> None:
        active = active and not self.player.source().isEmpty()
        target = 1.0 if active else 0.0
        step = dt / SOUND_FADE_SECONDS if SOUND_FADE_SECONDS > 0 else 1.0
        if self.level < target:
            self.level = min(target, self.level + step)
        else:
            self.level = max(target, self.level - step)
        self.audio.setVolume(self.level * volume)

        playing = self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState
        if active and not playing:
            self.player.play()
        elif not active and playing and self.level <= 0.0:
            self.player.pause()


class PetWindow(QWidget):
    settings_requested = Signal()
    hide_requested = Signal()
    quit_requested = Signal()
    spawn_requested = Signal()
    changed = Signal()

    def __init__(self, settings: Settings, config: PetConfig) -> None:
        super().__init__()
        self._s = settings
        self._p = config
        self._main: SkinSource | None = None   # the skin the user picked
        self._dance = SkinSource(find_skin(DANCE_SKIN_ID), self, running=False)
        self._dance.frameChanged.connect(partial(self._on_source_frame, self._dance))
        self._dancing = False                  # true while Mart dances by the cursor
        self._cache = QPixmap()                # active frame scaled for painting
        self._skin_id: str | None = None
        self._pos = QPointF()
        self._hop = 1.0          # 1.0 means resting, 0..1 means mid-hop
        self._grab: QPointF | None = None      # set while the user drags Mart
        self._press: QPointF | None = None
        self._stroke_last: QPointF | None = None  # last pointer spot over Mart while petting
        self._stroke_energy = 0.0                 # pointer distance gathered towards the next stroke
        self._pet_left = 0.0                      # seconds of petting wiggle left
        self._hearts: list[list[float]] = []      # [age in seconds, horizontal offset as a share of size]
        self._dragged = False
        self._flags_on_top: bool | None = None
        self._last = time.monotonic()
        self._last_cursor = QPoint()
        self._cursor_idle = 0.0
        self._moving_left = 0.0  # seconds of movement grace left
        self._move_track = TrackFader(self, MART_SOUND)
        self._dance_track = TrackFader(self, DANCE_SOUND)
        self._speech = ""                                          # the line on the bubble now
        self._speech_left = 0.0                                    # seconds the bubble stays up
        self._speech_wait = random.uniform(0.5, 1.0) * self._s.speech_interval
        self._reaction_cooldown = 0.0                              # reactions wait between each other
        self._last_phrase = ""

        self.setWindowTitle("JustAMart")
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.OpenHandCursor)
        self.setMouseTracking(True)  # hover moves reach us, so Mart can be petted without a click

        self._build_bar()
        self.apply_settings()
        self._restore_position()

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    # ------------------------------------------------------------------ setup

    def _build_bar(self) -> None:
        self._bar = QWidget(self)
        self._bar.setObjectName("bar")
        self._bar.setAttribute(Qt.WA_StyledBackground, True)
        self._bar.setStyleSheet(bar_qss())
        self._bar.setFixedHeight(BAR_HEIGHT)

        row = QHBoxLayout(self._bar)
        row.setContentsMargins(4, 2, 4, 2)
        row.setSpacing(2)

        self._btn_settings = self._make_bar_button("⚙")
        self._btn_settings.clicked.connect(lambda *_: self.settings_requested.emit())
        self._btn_sound = self._make_bar_button("♪", checkable=True)
        self._btn_sound.clicked.connect(lambda *_: self._toggle_sound_setting())
        self._btn_hide = self._make_bar_button("✕")
        self._btn_hide.clicked.connect(lambda *_: self.hide_requested.emit())

        for button in (self._btn_settings, self._btn_sound, self._btn_hide):
            row.addWidget(button)
        self._bar.setVisible(False)

    @staticmethod
    def _make_bar_button(text: str, checkable: bool = False) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName("barButton")
        button.setCheckable(checkable)
        button.setCursor(Qt.PointingHandCursor)
        button.setFocusPolicy(Qt.NoFocus)
        return button

    # ---------------------------------------------------------------- skins

    def _active_source(self) -> SkinSource | None:
        return self._dance if self._dancing else self._main

    def _on_source_frame(self, source: SkinSource) -> None:
        if source is self._active_source():
            self._rebuild_cache()
            self.update()

    def _load_skin(self) -> None:
        skin = find_skin(self._p.skin)
        self._skin_id = skin.id
        old = self._main
        main = SkinSource(skin, self)
        main.frameChanged.connect(partial(self._on_source_frame, main))
        self._main = main
        if old is not None:
            old.stop()
            old.deleteLater()
        self._rebuild_cache()

    def _set_dancing(self, on: bool) -> None:
        if on == self._dancing:
            return
        self._dancing = on
        if on:
            self._dance.start()
            self.react("dance")
        else:
            self._dance.stop()
        self._rebuild_cache()
        self.update()

    def _rebuild_cache(self) -> None:
        source = self._active_source()
        frame = source.pixmap() if source is not None else QPixmap()
        if frame.isNull():
            self._cache = QPixmap()
            return
        # Scale to twice the on-screen size so the sprite stays sharp on high-DPI displays.
        target = self._s.pet_size * 2
        self._cache = frame.scaled(target, target, Qt.KeepAspectRatio, Qt.SmoothTransformation)

    # --------------------------------------------------------------- settings

    def apply_settings(self) -> None:
        if self._flags_on_top != self._s.always_on_top:
            was_visible = self.isVisible()
            flags = Qt.FramelessWindowHint | Qt.Tool | Qt.NoDropShadowWindowHint
            if self._s.always_on_top:
                flags |= Qt.WindowStaysOnTopHint
            self.setWindowFlags(flags)
            self.setAttribute(Qt.WA_TranslucentBackground)
            self._flags_on_top = self._s.always_on_top
            if was_visible:
                self.show()

        size = self._s.pet_size
        side = size + MARGIN * 2
        self.resize(side, side + TOP_GAP)

        if self._skin_id != self._p.skin:
            self._load_skin()
        else:
            self._rebuild_cache()

        self.setWindowOpacity(self._s.opacity / 100)
        self._btn_sound.setChecked(self._s.sound_enabled)
        self._layout_bar()
        self.retranslate()
        self._move_to(self._clamp(self._pos))
        self._update_sound(0.0)
        self.update()

    def retranslate(self) -> None:
        self._btn_settings.setToolTip(i18n.tr("tip_settings"))
        self._btn_hide.setToolTip(i18n.tr("tip_hide"))
        self._btn_sound.setToolTip(
            i18n.tr("tip_sound_on" if self._s.sound_enabled else "tip_sound_off")
        )

    def restyle(self) -> None:
        """Re-apply the stylesheet after the accent colour or font changed."""
        self._bar.setStyleSheet(bar_qss())
        self.update()

    @property
    def config(self) -> PetConfig:
        return self._p

    def reset_position(self) -> None:
        self._p.pos_x = None
        self._p.pos_y = None
        self._restore_position()
        self.changed.emit()

    def place_near(self, index: int) -> None:
        """Put this Mart in a row from the bottom-right corner, one slot per index."""
        area = QGuiApplication.primaryScreen().availableGeometry()
        target = QPointF(
            area.right() - self.width() - 24 - index * PET_SPACING_PX,
            area.bottom() - self.height() - 24,
        )
        self._move_to(self._clamp(target))
        self._p.pos_x = round(self._pos.x())
        self._p.pos_y = round(self._pos.y())
        self.changed.emit()

    def shutdown(self) -> None:
        """Stop this Mart for good: timers, sound, window."""
        self._timer.stop()
        self._move_track.player.stop()
        self._dance_track.player.stop()
        self.hide()
        self.deleteLater()

    def _toggle_sound_setting(self) -> None:
        self._s.sound_enabled = self._btn_sound.isChecked()
        self.retranslate()
        self.changed.emit()

    # ----------------------------------------------------------- positioning

    def _restore_position(self) -> None:
        if self._p.pos_x is not None and self._p.pos_y is not None:
            target = QPointF(self._p.pos_x, self._p.pos_y)
        else:
            area = QGuiApplication.primaryScreen().availableGeometry()
            target = QPointF(
                area.right() - self.width() - 24,
                area.bottom() - self.height() - 24,
            )
        self._move_to(self._clamp(target))

    def _clamp(self, point: QPointF) -> QPointF:
        screen = QGuiApplication.screenAt(point.toPoint()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        x = min(max(point.x(), area.left()), area.right() - self.width())
        y = min(max(point.y(), area.top()), area.bottom() - self.height())
        return QPointF(x, y)

    def _move_to(self, point: QPointF) -> None:
        self._pos = point
        self.move(round(point.x()), round(point.y()))

    def _layout_bar(self) -> None:
        width = self._bar.sizeHint().width()
        self._bar.setGeometry((self.width() - width) // 2, BAR_TOP, width, BAR_HEIGHT)

    # --------------------------------------------------------------- animation

    def _tick(self) -> None:
        now = time.monotonic()
        dt = min(now - self._last, 0.05)
        self._last = now
        if not self.isVisible():
            return

        if self._hop < 1.0:
            self._hop = min(1.0, self._hop + dt / HOP_SECONDS)

        moved = False
        if self._grab is None and self._s.follow_cursor:
            moved = self._follow(dt)
        if moved:
            self._moving_left = MOVING_GRACE_SECONDS
        else:
            self._moving_left = max(0.0, self._moving_left - dt)

        self._pet_left = max(0.0, self._pet_left - dt)
        self._update_speech(dt)
        for heart in self._hearts:
            heart[0] += dt
        self._hearts = [heart for heart in self._hearts if heart[0] < HEART_SECONDS]

        self._update_dance()
        self._sync_bar_visibility(dt)
        self._update_sound(dt)
        self.update()

    # ----------------------------------------------------------------- speech

    def _update_speech(self, dt: float) -> None:
        self._reaction_cooldown = max(0.0, self._reaction_cooldown - dt)
        self._speech_left = max(0.0, self._speech_left - dt)
        if not self._s.speech_enabled:
            self._speech_wait = float(self._s.speech_interval)
            return
        self._speech_wait -= dt
        if self._speech_wait <= 0.0:
            self._speech_wait = float(self._s.speech_interval)
            self.say(self._random_phrase())

    def _random_phrase(self) -> str:
        custom = self._s.custom_phrases
        idle = idle_phrases(i18n.current_language())
        if custom and (not idle or random.random() < 0.5):
            return self._pick(custom)
        return self._pick(idle)

    def _pick(self, pool) -> str:
        """A random line from the pool, never the one he just said."""
        choices = [line for line in pool if line != self._last_phrase] or list(pool)
        phrase = random.choice(choices)
        self._last_phrase = phrase
        return phrase

    def say(self, text: str) -> None:
        self._speech = text
        self._speech_left = min(SPEECH_MAX_SECONDS, SPEECH_BASE_SECONDS + SPEECH_PER_CHAR * len(text))
        self.update()

    def react(self, kind: str) -> None:
        """Answer something that happened to Mart, if reactions are on and the cooldown is over."""
        if not self._s.speech_reactions or self._reaction_cooldown > 0.0:
            return
        lines = reactions_for(i18n.current_language()).get(kind)
        if not lines:
            return
        self._reaction_cooldown = REACTION_COOLDOWN_SECONDS
        self.say(self._pick(lines))

    def _visual_center(self) -> QPointF:
        # The window is square below the control-bar gap, so its width gives the sprite radius.
        return self._pos + QPointF(self.width() / 2, TOP_GAP + self.width() / 2)

    def _follow(self, dt: float) -> bool:
        cursor = QPointF(QCursor.pos())
        center = self._visual_center()
        distance_wanted = float(self._s.follow_distance)

        if distance_wanted <= 0:
            desired = cursor
        else:
            away = center - cursor
            distance = math.hypot(away.x(), away.y())
            if distance < 1e-3:
                away = QPointF(0.0, 1.0)
                distance = 1.0
            desired = cursor + QPointF(
                away.x() / distance * distance_wanted,
                away.y() / distance * distance_wanted,
            )

        offset = desired - center
        gap = math.hypot(offset.x(), offset.y())
        if gap < 1.0:
            return False

        # Ease out as Mart closes in, so he settles instead of overshooting.
        speed = self._s.follow_speed * min(1.0, gap / (self._s.pet_size * 0.5))
        step = min(speed * dt, gap)
        self._move_to(self._pos + QPointF(offset.x() / gap * step, offset.y() / gap * step))
        return step > MOVE_EPSILON_PX

    def _update_dance(self) -> None:
        """Dance while Mart sits at the cursor. A dance that has started carries on while he is dragged."""
        if not (self._s.dance_near_cursor and self._s.follow_cursor):
            self._set_dancing(False)
            return
        if self._grab is not None:
            return  # being dragged: keep whatever he is doing right now
        cursor = QPointF(QCursor.pos())
        distance = math.hypot(
            self._visual_center().x() - cursor.x(),
            self._visual_center().y() - cursor.y(),
        )
        threshold = self._s.follow_distance + NEAR_PX
        if self._dancing:
            threshold += NEAR_HYSTERESIS_PX
        self._set_dancing(distance <= threshold)

    # -------------------------------------------------------------------- sound

    def _update_sound(self, dt: float) -> None:
        volume = self._s.volume / 100
        enabled = self._s.sound_enabled
        # Walking tracks play while moving; the dance track plays while dancing.
        self._move_track.update(dt, enabled and self._moving_left > 0.0 and not self._dancing, volume)
        self._dance_track.update(dt, enabled and self._dancing, volume)

    # ----------------------------------------------------------------- drawing

    def _sync_bar_visibility(self, dt: float) -> None:
        cursor = QCursor.pos()
        if cursor != self._last_cursor:
            self._last_cursor = QPoint(cursor)
            self._cursor_idle = 0.0
        else:
            self._cursor_idle += dt

        window_rect = QRect(self.mapToGlobal(QPoint(0, 0)), self.size())
        resting = self._cursor_idle >= BAR_IDLE_SECONDS
        wanted = self._s.show_controls and resting and window_rect.contains(cursor)
        if self._bar.isVisible() != wanted:
            self._bar.setVisible(wanted)

    def paintEvent(self, _event) -> None:
        if self._cache.isNull():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        painter.setRenderHint(QPainter.Antialiasing, True)

        size = float(self._s.pet_size)
        half = size / 2
        arc = math.sin(math.pi * self._hop)          # 0 on the ground, 1 at the apex
        lift = -arc * size * HOP_HEIGHT
        shape = 0.0 if self._hop >= 1.0 else 0.08 * (1.0 - arc)  # flatten on takeoff and landing

        painter.save()
        painter.translate(self.width() / 2, TOP_GAP + MARGIN + half + lift)
        painter.rotate(self._pet_sway())
        painter.scale(1.0 + shape, 1.0 - shape)
        painter.drawPixmap(
            QRectF(-half, -half, size, size),
            self._cache,
            QRectF(self._cache.rect()),
        )
        painter.restore()

        self._paint_hearts(painter, size)
        self._paint_speech(painter, size, lift)
        self._paint_name(painter)
        painter.end()

    def _paint_speech(self, painter: QPainter, size: float, lift: float) -> None:
        """Speech bubble above Mart's head. It fades out over its last moments."""
        if not self._speech or self._speech_left <= 0.0:
            return
        font = painter.font()
        font.setFamily(theme.FONT_FAMILY)
        font.setPointSizeF(SPEECH_FONT_PT)
        painter.setFont(font)

        max_text_width = self.width() - 2 * BUBBLE_PAD_PX - 8
        measured = painter.fontMetrics().boundingRect(
            QRect(0, 0, max_text_width, 2000),
            Qt.TextWordWrap | Qt.AlignHCenter,
            self._speech,
        )
        box = QRectF(0, 0, measured.width() + 2 * BUBBLE_PAD_PX, measured.height() + 2 * BUBBLE_PAD_PX)
        sprite_top = TOP_GAP + MARGIN + lift
        left = min(max(2.0, self.width() / 2 - box.width() / 2), self.width() - box.width() - 2.0)
        top = max(2.0, sprite_top - BUBBLE_GAP_PX - box.height())
        box.moveTo(left, top)

        alpha = min(1.0, self._speech_left / SPEECH_FADE_SECONDS)
        fill = QColor(theme.SURFACE)
        fill.setAlphaF(0.96 * alpha)
        edge = QColor(theme.LINE)
        edge.setAlphaF(alpha)
        ink = QColor(theme.TEXT)
        ink.setAlphaF(alpha)

        painter.setPen(edge)
        painter.setBrush(fill)
        painter.drawRoundedRect(box, 10.0, 10.0)
        painter.setPen(ink)
        painter.drawText(
            box.adjusted(BUBBLE_PAD_PX, BUBBLE_PAD_PX, -BUBBLE_PAD_PX, -BUBBLE_PAD_PX),
            Qt.AlignHCenter | Qt.AlignVCenter | Qt.TextWordWrap,
            self._speech,
        )

    def _paint_name(self, painter: QPainter) -> None:
        """Name under the sprite, in the bottom margin that the window keeps free."""
        if not self._s.show_names or not self._p.name:
            return
        font = painter.font()
        font.setFamily(theme.FONT_FAMILY)
        font.setPointSizeF(float(self._s.name_size))
        painter.setFont(font)
        painter.setPen(QColor(self._s.name_color))
        rect = QRectF(NAME_OFFSET_PX, self.height() - MARGIN, self.width(), MARGIN)
        painter.drawText(rect, Qt.AlignHCenter | Qt.AlignVCenter, self._p.name)

    def _pet_sway(self) -> float:
        """Angle in degrees of the petting wiggle. Starts and ends at zero."""
        if self._pet_left <= 0.0:
            return 0.0
        phase = 1.0 - self._pet_left / PET_SECONDS
        return math.sin(phase * 4 * math.pi) * PET_SWAY_DEG * math.sin(phase * math.pi)

    def _paint_hearts(self, painter: QPainter, size: float) -> None:
        if not self._hearts:
            return
        font = painter.font()
        font.setPointSizeF(max(8.0, size * 0.09))
        painter.setFont(font)
        top = TOP_GAP + MARGIN
        for age, offset in self._hearts:
            color = QColor(PINK)
            color.setAlphaF(max(0.0, 1.0 - age / HEART_SECONDS))
            painter.setPen(color)
            x = self.width() / 2 + offset * size
            y = top + size * 0.15 - age * size * 0.35
            painter.drawText(QPointF(x, y), "♥")

    # ------------------------------------------------------------------- input

    def mousePressEvent(self, event) -> None:
        if event.button() != Qt.LeftButton:
            return
        point = QPointF(event.globalPosition())
        self._press = point
        self._grab = point - self._pos
        self._dragged = False
        self.setCursor(Qt.ClosedHandCursor)
        event.accept()

    def _cancel_press(self) -> None:
        """Forget a press that is no longer active, e.g. when its release never arrived."""
        self._grab = None
        self._press = None
        self._dragged = False
        self.setCursor(Qt.OpenHandCursor)

    def mouseMoveEvent(self, event) -> None:
        if self._grab is not None and not (event.buttons() & Qt.LeftButton):
            # The left button is up but we still think it is held: the release was lost.
            self._cancel_press()
        if self._grab is None and event.buttons() == Qt.NoButton:
            self._stroke(QPointF(event.globalPosition()))
            event.accept()
            return
        if self._grab is None or self._press is None:
            return
        point = QPointF(event.globalPosition())
        moved = abs(point.x() - self._press.x()) + abs(point.y() - self._press.y())
        if not self._dragged and moved > DRAG_PX:
            self._dragged = True
        if self._dragged:
            self._move_to(point - self._grab)
            self._moving_left = MOVING_GRACE_SECONDS  # being dragged counts as moving
        event.accept()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() != Qt.LeftButton or self._grab is None:
            return
        was_drag = self._dragged
        self._grab = None
        self._press = None
        self._dragged = False
        self.setCursor(Qt.OpenHandCursor)
        if was_drag:
            self.react("drag")
            self._move_to(self._clamp(self._pos))
            self._p.pos_x = round(self._pos.x())
            self._p.pos_y = round(self._pos.y())
            self.changed.emit()
        else:
            self.react("click")
            self._hop = 0.0  # a click only makes Mart hop; sound follows movement
        event.accept()

    def _stroke(self, point: QPointF) -> None:
        """Petting: the pointer moves back and forth over Mart with no button pressed."""
        center = self._visual_center()
        inside = math.hypot(point.x() - center.x(), point.y() - center.y()) <= self._s.pet_size / 2
        if not inside:
            self._stroke_last = None
            self._stroke_energy = 0.0
            return
        if self._stroke_last is not None:
            self._stroke_energy += math.hypot(
                point.x() - self._stroke_last.x(),
                point.y() - self._stroke_last.y(),
            )
        self._stroke_last = point
        if self._stroke_energy >= PET_STROKE_PX:
            self._stroke_energy = 0.0
            self._pet_left = PET_SECONDS
            self._hearts.append([0.0, random.uniform(-0.25, 0.25)])
            del self._hearts[:-HEART_MAX]
            self.react("pet")

    def contextMenuEvent(self, event) -> None:
        # The menu runs its own event loop and swallows the release of any button held before it.
        self._cancel_press()
        menu = QMenu(self)
        menu.addAction(i18n.tr("open_settings")).triggered.connect(
            lambda *_: self.settings_requested.emit()
        )
        menu.addAction(i18n.tr("hide_pet")).triggered.connect(
            lambda *_: self.hide_requested.emit()
        )
        menu.addAction(i18n.tr("tray_add")).triggered.connect(
            lambda *_: self.spawn_requested.emit()
        )
        menu.addSeparator()
        menu.addAction(i18n.tr("quit")).triggered.connect(
            lambda *_: self.quit_requested.emit()
        )
        menu.exec(event.globalPos())
