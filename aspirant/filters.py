"""Loot filters: read-only look at the game's filter files and which one is active.

Reads Documents/My Games/Path of Exile 2: *.filter files, FilterBlade's OnlineFilters folder, and
poe2_production_Config.ini for the active filter. The [LOGIN] section of that file is skipped
entirely (it holds the account name). Nothing here is ever written.
"""
from __future__ import annotations

import os
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

_SECTION = re.compile(r"^#\s*\[\[(\d+)\]\]\s*(.+?)\s*$")
_SUB = re.compile(r"^#\s*\[(\d+)\]\s*(.+?)\s*$")
_RULE = re.compile(r"^(Show|Hide|Minimal)\b")
_EFFECT = re.compile(r"^\s*PlayEffect\s+(\w+)", re.I)
_SOUND = re.compile(r"^\s*(PlayAlertSound|CustomAlertSound|PlayAlertSoundPositional)\b", re.I)
_BASE = re.compile(r'^\s*(?:BaseType|Class)\s*(?:==|=)?\s*(.+)$')


def docs_dir(settings) -> Path | None:
    """The game's documents folder (OneDrive-moved Documents too). settings['game_docs'] overrides."""
    if settings and settings.data.get("game_docs"):
        p = Path(settings.data["game_docs"])
        return p if p.exists() else None
    homes = [Path.home() / "Documents", Path.home() / "OneDrive" / "Documents"]
    if os.environ.get("USERPROFILE"):
        homes.append(Path(os.environ["USERPROFILE"]) / "Documents")
    for h in homes:
        p = h / "My Games" / "Path of Exile 2"
        if p.exists():
            return p
    return None


def read_config(path: Path) -> dict[str, dict[str, str]]:
    """poe2_production_Config.ini as {section: {key: value}}, without [LOGIN]."""
    out: dict[str, dict[str, str]] = {}
    sec = None
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return out
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("[") and line.endswith("]"):
            sec = line[1:-1]
            if sec.upper() == "LOGIN":
                sec = None                # never read the account section
                continue
            out.setdefault(sec, {})
        elif sec and "=" in line:
            k, v = line.split("=", 1)
            out[sec][k.strip()] = v.strip()
    return out


def parse_filter(path: Path) -> dict:
    """Header facts, sections with Show/Hide counts, and what makes sounds or beams."""
    info = {"path": path, "file": path.name, "name": path.stem, "version": "", "strictness": "", "style": "",
            "updated": None, "errors": "", "online": path.parent.name == "OnlineFilters", "sections": [],
            "rules": 0, "show": 0, "hide": 0, "effects": Counter(), "sounds": 0, "mtime": None}
    try:
        info["mtime"] = datetime.fromtimestamp(path.stat().st_mtime)
        lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    except OSError:
        info["errors"] = "Can't be read"
        return info
    sections: dict[str, dict] = {}
    order: list[str] = []
    cur = None
    for i, line in enumerate(lines):
        if i < 40 and line.startswith("#") and ":" in line and not line.startswith("# "):
            k, v = line[1:].split(":", 1)
            k = k.strip().lower()
            if k == "name":
                info["name"] = v.strip()
            elif k == "version":
                info["version"] = v.strip()
            elif k == "lastupdate":
                try:
                    info["updated"] = datetime.fromisoformat(v.strip().replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
                except ValueError:
                    pass
            elif k == "errors":
                info["errors"] = v.strip()
        if line.startswith("# TYPE:"):
            info["strictness"] = re.sub(r"^\d+-", "", line.split(":", 1)[1].strip()).title()
        elif line.startswith("# STYLE:"):
            info["style"] = line.split(":", 1)[1].strip().title()
        m = _SECTION.match(line)
        if m:
            title = m.group(2)
            key = title
            if key not in sections:
                sections[key] = {"title": title, "show": 0, "hide": 0}
                order.append(key)
            cur = key
            continue
        r = _RULE.match(line)
        if r:
            info["rules"] += 1
            if r.group(1) == "Hide":
                info["hide"] += 1
                if cur:
                    sections[cur]["hide"] += 1
            else:
                info["show"] += 1
                if cur:
                    sections[cur]["show"] += 1
            continue
        e = _EFFECT.match(line)
        if e:
            info["effects"][e.group(1).capitalize()] += 1
        elif _SOUND.match(line):
            info["sounds"] += 1
    info["sections"] = [sections[k] for k in order if sections[k]["show"] or sections[k]["hide"]]
    return info


def find_filters(settings) -> dict:
    """Everything the Loot Filter page shows. Cheap enough to run on each redraw of that page."""
    d = docs_dir(settings)
    res = {"dir": d, "filters": [], "active": None, "loaded_ok": None, "config": {}}
    if not d:
        return res
    cfg = read_config(d / "poe2_production_Config.ini")
    ui_cfg = cfg.get("UI", {})
    active = ui_cfg.get("item_filter", "")
    res["config"] = {"active": active, "loaded": ui_cfg.get("item_filter_loaded_successfully", ""),
                     "hide_all": ui_cfg.get("hide_all_filtered_ground_items", ""),
                     "volume": cfg.get("SOUND", {}).get("item_filter_sound_volume2", "")}
    files = sorted(d.glob("*.filter"))
    online = d / "OnlineFilters"
    if online.exists():
        files += sorted(p for p in online.iterdir() if p.is_file())
    for f in files:
        info = parse_filter(f)
        key = f.name if not info["online"] else f.name
        info["active"] = bool(active) and (key == active or f.stem == active or info["name"] == active)
        res["filters"].append(info)
    res["active"] = next((f for f in res["filters"] if f["active"]), None)
    if res["active"]:
        res["loaded_ok"] = res["config"]["loaded"] == active
    return res
