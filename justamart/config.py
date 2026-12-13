"""Asset paths and persisted user settings."""
from __future__ import annotations

import json
import os
import re
import sys
import uuid
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = PROJECT_ROOT / "Assets"
MART_IMAGE = ASSETS_DIR / "Textures" / "Mart_animatedNEW.gif"  # source for the app and tray icon (first frame)
MART_SOUND = ASSETS_DIR / "Audio" / "POSTAL Redux OST - Osaka.mp3"
DANCE_SOUND = ASSETS_DIR / "Audio" / "Seahorsey.ogg"
MAIN_SCRIPT = PROJECT_ROOT / "main.py"

_app_data_root = os.environ.get("APPDATA") or str(Path.home() / ".config")
APP_DATA_DIR = Path(_app_data_root) / "JustAMart"
SETTINGS_FILE = APP_DATA_DIR / "settings.json"

SETTINGS_VERSION = 4
DEFAULT_VOLUME = 1    # percent: the tracks are loud, so the default is almost silent
MAX_VOLUME = 50       # percent, the slider cannot go louder than this
MAX_PETS = 10         # how many Marts can be on screen at once
MAX_NAME_LENGTH = 24
MAX_CUSTOM_PHRASES = 200     # the user's own lines for Mart to say
MAX_PHRASE_LENGTH = 60
DEFAULT_PET_NAME = "Март"  # name given to the Mart migrated from version 3
DEFAULT_ACCENT = "#5CC8EA"
DEFAULT_NAME_COLOR = "#8A96A9"
FONT_FAMILIES = ("Segoe UI", "Arial", "Georgia", "Verdana", "Consolas")
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def _clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, int(value)))


def _hex_color(value: object, fallback: str) -> str:
    return value if isinstance(value, str) and _HEX.match(value) else fallback


def new_pet_id() -> str:
    return uuid.uuid4().hex[:8]


@dataclass
class PetConfig:
    """One Mart on screen: its id, name, skin and position."""
    id: str = field(default_factory=new_pet_id)
    name: str = ""                  # empty until the user names this Mart
    skin: str = "classic"            # id from skins.SKINS
    pos_x: int | None = None
    pos_y: int | None = None

    def sanitized(self) -> "PetConfig":
        self.id = str(self.id) if self.id else new_pet_id()
        self.name = str(self.name).strip()[:MAX_NAME_LENGTH] if self.name else ""
        self.skin = str(self.skin) if self.skin else "classic"
        return self

    @classmethod
    def from_dict(cls, raw: dict) -> "PetConfig":
        known = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in raw.items() if k in known}).sanitized()


@dataclass
class Settings:
    version: int = SETTINGS_VERSION
    language: str = ""               # "ru" or "en"; empty means "follow Windows"
    follow_cursor: bool = True
    follow_speed: int = 160          # px per second, maximum flight speed
    follow_distance: int = 0         # px from the cursor centre; 0 means Mart sits on the cursor
    show_controls: bool = True       # control bar appears when the pointer rests on Mart
    always_on_top: bool = True
    pet_size: int = 160              # px, side of the sprite (shared by all Marts)
    opacity: int = 100               # percent (shared by all Marts)
    show_names: bool = True          # each Mart shows its name under the sprite
    name_color: str = DEFAULT_NAME_COLOR
    name_size: int = 9               # pt, size of the names under the Marts
    accent_color: str = DEFAULT_ACCENT
    font_family: str = FONT_FAMILIES[0]
    ui_scale: int = 100              # percent, size of the settings panel text
    sound_enabled: bool = True       # the tracks play at all
    dance_near_cursor: bool = True   # Mart dances with Seahorsey when he reaches the cursor
    volume: int = DEFAULT_VOLUME     # percent
    speech_enabled: bool = True      # Mart says a line on the timer
    speech_interval: int = 60        # seconds between lines on the timer
    speech_reactions: bool = True    # Mart answers clicks, petting, drags and dancing
    custom_phrases: list[str] = field(default_factory=list)  # the user's own lines
    start_with_windows: bool = False
    pets: list[PetConfig] = field(default_factory=lambda: [PetConfig()])

    def sanitized(self) -> "Settings":
        if self.language not in ("ru", "en", ""):
            self.language = ""
        self.follow_speed = _clamp(self.follow_speed, 40, 600)
        self.follow_distance = _clamp(self.follow_distance, 0, 200)
        self.pet_size = _clamp(self.pet_size, 96, 320)
        self.opacity = _clamp(self.opacity, 30, 100)
        self.volume = _clamp(self.volume, 0, MAX_VOLUME)
        self.speech_interval = _clamp(self.speech_interval, 10, 600)
        phrases: list[str] = []
        for raw in (self.custom_phrases if isinstance(self.custom_phrases, list) else []):
            text = str(raw).strip()[:MAX_PHRASE_LENGTH]
            if text:
                phrases.append(text)
        self.custom_phrases = phrases[:MAX_CUSTOM_PHRASES]
        self.name_size = _clamp(self.name_size, 7, 16)
        self.ui_scale = _clamp(self.ui_scale, 80, 140)
        self.accent_color = _hex_color(self.accent_color, DEFAULT_ACCENT)
        self.name_color = _hex_color(self.name_color, DEFAULT_NAME_COLOR)
        if self.font_family not in FONT_FAMILIES:
            self.font_family = FONT_FAMILIES[0]

        pets: list[PetConfig] = []
        seen: set[str] = set()
        for pet in self.pets[:MAX_PETS]:
            pet.sanitized()
            if pet.id in seen:
                pet.id = new_pet_id()
            seen.add(pet.id)
            pets.append(pet)
        self.pets = pets or [PetConfig()]
        return self

    @classmethod
    def load(cls) -> "Settings":
        try:
            raw = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return cls()
        if not isinstance(raw, dict):
            return cls()

        known = {f.name for f in fields(cls)}
        data = {k: v for k, v in raw.items() if k in known and k != "pets"}
        version = raw.get("version", 1)
        if version < 2:
            # Version 1 played on click. Carry over the mute choice.
            data["sound_enabled"] = bool(raw.get("sound_on_click", True))
        if version < 3:
            # Version 2 was loud and had the language hard-coded to Russian.
            # Reset the volume and let the language follow Windows again.
            data["volume"] = DEFAULT_VOLUME
            data["language"] = ""
        if version < 4:
            # Version 3 had one Mart whose skin and position sat on the settings object.
            data["pets"] = [PetConfig(
                name=DEFAULT_PET_NAME,
                skin=raw.get("skin", "classic"),
                pos_x=raw.get("pos_x"),
                pos_y=raw.get("pos_y"),
            )]
        else:
            raw_pets = raw.get("pets")
            if not isinstance(raw_pets, list):
                raw_pets = []
            data["pets"] = [PetConfig.from_dict(p) for p in raw_pets if isinstance(p, dict)]
        data["version"] = SETTINGS_VERSION
        return cls(**data).sanitized()

    def save(self) -> None:
        APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
        tmp = SETTINGS_FILE.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(asdict(self), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        # Replace atomically so a crash mid-write cannot leave a broken file.
        os.replace(tmp, SETTINGS_FILE)
