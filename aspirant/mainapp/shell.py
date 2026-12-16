"""Main App window: top bar (league and character pickers), stash-style tabs, left panel, page.

Like the tracker, the page is one HTML block. It is redrawn when the log moves on (checked every
2 seconds), and clicks come back as small events.
"""
from __future__ import annotations

from datetime import datetime

from nicegui import ui

from .. import __version__
from ..ui.theme import CSS as BASE_CSS, esc
from . import pages
from .data import ALL, Records
from .fmt import ago, hm, day
from .style import CSS

TABS = [("journey", "Journey"), ("campaign", "Campaign"), ("rewards", "Rewards"), ("maps", "Maps"),
        ("ascendancy", "Ascendancy"), ("overview", "Overview"), ("characters", "Characters"),
        ("atlas", "Atlas"), ("filter", "Loot Filter")]
BUILT = {"journey", "campaign", "maps", "characters"}
LEAGUE_PAGES = {"characters", "overview", "atlas"}


def main_page(ctx) -> None:
    if not hasattr(ctx, "records"):
        ctx.records = Records(ctx)
    rec = ctx.records
    ui.add_head_html(BASE_CSS + CSS)
    ui.query("body").style("background:#0c0a08")
    root = ui.html("", sanitize=False).classes("w-full")

    leagues = rec.leagues()
    state = {"tab": "journey", "league": leagues[0], "char": None, "run": None, "compare": None, "act": None,
             "seen": None}

    def chars():
        return rec.characters(state["league"])

    def pick_default():
        cs = chars()
        if not cs:
            state["char"] = None
        elif state["char"] not in {c["name"] for c in cs}:
            playing = ctx.engine.current_char
            state["char"] = playing if playing in {c["name"] for c in cs} else cs[0]["name"]

    def draw(force: bool = True):
        v = ctx.engine.version
        if not force and v == state["seen"]:
            return
        state["seen"] = v
        pick_default()
        root.set_content(render(ctx, rec, state))

    def on(name, fn):
        def handler(e):
            arg = e.args
            if isinstance(arg, list):
                arg = arg[0] if arg else None
            fn(arg)
            draw()
        ui.on(name, handler)

    def set_tab(t):
        if t in BUILT:
            state["tab"] = t

    def set_char(n):
        state["char"], state["run"], state["compare"], state["act"] = n, None, None, None
        if state["tab"] in LEAGUE_PAGES:
            state["tab"] = "journey"

    def set_league(l):
        state["league"] = l
        set_char(None)

    on("tab", set_tab)
    on("char", set_char)
    on("league", set_league)
    on("run", lambda r: state.update(run=r, compare=None, act=None))
    on("compare", lambda r: state.update(compare=r))
    on("act", lambda a: state.update(act=None if state["act"] == a else a))
    ui.on("tracker", lambda: ctx.windows.open_tracker())
    ui.on("update", lambda: ctx.updater and ctx.updater.install())
    draw()
    ui.timer(2.0, lambda: draw(force=False))


# ---------------------------------------------------------------- layout
def _select(event: str, options: list[tuple[str, str]], value) -> str:
    opts = "".join(f'<option value="{esc(v)}"{" selected" if v == value else ""}>{esc(t)}</option>' for v, t in options)
    return f'<select onchange="emitEvent(\'{event}\', this.value)">{opts}</select>'


def render(ctx, rec: Records, state) -> str:
    league, tab = state["league"], state["tab"]
    cs = rec.characters(league)
    c = rec.character(state["char"]) if state["char"] else None

    # top bar
    lsel = _select("league", [(l, l) for l in rec.leagues()], league)
    copts = [(x["name"], f'{x["name"]} · {x["class"]} {x["level"]}') for x in cs] or [("", "No characters yet")]
    csel = _select("char", copts, state["char"] or "")
    u = ctx.updater
    upd = ""
    if u and u.status == "available":
        upd = f'<a class="ma-btn upd" onclick="emitEvent(\'update\')" title="Version {esc(u.latest)} is out. Click to update.">Update</a>'
    top = (f'<div class="ma-top"><span class="ma-word gold">Aspirant’s Record</span>'
           f'<label class="ma-pick">LEAGUE {lsel}</label><label class="ma-pick">CHARACTER {csel}</label>'
           f'<span class="ma-sp"></span>{upd}<a class="ma-btn" onclick="emitEvent(\'tracker\')">Open Campaign Tracker</a></div>')

    # tabs
    tabs = []
    for key, label in TABS:
        if key not in BUILT:
            tabs.append(f'<span class="ma-tab off" title="Coming in a later update">{label}</span>')
        else:
            on = " on" if key == tab else ""
            tabs.append(f'<a class="ma-tab{on}" onclick="emitEvent(\'tab\', \'{key}\')">{label}</a>')
    live = ctx.watcher is not None
    watch = (f'<span class="ma-watch"><i style="{"" if live else "background:#7a6e5a"}"></i>'
             f'<b style="font-weight:400">{"Watching Client.txt" if live else "Client.txt not found"}</b></span>')
    tabrow = f'<div class="ma-tabs">{"".join(tabs)}{watch}</div>'

    league_page = tab in LEAGUE_PAGES
    left = _left(rec, state, c, cs, league_page)
    if not c and not league_page:
        page = ('<div class="pg"><div class="empty" style="margin:40px auto">No characters in this league yet. '
                'They appear here after their first level-up.</div></div>')
    else:
        page = pages.PAGES[tab](ctx, rec, state, c)
    return f'<div class="ma">{top}{tabrow}<div class="ma-body">{left}{page}</div></div>'


