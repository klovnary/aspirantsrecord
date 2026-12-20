"""Start menu shortcut, so Windows Search finds the portable exe. Start menu only: never the
desktop or startup. Made with PowerShell's WScript.Shell, so no extra packages."""
from __future__ import annotations

import os
import subprocess
import sys
import threading
from pathlib import Path

NO_WINDOW = 0x08000000      # CREATE_NO_WINDOW


def _lnk() -> Path | None:
    appdata = os.environ.get("APPDATA")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Aspirant's Record.lnk" if appdata else None


def _active() -> bool:
    return sys.platform == "win32" and getattr(sys, "frozen", False)


def _ps(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"            # PowerShell single-quoted string


def _make(settings) -> None:
    lnk, exe = _lnk(), sys.executable
    if not lnk:
        return
    script = (f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut({_ps(str(lnk))}); "
              f"$s.TargetPath = {_ps(exe)}; $s.WorkingDirectory = {_ps(str(Path(exe).parent))}; "
              f"$s.IconLocation = {_ps(exe + ',0')}; $s.Description = 'Aspirant''s Record'; $s.Save()")
    try:
        lnk.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                       creationflags=NO_WINDOW, timeout=30, capture_output=True)
        if lnk.exists():
            settings["shortcut_target"] = exe
            settings.save()
    except Exception as exc:
        print(f"Couldn't make the Start menu shortcut ({exc}).")


def ensure(settings) -> None:
    """On startup: make the shortcut if it's missing or the exe has moved (in the background)."""
    if not _active() or not settings["start_menu_shortcut"]:
        return
    lnk = _lnk()
    if lnk and lnk.exists() and settings.data.get("shortcut_target") == sys.executable:
        return
    threading.Thread(target=_make, args=(settings,), daemon=True).start()


def set_enabled(settings, on: bool) -> None:
    settings["start_menu_shortcut"] = on
    settings.save()
    if not _active():
        return
    if on:
        threading.Thread(target=_make, args=(settings,), daemon=True).start()
    else:
        lnk = _lnk()
        try:
            if lnk and lnk.exists():
                lnk.unlink()
        except OSError:
            pass
        settings.data.pop("shortcut_target", None)
        settings.save()
