"""Aspirant's Record: Campaign Tracker + Death Counter.

Run:  python -m aspirant            (opens the Campaign Tracker window)
      python -m aspirant --browser  (no app window: prints a link to open in your browser)
"""
from __future__ import annotations

import os
import socket
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from nicegui import app as ng_app, ui

from .config import Settings, data_dir, find_client_txt
from .engine import Engine, Run
from .store import Store
from .updater import Updater
from .ui.pages import deaths_page, launcher_page, tracker_page
from .watcher import LogWatcher
from .windows import Windows

# Bump when an update changes how the log is read: the next start re-reads Client.txt from the
# top (about 10 s) so earlier sessions get the new rules too.
ENGINE_REV = 11
GAME_EXES = {"pathofexile.exe", "pathofexile_x64.exe", "pathofexilesteam.exe", "pathofexile_x64steam.exe"}
ASSETS = Path(__file__).parent / "assets"
ART_DIR = data_dir() / "art"          # your own key art goes here (GGG's art isn't shipped with the app)
ART_NAMES = ("launcher.jpg", "launcher.jpeg", "launcher.png", "launcher.webp")


class Context:
    def __init__(self):
        self.settings = Settings()
        self.store = Store(data_dir() / "record.sqlite")
        if self.store.get("engine_rev") != ENGINE_REV:
            self.store.reset_for_reread()
            self.store.put("engine_rev", ENGINE_REV)
            self.store.commit()
        self.engine = Engine(self.store)
        self.watcher: LogWatcher | None = None
        self.windows: Windows | None = None
        self.deaths_clients = 0
        self.updater: Updater | None = None
        self.base = ""
        self._game = (0.0, False)
        self._restore()

    def _restore(self) -> None:
        """Pick up where the last session stopped, so only new log lines are read."""
        e, s = self.engine, self.store
        e.deaths = s.death_counts()
        e.current_char = s.get("current_char")
        e.death_adjust = s.get("death_adjust") or {}
        for name, n in e.death_adjust.items():
            e.deaths[name] = e.deaths.get(name, 0) + n
        if s.get("last_event"):
            e.last_event = datetime.fromisoformat(s.get("last_event"))
        from .engine import MapRun
        e.maps = [MapRun.from_dict(d) for d in s.recent_maps()]
        e.map_cur = e.maps[-1] if e.maps else None
        if e.map_cur and e.map_cur.in_since and e.last_event:
            e._leave_map(e.last_event)          # the app was closed while in a map
        e._last_level = {k: datetime.fromisoformat(v) for k, v in (s.get("last_level") or {}).items()}
        last = s.last_complete_run()
        if last:
            e.latest_complete = e.summary(last)
        live = s.get("live_run")
        if live:
            e.run = Run.from_dict(live)
            e.last_run = e.latest_complete
        elif last:
            e.last_run = e.latest_complete

    def launcher_art(self) -> str:
        """URL of the launcher art if you've dropped an image into the art folder, else ''."""
        for n in ART_NAMES:
            f = ART_DIR / n
            if f.exists():
                return f"/art/{n}?v={int(f.stat().st_mtime)}"
        return ""

    def open_data_folder(self) -> None:
        folder = str(data_dir())
        try:
            if sys.platform == "win32":
                os.startfile(folder)
            else:
                import webbrowser
                webbrowser.open("file://" + folder)
        except OSError:
            pass

    def game_running(self) -> bool:
        """Is PoE2 open? Checked every few seconds; if psutil is missing, guess from recent log lines."""
        now = time.monotonic()
        if now - self._game[0] < 3:
            return self._game[1]
        running = False
        try:
            import psutil
            running = any((p.info.get("name") or "").lower() in GAME_EXES for p in psutil.process_iter(["name"]))
        except Exception:
            last = self.engine.last_event
            running = bool(last and (datetime.now() - last).total_seconds() < 600)
        self._game = (now, running)
        return running

    def write_deaths_txt(self, *_):
        if not self.settings["deaths_txt"] or (self.watcher and not self.watcher.caught_up):
            return
        try:
            (data_dir() / "deaths.txt").write_text(str(self.engine.deaths.get(self.engine.current_char or "", 0)),
                                                   encoding="utf-8")
        except OSError:
            pass


def free_port(preferred: int = 0) -> int:
    """The preferred port if it's free (so stream links stay the same), else any free one."""
    for p in (preferred, 0) if preferred else (0,):
        try:
            with socket.socket() as s:
                s.bind(("127.0.0.1", p))
                return s.getsockname()[1]
        except OSError:
            continue
    return 0


def take_over(port: int) -> None:
    """One copy at a time: close any older AspirantsRecord.exe (but not our own one-file launcher
    parent or children), then wait for its overlay port to free, so OBS never talks to a stale copy."""
    if not getattr(sys, "frozen", False):
        return                                    # running from source: python.exe is shared, leave it
    try:
        import psutil
    except Exception:
        return
    me = psutil.Process()
    ours = {me.pid} | {p.pid for p in me.parents()} | {c.pid for c in me.children(recursive=True)}
    exe = Path(sys.executable).name.lower()
    old = [p for p in psutil.process_iter(["name"]) if (p.info.get("name") or "").lower() == exe and p.pid not in ours]
    for p in old:
        try:
            p.terminate()
        except psutil.Error:
            pass
    gone, alive = psutil.wait_procs(old, timeout=4)
    for p in alive:
        try:
            p.kill()
        except psutil.Error:
            pass
    if old and port:
        for _ in range(50):                        # up to ~5 s for Windows to release the port
            if free_port(port) == port:
                break
            time.sleep(0.1)


