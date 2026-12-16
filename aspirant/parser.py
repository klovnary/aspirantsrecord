"""Turns single Client.txt lines into events.

Only the line shapes below are recognised. Everything else is ignored and never
stored, which is how chat stays out: a chat line never matches these patterns,
because chat lines carry a channel prefix or "Name:" before the message.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime

# 2024/12/06 15:43:17 9063968 3ef2336d [INFO Client 39860] : Klovnery (Monk) is now level 2
_PREFIX = re.compile(r"^(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}) ")
_GENERATING = re.compile(r'\] Generating level (\d+) area "([^"]+)"(?: with seed (\d+))?')
_SCENE = re.compile(r"\] \[SCENE\] Set Source \[([^\]]*)\]\s*$")
_LEVEL = re.compile(r"\] : (\S+) \(([^)]+)\) is now level (\d+)\s*$")
_SLAIN = re.compile(r"\] : (\S+) has been slain\.\s*$")
_OPENING = re.compile(r"\*\*\*\*\* LOG FILE OPENING \*\*\*\*\*")
_AFK = re.compile(r"\] : AFK mode is now (ON|OFF)\.")
_REWARD = re.compile(r"\] : You have received (.+?)\.?\s*$")         # quest rewards: skill points, resistances...
_KEY = re.compile(r"\] : Collected an? (\w+) Key\s*$")                  # Trial of the Sekhemas keys
_DIED = re.compile(r"\] : You have died (\d+) times?\.\s*$")      # the game's answer to /deaths


@dataclass(frozen=True)
class Event:
    kind: str            # 'generating' | 'scene' | 'level' | 'slain' | 'deathcount' | 'opening' | 'afk' | 'reward' | 'key'
    ts: datetime
    area_id: str = ""
    area_level: int = 0
    name: str = ""       # scene name, or character name
    char_class: str = ""
    level: int = 0
    seed: int = 0        # same map instance = same seed (portalling back in)


def parse_ts(text: str) -> datetime:
    return datetime.strptime(text, "%Y/%m/%d %H:%M:%S")


def parse_line(line: str) -> Event | None:
    m = _PREFIX.match(line)
    if not m:
        return None
    ts = parse_ts(m.group(1))

    if "Generating level" in line:
        g = _GENERATING.search(line)
        if g:
            return Event("generating", ts, area_id=g.group(2), area_level=int(g.group(1)),
                         seed=int(g.group(3) or 0))
    if "[SCENE] Set Source" in line:
        s = _SCENE.search(line)
        if s and s.group(1) not in ("(null)", "(unknown)", ""):
            return Event("scene", ts, name=s.group(1))
        return None
    if "is now level" in line:
        lv = _LEVEL.search(line)
        if lv:
            return Event("level", ts, name=lv.group(1), char_class=lv.group(2), level=int(lv.group(3)))
    if "has been slain" in line:
        sl = _SLAIN.search(line)
        if sl:
            return Event("slain", ts, name=sl.group(1))
    if "You have died" in line:
        dd = _DIED.search(line)
        if dd:
            return Event("deathcount", ts, level=int(dd.group(1)))
    if "You have received" in line:
        rw = _REWARD.search(line)
        if rw:
            return Event("reward", ts, name=rw.group(1))
    if "Collected a" in line:
        k = _KEY.search(line)
        if k:
            return Event("key", ts, name=k.group(1))
    if "AFK mode is now" in line:
        a = _AFK.search(line)
        if a:
            return Event("afk", ts, level=1 if a.group(1) == "ON" else 0)
    if "LOG FILE OPENING" in line and _OPENING.search(line):
        return Event("opening", ts)
    return None
