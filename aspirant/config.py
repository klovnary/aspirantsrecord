"""Where things live, and the user's settings (a small JSON file in the app-data folder)."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

APP_NAME = "Aspirant's Record"


def data_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    d = base / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


DEFAULTS = {
    "client_txt": "",                 # empty = find it automatically
    "keep_on_top": False,
    "close_to_tray": True,
    "start_menu_shortcut": True,      # Start menu shortcut so Windows Search finds the exe            # closing the launcher hides it to the tray (after a restart)
    "tracker": {"width": 360, "height": 520, "x": None, "y": None},
    "deaths": {"width": 360, "height": 260, "x": None, "y": None, "open": False},
    "main": {"width": 1280, "height": 840, "x": None, "y": None},
    "deaths_mode": "attached",        # attached (inside the tracker) | window (its own window) | off
    "deaths_txt": True,               # write deaths.txt for an OBS text source
    "show_chat_strip": False,         # the "!deaths in chat" line (Twitch reply comes later, optional)
    "check_updates": True,            # look for a new version on GitHub (klovnary/aspirantsrecord)
    "port": 47300,                    # fixed, so the OBS stream link keeps working (falls back if taken)
    "stream_recent": 3,               # last maps / zones on the stream card (0-5); the link can override
    "auto_open": False,               # skip the launcher and open the Campaign Tracker
    "captions": [                     # one is picked at random on every death, never the same twice in a row
        "Resistances are a social construct.",
        "The floor was lava. Briefly.",
        "Bold strategy. Let's see if it pays off.",
        "Respawning with renewed confidence.",
        "That one had a lot of health.",
        "Wraeclast sends its regards.",
        "Dodge roll was on cooldown. Probably.",
        "A learning experience, allegedly.",
        "Flask charges: theoretical.",
        "Stood in the red circle. On purpose.",
        "Energy shield sold separately.",
        "The checkpoint missed me.",
        "Too greedy. Worth it.",
        "Should have rolled left.",
        "One more hit would've been fine. It wasn't.",
        "Armour is more of a suggestion.",
        "Explored the floor up close.",
        "That boss had a second phase. Who knew.",
        "Chat saw that coming.",
        "Recovering, emotionally.",
        "Played it safe. Died anyway.",
        "Life total briefly negotiable.",
        "Learning the fight the hard way.",
        "Speedran the checkpoint.",
        "Blinked. Shouldn't have.",
        "The rare pack had other plans.",
        "Health bar went on holiday.",
        "Respec pending.",
        "That was a warm-up.",
        "Everything is fine.",
        "New personal best: falling over.",
        "Gravity remains undefeated.",
        "Still faster than walking back.",
        "Calculated. Badly.",
    ],
}

# The captions the first versions saved into settings.json. If a file still has exactly these,
# it gets the longer list above; a list you've edited yourself is left alone.
_OLD_CAPTIONS = [
    "Resistances are a social construct.", "The floor was lava. Briefly.",
    "Bold strategy. Let's see if it pays off.", "Respawning with renewed confidence.",
    "That one had a lot of health.", "Wraeclast sends its regards.",
    "Dodge roll was on cooldown. Probably.", "A learning experience, allegedly.",
]


class Settings:
    def __init__(self, path: Path | None = None):
        self.path = path or data_dir() / "settings.json"
        self.data = json.loads(json.dumps(DEFAULTS))
        saved_keys = set(DEFAULTS)
        if self.path.exists():
            try:
                saved = json.loads(self.path.read_text(encoding="utf-8"))
                saved_keys = set(saved)
                for k, v in saved.items():
                    if isinstance(v, dict) and isinstance(self.data.get(k), dict):
                        self.data[k].update(v)
                    else:
                        self.data[k] = v
            except (OSError, ValueError):
                pass                      # a broken settings file falls back to defaults
        if "deaths_mode" not in saved_keys:   # older settings: an open counter window stays a window
            self.data["deaths_mode"] = "window" if self.data["deaths"].get("open") else "attached"
        if self.data.get("captions") == _OLD_CAPTIONS:
            self.data["captions"] = list(DEFAULTS["captions"])

    def __getitem__(self, key):
        return self.data[key]

    def __setitem__(self, key, value):
        self.data[key] = value
        self.save()

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        tmp.replace(self.path)


# ---------------------------------------------------------------- finding Client.txt
def _steam_libraries() -> list[Path]:
    roots = [Path(r"C:\Program Files (x86)\Steam"), Path(r"C:\Program Files\Steam")]
    libs: list[Path] = []
    for root in roots:
        vdf = root / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            libs.append(root)
            try:
                for m in re.finditer(r'"path"\s+"([^"]+)"', vdf.read_text(encoding="utf-8", errors="replace")):
                    libs.append(Path(m.group(1).replace("\\\\", "\\")))
            except OSError:
                pass
    return list(dict.fromkeys(libs))


def find_client_txt(settings: Settings) -> Path | None:
    if settings["client_txt"]:
        p = Path(settings["client_txt"])
        return p if p.exists() else None
    candidates = [lib / "steamapps" / "common" / "Path of Exile 2" / "logs" / "Client.txt" for lib in _steam_libraries()]
    candidates += [
        Path(r"C:\Program Files (x86)\Grinding Gear Games\Path of Exile 2\logs\Client.txt"),
        Path(r"C:\Program Files\Grinding Gear Games\Path of Exile 2\logs\Client.txt"),
    ]
    for p in candidates:
        if p.exists():
            return p
    return None
