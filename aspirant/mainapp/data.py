"""Everything the Main App shows, worked out from the SQLite record (never from the game).

Results are cached and rebuilt at most every few seconds, so redrawing a page is cheap.
"""
from __future__ import annotations

import re
import threading
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from .. import areas

# Leagues can't be read from Client.txt, so they're told apart by date. Newest first.
LEAGUES = [
    ("Conquerors of Wraeclast", datetime(2026, 12, 11, 0, 0)),
    ("Early Access", datetime(2024, 12, 6, 0, 0)),
]
ALL = "All leagues"
SESSION_GAP = 30 * 60          # a break longer than this starts a new session
TEST_CHAR = 15 * 60            # characters played less than this (and below level 5) are hidden as tests


def league_of(ts: datetime | None) -> str:
    if ts is None:
        return LEAGUES[0][0]
    for name, start in LEAGUES:
        if ts >= start:
            return name
    return LEAGUES[-1][0]


def parse(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s) if s else None


_NUM = re.compile(r"^(a|an|\d+) ")
_TAG = re.compile(r"\[(?:[^|\]]*\|)?([^\]]*)\]")


def parse_reward(character, ts, kind, text, area_id, area_name) -> dict:
    """'2 Passive Skill Points' -> passive 2; '3 Breach Atlas Skill Points' -> atlas Breach 3;
    'a Genesis Tree Ring Skill Point' -> genesis Ring 1; '+10% to [Resistances|Cold Resistance]' -> bonus."""
    r = {"character": character, "ts": ts, "area_id": area_id, "area": area_name, "kind": kind, "text": text,
         "type": "key" if kind == "key" else "bonus", "group": "", "points": 0}
    if kind == "key":
        r["group"], r["points"] = text, 1
        return r
    m = _NUM.match(text)
    n = 1 if m and m.group(1) in ("a", "an") else int(m.group(1)) if m else 0
    rest = text[m.end():] if m else text
    rest = re.sub(r"Skill Points?$", "", rest).strip()
    if m and text.endswith(("Skill Point", "Skill Points")):
        r["points"] = n
        if rest == "Passive":
            r["type"] = "passive"
        elif rest == "Weapon Set Passive":
            r["type"] = "weapon"
        elif rest.startswith("Genesis Tree"):
            r["type"], r["group"] = "genesis", rest[len("Genesis Tree"):].strip() or "General"
        elif rest.endswith("Atlas"):
            r["type"], r["group"] = "atlas", rest[:-len("Atlas")].strip() or "General"
        else:
            r["type"], r["group"] = "other_points", rest
        return r
    r["text"] = _TAG.sub(lambda mm: mm.group(1), text)
    return r


def _split_reused_names(stints, levels, deaths, maps, rewards):
    """A name used again after deleting its character (level drops back to 1-3) is a new character.
    Older ones get their class added ("ReservationStacking (Mercenary)"); the newest keeps the plain name."""
    lives: dict[str, list] = {}                 # name -> [(start, class)] per character that used it
    last: dict[str, int] = {}
    for ch, cls, lv, ts in levels:
        if ch not in lives or (lv <= 3 and lv < last.get(ch, 0)):
            lives.setdefault(ch, []).append((ts, cls))
        last[ch] = lv
    reused = {n: v for n, v in lives.items() if len(v) > 1}
    if not reused:
        return stints, levels, deaths, maps, rewards, lambda name, ts: name

    labels: dict[str, list] = {}
    for n, v in reused.items():
        seen: Counter = Counter()
        out = []
        for i, (start, cls) in enumerate(v):
            seen[cls] += 1
            label = n if i == len(v) - 1 else f"{n} ({cls}{' ' + str(seen[cls]) if seen[cls] > 1 else ''})"
            out.append((start, label))
        labels[n] = out

    def who(name, ts):
        v = labels.get(name)
        if not v or ts is None:
            return name
        label = v[0][1]
        for start, lab in v:
            # zones just before the first level-up belong to the new character too
            if ts >= start - timedelta(minutes=10):
                label = lab
        return label

    stints = [(st, a, nm, k, who(ch, st), s) for st, a, nm, k, ch, s in stints]
    levels = [(who(ch, ts), cls, lv, ts) for ch, cls, lv, ts in levels]
    deaths = [(who(ch, ts), ts, a, n) for ch, ts, a, n in deaths]
    for m in maps:
        m["character"] = who(m["character"], m["start"])
    for r in rewards:
        r["character"] = who(r["character"], r["ts"])
    return stints, levels, deaths, maps, rewards, who


