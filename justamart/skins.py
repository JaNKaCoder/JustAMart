"""Pet skins: the looks Mart can wear. Each skin is a texture file, animated or static."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QMovie, QPixmap

from .config import ASSETS_DIR

TEXTURES_DIR = ASSETS_DIR / "Textures"


@dataclass(frozen=True)
class Skin:
    id: str
    name_ru: str
    name_en: str
    file: Path
    animated: bool = False

    def name(self, lang: str) -> str:
        return self.name_en if lang == "en" else self.name_ru


SKINS: tuple[Skin, ...] = (
    Skin("classic", "Классический", "Classic", TEXTURES_DIR / "Mart_animatedNEW.gif", animated=True),
    Skin("plushie", "Плюшевый", "Plushie", TEXTURES_DIR / "MartPlushie.png"),
    Skin("red", "Красный", "Red", TEXTURES_DIR / "RedMart.webp"),
    Skin("dancing", "Танцующий", "Dancing", TEXTURES_DIR / "MartDancing.gif", animated=True),
)

DEFAULT_SKIN_ID = "classic"
DANCE_SKIN_ID = "dancing"


def find_skin(skin_id: str) -> Skin:
    """Return the skin with this id, or the classic one if the id is unknown."""
    for skin in SKINS:
        if skin.id == skin_id:
            return skin
    return SKINS[0]


def read_pixmap(skin: Skin) -> QPixmap:
    """A still image of the skin. For animated skins this is the first frame."""
    pixmap = QPixmap(str(skin.file))
    if pixmap.isNull() and skin.id != DEFAULT_SKIN_ID:
        pixmap = QPixmap(str(SKINS[0].file))
    return pixmap


class SkinSource(QObject):
    """The live picture of one skin. Animated skins emit frameChanged for every new frame."""

    frameChanged = Signal()

    def __init__(self, skin: Skin, parent: QObject | None = None, running: bool = True) -> None:
        super().__init__(parent)
        self.skin = skin
        self._movie: QMovie | None = None
        self._pixmap = read_pixmap(skin)
        if skin.animated:
            movie = QMovie(str(skin.file))
            if movie.isValid():
                movie.setCacheMode(QMovie.CacheMode.CacheAll)
                movie.frameChanged.connect(self._on_frame)
                self._movie = movie
                if running:
                    self.start()

    def pixmap(self) -> QPixmap:
        return self._pixmap

    def start(self) -> None:
        if self._movie is None:
            return
        state = self._movie.state()
        if state == QMovie.MovieState.Paused:
            self._movie.setPaused(False)
        elif state != QMovie.MovieState.Running:
            self._movie.start()

    def stop(self) -> None:
        if self._movie is not None and self._movie.state() == QMovie.MovieState.Running:
            self._movie.setPaused(True)

    def _on_frame(self, _frame_number: int) -> None:
        if self._movie is not None:
            self._pixmap = self._movie.currentPixmap()
            self.frameChanged.emit()


def thumbnail(skin: Skin, size: int) -> QPixmap:
    pixmap = read_pixmap(skin)
    if pixmap.isNull():
        return QPixmap()
    return pixmap.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
