"""Per-user login entry. No elevation or machine-wide changes."""
import sys
import winreg
from pathlib import Path

KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
NAME = "WOMic-BangBang"


def command():
    path = Path(sys.executable if getattr(sys, "frozen", False)
                else Path(__file__).resolve().parent.parent / "WOMic-BangBang.exe")
    if not path.is_file():
        raise FileNotFoundError(path)
    return f'"{path}"'


def enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as key:
            return winreg.QueryValueEx(key, NAME)[0] == command()
    except OSError:
        return False


def change(on):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as key:
        if on:
            winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, command())
        elif enabled():
            winreg.DeleteValue(key, NAME)
    if enabled() != on:
        raise OSError("无法更新登录启动项")


def migrate():
    """Copy settings once. Never replace an unrelated login entry."""
    from PySide6.QtCore import QSettings
    settings = QSettings(NAME, "MicPanel")
    if not settings.contains("migrationV1"):
        legacy = QSettings("Ripple", "MicPanel")
        for key in legacy.allKeys():
            if not settings.contains(key):
                settings.setValue(key, legacy.value(key))
        settings.setValue("migrationV1", True)
        settings.sync()
    if not getattr(sys, "frozen", False):
        return
    old = Path(sys.executable).with_name("Ripple.exe")
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY, 0,
                            winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as run:
            previous = winreg.QueryValueEx(run, "RippleMicPanel")[0]
            if Path(previous.strip('"')) != old:
                return
            try:
                current = winreg.QueryValueEx(run, NAME)[0]
            except FileNotFoundError:
                current = None
            if current is None:
                change(True)
            if enabled():
                winreg.DeleteValue(run, "RippleMicPanel")
    except OSError:
        return
