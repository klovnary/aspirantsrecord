"""What an area id tells us: which act it belongs to, and whether it is a town or endgame.

Area ids come from the "Generating level N area "<id>"" line, e.g. G2_4_1 (Act II, Keth),
P1_3 (Interlude 1), G1_town (Clearfell Encampment). Early-access cruel copies start with C_.
Acts V and VI arrive with 1.0; they are assumed to follow the same G5_/G6_ pattern and the
list can be corrected here (or in a shipped data file) once the real ids are known.
"""
from __future__ import annotations

import re

ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII"}
DEFAULT_ACTS = ["I", "II", "III", "IV", "V", "VI"]

_ACT = re.compile(r"^G(\d+)_")
_INTERLUDE = re.compile(r"^P(\d+)_")

# Zones that are part of an act's area list but are side activities, not campaign progress.
SIDE_AREAS = {"G2_13", "G3_10", "G3_10_Airlock"}   # Trial of the Sekhemas, Trial of Chaos


def act_of(area_id: str) -> str | None:
    """Act label ('I'..'VI', 'Int.') or None when the area is not campaign."""
    if area_id.startswith("C_"):
        return None                       # early-access cruel copies: not part of 1.0's campaign
    if area_id in SIDE_AREAS:
        return None
    m = _ACT.match(area_id)
    if m:
        return ROMAN.get(int(m.group(1)), m.group(1))
    if _INTERLUDE.match(area_id):
        return "Int."
    return None


def is_town(area_id: str) -> bool:
    return area_id.lower().endswith("_town")


def is_hideout(area_id: str) -> bool:
    return area_id.startswith("Hideout")


def is_campaign_start(area_id: str, area_level: int) -> bool:
    return area_id == "G1_1" and area_level <= 1


def is_campaign_end(area_id: str) -> bool:
    """First map, or the endgame town, ends the campaign."""
    return area_id.startswith("Map") or area_id == "G_Endgame_Town"


def act_order(label: str) -> int:
    if label == "Int.":
        return 50
    rev = {v: k for k, v in ROMAN.items()}
    return rev.get(label, 99)


def is_map(area_id: str) -> bool:
    """Endgame maps: MapReservoir, MapUniqueInitialTower, MapUberBoss_Monolith, ..."""
    return area_id.startswith("Map")


def map_tier(area_id: str, area_level: int) -> str:
    """'T6' for a level 70 waystone (T1 = level 65), or 'Unique' / 'Boss' for special maps."""
    if area_id.startswith("MapUberBoss"):
        return "Boss"
    if area_id.startswith("MapUnique"):
        return "Unique"
    return f"T{area_level - 64}" if area_level >= 65 else f"Lv {area_level}"


def kind_of(area_id: str) -> str:
    """Where the time went: map, hideout, town, campaign or other (league areas, trials...)."""
    if is_map(area_id):
        return "map"
    if is_hideout(area_id):
        return "hideout"
    if is_town(area_id):
        return "town"
    if area_id.startswith(("Sanctum_", "ChayulaLeague")) or area_id in SIDE_AREAS:
        return "trial"
    if area_id.startswith(("G1_", "G2_", "G3_", "G4_", "G5_", "G6_", "P1_", "P2_", "P3_")):
        return "campaign"
    if league_content(area_id):
        return "league"
    return "other"


_LEAGUE = [("Abyss", "Abyss"), ("Breach", "Breach"), ("Expedition", "Expedition"), ("Delirium", "Delirium"),
           ("Ritual", "Ritual"), ("Incursion", "Temple"), ("Conquerors", "Conquerors"), ("Ultimatum", "Ultimatum")]


def league_content(area_id: str) -> str | None:
    """Which league mechanic an area belongs to (Abyss_Depths1 -> Abyss), if any."""
    for prefix, name in _LEAGUE:
        if area_id.startswith(prefix):
            return name
    return None


def trial_of(area_id: str) -> str | None:
    if area_id.startswith("Sanctum_") or area_id == "G2_13":
        return "Sekhemas"
    if area_id.startswith("ChayulaLeague") or area_id.startswith("G3_10"):
        return "Chaos"
    return None
