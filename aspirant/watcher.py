"""Reads Client.txt from where we left off, then keeps following it. Read-only, always."""
from __future__ import annotations

import threading
import time
from pathlib import Path

from .parser import parse_line


class LogWatcher(threading.Thread):
    def __init__(self, path: Path, engine, store, poll: float = 0.5):
        super().__init__(daemon=True, name="log-watcher")
        self.path, self.engine, self.store, self.poll = path, engine, store, poll
        self.offset = store.get("offset", 0) if store.get("log_path") == str(path) else 0
        self.backfill_total = 0
        self.backfill_done = 0
        self.caught_up = False
        self._stop = threading.Event()

    def stop(self) -> None:
        self._stop.set()

    @property
    def progress(self) -> float:
        if self.caught_up or not self.backfill_total:
            return 1.0
        return min(1.0, self.backfill_done / self.backfill_total)

    def run(self) -> None:
        while not self._stop.is_set():
            try:
                self._read_new()
            except OSError:
                pass                                  # file busy or missing for a moment: try again
            if not self.caught_up:
                self.caught_up = True
                self.engine.version += 1
            self._stop.wait(self.poll)

    def _read_new(self) -> None:
        size = self.path.stat().st_size
        if size < self.offset:                        # the log was cleared: start over
            self.offset = 0
        if size == self.offset:
            return
        if not self.caught_up:
            self.backfill_total = size - self.offset
        start = self.offset
        batch = 0
        # Binary mode so offsets are exact bytes; decode each line forgivingly.
        with open(self.path, "rb") as f:
            f.seek(self.offset)
            for raw in f:
                if not raw.endswith(b"\n"):
                    break                             # half-written line: pick it up next time
                self.offset += len(raw)
                ev = parse_line(raw.decode("utf-8", errors="replace"))
                if ev:
                    self.engine.feed(ev)
                batch += 1
                if batch % 20000 == 0:
                    self.backfill_done = self.offset - start
                    self._save()
        self.backfill_done = self.offset - start
        self._save()

    def _save(self) -> None:
        s, e = self.store, self.engine
        with e.lock:
            s.put("log_path", str(self.path))
            s.put("offset", self.offset)
            s.put("live_run", e.run.to_dict() if e.run and e.run.status == "live" else None)
            s.put("current_char", e.current_char)
            # When the last line was read. Without it, a game closed while the app was closed
            # would count as campaign time on the next start.
            s.put("last_event", e.last_event.isoformat() if e.last_event else None)
            s.put("last_level", {k: v.isoformat() for k, v in e._last_level.items()})
        s.commit()
