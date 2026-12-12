"""Start-with-Windows support via the per-user Run registry key."""
from __future__ import annotations

import sys
from pathlib import Path

from .config import MAIN_SCRIPT

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "JustAMart"


def set_autostart(enabled: bool) -> None:
    if sys.platform != "win32":
        return
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            pythonw = Path(sys.executable).with_name("pythonw.exe")
            interpreter = pythonw if pythonw.exists() else Path(sys.executable)
            command = f'"{interpreter}" "{MAIN_SCRIPT}"'
            winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, VALUE_NAME)
            except FileNotFoundError:
                pass
