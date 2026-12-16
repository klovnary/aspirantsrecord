"""Small formatters for the Main App."""
from __future__ import annotations

import json
from datetime import datetime

from ..ui.theme import esc


def hm(seconds: float | None) -> str:
    """121h 04m · 4h 16m · 38m."""
    if seconds is None:
        return "—"
    m = int(round(seconds / 60))
    h, m = divmod(m, 60)
    if h >= 100:
        return f"{h + (m >= 30)}h"
    return f"{h}h {m:02d}m" if h else f"{m}m"


def mmss(seconds: float | None) -> str:
    """Map and zone times: 4:05, or 1:02:03."""
    if seconds is None:
        return "—"
    s = int(round(seconds))
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def signed(seconds: float | None) -> str:
    """'-0:19' in green or '+1:04' in red, as HTML."""
    if seconds is None:
        return '<span class="dim">—</span>'
    if abs(seconds) < 0.5:
        return '<span class="grey">±0:00</span>'
    cls = "pos" if seconds < 0 else "neg"
    return f'<span class="{cls}">{"-" if seconds < 0 else "+"}{mmss(abs(seconds))}</span>'


def day(ts: datetime | None) -> str:
    return f"{ts:%b} {ts.day}" if ts else "—"


def stamp(ts: datetime | None) -> str:
    return f"{ts:%b} {ts.day}, {ts:%H:%M}" if ts else "—"


def ago(ts: datetime | None) -> str:
    if not ts:
        return "—"
    s = (datetime.now() - ts).total_seconds()
    if s < 120:
        return "Just now"
    if s < 3600:
        return f"{int(s // 60)}m ago"
    if s < 86400:
        return f"{int(s // 3600)}h ago"
    if s < 86400 * 14:
        return f"{int(s // 86400)}d ago"
    return day(ts)


def js(text) -> str:
    """A value for an inline onclick (JSON, then HTML-escaped)."""
    return esc(json.dumps(text))
