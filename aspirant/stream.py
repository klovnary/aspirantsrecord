"""Stream data for Circus Entertainment Stream Gear, which draws the stream card.

  GET /stream/data?layout=card|strip&recent=0..5
  -> {"html", "deaths", "toasts", "character", "v"}

html is the same card the tracker shows (card_html / strip_html, styled by CARD_CSS's kc-* classes).
Only what's already on the tracker is in it: no chat, no account names.
"""
from __future__ import annotations

import itertools
import threading
import time
from datetime import datetime

from . import __version__
from .ui.card import card_data, card_html, strip_html


class StreamFeed:
    """Builds the overlay's card, plus short pop-ups for moments viewers care about
    (new map, level up). Shared by every open overlay."""

    def __init__(self, ctx):
        self.ctx = ctx
        self.lock = threading.Lock()
        self.ids = itertools.count(1)
        self.toasts: list[dict] = []           # newest last
        self.seen: dict = {}                    # what the last poll saw, to spot changes
        self.deaths: dict = {}                  # caption state (same rules as the tracker)

    def _toast(self, text: str, kind: str) -> None:
        self.toasts.append({"id": next(self.ids), "text": text, "kind": kind, "at": time.time()})
        del self.toasts[:-10]

    def data(self, layout: str = "card", recent: int | None = None) -> dict:
        from .ui.pages import _death_tick       # same caption picking as the tracker
        ctx = self.ctx
        if recent is None:
            recent = int(ctx.settings["stream_recent"])
        recent = max(0, min(5, recent))
        snap = ctx.engine.snapshot(datetime.now(), ctx.game_running())
        run, maps = snap["run"], snap.get("maps")
        with self.lock:
            _death_tick(ctx, self.deaths, snap["deaths"])
            d = card_data(snap, self.deaths.get("caption", ""), recent=recent,
                          flash_until=self.deaths.get("flash", 0))
            # pop-ups: a new map, a level-up (not on the first poll)
            key = (maps["cur"]["name"], maps["cur"]["start"]) if maps else None
            live = bool(run and run["status"] == "live")
            level = run["level"] if run else None
            if self.seen:
                if maps and maps["in_map"] and key != self.seen.get("map"):
                    self._toast(f'New map · {maps["cur"]["name"]} {maps["cur"]["tier"]}', "map")
                if live and level and self.seen.get("level") and level > self.seen["level"]:
                    self._toast(f"Level {level}", "level")
            self.seen = {"map": key, "level": level}
            toasts = [t for t in self.toasts if time.time() - t["at"] < 8]
        html = strip_html(d, recent_rows=min(2, recent)) if layout == "strip" else card_html(d, deaths=True)
        return {"html": html, "deaths": snap["deaths"], "toasts": toasts,
                "character": ctx.engine.current_char or "", "v": __version__}