class Records:
    def __init__(self, ctx):
        self.ctx = ctx
        self.lock = threading.Lock()
        self._cache: dict = {}
        self._built = 0.0
        self._version = -1

    # ------------------------------------------------------------------ cache
    def _fresh(self) -> dict:
        """Rebuild when the log has moved on, at most every 3 seconds."""
        v = self.ctx.engine.version
        with self.lock:
            if v != self._version and time.time() - self._built > 3 or not self._cache:
                self._cache = self._build()
                self._built, self._version = time.time(), v
            return self._cache

    def _build(self) -> dict:
        q = self.ctx.store.query
        stints = [(parse(s), aid, name, kind, ch, secs) for s, aid, name, kind, ch, secs in
                  q("SELECT start, area_id, name, kind, character, seconds FROM stints ORDER BY start")]
        levels = [(ch, cls, lv, parse(ts)) for ch, cls, lv, ts in
                  q("SELECT character, class, level, ts FROM levels ORDER BY ts")]
        deaths = [(ch, parse(ts), aid or "", nm or "") for ch, ts, aid, nm in
                  q("SELECT character, ts, area_id, area_name FROM deaths ORDER BY ts")]
        maps = [dict(zip(("character", "start", "area_id", "name", "level", "seconds", "deaths", "entries"), r))
                for r in q("SELECT character, start, area_id, name, level, seconds, deaths, entries FROM maps ORDER BY start")]
        for m in maps:
            m["start"] = parse(m["start"])
            m["tier"] = areas.map_tier(m["area_id"], m["level"])
        rewards = [parse_reward(ch, parse(ts), kind, text, aid or "", nm or "") for ch, ts, kind, text, aid, nm in
                   q("SELECT character, ts, kind, text, area_id, area_name FROM rewards ORDER BY ts")]
        stints, levels, deaths, maps, rewards, runs_fix = _split_reused_names(stints, levels, deaths, maps, rewards)
        levels_by = {}
        for st in q("SELECT start, level FROM stints"):
            levels_by[st[0]] = st[1] or 0
        runs = self.ctx.store.runs()
        for r in runs:
            r["started"], r["finished"] = parse(r["started"]), parse(r["finished"])
            r["character"] = runs_fix(r["character"], r["started"])
        return {"stints": stints, "levels": levels, "deaths": deaths, "maps": maps, "runs": runs, "rewards": rewards,
                "trials": self._trials(stints, deaths, levels_by),
                "chars": self._characters(stints, levels, deaths, maps, runs),
                "sessions": self._sessions(stints, deaths, maps, levels)}

    def _trials(self, stints, deaths, levels_by) -> list[dict]:
        """Trial runs: back-to-back zones of the same trial (Sekhemas or Chaos) for one character."""
        out: list[dict] = []
        cur = None
        for start, aid, name, kind, ch, secs in stints:
            trial = areas.trial_of(aid) if kind == "trial" else None
            if trial and cur and cur["trial"] == trial and cur["character"] == ch \
                    and (start - cur["end"]).total_seconds() < 300:
                cur["end"] = start + timedelta(seconds=secs)
                cur["seconds"] += secs
                cur["rooms"] += 1
                cur["level"] = max(cur["level"], levels_by.get(start.isoformat(), 0))
                continue
            if trial:
                cur = {"trial": trial, "character": ch, "start": start, "end": start + timedelta(seconds=secs),
                       "seconds": secs, "rooms": 1, "name": name, "level": levels_by.get(start.isoformat(), 0)}
                out.append(cur)
            elif kind not in ("hideout", "town"):
                cur = None
        for r in out:
            r["deaths"] = sum(1 for ch, ts, a, n in deaths if ch == r["character"] and r["start"] <= ts <= r["end"])
            r["league"] = league_of(r["start"])
        return out

    # ------------------------------------------------------------------ characters
    def _characters(self, stints, levels, deaths, maps, runs) -> dict[str, dict]:
        chars: dict[str, dict] = {}
        for ch, cls, lv, ts in levels:
            c = chars.setdefault(ch, {"name": ch, "base": cls, "class": cls, "level": lv, "first": ts, "last": ts,
                                      "ascended": None, "levels": [], "played": 0.0, "kinds": Counter(),
                                      "deaths": 0, "maps": 0, "last_area": ""})
            if cls != c["class"] and c["ascended"] is None and cls != c["base"]:
                c["ascended"] = (ts, cls, lv)
            c["class"], c["level"] = cls, max(c["level"], lv)
            c["last"] = max(c["last"], ts)
            c["levels"].append((ts, lv, cls))
        for start, aid, name, kind, ch, secs in stints:
            c = chars.get(ch)
            if not c:
                continue
            c["played"] += secs
            c["kinds"][kind] += secs
            c["first"] = min(c["first"], start)
            if start >= c["last"]:
                c["last"], c["last_area"] = start, name
        for ch, ts, aid, nm in deaths:
            if ch in chars:
                chars[ch]["deaths"] += 1
        for m in maps:
            if m["character"] in chars:
                chars[m["character"]]["maps"] += 1
        adjust = self.ctx.engine.death_adjust
        for ch, n in adjust.items():
            if ch in chars:
                chars[ch]["deaths"] += n
        for c in chars.values():
            c["league"] = league_of(c["first"])
            c["test"] = c["played"] < TEST_CHAR and c["level"] < 5
            c["runs"] = [r for r in runs if r["character"] == c["name"]]
        return chars

    def _sessions(self, stints, deaths, maps, levels) -> list[dict]:
        """Play sessions: stretches of play with no break longer than 30 minutes. Newest first."""
        out: list[dict] = []
        cur = None
        for start, aid, name, kind, ch, secs in stints:
            end = start + timedelta(seconds=secs)
            if cur and (start - cur["end"]).total_seconds() <= SESSION_GAP:
                cur["end"] = max(cur["end"], end)
                cur["played"] += secs
                cur["chars"][ch] += secs
            else:
                cur = {"start": start, "end": end, "played": secs, "chars": Counter({ch: secs})}
                out.append(cur)
        for s in out:
            s["character"] = s["chars"].most_common(1)[0][0] if s["chars"] else None
            s["maps"] = sum(1 for m in maps if s["start"] <= m["start"] <= s["end"])
            s["deaths"] = sum(1 for _, ts, _, _ in deaths if s["start"] <= ts <= s["end"] + timedelta(minutes=1))
            s["levels"] = sum(1 for _, _, _, ts in levels if s["start"] <= ts <= s["end"])
            s["league"] = league_of(s["start"])
        return out[::-1]

    # ------------------------------------------------------------------ public
    def leagues(self) -> list[str]:
        have = {c["league"] for c in self._fresh()["chars"].values()}
        return [name for name, _ in LEAGUES if name in have] + [ALL]

    def characters(self, league: str, include_tests: bool = False) -> list[dict]:
        cs = [c for c in self._fresh()["chars"].values()
              if (league == ALL or c["league"] == league) and (include_tests or not c["test"])]
        return sorted(cs, key=lambda c: c["last"], reverse=True)

    def character(self, name: str) -> dict | None:
        return self._fresh()["chars"].get(name)

    def sessions(self, league: str) -> list[dict]:
        return [s for s in self._fresh()["sessions"] if league == ALL or s["league"] == league]

    def played_at(self, name: str, when: datetime) -> float:
        """How long this character had been played when `when` happened."""
        total = 0.0
        for start, aid, nm, kind, ch, secs in self._fresh()["stints"]:
            if ch != name:
                continue
            if start >= when:
                break
            total += min(secs, (when - start).total_seconds())
        return total

    def deaths_of(self, name: str | None = None, league: str | None = None) -> list[tuple]:
        ds = self._fresh()["deaths"]
        if name:
            return [d for d in ds if d[0] == name]
        if league and league != ALL:
            return [d for d in ds if league_of(d[1]) == league]
        return ds

    def maps_of(self, name: str | None = None, league: str | None = None) -> list[dict]:
        ms = self._fresh()["maps"]
        if name:
            return [m for m in ms if m["character"] == name]
        if league and league != ALL:
            return [m for m in ms if league_of(m["start"]) == league]
        return ms

    def stints_of(self, league: str) -> list[tuple]:
        return [s for s in self._fresh()["stints"] if league == ALL or league_of(s[0]) == league]

    def rewards_of(self, name: str | None = None, league: str | None = None) -> list[dict]:
        rs = self._fresh()["rewards"]
        if name:
            return [r for r in rs if r["character"] == name]
        if league and league != ALL:
            return [r for r in rs if league_of(r["ts"]) == league]
        return rs

    def trials_of(self, name: str | None = None, league: str | None = None) -> list[dict]:
        ts = self._fresh()["trials"]
        if name:
            return [t for t in ts if t["character"] == name]
        if league and league != ALL:
            return [t for t in ts if t["league"] == league]
        return ts

    def runs(self, complete_only: bool = True) -> list[dict]:
        return [r for r in self._fresh()["runs"] if r["status"] == "complete" or not complete_only]

    def run_zones(self, run: dict) -> list[dict]:
        return self.ctx.store.run_zones(run["id"], run["total"] or 0.0)

    def act_totals(self, run: dict) -> dict[str, float]:
        t: dict[str, float] = defaultdict(float)
        for z in self.run_zones(run):
            if z["act"]:
                t[z["act"]] += z["seconds"]
        return dict(t)

    def death_acts(self, run: dict) -> Counter:
        """Deaths per act during a run (by time: a death belongs to the act you were in)."""
        zones = self.run_zones(run)
        out: Counter = Counter()
        end = run["finished"] or datetime.max
        for ch, ts, aid, nm in self.deaths_of(run["character"]):
            if not (run["started"] <= ts <= end):
                continue
            act = None
            for z in zones:
                if parse(z["arrived"]) <= ts:
                    act = z["act"] or act
                else:
                    break
            if act:
                out[act] += 1
        return out

    # ------------------------------------------------------------------ one character's story
    def timeline(self, name: str) -> dict:
        """Played time (seconds) at each moment that matters for one character: level-ups, the first
        visit to each act, first map, first pinnacle, ascension. Cached with the rest."""
        d = self._fresh()
        key = ("timeline", name)
        if key in d:
            return d[key]
        import bisect
        own = [s for s in d["stints"] if s[4] == name]
        starts, cum, total = [], [], 0.0
        acts: dict[str, tuple] = {}
        first_map = first_boss = None
        for start, aid, nm, kind, ch, secs in own:
            starts.append(start)
            cum.append(total)
            act = areas.act_of(aid) if kind in ("campaign", "town") else None
            if act and act not in acts:
                acts[act] = (total, start, nm)
            if kind == "map" and first_map is None:
                first_map = (total, start, nm)
            if aid.startswith("MapUberBoss") and first_boss is None:
                first_boss = (total, start, nm)
            total += secs

        def at(ts: datetime) -> float:
            i = bisect.bisect_right(starts, ts) - 1
            if i < 0:
                return 0.0
            return cum[i] + min(own[i][5], max(0.0, (ts - starts[i]).total_seconds()))

        c = d["chars"].get(name) or {}
        lv = [(at(ts), level, ts) for ts, level, cls in c.get("levels", [])]
        asc = c.get("ascended")
        done = next((r for r in sorted(c.get("runs", []), key=lambda r: r["started"])
                     if r["status"] == "complete" and r["full"]), None)
        out = {"played": total, "levels": lv, "acts": acts, "first_map": first_map, "first_boss": first_boss,
               "ascended": (at(asc[0]), asc[0], asc[1]) if asc else None,
               "campaign": (at(done["finished"]), done["finished"], done["total"]) if done and done["finished"] else None,
               "at": at}
        d[key] = out
        return out