def main() -> None:
    hidden = "--hidden" in sys.argv
    preferred = 0
    try:
        preferred = int(Settings().data.get("port") or 0)
    except Exception:
        pass
    take_over(preferred)
    ctx = Context()
    log = find_client_txt(ctx.settings)
    if log:
        ctx.watcher = LogWatcher(log, ctx.engine, ctx.store)
        ctx.engine.on_death.append(ctx.write_deaths_txt)
        ctx.watcher.start()

    def quit_for_update():
        # Come back exactly where you were: the same windows reopen after the swap.
        if ctx.windows:
            ctx.settings["resume"] = ctx.windows.open_windows()
            ctx.settings.save()
        if ctx.watcher:
            ctx.watcher.stop()
            time.sleep(0.5)             # let the reader finish its current batch
        ctx.store.commit()
        os._exit(0)

    if ctx.settings["check_updates"]:
        ctx.updater = Updater(quit_for_update)
        ctx.updater.start()

    ng_app.add_static_files("/fonts", ASSETS / "fonts")
    ART_DIR.mkdir(parents=True, exist_ok=True)
    ng_app.add_static_files("/art", ART_DIR)

    @ui.page("/launcher", title="Aspirant's Record")
    def _launcher():
        launcher_page(ctx)

    @ui.page("/tracker", title="Campaign Tracker")
    def _tracker():
        tracker_page(ctx)

    @ui.page("/main", title="Aspirant's Record")
    def _main():
        from .mainapp.shell import main_page
        main_page(ctx)

    @ui.page("/deaths", title="Death Counter")
    async def _deaths(client):
        ctx.deaths_clients += 1
        client.on_disconnect(lambda: setattr(ctx, "deaths_clients", max(0, ctx.deaths_clients - 1)))
        deaths_page(ctx)
        ctx.write_deaths_txt()

    want = int(ctx.settings["port"] or 0)
    port = free_port(want)
    ctx.port_warning = ""
    if want and port != want:
        ctx.port_warning = (f"Port {want} is taken by another program, so the stream overlay is on port {port} "
                            f"this time. Update the OBS Browser Source links, or close that program and restart.")
    api = FastAPI()

    # Stream overlay for an OBS Browser Source (plain page + JSON, no NiceGUI connection).
    from fastapi.responses import HTMLResponse, JSONResponse
    from .stream import STREAM_HTML, StreamFeed
    feed = StreamFeed(ctx)
    api.add_api_route("/stream", lambda: HTMLResponse(STREAM_HTML, headers={"Cache-Control": "no-store"}), methods=["GET"])
    def stream_data(layout: str = "card", recent: int | None = None):
        return JSONResponse(feed.data(layout, recent))
    api.add_api_route("/stream/data", stream_data, methods=["GET"])

    def hello():
        """Status for Circus Entertainment Stream Gear: who we are and which overlays we offer."""
        from . import __version__
        b = f"http://127.0.0.1:{port}"
        return JSONResponse({
            "app": "Aspirant's Record", "version": __version__, "game_running": ctx.game_running(),
            "overlays": [
                {"name": "Stream card", "url": f"{b}/stream", "width": 400, "height": 380},
                {"name": "Stream strip", "url": f"{b}/stream?layout=strip", "width": 880, "height": 120},
            ]}, headers={"Cache-Control": "no-store"})
    api.add_api_route("/hello", hello, methods=["GET"])

    ui.run_with(api, title="Aspirant's Record", favicon=ASSETS / "icon.png", dark=True, show_welcome_message=False, reconnect_timeout=10)
    from .guard import LocalOnly
    server = uvicorn.Server(uvicorn.Config(LocalOnly(api, port), host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True, name="ui-server").start()
    while not server.started:
        time.sleep(0.05)

    from .shortcut import ensure
    ensure(ctx.settings)
    base = f"http://127.0.0.1:{port}"
    ctx.base = base
    ctx.windows = Windows(ctx, base)
    if "--browser" in sys.argv:
        print(f"Launcher:         {base}/launcher\nCampaign Tracker: {base}/tracker\n"
              f"Death Counter:    {base}/deaths\nStream overlay:   {base}/stream  (or ?layout=strip)\nCtrl+C to quit.")
        ctx.windows.webview = None
        threading.Event().wait()
    else:
        if ctx.settings["close_to_tray"] or hidden:
            from .tray import Tray
            tray = Tray(ctx)
            if tray.start():
                ctx.windows.tray = tray
                if ctx.port_warning:
                    tray.notify(ctx.port_warning)
        if ctx.port_warning or not ctx.windows.tray:
            hidden = False                           # never hide a warning (or hide with no tray to come back)
        ctx.windows.run_main_loop(hidden=hidden)
    if ctx.watcher:
        ctx.watcher.stop()
    ctx.store.commit()


if __name__ == "__main__":
    main()
