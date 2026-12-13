"""Application controller: connects the Marts, the settings panel, the tray icon and saving."""
from __future__ import annotations

import sys

from PySide6.QtCore import QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

from . import i18n
from .config import MART_IMAGE, MAX_PETS, PetConfig, Settings
from .icon import build_app_icon
from .pet import PetWindow
from .settings_window import SettingsWindow
from .theme import app_qss, set_look, settings_qss

APP_USER_MODEL_ID = "JustAMart.Desktop"


class JustAMartApp:
    def __init__(self, qapp: QApplication, icon) -> None:
        self._qapp = qapp
        self.settings = Settings.load()
        if self.settings.language not in ("ru", "en"):
            # No language chosen yet: follow Windows.
            self.settings.language = i18n.system_language()
        i18n.set_language(self.settings.language)
        self._last_look: tuple | None = None
        self._apply_look()

        # Saving is debounced so a drag or a slider does not write on every pixel,
        # and it is flushed on quit so the last change is never lost.
        self._save_timer = QTimer()
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(150)
        self._save_timer.timeout.connect(self._save_now)
        self._qapp.aboutToQuit.connect(self._save_now)

        self.pets: list[PetWindow] = [self._create_pet(c) for c in self.settings.pets]
        self.settings_win = SettingsWindow(self.settings)

        self._tray_menu = QMenu()
        self._act_toggle = self._tray_menu.addAction("")
        self._act_add = self._tray_menu.addAction("")
        self._act_settings = self._tray_menu.addAction("")
        self._tray_menu.addSeparator()
        self._act_quit = self._tray_menu.addAction("")
        self._act_toggle.triggered.connect(self.toggle_pets)
        self._act_add.triggered.connect(self.add_pet)
        self._act_settings.triggered.connect(self.show_settings)
        self._act_quit.triggered.connect(self.quit)

        self._tray = QSystemTrayIcon(icon)
        self._tray.setContextMenu(self._tray_menu)
        self._tray.activated.connect(self._on_tray_activated)

        self.settings_win.changed.connect(self._on_settings_changed)
        self.settings_win.language_changed.connect(self.set_language)
        self.settings_win.reset_requested.connect(self.reset_positions)
        self.settings_win.add_pet_requested.connect(self.add_pet)
        self.settings_win.remove_pet_requested.connect(self.remove_pet)

        self._tray.show()
        for pet in self.pets:
            pet.show()
        self.retranslate()
        self._save_now()

    # ------------------------------------------------------------- look

    def _look_key(self) -> tuple:
        s = self.settings
        return (s.accent_color, s.name_color, s.name_size, s.font_family, s.ui_scale)

    def _apply_look(self) -> None:
        """Push the accent, font and scale into the theme and the application stylesheet."""
        s = self.settings
        set_look(s.accent_color, s.font_family, s.ui_scale)
        self._qapp.setStyleSheet(app_qss())
        self._last_look = self._look_key()

    def _restyle(self) -> None:
        """Rebuild every stylesheet after a look change, then repaint what paints itself."""
        self._apply_look()
        self.settings_win.setStyleSheet(settings_qss())
        for pet in self.pets:
            pet.restyle()
        for widget in self.settings_win.findChildren(QWidget):
            widget.update()

    # ------------------------------------------------------------- pets

    def _create_pet(self, config: PetConfig) -> PetWindow:
        pet = PetWindow(self.settings, config)
        pet.settings_requested.connect(self.show_settings)
        pet.hide_requested.connect(lambda *_, p=pet: self._hide_pet(p))
        pet.quit_requested.connect(self.quit)
        pet.spawn_requested.connect(self.add_pet)
        pet.changed.connect(self._on_pet_changed)
        return pet

    def _any_visible(self) -> bool:
        return any(pet.isVisible() for pet in self.pets)

    def add_pet(self) -> None:
        if len(self.pets) >= MAX_PETS:
            return
        config = PetConfig()  # no name until the user gives one
        self.settings.pets.append(config)
        pet = self._create_pet(config)
        self.pets.append(pet)
        pet.place_near(len(self.pets) - 1)
        pet.show()
        self.settings_win.rebuild_pets()
        self.retranslate()
        self._schedule_save()

    def remove_pet(self, pet_id: str) -> None:
        if len(self.pets) <= 1:
            return
        pet = next((p for p in self.pets if p.config.id == pet_id), None)
        if pet is None:
            return
        self.pets.remove(pet)
        self.settings.pets = [c for c in self.settings.pets if c.id != pet_id]
        pet.shutdown()
        self.settings_win.rebuild_pets()
        self.retranslate()
        self._schedule_save()

    def reset_positions(self) -> None:
        for index, pet in enumerate(self.pets):
            pet.reset_position()
            pet.place_near(index)

    def toggle_pets(self) -> None:
        show = not self._any_visible()
        for pet in self.pets:
            if show:
                pet.show()
            else:
                pet.hide()
        self.retranslate()

    def _hide_pet(self, pet: PetWindow) -> None:
        pet.hide()
        self.retranslate()

    # -------------------------------------------------------------- commands

    def show_settings(self) -> None:
        self.settings_win.show()
        self.settings_win.raise_()
        self.settings_win.activateWindow()

    def set_language(self, lang: str) -> None:
        self.settings.language = lang
        i18n.set_language(lang)
        self.retranslate()
        self._schedule_save()

    def quit(self) -> None:
        self._save_now()
        self._tray.hide()
        self._qapp.quit()

    # -------------------------------------------------------------- handlers

    def retranslate(self) -> None:
        self._act_toggle.setText(i18n.tr("hide_pet" if self._any_visible() else "show_pet"))
        self._act_add.setText(i18n.tr("tray_add"))
        self._act_settings.setText(i18n.tr("open_settings"))
        self._act_quit.setText(i18n.tr("quit"))
        self._tray.setToolTip(i18n.tr("tray_tip"))
        for pet in self.pets:
            pet.retranslate()
        self.settings_win.retranslate()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger,
                      QSystemTrayIcon.ActivationReason.DoubleClick):
            self.toggle_pets()

    def _on_pet_changed(self) -> None:
        self.settings_win.refresh()
        self._schedule_save()

    def _on_settings_changed(self) -> None:
        if self._look_key() != self._last_look:
            self._restyle()
        for pet in self.pets:
            pet.apply_settings()
        self._schedule_save()

    def _schedule_save(self) -> None:
        self._save_timer.start()

    def _save_now(self) -> None:
        self._save_timer.stop()
        try:
            self.settings.save()
        except OSError as exc:
            print(f"Не удалось сохранить настройки: {exc}", file=sys.stderr)


def _set_taskbar_identity() -> None:
    """Give the process its own taskbar identity so Windows shows our icon, not Python's."""
    if sys.platform != "win32":
        return
    import ctypes

    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except (AttributeError, OSError):
        pass


def run() -> int:
    _set_taskbar_identity()
    qapp = QApplication(sys.argv)
    qapp.setApplicationName("JustAMart")
    qapp.setQuitOnLastWindowClosed(False)

    sprite = QPixmap(str(MART_IMAGE))
    if sprite.isNull():
        print(f"Не удалось загрузить изображение: {MART_IMAGE}", file=sys.stderr)
        return 1
    icon = build_app_icon(sprite)
    qapp.setWindowIcon(icon)

    controller = JustAMartApp(qapp, icon)  # noqa: F841 - kept alive for the event loop
    return qapp.exec()
