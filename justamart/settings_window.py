"""Settings: a sidebar of pages with live-applied controls, bilingual."""
from __future__ import annotations

import sys
from typing import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from . import i18n
from .autostart import set_autostart
from .config import Settings
from .skins import SKINS, SkinSource, find_skin
from .theme import SETTINGS_QSS
from .widgets import SkinCard, SkinPreview, Switch

PAGES = ("skins", "behavior", "appearance", "sound", "system")


class SettingsWindow(QWidget):
    changed = Signal()
    language_changed = Signal(str)
    reset_requested = Signal()

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self._s = settings
        self._syncing = False
        self._texts: list[tuple[Callable[[str], None], str]] = []
        self._switches: dict[str, Switch] = {}
        self._sliders: dict[str, QSlider] = {}
        self._value_labels: dict[str, tuple[QLabel, Callable[[int], str]]] = {}
        self._cards: dict[str, SkinCard] = {}
        self._nav: dict[str, QPushButton] = {}
        self._sources: dict[str, SkinSource] = {s.id: SkinSource(s, self) for s in SKINS}

        self.setObjectName("settingsRoot")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(SETTINGS_QSS)
        self.resize(780, 560)
        self.setMinimumSize(700, 500)

        self._bind(self.setWindowTitle, "settings_title")
        self._build()
        self.retranslate()
        self.refresh()

    # --------------------------------------------------------------- building

    def _bind(self, setter: Callable[[str], None], key: str) -> None:
        self._texts.append((setter, key))

    def _build(self) -> None:
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self._stack = QStackedWidget()
        self._stack.setObjectName("stack")
        self._build_pages()

        root.addWidget(self._build_sidebar())
        root.addWidget(self._stack, 1)

    def _build_sidebar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("sidebar")
        bar.setFixedWidth(206)
        layout = QVBoxLayout(bar)
        layout.setContentsMargins(18, 26, 18, 22)
        layout.setSpacing(0)

        brand = QLabel("JustAMart")
        brand.setObjectName("brand")
        layout.addWidget(brand)
        layout.addSpacing(20)

        self._preview = SkinPreview(170)
        layout.addWidget(self._preview, 0, Qt.AlignHCenter)
        layout.addSpacing(22)

        group = QButtonGroup(self)
        group.setExclusive(True)
        for index, key in enumerate(PAGES):
            button = QPushButton()
            button.setObjectName("nav")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.setFocusPolicy(Qt.NoFocus)
            self._bind(button.setText, f"nav_{key}")
            group.addButton(button, index)
            button.clicked.connect(lambda *_, i=index: self._stack.setCurrentIndex(i))
            layout.addWidget(button)
            self._nav[key] = button
        self._nav[PAGES[0]].setChecked(True)
        self._nav_group = group

        layout.addStretch(1)
        return bar

    def _build_pages(self) -> None:
        self._skin_group = QButtonGroup(self)
        self._skin_group.setExclusive(True)

        self._fill_skins(self._new_page("skins"))
        self._fill_behavior(self._new_page("behavior"))
        self._fill_appearance(self._new_page("appearance"))
        self._fill_sound(self._new_page("sound"))
        self._fill_system(self._new_page("system"))

    def _new_page(self, key: str) -> QVBoxLayout:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.viewport().setObjectName("settingsViewport")
        scroll.viewport().setAttribute(Qt.WA_StyledBackground, True)

        content = QWidget()
        content.setObjectName("pageContent")
        content.setAttribute(Qt.WA_StyledBackground, True)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(36, 32, 36, 32)
        layout.setSpacing(0)

        title = QLabel()
        title.setObjectName("pageTitle")
        self._bind(title.setText, f"nav_{key}")
        hint = QLabel()
        hint.setObjectName("pageHint")
        hint.setWordWrap(True)
        self._bind(hint.setText, f"hint_{key}")

        layout.addWidget(title)
        layout.addSpacing(6)
        layout.addWidget(hint)
        layout.addSpacing(24)

        scroll.setWidget(content)
        self._stack.addWidget(scroll)
        return layout

    @staticmethod
    def _group(page: QVBoxLayout) -> QVBoxLayout:
        group = QVBoxLayout()
        group.setSpacing(0)
        page.addLayout(group)
        page.addSpacing(18)
        return group

    @staticmethod
    def _rule() -> QFrame:
        rule = QFrame()
        rule.setObjectName("rule")
        rule.setFixedHeight(1)
        return rule

    def _row(self, group: QVBoxLayout, label_key: str, control: QWidget) -> None:
        if group.count() > 0:
            group.addWidget(self._rule())
        row = QHBoxLayout()
        row.setContentsMargins(0, 14, 0, 14)
        row.setSpacing(16)
        label = QLabel()
        label.setObjectName("rowLabel")
        self._bind(label.setText, label_key)
        row.addWidget(label, 1)
        row.addWidget(control)
        group.addLayout(row)

    def _switch_row(self, group: QVBoxLayout, label_key: str, field: str) -> None:
        switch = Switch()
        switch.toggled.connect(lambda on, f=field: self._set(f, on))
        self._switches[field] = switch
        self._row(group, label_key, switch)

    def _slider_row(
        self,
        group: QVBoxLayout,
        label_key: str,
        field: str,
        low: int,
        high: int,
        fmt: Callable[[int], str],
    ) -> None:
        slider = QSlider(Qt.Horizontal)
        slider.setRange(low, high)
        slider.setFixedWidth(220)
        slider.setCursor(Qt.PointingHandCursor)
        value = QLabel()
        value.setObjectName("value")
        value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        slider.valueChanged.connect(lambda v, f=field: self._set(f, v))
        self._sliders[field] = slider
        self._value_labels[field] = (value, fmt)

        box = QWidget()
        box_layout = QHBoxLayout(box)
        box_layout.setContentsMargins(0, 0, 0, 0)
        box_layout.setSpacing(12)
        box_layout.addWidget(slider)
        box_layout.addWidget(value)
        self._row(group, label_key, box)

    def _fill_skins(self, page: QVBoxLayout) -> None:
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(16)
        for index, skin in enumerate(SKINS):
            card = SkinCard(self._sources[skin.id], skin.name(self._s.language))
            card.toggled.connect(lambda on, sid=skin.id: self._on_skin_card(sid, on))
            self._skin_group.addButton(card)
            self._cards[skin.id] = card
            grid.addWidget(card, index // 2, index % 2, Qt.AlignLeft)
        page.addLayout(grid)
        page.addStretch(1)

    def _fill_behavior(self, page: QVBoxLayout) -> None:
        group = self._group(page)
        self._switch_row(group, "follow_cursor", "follow_cursor")
        self._slider_row(group, "follow_speed", "follow_speed", 40, 600, lambda v: f"{v} px/s")
        self._slider_row(group, "follow_distance", "follow_distance", 0, 200, lambda v: f"{v}px")
        self._switch_row(group, "show_controls", "show_controls")
        self._switch_row(group, "always_on_top", "always_on_top")
        page.addStretch(1)

    def _fill_appearance(self, page: QVBoxLayout) -> None:
        group = self._group(page)
        self._slider_row(group, "pet_size", "pet_size", 96, 320, lambda v: f"{v}px")
        self._slider_row(group, "opacity", "opacity", 30, 100, lambda v: f"{v}%")
        page.addStretch(1)

    def _fill_sound(self, page: QVBoxLayout) -> None:
        group = self._group(page)
        self._switch_row(group, "sound_enabled", "sound_enabled")
        self._switch_row(group, "dance_near_cursor", "dance_near_cursor")
        self._slider_row(group, "volume", "volume", 0, 50, lambda v: f"{v}%")
        page.addStretch(1)

    def _fill_system(self, page: QVBoxLayout) -> None:
        group = self._group(page)

        self._language = QComboBox()
        self._language.addItem("Русский", "ru")
        self._language.addItem("English", "en")
        self._language.currentIndexChanged.connect(self._on_language)
        self._row(group, "language", self._language)

        self._switch_row(group, "start_with_windows", "start_with_windows")

        reset = QPushButton()
        reset.setObjectName("ghost")
        reset.setCursor(Qt.PointingHandCursor)
        reset.setFocusPolicy(Qt.NoFocus)
        self._bind(reset.setText, "reset_position")
        reset.clicked.connect(lambda *_: self.reset_requested.emit())
        self._row(group, "reset_position", reset)
        page.addStretch(1)

    # ----------------------------------------------------------------- state

    def retranslate(self) -> None:
        for setter, key in self._texts:
            setter(i18n.tr(key))
        for skin in SKINS:
            self._cards[skin.id].setTitle(skin.name(self._s.language))

    def refresh(self) -> None:
        """Pull values from the shared Settings object into the widgets."""
        self._syncing = True
        try:
            index = self._language.findData(self._s.language)
            self._language.setCurrentIndex(max(0, index))
            for field, switch in self._switches.items():
                switch.sync(bool(getattr(self._s, field)))
            for field, slider in self._sliders.items():
                value = int(getattr(self._s, field))
                slider.setValue(value)
                self._update_value(field, value)
            for skin_id, card in self._cards.items():
                card.setChecked(skin_id == self._s.skin)
            self._update_preview()
        finally:
            self._syncing = False

    def _update_value(self, field: str, value: object) -> None:
        if field in self._value_labels:
            label, fmt = self._value_labels[field]
            label.setText(fmt(int(value)))

    def _update_preview(self) -> None:
        self._preview.set_source(self._sources[find_skin(self._s.skin).id])

    def _set(self, field: str, value: object) -> None:
        self._update_value(field, value)
        if self._syncing:
            return
        if field == "start_with_windows":
            try:
                set_autostart(bool(value))
            except OSError as exc:
                print(f"autostart: {exc}", file=sys.stderr)
        setattr(self._s, field, value)
        if field == "skin":
            self._update_preview()
        self.changed.emit()

    def _on_skin_card(self, skin_id: str, checked: bool) -> None:
        if checked and not self._syncing:
            self._set("skin", skin_id)

    def _on_language(self, _index: int) -> None:
        if self._syncing:
            return
        lang = self._language.currentData()
        if lang and lang != self._s.language:
            self.language_changed.emit(lang)
