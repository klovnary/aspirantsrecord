"""SQLite storage. One file in the app's data folder; nothing is ever written to the game folder."""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta   (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS runs   (id TEXT PRIMARY KEY, character TEXT, char_class TEXT, level INTEGER,
                                   status TEXT, started TEXT, finished TEXT, total_s REAL,
                                   loading_s REAL, paused_s REAL, deaths INTEGER);
CREATE TABLE IF NOT EXISTS visits (run_id TEXT, seq INTEGER, area_id TEXT, name TEXT, act TEXT,
                                   area_level INTEGER, arrived TEXT, left_at TEXT, loading_s REAL,
                                   elapsed_at_arrival REAL, PRIMARY KEY (run_id, seq));
CREATE TABLE IF NOT EXISTS maps   (key TEXT, start TEXT, character TEXT, area_id TEXT, name TEXT, level INTEGER,
                                   seconds REAL, deaths INTEGER, entries INTEGER, data TEXT, PRIMARY KEY (key, start));
CREATE TABLE IF NOT EXISTS deaths (character TEXT, ts TEXT, area_id TEXT, PRIMARY KEY (character, ts));
"""


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(SCHEMA)
        self.lock = threading.Lock()

    # ---- meta (log offset, live-run cache)
    def get(self, key: str, default=None):
        with self.lock:
            row = self.db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def put(self, key: str, value) -> None:
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (key, json.dumps(value)))

    def commit(self) -> None:
        with self.lock:
            self.db.commit()

    # ---- deaths (primary key makes re-reading the log harmless)
    def reset_for_reread(self) -> None:
        """Forget everything worked out from the log, so it's read again from the top.
        Used when an update changes how the log is understood. Settings are untouched."""
        with self.lock:
            for t in ("runs", "visits", "deaths", "maps"):
                self.db.execute(f"DELETE FROM {t}")
            self.db.execute("DELETE FROM meta WHERE key IN ('offset','live_run','current_char','death_adjust','last_event','last_level')")
            self.db.commit()

    def save_map(self, m) -> None:
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO maps VALUES (?,?,?,?,?,?,?,?,?,?)",
                            (m.key, m.start.isoformat(), m.character, m.area_id, m.name, m.level,
                             m.seconds, m.deaths, m.entries, json.dumps(m.to_dict())))

    def recent_maps(self, limit: int = 200) -> list[dict]:
        with self.lock:
            rows = self.db.execute("SELECT data FROM maps ORDER BY start DESC LIMIT ?", (limit,)).fetchall()
        return [json.loads(r[0]) for r in reversed(rows)]

    def add_death(self, character: str, ts: datetime, area_id: str) -> None:
        with self.lock:
            self.db.execute("INSERT OR IGNORE INTO deaths VALUES (?,?,?)", (character, ts.isoformat(), area_id))

    def death_counts(self) -> dict[str, int]:
        with self.lock:
            return dict(self.db.execute("SELECT character, COUNT(*) FROM deaths GROUP BY character").fetchall())

    # ---- runs
    def save_run(self, r) -> None:
        end = r.end or datetime.now()
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                            (r.id, r.character, r.char_class, r.level, r.status, r.start.isoformat(),
                             r.end.isoformat() if r.end else None, r.elapsed(end), r.loading(), r.paused, r.deaths))
            self.db.execute("DELETE FROM visits WHERE run_id=?", (r.id,))
            self.db.executemany("INSERT INTO visits VALUES (?,?,?,?,?,?,?,?,?,?)", [
                (r.id, i, v.area_id, v.name, v.act, v.area_level, v.arrived.isoformat(),
                 v.left.isoformat() if v.left else None, v.loading, v.elapsed_at_arrival)
                for i, v in enumerate(r.visits)])

    def last_complete_run(self):
        from .engine import Run, Visit
        with self.lock:
            row = self.db.execute("SELECT id, character, char_class, level, status, started, finished, paused_s, deaths "
                                  "FROM runs WHERE status='complete' "
                                  # only full 1.0 campaigns (Acts I–VI) are fair comparisons;
                                  # early-access ones were Acts I–III plus interludes
                                  "AND EXISTS (SELECT 1 FROM visits v WHERE v.run_id = runs.id AND v.act = 'VI') "
                                  "ORDER BY finished DESC LIMIT 1").fetchone()
            if not row:
                return None
            vis = self.db.execute("SELECT area_id, name, act, area_level, arrived, left_at, loading_s, elapsed_at_arrival "
                                  "FROM visits WHERE run_id=? ORDER BY seq", (row[0],)).fetchall()
        p = lambda s: datetime.fromisoformat(s) if s else None
        r = Run(id=row[0], start=p(row[5]), character=row[1], char_class=row[2], level=row[3] or 1,
                status=row[4], end=p(row[6]), paused=row[7] or 0.0, deaths=row[8] or 0)
        r.visits = [Visit(area_id=a, name=n, act=act, area_level=lv, arrived=p(ar), left=p(lf),
                          loading=ld or 0.0, elapsed_at_arrival=ea or 0.0) for a, n, act, lv, ar, lf, ld, ea in vis]
        return r

    def run_count(self) -> int:
        with self.lock:
            return self.db.execute("SELECT COUNT(*) FROM runs WHERE status='complete'").fetchone()[0]
