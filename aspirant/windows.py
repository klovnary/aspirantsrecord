"""Desktop windows for the pages. Uses pywebview (a real app window). If pywebview can't start,
it falls back to Microsoft Edge's app mode (a chromeless window), then to the default browser."""
from __future__ import annotations

import shutil
import subprocess
import sys
import threading
from pathlib import Path
import webbrowser


ICON = Path(__file__).parent / "assets" / "icon.ico"


def ui_navigate(path: str) -> None:
    """Browser fallback: swap the page in the same tab."""
    from nicegui import ui
    ui.navigate.to(path)


class Windows:
    def __init__(self, ctx, base_url: str):
        self.ctx, self.base = ctx, base_url
        self.webview = None
        self.tracker = None
        self.deaths = None
        self.launcher = None
        self.main = None
        self.tray = None            # set by main() when "Close to the tray" is on
        try:
            import webview  # noqa: F401
            self.webview = webview
        except Exception:
            self.webview = None

    # deaths_open comes from the page itself (a client connected to /deaths), so it is right
    # whichever kind of window is showing it.
    @property
    def deaths_open(self) -> bool:
        return self.ctx.deaths_clients > 0

    # ------------------------------------------------------------ pywebview
    def _make(self, name: str, title: str, path: str, min_size):
        geo = self.ctx.settings[name]
        w = self.webview.create_window(
            title, self.base + path, width=geo["width"], height=geo["height"], x=geo["x"], y=geo["y"],
            resizable=True, min_size=min_size, on_top=self.ctx.settings["keep_on_top"],
            background_color="#0c0a08", text_select=False, focus=False)

        def remember_size(width, height):
            geo["width"], geo["height"] = width, height
            self.ctx.settings.save()

        def remember_pos(x, y):
            geo["x"], geo["y"] = x, y
            self.ctx.settings.save()

        w.events.resized += remember_size
        w.events.moved += remember_pos
        return w

    def all(self) -> list:
        return [w for w in (self.tracker, self.deaths, self.main, self.launcher) if w]

    def _no_taskbar(self, w) -> None:
        """Small always-on-top windows get no taskbar button (Windows only); the tray reaches them."""
        import sys
        if sys.platform != "win32":
            return

        def apply():
            try:
                from System import Action
                form = w.native
                form.BeginInvoke(Action(lambda: setattr(form, "ShowInTaskbar", False)))
            except Exception as exc:
                print(f"Couldn't hide the taskbar button ({exc}).")
        w.events.shown += apply

    def _visible(self) -> bool:
        return any(w for w in (self.tracker, self.deaths, self.main)) or getattr(self, "_launcher_shown", False)

    def open_windows(self) -> list[str]:
        """Which main windows are open, so an update can reopen the same ones."""
        launcher = self.launcher if getattr(self, "_launcher_shown", True) else None
        return [n for n, w in (("tracker", self.tracker), ("launcher", launcher), ("main", self.main)) if w] or ["tracker"]

    def run_main_loop(self, hidden: bool = False) -> None:
        """Opens the launcher (or the tracker, with "Auto-open my pick", or whatever was open before an
        update). Blocks until every window is closed."""
        resume = self.ctx.settings.data.pop("resume", None)
        if resume is not None:
            self.ctx.settings.save()
        want = resume or (["tracker"] if self.ctx.settings["auto_open"] else ["launcher"])
        if hidden:
            want = []
        direct = "tracker" in want
        if self.webview:
            try:
                if "tracker" in want:
                    self._open_tracker_window()
                # With the tray, the launcher always exists (hidden if not wanted): it keeps
                # webview.start() running when every other window is closed.
                if "launcher" in want or self.tray:
                    self._open_launcher_window(hidden="launcher" not in want)
                if "main" in want:
                    self._open_main_window()
                self.webview.start(private_mode=False, icon=str(ICON))
                return
            except Exception as exc:   # e.g. WebView2 runtime missing
                print(f"pywebview could not start ({exc}); using a browser window instead.")
                self.webview = None
        self._browser("/tracker" if direct else "/launcher", self.ctx.settings["tracker"])
        threading.Event().wait()       # keep the server alive; Ctrl+C to quit

    def _open_launcher_window(self, hidden: bool = False) -> None:
        self.launcher = self.webview.create_window(
            "Aspirant's Record", self.base + "/launcher", width=640, height=440, resizable=False,
            background_color="#0c0a08", text_select=False, hidden=hidden)
        self._launcher_shown = not hidden
        self.launcher.events.closed += lambda: setattr(self, "launcher", None)
        if self.tray:
            def closing():
                if self.tray.quitting:
                    return True
                self.launcher.hide()            # X, Alt+F4 or the taskbar: off to the tray
                self._launcher_shown = False
                if not self._visible():
                    self.tray.hinted()
                return False
            self.launcher.events.closing += closing

    def _open_tracker_window(self) -> None:
        self.tracker = self._make("tracker", "Campaign Tracker · Aspirant's Record", "/tracker", (300, 200))
        self.tracker.events.closed += self._tracker_closed
        self._no_taskbar(self.tracker)
        if self.ctx.settings["deaths_mode"] == "window" and not self.deaths:
            threading.Timer(1.0, self.open_deaths).start()

    def _open_main_window(self) -> None:
        self.main = self._make("main", "Aspirant's Record", "/main", (720, 560))
        def closed():
            self.main = None
            if self.tray and not self._visible():
                self.tray.hinted()
        self.main.events.closed += closed

    def _tracker_closed(self) -> None:
        self.tracker = None
        if self.tray and not self._visible():
            self.tray.hinted()
        if self.deaths and not self.launcher:
            try:
                self.deaths.destroy()
            except Exception:
                pass

    # ------------------------------------------------------------ actions from the pages
    def open_tracker(self) -> None:
        """Launcher → Campaign Tracker. The launcher stays open beside it."""
        if not self.webview:
            ui_navigate("/tracker")
            return
        if self.tracker:
            self.focus_tracker()
        else:
            self._open_tracker_window()

    def open_main(self) -> None:
        """Launcher → Main App. Opens beside whatever is already open."""
        if not self.webview:
            ui_navigate("/main")
            return
        if self.main:
            self._bring_up(self.main)
        else:
            self._open_main_window()

    def show_launcher(self) -> None:
        """Tracker's home button → bring the launcher up (opening it again if it was closed).
        The tracker stays where it is."""
        if not self.webview:
            ui_navigate("/launcher")
            return
        if self.launcher:
            self._launcher_shown = True
            self._bring_up(self.launcher)
        else:
            self._open_launcher_window()

    @staticmethod
    def _bring_up(w) -> None:
        """Restore a minimised window and lift it in front of the others for a moment."""
        try:
            w.restore()
            w.show()
            was = w.on_top
            w.on_top = True
            if not was:
                threading.Timer(0.3, lambda: setattr(w, "on_top", False)).start()
        except Exception:
            pass

    def _set_mode(self, mode: str) -> None:
        self.ctx.settings["deaths_mode"] = mode
        self.ctx.settings["deaths"]["open"] = mode == "window"
        self.ctx.settings.save()

    def open_deaths(self) -> None:
        """Pop the Death Counter out into its own window (the tracker drops its panel)."""
        self._set_mode("window")
        if self.webview:
            if self.deaths:
                return
            self.deaths = self._make("deaths", "Death Counter · Aspirant's Record", "/deaths", (260, 150))
            self._no_taskbar(self.deaths)

            def closed():
                self.deaths = None
                if self.ctx.settings["deaths_mode"] == "window":
                    self._set_mode("attached")      # closing the window puts it back in the tracker

            self.deaths.events.closed += closed
        else:
            self._browser("/deaths", self.ctx.settings["deaths"])

    def attach_deaths(self) -> None:
        """Window → back inside the Campaign Tracker."""
        self._set_mode("attached")
        if self.webview and self.deaths:
            w, self.deaths = self.deaths, None
            threading.Timer(0.2, w.destroy).start()

    def toggle_deaths(self) -> None:
        """The tracker's Deaths button: show or hide the counter (wherever it lives)."""
        mode = self.ctx.settings["deaths_mode"]
        if mode == "window" or self.deaths:
            self._set_mode("off")
            if self.webview and self.deaths:
                w, self.deaths = self.deaths, None
                threading.Timer(0.2, w.destroy).start()
        elif mode == "attached":
            self._set_mode("off")
        else:
            self._set_mode("attached")

    def focus_tracker(self) -> None:
        if self.webview and not self.tracker:
            self.open_tracker()
            return
        if self.tracker:
            self._bring_up(self.tracker)

    def set_on_top(self, value: bool) -> None:
        self.ctx.settings["keep_on_top"] = value
        for w in (self.tracker, self.deaths):
            if w:
                try:
                    w.on_top = value
                except Exception:
                    pass

    # ------------------------------------------------------------ fallback
    def _browser(self, path: str, geo: dict) -> None:
        url = self.base + path
        edge = shutil.which("msedge") or (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
                                          if sys.platform == "win32" else None)
        if edge:
            try:
                subprocess.Popen([edge, f"--app={url}", f"--window-size={geo['width']},{geo['height']}"])
                return
            except OSError:
                pass
        webbrowser.open(url)