def _st(label: str, value: str) -> str:
    return f'<div class="lp-st"><span>{label}</span><span>{value}</span></div>'


def _left(rec: Records, state, c, cs, league_page: bool) -> str:
    league = state["league"]
    out = []
    sessions = rec.sessions(league)
    if league_page or not c:
        out.append('<div class="lp-banner"><div class="lp-name gold">All characters</div>'
                   f'<div class="lp-bar">{len(cs)} character{"s" if len(cs) != 1 else ""} this league</div>'
                   f'<div class="lp-bar dim">{esc(league)}</div></div>')
        played = sum(x["played"] for x in cs)
        out.append('<div class="lp-h">Record</div>')
        out.append(_st("Time played", hm(played)))
        out.append(_st("Deaths", f'{sum(x["deaths"] for x in cs):,}'))
        out.append(_st("Maps run", f'{sum(x["maps"] for x in cs):,}'))
        out.append(_st("Highest level", str(max((x["level"] for x in cs), default=0) or "—")))
        out.append(_st("Ascended", str(sum(1 for x in cs if x["ascended"]))))
        out.append('<div class="lp-h">This league</div>')
        out.append(_st("Sessions", str(len(sessions))))
        if sessions:
            out.append(_st("Last session", f'{day(sessions[0]["start"])} · {hm(sessions[0]["played"])}'))
    else:
        t = rec.timeline(c["name"])
        asc = c["ascended"]
        out.append(f'<div class="lp-banner"><div class="lp-name gold">{esc(c["name"])}</div>'
                   f'<div class="lp-bar">Level {c["level"]} · {esc(c["base"])}</div>'
                   f'<div class="lp-bar">{esc(asc[1]) if asc else "Not yet ascended"}</div>'
                   f'<div class="lp-bar dim">{esc(c["league"])}</div></div>')
        out.append('<div class="lp-h">Record</div>')
        out.append(_st("Time played", hm(c["played"])))
        out.append(_st("Deaths", f'{c["deaths"]:,}'))
        out.append(_st("Maps run", f'{c["maps"]:,}'))
        out.append(_st("Campaign", hm(t["campaign"][2]) if t["campaign"] else "Not finished"))
        out.append(_st("First ascension", f'at {hm(t["ascended"][0])}' if t["ascended"] else "—"))
        out.append(_st("Last played", ago(c["last"])))
        mine = [s for s in sessions if s["chars"].get(c["name"])]
        if mine:
            s = mine[0]
            gained = sum(1 for ts, lv, cls in c["levels"] if s["start"] <= ts <= s["end"])
            maps = sum(1 for m in rec.maps_of(c["name"]) if s["start"] <= m["start"] <= s["end"])
            out.append('<div class="lp-h">This session</div>')
            out.append(_st("Played", f'{hm(s["chars"][c["name"]])} · {day(s["start"])}'))
            out.append(_st("Levels gained", str(gained)))
            out.append(_st("Maps · Deaths", f'{maps} · {s["deaths"]}'))

    # personal bests (league wide)
    runs = [r for r in rec.runs() if r["full"] and r["character"] in {x["name"] for x in cs}]
    best = min(runs, key=lambda r: r["total"], default=None)
    maps = [m for m in rec.maps_of(league=league) if m["seconds"] > 30]
    fast = min(maps, key=lambda m: m["seconds"], default=None)
    days: dict = {}
    for m in maps:
        days[m["start"].date()] = days.get(m["start"].date(), 0) + 1
    bday = max(days.items(), key=lambda kv: kv[1], default=None)
    longest = max(sessions, key=lambda s: s["played"], default=None)
    out.append('<div class="lp-h">Personal bests</div>')
    out.append(_st("Best campaign", f'{hm(best["total"])}' if best else "—"))
    out.append(_st("Fastest map", f'{_mmss(fast["seconds"])} · {esc(fast["name"])}' if fast else "—"))
    out.append(_st("Best map day", f'{bday[1]} maps · {bday[0]:%b %d}' if bday else "—"))
    out.append(_st("Longest session", hm(longest["played"]) if longest else "—"))

    out.append('<div class="lp-h">Recent characters</div>')
    for x in cs[:5]:
        out.append(f'<div class="lp-rc"><a onclick="emitEvent(\'char\', {_js(x["name"])})">{esc(x["name"])}</a>'
                   f'<span>{esc(x["class"])} {x["level"]}</span></div>')
    out.append('<div class="lp-foot">Reads Client.txt only. Never writes game files. '
               'Not affiliated with Grinding Gear Games.</div>')
    return f'<div class="lp">{"".join(out)}</div>'


def _mmss(s: float) -> str:
    s = int(round(s))
    return f"{s // 60}:{s % 60:02d}"


def _js(text: str) -> str:
    import json
    return esc(json.dumps(text))
