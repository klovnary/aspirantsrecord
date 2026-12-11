"""Self-update from the public releases repo (klovnary/aspirantsrecord).

Only talks to GitHub (api.github.com and its download host). Never to GGG.

How it works:
- On start, then every 15 seconds, it asks github.com which tag /releases/latest points to
  (one tiny request, not GitHub's rate-limited API). Only when that tag is newer does it
  call the API once to get the download.
- If its version is newer than ours, the tracker shows an "Update" button.
- Clicking it downloads the new .exe next to this one, checks its size and SHA-256,
  then a tiny .bat waits for this app to close, swaps the files and starts the new one.
- Running from source (python -m aspirant) it just opens the release page instead.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

from . import __version__

REPO = "klovnary/aspirantsrecord"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
ASSET = "AspirantsRecord.exe"
EVERY = 15
LATEST_PAGE = f"https://github.com/{REPO}/releases/latest"


def version_tuple(v: str) -> tuple[int, ...]:
    """'v0.1.10' -> (0, 1, 10). Compares as numbers, so 0.1.10 > 0.1.9."""
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None                     # we only want the Location header


def latest_tag() -> str:
    """'v0.1.3' from the redirect github.com/<repo>/releases/latest -> .../releases/tag/v0.1.3."""
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(LATEST_PAGE, method="HEAD",
                                 headers={"User-Agent": f"AspirantsRecord/{__version__}"})
    try:
        with opener.open(req, timeout=10) as r:
            loc = r.geturl()
    except urllib.error.HTTPError as e:
        loc = e.headers.get("Location", "")
    return loc.rsplit("/tag/", 1)[1] if "/tag/" in loc else ""


class Updater:
    def __init__(self, on_quit):
        self.on_quit = on_quit          # saves and closes the app before the swap
        self.status = "idle"            # idle | available | downloading | error
        self.latest = ""
        self.page = f"https://github.com/{REPO}/releases/latest"
        self.error = ""
        self._asset: dict | None = None

    # ------------------------------------------------------------ checking
    def start(self) -> None:
        threading.Thread(target=self._loop, daemon=True, name="updater").start()

    def _loop(self) -> None:
        while True:
            self.check()
            time.sleep(EVERY)

    def check(self) -> None:
        if self.status == "downloading":
            return
        try:
            tag = latest_tag()
        except Exception:
            return                      # offline: try again next minute, quietly
        if not tag or version_tuple(tag) <= version_tuple(__version__):
            return
        if self.status == "available" and version_tuple(tag) == version_tuple(self.latest):
            return                      # already showing this one
        try:
            req = urllib.request.Request(API, headers={"Accept": "application/vnd.github+json",
                                                       "User-Agent": f"AspirantsRecord/{__version__}"})
            with urllib.request.urlopen(req, timeout=15) as r:
                rel = json.load(r)
        except Exception:
            return
        tag = rel.get("tag_name", "")
        asset = next((a for a in rel.get("assets", []) if a.get("name") == ASSET), None)
        if not tag or not asset or version_tuple(tag) <= version_tuple(__version__):
            return                      # e.g. the release is still being built: next minute
        self.latest, self._asset = tag.lstrip("vV"), asset
        self.page = rel.get("html_url") or self.page
        self.status = "available"

    # ------------------------------------------------------------ installing
    def install(self) -> None:
        if self.status == "error":
            webbrowser.open(self.page)  # let them grab it by hand
            return
        if self.status != "available":
            return
        if not getattr(sys, "frozen", False):
            webbrowser.open(self.page)  # running from source: nothing to swap
            return
        self.status = "downloading"
        threading.Thread(target=self._install, daemon=True, name="updater-install").start()

    def _install(self) -> None:
        exe = Path(sys.executable)
        new = exe.with_name(exe.stem + ".new.exe")
        try:
            a = self._asset
            req = urllib.request.Request(a["browser_download_url"],
                                         headers={"User-Agent": f"AspirantsRecord/{__version__}"})
            h = hashlib.sha256()
            with urllib.request.urlopen(req, timeout=60) as r, open(new, "wb") as f:
                while chunk := r.read(1 << 20):
                    f.write(chunk)
                    h.update(chunk)
            if new.stat().st_size != a.get("size", -1):
                raise ValueError("download was incomplete")
            digest = a.get("digest") or ""          # "sha256:<hex>" on newer GitHub releases
            if digest.startswith("sha256:") and digest[7:].lower() != h.hexdigest():
                raise ValueError("download didn't match the release")
        except PermissionError:
            return self._fail(new, "Can't write next to the app. Move it to a folder you own.")
        except Exception as e:
            return self._fail(new, f"Update failed: {e}")

        # The .bat keeps retrying the move until this app has fully closed and released the file.
        bat = Path(tempfile.gettempdir()) / "aspirants_record_update.bat"
        bat.write_text(
            "@echo off\r\n"
            "set n=0\r\n"
            ":retry\r\n"
            f'move /y "{new}" "{exe}" >nul 2>&1 && goto done\r\n'
            "set /a n+=1\r\n"
            "if %n% geq 60 goto done\r\n"
            "ping -n 2 127.0.0.1 >nul\r\n"
            "goto retry\r\n"
            ":done\r\n"
            f'start "" "{exe}"\r\n'
            'del "%~f0"\r\n', encoding="utf-8")
        env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")   # the new exe unpacks fresh
        # CREATE_NO_WINDOW gives cmd (and the ping/move it runs) a hidden console, so no terminal
        # window flashes up. (DETACHED_PROCESS would make each of those open a visible one.)
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        si = None
        if hasattr(subprocess, "STARTUPINFO"):
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = 0                       # SW_HIDE
        subprocess.Popen(["cmd", "/c", str(bat)], env=env, creationflags=flags, startupinfo=si, close_fds=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.on_quit()

    def _fail(self, new: Path, msg: str) -> None:
        try:
            new.unlink(missing_ok=True)
        except OSError:
            pass
        self.error, self.status = msg, "error"
