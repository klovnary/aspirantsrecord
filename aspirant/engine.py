"""The campaign engine: feeds on parser events and keeps the current run, deaths and history.

Timing rules (CLAUDE.md, "Zone timing"):
- A zone's clock runs from arriving (the SCENE line) until the next "Generating" line (leaving).
- Loading = Generating line -> SCENE line, kept separately.
- Revisits add to the same zone's total; each zone shows once per act, in first-entered order.
- Time while the game is closed (between the last line and the next LOG FILE OPENING, up to
  the first zone after it) is paused and never counted.
- The campaign starts in The Riverbank (G1_1, area level 1) and ends at the first map.
"""
from __future__ import annotations

import threading
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta

from . import areas
from .parser import Event


@dataclass
class Visit:
    area_id: str
    name: str
    act: str | None
    area_level: int
    arrived: datetime
    left: datetime | None
    loading: float              # seconds
    elapsed_at_arrival: float   # campaign seconds when this visit began
    idle: float = 0.0           # AFK seconds inside this visit, not counted

    def seconds(self, now: datetime, afk_since: datetime | None = None) -> float:
        end = self.left or now
        if self.left is None and afk_since:
            end = min(end, afk_since)
        return max(0.0, (end - self.arrived).total_seconds() - self.idle)


@dataclass
class Run:
    id: str
    start: datetime
    character: str | None = None
    char_class: str | None = None
    level: int = 1
    status: str = "live"            # live | complete | abandoned
    end: datetime | None = None
    paused: float = 0.0
    deaths: int = 0
    visits: list[Visit] = field(default_factory=list)
    resume_from: datetime | None = None   # set when the game closed mid-run
    away: bool = False                    # another character is being played
    afk_since: datetime | None = None     # AFK right now (paused)

    # ----- derived numbers -----
    def elapsed(self, now: datetime) -> float:
        end = self.end or now
        if self.resume_from and not self.end:
            end = min(end, self.resume_from)
        if self.afk_since and not self.end:
            end = min(end, self.afk_since)
        return max(0.0, (end - self.start).total_seconds() - self.paused)

    def loading(self) -> float:
        return sum(v.loading for v in self.visits)

    def town_time(self, now: datetime) -> float:
        return sum(v.seconds(now, self.afk_since) for v in self.visits if areas.is_town(v.area_id))

    def act_totals(self, now: datetime) -> dict[str, float]:
        out: dict[str, float] = {}
        for v in self.visits:
            if v.act:
                out[v.act] = out.get(v.act, 0.0) + v.seconds(now, self.afk_since) + v.loading
        return out

    def acts_in_order(self) -> list[str]:
        seen: list[str] = []
        for v in self.visits:
            if v.act and v.act not in seen:
                seen.append(v.act)
        return seen

    def zones_of(self, act: str, now: datetime) -> list[dict]:
        """One row per zone in this act, in first-entered order, revisits added together."""
        rows: dict[str, dict] = {}
        for v in self.visits:
            if v.act != act:
                continue
            row = rows.setdefault(v.area_id, {"area_id": v.area_id, "name": v.name, "seconds": 0.0,
                                              "town": areas.is_town(v.area_id), "live": False})
            row["seconds"] += v.seconds(now, self.afk_since)
        if self.visits and self.status == "live" and self.visits[-1].act == act:   # still "here" while the next zone loads
            rows[self.visits[-1].area_id]["live"] = True
        return list(rows.values())

    def area_totals(self, now: datetime) -> dict[str, float]:
        out: dict[str, float] = {}
        for v in self.visits:
            out[v.area_id] = out.get(v.area_id, 0.0) + v.seconds(now, self.afk_since)
        return out

    def first_arrival(self) -> dict[str, float]:
        out: dict[str, float] = {}
        for v in self.visits:
            out.setdefault(v.area_id, v.elapsed_at_arrival)
        return out

    def current(self) -> Visit | None:
        return self.visits[-1] if self.visits else None

    # ----- (de)serialise for the live-run cache -----
    def to_dict(self) -> dict:
        d = asdict(self)
        for k in ("start", "end", "resume_from", "afk_since"):
            d[k] = d[k].isoformat() if d[k] else None
        for v in d["visits"]:
            v["arrived"] = v["arrived"].isoformat()
            v["left"] = v["left"].isoformat() if v["left"] else None
        return d

    @staticmethod
    def from_dict(d: dict) -> "Run":
        p = lambda s: datetime.fromisoformat(s) if s else None
        visits = [Visit(**{**v, "arrived": p(v["arrived"]), "left": p(v["left"])}) for v in d.pop("visits")]
        return Run(**{**d, "start": p(d["start"]), "end": p(d["end"]), "resume_from": p(d["resume_from"]),
                      "afk_since": p(d.get("afk_since")), "visits": visits})


