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
CREATE TABLE IF NOT EXISTS levels (character TEXT, class TEXT, level INTEGER, ts TEXT, PRIMARY KEY (character, level, ts));
CREATE TABLE IF NOT EXISTS stints (start TEXT, area_id TEXT, name TEXT, kind TEXT, character TEXT, seconds REAL,
                                   PRIMARY KEY (start, area_id));
CREATE TABLE IF NOT EXISTS rewards (character TEXT, ts TEXT, kind TEXT, text TEXT, area_id TEXT, area_name TEXT,
                                   PRIMARY KEY (ts, kind, text));
CREATE INDEX IF NOT EXISTS stints_char ON stints (character, start);
"""


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(SCHEMA)
        for sql in ("ALTER TABLE deaths ADD COLUMN area_name TEXT",      # older files: where each death happened
                    "ALTER TABLE stints ADD COLUMN level INTEGER"):       # and each zone's area level
            try:
                self.db.execute(sql)
            except sqlite3.OperationalError:
                pass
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
            for t in ("runs", "visits", "deaths", "maps", "levels", "stints", "rewards"):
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

    def add_death(self, character: str, ts: datetime, area_id: str, area_name: str = "") -> None:
        with self.lock:
            self.db.execute("INSERT OR IGNORE INTO deaths (character, ts, area_id, area_name) VALUES (?,?,?,?)",
                            (character, ts.isoformat(), area_id, area_name))

    def add_level(self, character: str, char_class: str, level: int, ts: datetime) -> None:
        with self.lock:
            self.db.execute("INSERT OR IGNORE INTO levels VALUES (?,?,?,?)", (character, char_class, level, ts.isoformat()))

    def add_stint(self, start: datetime, area_id: str, name: str, kind: str, character: str | None, seconds: float,
                  level: int = 0) -> None:
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO stints (start, area_id, name, kind, character, seconds, level) "
                            "VALUES (?,?,?,?,?,?,?)", (start.isoformat(), area_id, name, kind, character, seconds, level))

    def add_reward(self, character: str | None, ts: datetime, kind: str, text: str, area_id: str, area_name: str) -> None:
        with self.lock:
            self.db.execute("INSERT OR REPLACE INTO rewards VALUES (?,?,?,?,?,?)",
                            (character, ts.isoformat(), kind, text, area_id, area_name))

    def recredit(self, since: datetime, old: str, new: str) -> None:
        """Time and maps since a login were credited to the character played before it; a level-up
        just showed it was another one. Client.txt doesn't say who you log in as."""
        with self.lock:
            for table, col in (("stints", "start"), ("maps", "start"), ("rewards", "ts")):
                self.db.execute(f"UPDATE {table} SET character=? WHERE character=? AND {col}>=?",
                                (new, old, since.isoformat()))

    def query(self, sql: str, args: tuple = ()) -> list[tuple]:
        """Read-only queries for the Main App."""
        with self.lock:
            return self.db.execute(sql, args).fetchall()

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

    def runs(self) -> list[dict]:
        """Every saved campaign run, newest first (for the Main App)."""
        rows = self.query("SELECT id, character, char_class, level, status, started, finished, total_s, loading_s, deaths, "
                          "EXISTS (SELECT 1 FROM visits v WHERE v.run_id = runs.id AND v.act = 'VI') "
                          "FROM runs ORDER BY started DESC")
        return [dict(zip(("id", "character", "char_class", "level", "status", "started", "finished",
                          "total", "loading", "deaths", "full"), r)) for r in rows]

    def run_zones(self, run_id: str, total: float) -> list[dict]:
        """A run's zone visits with their time on the campaign clock (pauses and idle already left out):
        a visit lasts from its arrival to the next arrival, minus that next loading screen."""
        rows = self.query("SELECT area_id, name, act, arrived, loading_s, elapsed_at_arrival FROM visits "
                          "WHERE run_id=? ORDER BY seq", (run_id,))
        out = []
        for i, (aid, name, act, arrived, loading, at) in enumerate(rows):
            if i + 1 < len(rows):
                secs = rows[i + 1][5] - at - (rows[i + 1][4] or 0)
            else:
                secs = total - at
            out.append({"area_id": aid, "name": name, "act": act, "arrived": arrived,
                        "loading": loading or 0.0, "at": at, "seconds": max(0.0, secs)})
        return out

    def run_count(self) -> int:
        with self.lock:
            return self.db.execute("SELECT COUNT(*) FROM runs WHERE status='complete'").fetchone()[0]
