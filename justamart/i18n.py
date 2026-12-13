"""Two-language UI strings. Every key exists in both languages."""
from __future__ import annotations

from PySide6.QtCore import QLocale

_STRINGS: dict[str, dict[str, str]] = {
    "ru": {
        "settings_title": "Настройки",
        "tip_settings": "Настройки",
        "tip_sound_on": "Звук при движении: включён",
        "tip_sound_off": "Звук при движении: выключен",
        "tip_hide": "Скрыть Марта",
        "tray_tip": "JustAMart",
        "show_pet": "Показать Марта",
        "hide_pet": "Скрыть Марта",
        "open_settings": "Настройки…",
        "quit": "Выход",
        "nav_skins": "Скины",
        "nav_behavior": "Поведение",
        "nav_appearance": "Внешний вид",
        "nav_sound": "Звук",
        "nav_system": "Система",
        "hint_skins": "Выберите облик Марта. Изменение сразу видно на экране.",
        "hint_behavior": "Как Март летает за курсором и когда появляется панель.",
        "hint_appearance": "Размер и прозрачность Марта.",
        "hint_sound": "Музыка играет, пока Март движется, и затихает после остановки.",
        "hint_system": "Язык, автозапуск и положение на экране.",
        "language": "Язык интерфейса",
        "follow_cursor": "Следовать за курсором",
        "follow_speed": "Скорость полёта",
        "follow_distance": "Расстояние до курсора",
        "show_controls": "Панель при наведении",
        "always_on_top": "Поверх других окон",
        "pet_size": "Размер",
        "opacity": "Непрозрачность",
        "sound_enabled": "Звук при движении",
        "dance_near_cursor": "Танцевать у курсора с музыкой",
        "volume": "Громкость",
        "start_with_windows": "Запускать с Windows",
        "reset_position": "Сбросить положение",
        "tray_add": "Добавить Марта",
        "pets_section": "Выбранный Март",
        "pets_name": "Имя",
        "pets_add": "Добавить",
        "pets_remove": "Удалить",
        "show_names": "Подписывать имена",
        "pet_unnamed": "Без имени",
        "nav_look": "Оформление",
        "hint_look": "Цвета, шрифт и размер. Меняются сразу.",
        "accent_color": "Цвет акцента",
        "name_color": "Цвет подписей",
        "name_size": "Размер подписей",
        "font_family": "Шрифт",
        "ui_scale": "Размер интерфейса",
        "reset_look": "Сбросить оформление",
        "pick_color": "Выберите цвет",
        "nav_speech": "Речь",
        "hint_speech": "Март говорит сам по себе и отвечает на ваши действия.",
        "speech_enabled": "Говорить по таймеру",
        "speech_interval": "Интервал между фразами",
        "speech_reactions": "Реагировать на действия",
        "phrases_section": "Свои фразы",
        "phrase_placeholder": "Введите фразу и нажмите Enter",
        "phrase_add": "Добавить",
        "phrase_remove": "Удалить",
    },
    "en": {
        "settings_title": "Settings",
        "tip_settings": "Settings",
        "tip_sound_on": "Sound while moving: on",
        "tip_sound_off": "Sound while moving: off",
        "tip_hide": "Hide Mart",
        "tray_tip": "JustAMart",
        "show_pet": "Show Mart",
        "hide_pet": "Hide Mart",
        "open_settings": "Settings…",
        "quit": "Quit",
        "nav_skins": "Skins",
        "nav_behavior": "Behavior",
        "nav_appearance": "Appearance",
        "nav_sound": "Sound",
        "nav_system": "System",
        "hint_skins": "Choose Mart's look. The change shows on screen right away.",
        "hint_behavior": "How Mart flies after the cursor and when the control bar shows.",
        "hint_appearance": "Mart's size and transparency.",
        "hint_sound": "The music plays while Mart moves and fades out after he stops.",
        "hint_system": "Language, autostart and position on screen.",
        "language": "Interface language",
        "follow_cursor": "Follow the cursor",
        "follow_speed": "Flight speed",
        "follow_distance": "Distance from the cursor",
        "show_controls": "Controls on hover",
        "always_on_top": "Always on top",
        "pet_size": "Size",
        "opacity": "Opacity",
        "sound_enabled": "Sound while moving",
        "dance_near_cursor": "Dance by the cursor with music",
        "volume": "Volume",
        "start_with_windows": "Start with Windows",
        "reset_position": "Reset position",
        "tray_add": "Add Mart",
        "pets_section": "Selected Mart",
        "pets_name": "Name",
        "pets_add": "Add",
        "pets_remove": "Remove",
        "show_names": "Show names",
        "pet_unnamed": "Unnamed",
        "nav_look": "Look",
        "hint_look": "Colours, font and size. Changes apply right away.",
        "accent_color": "Accent colour",
        "name_color": "Name colour",
        "name_size": "Name size",
        "font_family": "Font",
        "ui_scale": "Interface size",
        "reset_look": "Reset look",
        "pick_color": "Choose a colour",
        "nav_speech": "Speech",
        "hint_speech": "Mart talks on his own and answers what you do.",
        "speech_enabled": "Talk on a timer",
        "speech_interval": "Time between lines",
        "speech_reactions": "React to actions",
        "phrases_section": "Your phrases",
        "phrase_placeholder": "Type a phrase and press Enter",
        "phrase_add": "Add",
        "phrase_remove": "Remove",
    },
}

_lang = "en"


def system_language() -> str:
    """The language Windows is set to: Russian if it is Russian, English otherwise."""
    return "ru" if QLocale.system().language() == QLocale.Language.Russian else "en"


def set_language(lang: str) -> None:
    global _lang
    _lang = lang if lang in _STRINGS else "en"


def current_language() -> str:
    return _lang


def tr(key: str) -> str:
    return _STRINGS.get(_lang, {}).get(key) or _STRINGS["en"].get(key, key)