@dataclass
class MapRun:
    """One map: from first entry until you open a different map. Portalling back in (same seed)
    keeps adding to it; time in your hideout or town between portals doesn't count."""
    key: str                 # area_id:seed
    area_id: str
    name: str
    level: int
    character: str | None
    start: datetime
    seconds: float = 0.0
    deaths: int = 0
    entries: int = 1
    in_since: datetime | None = None    # set while you're inside it
    idle: float = 0.0                   # AFK / log silence during the current stay

    def time(self, now: datetime | None = None) -> float:
        live = 0.0
        if self.in_since and now:
            live = max(0.0, (now - self.in_since).total_seconds() - self.idle)
        return self.seconds + live

    def to_dict(self) -> dict:
        d = asdict(self)
        d["start"] = self.start.isoformat()
        d["in_since"] = self.in_since.isoformat() if self.in_since else None
        return d

    @staticmethod
    def from_dict(d: dict) -> "MapRun":
        p = lambda s: datetime.fromisoformat(s) if s else None
        return MapRun(**{**d, "start": p(d["start"]), "in_since": p(d.get("in_since"))})


class Engine:
    def __init__(self, store=None):
        self.store = store
        self.lock = threading.RLock()
        self.version = 0                    # bumps on every change the UI should redraw for
        self.run: Run | None = None
        self.last_run: dict | None = None   # comparison data: the finished run before the current one
        self.latest_complete: dict | None = None
        self.current_char: str | None = None
        self._login: datetime | None = None          # last game start (login), and who levelled since
        self._confirmed: set[str] = set()
        self._scenes = False                          # seen a "[SCENE] Set Source" line (0.2 and later)
        self.chars: dict[str, tuple[str, int]] = {}
        self.deaths: dict[str, int] = {}
        self.session_deaths = 0
        self.last_death: datetime | None = None
        self.last_event: datetime | None = None
        self._pending: tuple[str, int, datetime] | None = None
        self._candidate: tuple[int, datetime] | None = None
        self._last_level: dict[str, datetime] = {}
        self.area: tuple[str, str] = ("", "")              # (area_id, name) you're in now
        self._stint: dict | None = None                     # current stretch of play in one area
        self._unclaimed: list[tuple[str, datetime]] = []   # deaths of names not (yet) known as yours
        self.death_adjust: dict[str, int] = {}             # corrections from the game's own /deaths count
        self._map_afk: datetime | None = None
        self._seed = 0
        self.last_map_exit: datetime | None = None
        self.maps: list[MapRun] = []         # recent maps, newest last (the store keeps them all)
        self.map_cur: MapRun | None = None
        self.on_death = []                  # callbacks(name, total)
        self.on_run_finished = []           # callbacks(run)

    # ------------------------------------------------------------------ events
    GAP = 20 * 60   # seconds of log silence treated as "not playing" (PC asleep, crash, game left idle)

    def feed(self, ev: Event) -> None:
        with self.lock:
            r = self.run
            if r and r.status == "live" and self.last_event and ev.kind != "opening":
                gap = (ev.ts - self.last_event).total_seconds()
                if gap > self.GAP and not r.afk_since and not r.resume_from:
                    r.paused += gap
                    cur = r.current()
                    if cur and cur.left is None:
                        cur.idle += gap
            st = self._stint
            if st and self.last_event and ev.kind != "opening":
                gap = (ev.ts - self.last_event).total_seconds()
                if gap > self.GAP:
                    st["idle"] += gap
            m = self.map_cur
            if m and m.in_since and self.last_event and ev.kind != "opening":
                gap = (ev.ts - self.last_event).total_seconds()
                if gap > self.GAP:
                    m.idle += gap
            getattr(self, "_on_" + ev.kind)(ev)
            self.last_event = ev.ts
            self.version += 1

    def _end_afk(self, ts: datetime) -> None:
        st = self._stint
        if st and st.get("afk"):
            st["idle"] += max(0.0, (ts - st["afk"]).total_seconds())
            st["afk"] = None
        m = self.map_cur
        if m and m.in_since and self._map_afk:
            m.idle += max(0.0, (ts - self._map_afk).total_seconds())
        self._map_afk = None
        r = self.run
        if r and r.afk_since:
            d = max(0.0, (ts - r.afk_since).total_seconds())
            r.paused += d
            cur = r.current()
            if cur and cur.left is None:
                cur.idle += d
            r.afk_since = None

    def _on_afk(self, ev: Event) -> None:
        if not ev.level:
            self._end_afk(ev.ts)
            return
        if self.map_cur and self.map_cur.in_since and not self._map_afk:
            self._map_afk = ev.ts
        if self._stint and not self._stint.get("afk"):
            self._stint["afk"] = ev.ts
        r = self.run
        if r and r.status == "live" and not r.afk_since:
            r.afk_since = ev.ts

    def _on_opening(self, ev: Event) -> None:
        self._login, self._confirmed = ev.ts, set()
        if self.last_event:
            self._end_afk(self.last_event)
            self._leave_map(self.last_event)
            self._close_stint(self.last_event)
        self.session_deaths = 0
        self._pending = None
        r = self.run
        if r and r.status == "live" and self.last_event:
            cur = r.current()
            if cur and cur.left is None:
                cur.left = self.last_event          # the game closed somewhere after this
            r.resume_from = self.last_event

    def _on_generating(self, ev: Event) -> None:
        self._end_afk(ev.ts)
        self._leave_map(ev.ts)
        self._close_stint(ev.ts)
        self._seed = ev.seed
        r = self.run
        if r and r.status == "live":
            cur = r.current()
            if cur and cur.left is None:
                cur.left = ev.ts
        self._pending = (ev.area_id, ev.area_level, ev.ts)
        if not self._scenes:
            # Logs from before 0.2 (April 2025) have no "[SCENE] Set Source" line, so the zone
            # starts here and only its id is known.
            self.area = (ev.area_id, ev.area_id)
            self._stint = {"start": ev.ts, "area_id": ev.area_id, "name": ev.area_id, "kind": areas.kind_of(ev.area_id),
                           "character": self.current_char, "idle": 0.0, "afk": None, "level": ev.area_level}

    def _on_scene(self, ev: Event) -> None:
        if not self._pending:
            return
        self._scenes = True
        area_id, area_level, gen_ts = self._pending
        self._pending = None
        loading = max(0.0, (ev.ts - gen_ts).total_seconds())
        self._enter_area(area_id, area_level, ev)
        self.area = (area_id, ev.name)
        self._stint = {"start": ev.ts, "area_id": area_id, "name": ev.name, "kind": areas.kind_of(area_id),
                       "character": self.current_char, "idle": 0.0, "afk": None, "level": area_level}

        if areas.is_campaign_start(area_id, area_level):
            if not self.run or self.run.status != "live":
                self._start_run(ev.ts)
            elif self.run.away:
                # The run's character was left behind for someone else, and now a fresh character
                # is in the first zone: that's a new run. The old one stays as it was.
                old = self.run
                old.status, old.end = "abandoned", old.visits[-1].arrived if old.visits else ev.ts
                if old.visits and old.visits[-1].left is None:
                    old.visits[-1].left = old.end
                self._finish(old)
                self._start_run(ev.ts)
            elif self._candidate is None and len(self.run.visits) > 3:
                # Riverbank again mid-run: a new character, or the same one walking back.
                # The next level-up decides (see _on_level).
                self._candidate = (len(self.run.visits), ev.ts)

        r = self.run
        if not r or r.status != "live" or r.away:
            return
        if r.resume_from:
            r.paused += max(0.0, (ev.ts - r.resume_from).total_seconds())
            r.resume_from = None
        if areas.is_campaign_end(area_id):
            r.end = gen_ts
            r.status = "complete"
            self._finish(r)
            return
        # League and side areas (Conquerors_…, Abyss_…, trials) have no act of their own:
        # their time belongs to the act you're in.
        act = areas.act_of(area_id) or next((v.act for v in reversed(r.visits) if v.act), None)
        r.visits.append(Visit(area_id=area_id, name=ev.name, act=act,
                              area_level=area_level, arrived=ev.ts, left=None, loading=loading,
                              elapsed_at_arrival=r.elapsed(ev.ts)))

    def _on_level(self, ev: Event) -> None:
        try:
            self._level(ev)
        finally:
            if self._unclaimed:
                self._claim_deaths(ev.name, ev.ts)

    def _level(self, ev: Event) -> None:
        before = self.chars.get(ev.name)
        reborn = bool(before and ev.level <= 3 and ev.level < before[1])
        if reborn:
            # Same name, lower level: the old character was deleted and a new one made with its name.
            self.deaths[ev.name] = 0
            if self.death_adjust.pop(ev.name, None) is not None and self.store:
                self.store.put("death_adjust", self.death_adjust)
        self.chars[ev.name] = (ev.char_class, ev.level)
        prev = self.current_char
        if prev and prev != ev.name and prev not in self._confirmed and self._login:
            # Since this game start nobody but this character has levelled: the time so far was theirs.
            if self.store:
                self.store.recredit(self._login, prev, ev.name)
            for m in self.maps:
                if m.character == prev and m.start >= self._login:
                    m.character = ev.name
            if self._stint and self._stint["character"] == prev:
                self._stint["character"] = ev.name
        self._confirmed.add(ev.name)
        self.current_char = ev.name
        if self.store:
            self.store.add_level(ev.name, ev.char_class, ev.level, ev.ts)
        st = self._stint
        if st and st["character"] != ev.name and ev.level <= 2:
            st["character"] = ev.name              # a brand-new character's first zone is theirs
        r = self.run
        if not r or r.status != "live":
            return
        if r.character and (ev.name != r.character or ev.level < r.level) and ev.level <= 3:
            # A brand-new character is levelling. Its run began at the first Riverbank entry
            # after the old character last levelled (deaths respawn you there too, so the first one).
            since = self._last_level.get(r.character, r.start)
            starts = [i for i, v in enumerate(r.visits)
                      if i > 0 and v.arrived >= since and areas.is_campaign_start(v.area_id, v.area_level)]
            if starts:
                self._last_level[ev.name] = ev.ts
                self._split_new_run(starts[0], r.visits[starts[0]].arrived, ev)
                return
        if self._candidate and ev.name == r.character:
            self._candidate = None
        self._last_level[ev.name] = ev.ts
        if r.character is None:
            r.character, r.char_class, r.level = ev.name, ev.char_class, ev.level
        elif ev.name == r.character:
            r.away, r.level, r.char_class = False, ev.level, ev.char_class
        elif ev.level > 3:
            r.away = True        # someone else is being played; stop adding their zones

    def _on_slain(self, ev: Event) -> None:
        r = self.run
        if r and r.status == "live" and r.character is None:
            r.character = ev.name                      # a death names a brand-new character early
        mine = ev.name == self.current_char or (r is not None and ev.name == r.character) or self.current_char is None
        if not mine:
            # Maybe a party member, maybe a brand-new character of yours that hasn't levelled yet.
            # Held in memory only (never stored); counted if that name levels up as yours soon.
            self._unclaimed.append((ev.name, ev.ts))
            del self._unclaimed[:-20]
            return
        if self.current_char is None:
            self.current_char = ev.name
        self._count_death(ev.name, ev.ts, in_map=bool(self.map_cur and self.map_cur.in_since))

    def _count_death(self, name: str, ts: datetime, in_map: bool = False) -> None:
        r = self.run
        self.deaths[name] = self.deaths.get(name, 0) + 1
        self.session_deaths += 1
        self.last_death = max(self.last_death or ts, ts)
        if r and r.status == "live" and name == r.character and ts >= r.start:
            r.deaths += 1
        if in_map and self.map_cur:
            self.map_cur.deaths += 1
        if self.store:
            self.store.add_death(name, ts, self.area[0], self.area[1])
        for cb in self.on_death:
            cb(name, self.deaths[name])

    def _claim_deaths(self, name: str, now: datetime) -> None:
        """A name just levelled up as yours: count its deaths from the last couple of hours that
        arrived before we knew it was you (a new character dies before its first level-up)."""
        keep = []
        for n, ts in self._unclaimed:
            if n == name and (now - ts).total_seconds() < 2 * 3600:
                self._count_death(n, ts)
            elif n != name:
                keep.append((n, ts))
        self._unclaimed = keep

    def _on_reward(self, ev: Event) -> None:
        if self.store:
            aid, name = self.area if self.area else ("", "")
            self.store.add_reward(self.current_char, ev.ts, "reward", ev.name, aid, name)

    def _on_key(self, ev: Event) -> None:
        if self.store:
            aid, name = self.area if self.area else ("", "")
            self.store.add_reward(self.current_char, ev.ts, "key", ev.name, aid, name)

    def _on_deathcount(self, ev: Event) -> None:
        """'You have died 72 times.' (the game's /deaths) is the true count for the current character."""
        name = self.current_char
        if not name:
            return
        diff = ev.level - self.deaths.get(name, 0)
        if diff:
            self.deaths[name] = ev.level
            self.death_adjust[name] = self.death_adjust.get(name, 0) + diff
            if self.store:
                self.store.put("death_adjust", self.death_adjust)

    def _close_stint(self, end: datetime) -> None:
        st, self._stint = self._stint, None
        if not st:
            return
        if st.get("afk"):
            st["idle"] += max(0.0, (end - st["afk"]).total_seconds())
        seconds = (end - st["start"]).total_seconds() - st["idle"]
        if seconds > 0 and self.store:
            self.store.add_stint(st["start"], st["area_id"], st["name"], st["kind"], st["character"], seconds,
                                 st.get("level", 0))

    # ------------------------------------------------------------------ maps
    def _enter_area(self, area_id: str, area_level: int, ev: Event) -> None:
        m = self.map_cur
        if areas.is_map(area_id):
            key = f"{area_id}:{self._seed}"
            if m and m.key == key:
                m.entries += 1                          # portalled back into the same map
            else:
                if m and self.store:
                    self.store.save_map(m)              # the previous map is done
                m = MapRun(key=key, area_id=area_id, name=ev.name, level=area_level,
                           character=self.current_char, start=ev.ts)
                self.maps.append(m)
                del self.maps[:-200]
                self.map_cur = m
            m.in_since, m.idle = ev.ts, 0.0
        elif m and not areas.is_town(area_id) and not areas.is_hideout(area_id) \
                and areas.act_of(area_id) is None and m.character == self.current_char \
                and self.last_map_exit and (ev.ts - self.last_map_exit).total_seconds() < 120:
            m.in_since, m.idle = ev.ts, 0.0             # a league area opened from inside the map
        if m and self.store:
            self.store.save_map(m)

    def _leave_map(self, ts: datetime) -> None:
        m = self.map_cur
        if m and m.in_since:
            m.seconds += max(0.0, (ts - m.in_since).total_seconds() - m.idle)
            m.in_since, m.idle = None, 0.0
            self.last_map_exit = ts

    # ------------------------------------------------------------------ runs
    def _start_run(self, ts: datetime) -> None:
        self.run = Run(id=uuid.uuid4().hex[:12], start=ts)
        self.last_run = self.latest_complete
        self._candidate = None

    def _split_new_run(self, idx: int, ts: datetime, ev: Event) -> None:
        old = self.run
        moved = old.visits[idx:]
        old.visits = old.visits[:idx]
        if old.visits and old.visits[-1].left is None:
            old.visits[-1].left = moved[0].arrived if moved else ts
        old.status, old.end = "abandoned", ts
        self._finish(old)
        new = Run(id=uuid.uuid4().hex[:12], start=ts, character=ev.name, char_class=ev.char_class, level=ev.level)
        base = moved[0].elapsed_at_arrival if moved else 0.0
        for v in moved:
            v.elapsed_at_arrival -= base
        new.visits = moved
        self.run = new
        self.last_run = self.latest_complete
        self._candidate = None

    def _finish(self, r: Run) -> None:
        if r.status == "complete" and "VI" in r.acts_in_order():
            self.latest_complete = self.summary(r)      # full 1.0 campaigns only (see Store.last_complete_run)
        if self.store:
            self.store.save_run(r)
        for cb in self.on_run_finished:
            cb(r)

    @staticmethod
    def summary(r: Run) -> dict:
        end = r.end or datetime.now()
        return {"id": r.id, "character": r.character, "char_class": r.char_class,
                "total": r.elapsed(end), "acts": r.act_totals(end),
                "areas": r.area_totals(end), "first": r.first_arrival(),
                "acts_order": r.acts_in_order()}

    # ------------------------------------------------------------------ for the UI
    def snapshot(self, now: datetime, game_running: bool) -> dict:
        """Everything the tracker and death counter need, computed under the lock."""
        with self.lock:
            r, last = self.run, self.last_run
            if not game_running and self.last_event:
                now = min(now, self.last_event)
            snap = {"version": self.version, "deaths_char": self.current_char,
                    "deaths": self.deaths.get(self.current_char or "", 0),
                    "session_deaths": self.session_deaths, "last_death": self.last_death,
                    "now": now, "paused": not game_running, "run": None, "last": last}
            snap["maps"] = self._maps_snapshot(now)
            if not r:
                return snap
            cur = r.current()
            acts = r.acts_in_order()
            totals = r.act_totals(now)
            act_rows = []
            order = list(dict.fromkeys((last or {}).get("acts_order", []) + acts)) or list(areas.DEFAULT_ACTS)
            for a in areas.DEFAULT_ACTS:
                if a not in order:
                    order.append(a)
            order.sort(key=areas.act_order)
            current_act = cur.act if cur and r.status == "live" else None
            for a in order:
                mine = totals.get(a)
                theirs = (last or {}).get("acts", {}).get(a)
                if a == current_act:
                    state = "live"
                elif a in acts:
                    state = "done"
                else:
                    state = "future"
                act_rows.append({"act": a, "state": state, "seconds": mine,
                                 "diff": (mine - theirs) if (mine is not None and theirs is not None and state == "done") else None})
            focus_act = current_act or (acts[-1] if acts else None)
            zones = []
            if focus_act:
                for z in r.zones_of(focus_act, now):
                    other = (last or {}).get("areas", {}).get(z["area_id"])
                    z["last"] = other
                    z["diff"] = (z["seconds"] - other) if (other is not None and not z["live"]) else None
                    zones.append(z)
            vs_last = None
            if cur and last and cur.area_id in last.get("first", {}):
                vs_last = cur.elapsed_at_arrival - last["first"][cur.area_id]
            snap["run"] = {
                "status": r.status, "character": r.character, "char_class": r.char_class, "level": r.level,
                "elapsed": r.elapsed(now), "loading": r.loading(), "town": r.town_time(now),
                "deaths": r.deaths, "away": r.away,
                "zone": cur.name if cur else None, "zone_act": cur.act if cur else None,
                "acts": act_rows, "focus_act": focus_act, "zones": zones, "vs_last": vs_last,
                "zone_count": len({z["area_id"] for z in zones}),
            }
            return snap

    def _maps_snapshot(self, now: datetime) -> dict | None:
        """The current character's maps: the one you're in (or the last one), today's totals, recent list."""
        mine = [m for m in self.maps if m.character == self.current_char]
        if not mine:
            return None
        row = lambda m: {"name": m.name, "tier": areas.map_tier(m.area_id, m.level), "level": m.level,
                         "seconds": m.time(now), "deaths": m.deaths, "live": bool(m.in_since), "start": m.start}
        today = [m for m in mine if m.start.date() == now.date()]
        done = [m for m in today if not m.in_since]
        cur = mine[-1]
        return {"cur": row(cur), "in_map": bool(cur.in_since),
                "recent": [row(m) for m in mine[-30:]],
                "today": {"count": len(today), "seconds": sum(m.time(now) for m in today),
                          "deaths": sum(m.deaths for m in today),
                          "avg": (sum(m.seconds for m in done) / len(done)) if done else None},
                "total": len(mine)}

    def zones_for_act(self, act: str, now: datetime) -> list[dict]:
        with self.lock:
            if not self.run:
                return []
            out = []
            for z in self.run.zones_of(act, now):
                other = (self.last_run or {}).get("areas", {}).get(z["area_id"])
                z["last"] = other
                z["diff"] = (z["seconds"] - other) if (other is not None and not z["live"]) else None
                out.append(z)
            return out
