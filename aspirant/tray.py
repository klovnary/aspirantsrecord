"""System tray icon, so closing the launcher hides the app instead of quitting it.

The overlay server, Client.txt tracking and everything else keep running, so OBS Browser
Sources keep working. Quit (in the tray menu) is the only way to fully exit.
"""
from __future__ import annotations

import os
import threading
from pathlib import Path

ICON = Path(__file__).parent / "assets" / "icon.png"
HINT = "Still running here, so your OBS overlays keep working. Right-click to quit."


class Tray:
    def __init__(self, ctx):
        self.ctx = ctx
        self.icon = None
        self.quitting = False
        self._hinted = False

    def start(self) -> bool:
        try:
            import pystray
            from PIL import Image
        except Exception as exc:          # no tray: closing quits, like before
            print(f"No tray icon ({exc}).")
            return False
        w = self.ctx.windows
        item = pystray.MenuItem
        menu = pystray.Menu(
            item("Open Aspirant's Record", lambda: w.show_launcher(), default=True),   # default = double-click
            item("Main App", lambda: w.open_main()),
            item("Campaign Tracker", lambda: w.open_tracker()),
            item("Death Counter", lambda: w.open_deaths()),
            pystray.Menu.SEPARATOR,
            item("Settings", lambda: self.ctx.open_data_folder()),
            item("Quit", lambda: self.quit()),
        )
        self.icon = pystray.Icon("AspirantsRecord", Image.open(ICON), "Aspirant's Record", menu)
        self.icon.run_detached()
        return True

    def hinted(self) -> None:
        """One-time balloon the first time the app goes to the tray."""
        if self._hinted or not self.icon or self.ctx.store.get("tray_hint_shown"):
            return
        self._hinted = True
        self.ctx.store.put("tray_hint_shown", True)
        try:
            self.icon.notify(HINT, "Aspirant's Record")
        except Exception:
            pass

    def notify(self, text: str) -> None:
        try:
            self.icon and self.icon.notify(text, "Aspirant's Record")
        except Exception:
            pass

    def quit(self) -> None:
        self.quitting = True
        threading.Timer(1.5, lambda: os._exit(0)).start()      # safety net if a window hangs
        ctx = self.ctx
        try:
            if ctx.watcher:
                ctx.watcher.stop()
            ctx.store.commit()
        except Exception:
            pass
        for win in ctx.windows.all():
            try:
                win.destroy()
            except Exception:
                pass
        try:
            self.icon and self.icon.stop()
        except Exception:
            pass
