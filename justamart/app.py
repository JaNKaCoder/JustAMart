"""Application controller: connects Mart, the settings panel, the tray icon and saving."""
from __future__ import annotations

import sys

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from . import i18n
from .config import MART_IMAGE, Settings
from .icon import build_app_icon
from .pet import PetWindow
from .settings_window import SettingsWindow
from .theme import APP_QSS

APP_USER_MODEL_ID = "JustAMart.Desktop"


class JustAMartApp:
    def __init__(self, qapp: QApplication, icon) -> None:
        self._qapp = qapp
        self.settings = Settings.load()
        if self.settings.language not in ("ru", "en"):
            # No language chosen yet: follow Windows.
            self.settings.language = i18n.system_language()
        i18n.set_language(self.settings.language)

        self.pet = PetWindow(self.settings)
        self.settings_win = SettingsWindow(self.settings)

        # Saving is debounced so a drag or a slider does not write on every pixel,
        # and it is flushed on quit so the last change is never lost.
        self._save_timer = QTimer()
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(150)
        self._save_timer.timeout.connect(self._save_now)
        self._qapp.aboutToQuit.connect(self._save_now)

        self._tray_menu = QMenu()
        self._act_toggle = self._tray_menu.addAction("")
        self._act_settings = self._tray_menu.addAction("")
        self._tray_menu.addSeparator()
        self._act_quit = self._tray_menu.addAction("")
        self._act_toggle.triggered.connect(self.toggle_pet)
        self._act_settings.triggered.connect(self.show_settings)
        self._act_quit.triggered.connect(self.quit)

        self._tray = QSystemTrayIcon(icon)
        self._tray.setContextMenu(self._tray_menu)
        self._tray.activated.connect(self._on_tray_activated)

        self.pet.settings_requested.connect(self.show_settings)
        self.pet.hide_requested.connect(self.hide_pet)
        self.pet.quit_requested.connect(self.quit)
        self.pet.changed.connect(self._on_pet_changed)

        self.settings_win.changed.connect(self._on_settings_changed)
        self.settings_win.language_changed.connect(self.set_language)
        self.settings_win.reset_requested.connect(self.pet.reset_position)

        self._tray.show()
        self.pet.show()
        self.retranslate()
        self._save_now()

    # -------------------------------------------------------------- commands

    def toggle_pet(self) -> None:
        if self.pet.isVisible():
            self.pet.hide()
        else:
            self.pet.show()
        self.retranslate()

    def hide_pet(self) -> None:
        self.pet.hide()
        self.retranslate()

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
        self._act_toggle.setText(i18n.tr("hide_pet" if self.pet.isVisible() else "show_pet"))
        self._act_settings.setText(i18n.tr("open_settings"))
        self._act_quit.setText(i18n.tr("quit"))
        self._tray.setToolTip(i18n.tr("tray_tip"))
        self.pet.retranslate()
        self.settings_win.retranslate()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger,
                      QSystemTrayIcon.ActivationReason.DoubleClick):
            self.toggle_pet()

    def _on_pet_changed(self) -> None:
        self.settings_win.refresh()
        self._schedule_save()

    def _on_settings_changed(self) -> None:
        self.pet.apply_settings()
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
    qapp.setStyleSheet(APP_QSS)

    sprite = QPixmap(str(MART_IMAGE))
    if sprite.isNull():
        print(f"Не удалось загрузить изображение: {MART_IMAGE}", file=sys.stderr)
        return 1
    icon = build_app_icon(sprite)
    qapp.setWindowIcon(icon)

    controller = JustAMartApp(qapp, icon)  # noqa: F841 - kept alive for the event loop
    return qapp.exec()
