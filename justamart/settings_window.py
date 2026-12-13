"""Settings: a sidebar of pages with live-applied controls, bilingual."""
from __future__ import annotations

import sys
from typing import Callable

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QButtonGroup,
    QColorDialog,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QScrollArea,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from . import __version__, i18n, theme
from .autostart import set_autostart
from .config import (
    DEFAULT_ACCENT,
    DEFAULT_NAME_COLOR,
    FONT_FAMILIES,
    MAX_CUSTOM_PHRASES,
    MAX_NAME_LENGTH,
    MAX_PETS,
    MAX_PHRASE_LENGTH,
    PetConfig,
    Settings,
)
from .skins import SKINS, SkinSource, find_skin
from .theme import settings_qss
from .widgets import SkinCard, SkinPreview, Switch

PAGES = ("skins", "behavior", "speech", "appearance", "look", "sound", "system")


class SettingsWindow(QWidget):
    changed = Signal()
    language_changed = Signal(str)
    reset_requested = Signal()
    add_pet_requested = Signal()
    remove_pet_requested = Signal(str)

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self._s = settings
        self._syncing = False
        self._selected_id = settings.pets[0].id   # the Mart the skin and name controls edit
        self._texts: list[tuple[Callable[[str], None], str]] = []
        self._switches: dict[str, Switch] = {}
        self._sliders: dict[str, QSlider] = {}
        self._value_labels: dict[str, tuple[QLabel, Callable[[int], str]]] = {}
        self._swatches: dict[str, QPushButton] = {}
        self._cards: dict[str, SkinCard] = {}
        self._nav: dict[str, QPushButton] = {}
        self._tab_buttons: list[tuple[str, QPushButton]] = []
        self._sources: dict[str, SkinSource] = {s.id: SkinSource(s, self) for s in SKINS}

        self.setObjectName("settingsRoot")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(settings_qss())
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
        version = QLabel(f"v{__version__}")
        version.setObjectName("brandSub")
        title = QHBoxLayout()
        title.setContentsMargins(0, 0, 0, 0)
        title.setSpacing(6)
        title.addWidget(brand, 0, Qt.AlignBottom)
        title.addWidget(version, 0, Qt.AlignBottom)
        title.addStretch(1)
        layout.addLayout(title)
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
        self._fill_speech(self._new_page("speech"))
        self._fill_appearance(self._new_page("appearance"))
        self._fill_look(self._new_page("look"))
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

    def _swatch_row(self, group: QVBoxLayout, label_key: str, field: str) -> None:
        swatch = QPushButton()
        swatch.setCursor(Qt.PointingHandCursor)
        swatch.setFocusPolicy(Qt.NoFocus)
        swatch.setFixedSize(72, 28)
        swatch.clicked.connect(lambda *_, f=field: self._pick_color(f))
        self._swatches[field] = swatch
        self._row(group, label_key, swatch)

    def _font_row(self, group: QVBoxLayout) -> None:
        self._font_combo = QComboBox()
        for family in FONT_FAMILIES:
            self._font_combo.addItem(family, family)
        self._font_combo.currentIndexChanged.connect(self._on_font)
        self._row(group, "font_family", self._font_combo)

    def _make_ghost(self, key: str) -> QPushButton:
        button = QPushButton()
        button.setObjectName("ghost")
        button.setCursor(Qt.PointingHandCursor)
        button.setFocusPolicy(Qt.NoFocus)
        self._bind(button.setText, key)
        return button

    def _build_pet_manager(self, page: QVBoxLayout) -> None:
        """Tabs for choosing a Mart, plus name, add and remove controls for it."""
        section = QLabel()
        section.setObjectName("rowLabel")
        self._bind(section.setText, "pets_section")
        page.addWidget(section)
        page.addSpacing(10)

        self._tabs_row = QHBoxLayout()
        self._tabs_row.setSpacing(8)
        self._tab_group = QButtonGroup(self)
        self._tab_group.setExclusive(True)
        page.addLayout(self._tabs_row)
        page.addSpacing(12)

        controls = QHBoxLayout()
        controls.setSpacing(10)
        name_label = QLabel()
        name_label.setObjectName("rowLabel")
        self._bind(name_label.setText, "pets_name")
        self._name_edit = QLineEdit()
        self._name_edit.setMaxLength(MAX_NAME_LENGTH)
        self._name_edit.setFixedWidth(220)
        self._name_edit.editingFinished.connect(self._on_name_edited)
        self._add_btn = self._make_ghost("pets_add")
        self._add_btn.clicked.connect(lambda *_: self.add_pet_requested.emit())
        self._remove_btn = self._make_ghost("pets_remove")
        self._remove_btn.clicked.connect(
            lambda *_: self.remove_pet_requested.emit(self._selected_id)
        )
        controls.addWidget(name_label)
        controls.addWidget(self._name_edit)
        controls.addStretch(1)
        controls.addWidget(self._add_btn)
        controls.addWidget(self._remove_btn)
        page.addLayout(controls)
        page.addSpacing(24)

        self._rebuild_pet_tabs()

    def _tab_label(self, index: int, pet: PetConfig) -> str:
        return pet.name or f"{i18n.tr('pet_unnamed')} {index + 1}"

    def _rebuild_pet_tabs(self) -> None:
        if not any(p.id == self._selected_id for p in self._s.pets):
            self._selected_id = self._s.pets[0].id
        while self._tabs_row.count():
            widget = self._tabs_row.takeAt(0).widget()
            if widget is not None:
                self._tab_group.removeButton(widget)
                widget.deleteLater()
        self._tab_buttons = []
        for index, pet in enumerate(self._s.pets):
            button = QPushButton(self._tab_label(index, pet))
            button.setObjectName("petTab")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.setFocusPolicy(Qt.NoFocus)
            self._tab_group.addButton(button)
            button.clicked.connect(lambda *_, pid=pet.id: self._select_pet(pid))
            self._tabs_row.addWidget(button)
            self._tab_buttons.append((pet.id, button))
        self._tabs_row.addStretch(1)
        self._add_btn.setEnabled(len(self._s.pets) < MAX_PETS)
        self._remove_btn.setEnabled(len(self._s.pets) > 1)

    def _fill_skins(self, page: QVBoxLayout) -> None:
        self._build_pet_manager(page)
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

    def _fill_speech(self, page: QVBoxLayout) -> None:
        group = self._group(page)
        self._switch_row(group, "speech_enabled", "speech_enabled")
        self._slider_row(group, "speech_interval", "speech_interval", 10, 600, lambda v: f"{v} с")
        self._switch_row(group, "speech_reactions", "speech_reactions")
        page.addSpacing(6)

        section = QLabel()
        section.setObjectName("rowLabel")
        self._bind(section.setText, "phrases_section")
        page.addWidget(section)
        page.addSpacing(10)

        entry = QHBoxLayout()
        entry.setSpacing(10)
        self._phrase_edit = QLineEdit()
        self._phrase_edit.setMaxLength(MAX_PHRASE_LENGTH)
        self._bind(self._phrase_edit.setPlaceholderText, "phrase_placeholder")
        self._phrase_edit.returnPressed.connect(self._add_phrase)
        add = self._make_ghost("phrase_add")
        add.clicked.connect(lambda *_: self._add_phrase())
        entry.addWidget(self._phrase_edit, 1)
        entry.addWidget(add)
        page.addLayout(entry)
        page.addSpacing(12)

        self._phrase_list = QListWidget()
        self._phrase_list.setMinimumHeight(150)
        page.addWidget(self._phrase_list)
        page.addSpacing(10)

        remove = self._make_ghost("phrase_remove")
        remove.clicked.connect(lambda *_: self._remove_phrase())
        page.addWidget(remove, 0, Qt.AlignLeft)
        page.addStretch(1)

    def _refresh_phrases(self) -> None:
        self._phrase_list.clear()
        self._phrase_list.addItems(self._s.custom_phrases)

    def _add_phrase(self) -> None:
        text = self._phrase_edit.text().strip()[:MAX_PHRASE_LENGTH]
        if not text or len(self._s.custom_phrases) >= MAX_CUSTOM_PHRASES:
            return
        self._s.custom_phrases.append(text)
        self._phrase_edit.clear()
        self._refresh_phrases()
        self.changed.emit()

    def _remove_phrase(self) -> None:
        row = self._phrase_list.currentRow()
        if 0 <= row < len(self._s.custom_phrases):
            del self._s.custom_phrases[row]
            self._refresh_phrases()
            self.changed.emit()

    def _fill_appearance(self, page: QVBoxLayout) -> None:
        group = self._group(page)
        self._slider_row(group, "pet_size", "pet_size", 96, 320, lambda v: f"{v}px")
        self._slider_row(group, "opacity", "opacity", 30, 100, lambda v: f"{v}%")
        self._switch_row(group, "show_names", "show_names")
        page.addStretch(1)

    def _fill_look(self, page: QVBoxLayout) -> None:
        group = self._group(page)
        self._swatch_row(group, "accent_color", "accent_color")
        self._swatch_row(group, "name_color", "name_color")
        self._slider_row(group, "name_size", "name_size", 7, 16, lambda v: f"{v} pt")
        self._font_row(group)
        self._slider_row(group, "ui_scale", "ui_scale", 80, 140, lambda v: f"{v}%")
        reset = self._make_ghost("reset_look")
        reset.clicked.connect(lambda *_: self._reset_look())
        self._row(group, "reset_look", reset)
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

    def _selected(self) -> PetConfig:
        for pet in self._s.pets:
            if pet.id == self._selected_id:
                return pet
        return self._s.pets[0]

    def _select_pet(self, pet_id: str) -> None:
        self._selected_id = pet_id
        self.refresh()

    def rebuild_pets(self) -> None:
        """Called after a Mart is added or removed."""
        self._rebuild_pet_tabs()
        self.refresh()

    def _on_name_edited(self) -> None:
        if self._syncing:
            return
        pet = self._selected()
        name = self._name_edit.text().strip()[:MAX_NAME_LENGTH]
        if name != pet.name:
            pet.name = name
            self._rebuild_pet_tabs()
            self.refresh()
            self.changed.emit()
        else:
            self._name_edit.setText(pet.name)

    def retranslate(self) -> None:
        for setter, key in self._texts:
            setter(i18n.tr(key))
        for skin in SKINS:
            self._cards[skin.id].setTitle(skin.name(self._s.language))

    def refresh(self) -> None:
        """Pull values from the shared Settings object into the widgets."""
        self._syncing = True
        try:
            pet = self._selected()
            index = self._language.findData(self._s.language)
            self._language.setCurrentIndex(max(0, index))
            for field, switch in self._switches.items():
                switch.sync(bool(getattr(self._s, field)))
            for field, slider in self._sliders.items():
                value = int(getattr(self._s, field))
                slider.setValue(value)
                self._update_value(field, value)
            for field, swatch in self._swatches.items():
                swatch.setStyleSheet(
                    f"background: {getattr(self._s, field)};"
                    f" border: 1px solid {theme.LINE}; border-radius: 8px;"
                )
            self._font_combo.setCurrentIndex(max(0, self._font_combo.findData(self._s.font_family)))
            for skin_id, card in self._cards.items():
                card.setChecked(skin_id == pet.skin)
            self._name_edit.setText(pet.name)
            for pet_id, button in self._tab_buttons:
                button.setChecked(pet_id == self._selected_id)
            self._update_preview()
            self._refresh_phrases()
        finally:
            self._syncing = False

    def _update_value(self, field: str, value: object) -> None:
        if field in self._value_labels:
            label, fmt = self._value_labels[field]
            label.setText(fmt(int(value)))

    def _update_preview(self) -> None:
        self._preview.set_source(self._sources[find_skin(self._selected().skin).id])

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
        self.changed.emit()

    def _pick_color(self, field: str) -> None:
        color = QColorDialog.getColor(
            QColor(getattr(self._s, field)), self, i18n.tr("pick_color")
        )
        if color.isValid():
            setattr(self._s, field, color.name())
            self.refresh()
            self.changed.emit()

    def _on_font(self, _index: int) -> None:
        if self._syncing:
            return
        family = self._font_combo.currentData()
        if family and family != self._s.font_family:
            self._s.font_family = family
            self.changed.emit()

    def _reset_look(self) -> None:
        self._s.accent_color = DEFAULT_ACCENT
        self._s.name_color = DEFAULT_NAME_COLOR
        self._s.name_size = 9
        self._s.font_family = FONT_FAMILIES[0]
        self._s.ui_scale = 100
        self.refresh()
        self.changed.emit()

    def _on_skin_card(self, skin_id: str, checked: bool) -> None:
        if checked and not self._syncing:
            self._selected().skin = skin_id
            self._update_preview()
            self.changed.emit()

    def _on_language(self, _index: int) -> None:
        if self._syncing:
            return
        lang = self._language.currentData()
        if lang and lang != self._s.language:
            self.language_changed.emit(lang)
