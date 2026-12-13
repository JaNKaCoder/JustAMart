"""Palette and stylesheets. Colours come from Mart: slate-blue body, black hat, pink tongue.

The accent colour, font and interface size are user choices. set_look() changes the
module values; widgets read them when they paint, and the stylesheets are built by the
functions below, so call them again after a change."""
from __future__ import annotations

BG = "#131A24"        # night ink, the page ground
SIDEBAR = "#0E141D"   # a step darker than the pages, so the nav reads as its own surface
SURFACE = "#1B2432"   # raised surfaces: menus, dropdowns, cards, control bar
LINE = "#2A3547"      # hairlines and idle tracks
TEXT = "#ECE9E2"      # warm off-white, never pure white
MUTED = "#8A96A9"     # secondary text and hints
ACCENT = "#5CC8EA"    # Mart's body blue, used only for active state (user can change it)
PINK = "#F28BB3"      # Mart's tongue, used for the hearts when he is petted

FONT_FAMILY = "Segoe UI"
UI_SCALE = 1.0        # multiplier for font sizes in the stylesheets


def set_look(accent: str, font_family: str, scale_percent: int) -> None:
    global ACCENT, FONT_FAMILY, UI_SCALE
    ACCENT = accent
    FONT_FAMILY = font_family
    UI_SCALE = scale_percent / 100


def _px(size: float) -> str:
    return f"{round(size * UI_SCALE)}px"


def _font() -> str:
    return f'"{FONT_FAMILY}", "Segoe UI", "Helvetica Neue", Arial, sans-serif'


def app_qss() -> str:
    return f"""
QToolTip {{
    background: {SURFACE};
    color: {TEXT};
    border: 1px solid {LINE};
    padding: 4px 6px;
}}
QMenu {{
    background: {SURFACE};
    color: {TEXT};
    border: 1px solid {LINE};
    padding: 4px;
    font-family: {_font()};
    font-size: {_px(13)};
}}
QMenu::item {{ padding: 6px 18px; }}
QMenu::item:selected {{ background: {LINE}; }}
QMenu::separator {{ height: 1px; background: {LINE}; margin: 4px 8px; }}
"""


def settings_qss() -> str:
    return f"""
QWidget#settingsRoot {{
    background: {BG};
    color: {TEXT};
    font-family: {_font()};
    font-size: {_px(13)};
}}
QLabel {{ background: transparent; color: {TEXT}; }}

/* sidebar */
QFrame#sidebar {{ background: {SIDEBAR}; border-right: 1px solid {LINE}; }}
QLabel#brand {{ font-size: {_px(16)}; font-weight: bold; padding-left: 4px; }}
QLabel#brandSub {{ color: {MUTED}; font-size: {_px(12)}; padding-left: 4px; }}
QLabel#previewTile {{
    background: {BG};
    border: 1px solid {LINE};
    border-radius: 18px;
}}
QPushButton#nav {{
    background: transparent;
    color: {MUTED};
    border: none;
    border-left: 3px solid transparent;
    padding: 9px 14px 9px 12px;
    text-align: left;
    font-size: {_px(13)};
}}
QPushButton#nav:hover {{ color: {TEXT}; }}
QPushButton#nav:checked {{
    color: {TEXT};
    background: {SURFACE};
    border-left: 3px solid {ACCENT};
}}

/* pages */
QWidget#settingsViewport, QWidget#pageContent, QWidget#stack {{ background: {BG}; }}
QScrollArea {{ background: {BG}; border: none; }}
QLabel#pageTitle {{ font-size: {_px(24)}; font-weight: bold; }}
QLabel#pageHint {{ color: {MUTED}; font-size: {_px(13)}; }}
QLabel#rowLabel {{ font-size: {_px(13)}; }}
QLabel#value {{ color: {ACCENT}; font-weight: bold; min-width: 64px; }}
QFrame#rule {{ background: {LINE}; border: none; }}

/* scrollbar: slim, no arrows, rounded thumb */
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    margin: 6px 2px 6px 0;
}}
QScrollBar::handle:vertical {{
    background: {LINE};
    border-radius: 3px;
    min-height: 36px;
}}
QScrollBar::handle:vertical:hover {{ background: {MUTED}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
    background: none;
    border: none;
}}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}

/* slider */
QSlider::groove:horizontal {{ height: 4px; background: {LINE}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 2px; }}
QSlider::handle:horizontal {{
    width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; background: {TEXT};
}}
QSlider::handle:horizontal:hover {{ background: {ACCENT}; }}

/* dropdown */
QComboBox {{
    background: {SURFACE};
    color: {TEXT};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 6px 12px;
    min-width: 160px;
}}
QComboBox:hover {{ border-color: {MUTED}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{
    background: {SURFACE};
    border: 1px solid {LINE};
    selection-background-color: {LINE};
    color: {TEXT};
    outline: none;
}}

/* buttons */
QPushButton#ghost {{
    background: transparent;
    color: {TEXT};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 7px 16px;
}}
QPushButton#ghost:hover {{ border-color: {ACCENT}; color: {ACCENT}; }}
QPushButton#ghost:disabled {{ color: {LINE}; border-color: {LINE}; }}

/* Mart tabs and name field */
QPushButton#petTab {{
    background: transparent;
    color: {MUTED};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 6px 14px;
}}
QPushButton#petTab:hover {{ color: {TEXT}; }}
QPushButton#petTab:checked {{ color: {ACCENT}; border-color: {ACCENT}; }}
QLineEdit {{
    background: {SURFACE};
    color: {TEXT};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 6px 12px;
}}
QLineEdit:focus {{ border-color: {ACCENT}; }}
QListWidget {{
    background: {SURFACE};
    color: {TEXT};
    border: 1px solid {LINE};
    border-radius: 8px;
    padding: 4px;
    outline: none;
}}
QListWidget::item {{ padding: 6px 10px; border-radius: 6px; }}
QListWidget::item:selected {{ background: {LINE}; color: {TEXT}; }}
"""


def bar_qss() -> str:
    return f"""
QWidget#bar {{
    background: rgba(14, 20, 29, 235);
    border: 1px solid {LINE};
    border-radius: 14px;
}}
QPushButton#barButton {{
    background: transparent;
    color: {TEXT};
    border: none;
    border-radius: 10px;
    font-size: 14px;
    min-width: 28px;
    min-height: 22px;
    padding: 0 4px;
}}
QPushButton#barButton:hover {{ background: {LINE}; }}
QPushButton#barButton:checked {{ color: {ACCENT}; }}
QPushButton#barButton:!checked {{ color: {MUTED}; }}
"""
