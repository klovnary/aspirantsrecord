"""Main App window: top bar (league and character pickers), tabs, left panel, page.

Like the tracker, the page is one HTML block. It is redrawn when the log moves on (checked every
2 seconds), and clicks come back as small events.
"""
from __future__ import annotations

import webbrowser
from datetime import datetime

from nicegui import ui

from ..ui.theme import esc
from . import pages, pages2
from .data import ALL, Records
from .fmt import ago, day, hm, js, mmss
from .style import CSS

TABS = [("journey", "Journey"), ("campaign", "Campaign"), ("rewards", "Rewards"), ("maps", "Maps"),
        ("ascendancy", "Ascendancy"), ("overview", "Overview"), ("characters", "Characters"),
        ("atlas", "Atlas"), ("filter", "Loot Filter")]
LEAGUE_PAGES = {"characters", "overview", "atlas", "filter"}
PAGES = {**pages.PAGES, **pages2.PAGES}
LINKS = {"filterblade": "https://www.filterblade.xyz/?game=Poe2"}


def main_page(ctx) -> None:
    if not hasattr(ctx, "records"):
        ctx.records = Records(ctx)
    rec = ctx.records
    ui.add_head_html(CSS)
    ui.query("body").style("background:#0b0907")
    # Pages are pushed through arSet(): while a dropdown (league, character, compare) is open, the
    # new page waits until it closes. Redrawing under an open dropdown closed it before you could pick.
    ui.add_body_html("""<script>
    window.arPending = null;
    window.arSet = function (html) {
      const a = document.activeElement;
      if (a && a.tagName === 'SELECT') { window.arPending = html; return; }
      const el = document.getElementById('ar-root');
      if (el) { el.innerHTML = html; window.arPending = null; }
    };
    document.addEventListener('focusout', function (e) {
      if (e.target.tagName === 'SELECT' && window.arPending !== null) setTimeout(function () {
        if (window.arPending !== null) window.arSet(window.arPending); }, 0);
    });
    </script>""")
    holder = ui.html('<div id="ar-root"></div>', sanitize=False).classes("w-full")

    class _Root:
        def set_content(self, html: str) -> None:
            import json as _json
            ui.run_javascript(f"arSet({_json.dumps(html)})")
    root = _Root()

    leagues = rec.leagues()
    state = {"tab": ctx.settings.data.get("main_tab", "journey"), "league": leagues[0], "char": None, "run": None,
             "compare": None, "act": None, "seen": None}
    if state["tab"] not in PAGES:
        state["tab"] = "journey"

    def pick_default():
        names = {c["name"] for c in rec.characters(state["league"])}
        if not names:
            state["char"] = None
        elif state["char"] not in names:
            playing = ctx.engine.current_char
            state["char"] = playing if playing in names else rec.characters(state["league"])[0]["name"]

    def draw(force: bool = True):
        v = ctx.engine.version
        if not force and v == state["seen"]:
            return
        state["seen"] = v
        pick_default()
        try:
            root.set_content(render(ctx, rec, state))
        except Exception as exc:          # one broken page must never take the window down
            import traceback
            traceback.print_exc()
            root.set_content(f'<div class="ma" style="display:block;padding:30px">Something went wrong drawing this page: {esc(exc)}</div>')

    def on(name, fn):
        def handler(e):
            arg = e.args
            if isinstance(arg, list):
                arg = arg[0] if arg else None
            fn(arg)
            draw()
        ui.on(name, handler)

    def set_tab(t):
        if t in PAGES:
            state["tab"] = t
            ctx.settings.data["main_tab"] = t
            ctx.settings.save()

    def set_char(n):
        state["char"], state["run"], state["compare"], state["act"] = n, None, None, None
        if state["tab"] in LEAGUE_PAGES:
            state["tab"] = "journey"

    def set_league(l):
        state["league"] = l
        state["char"], state["run"], state["compare"], state["act"] = None, None, None, None

    def mark(slot):
        """Ascendancy: tick (or untick) a later ascension by hand; the log only shows the first."""
        if not state["char"]:
            return
        marks = ctx.store.get("ascension_marks", {}) or {}
        mine = marks.setdefault(state["char"], {})
        key = str(slot)
        if key in mine:
            del mine[key]
        else:
            mine[key] = datetime.now().isoformat(timespec="minutes")
        ctx.store.put("ascension_marks", marks)

    on("tab", set_tab)
    on("char", set_char)
    on("league", set_league)
    on("run", lambda r: state.update(run=r, compare=None, act=None))
    on("compare", lambda r: state.update(compare=r))
    on("act", lambda a: state.update(act=None if state["act"] == a else a))
    on("mark", mark)
    on("link", lambda k: LINKS.get(k) and webbrowser.open(LINKS[k]))
    ui.on("tracker", lambda: ctx.windows.open_tracker())
    ui.on("update", lambda: ctx.updater and ctx.updater.install())
    ui.timer(0.1, draw, once=True)          # first draw once the page (and arSet) is there
    ui.timer(2.0, lambda: draw(force=False))


# ---------------------------------------------------------------- layout
def _select(event: str, options: list[tuple[str, str]], value) -> str:
    opts = "".join(f'<option value="{esc(v)}"{" selected" if v == value else ""}>{esc(t)}</option>' for v, t in options)
    return f'<select onchange="this.blur(); emitEvent(\'{event}\', this.value)">{opts}</select>'


def render(ctx, rec: Records, state) -> str:
    league, tab = state["league"], state["tab"]
    cs = rec.characters(league)
    c = rec.character(state["char"]) if state["char"] else None

    lsel = _select("league", [(l, l) for l in rec.leagues()], league)
    copts = [(x["name"], f'{x["name"]} · {x["class"]} {x["level"]}') for x in cs] or [("", "No characters yet")]
    csel = _select("char", copts, state["char"] or "")
    u = ctx.updater
    upd = ""
    if u and u.status == "available":
        upd = f'<a class="ma-btn upd" onclick="emitEvent(\'update\')" title="Version {esc(u.latest)} is out. Click to update.">Update</a>'
    top = (f'<div class="ma-top"><span class="ma-word gold">Aspirant’s Record</span>'
           f'<label class="ma-pick"><span>LEAGUE</span>{lsel}</label><label class="ma-pick"><span>CHARACTER</span>{csel}</label>'
           f'<span class="ma-sp"></span>{upd}<a class="ma-btn" onclick="emitEvent(\'tracker\')">Open Campaign Tracker</a></div>')

    tabs = "".join(f'<a class="ma-tab{" on" if key == tab else ""}" onclick="emitEvent(\'tab\', \'{key}\')">{label}</a>'
                   for key, label in TABS)
    live = ctx.watcher is not None
    watch = (f'<span class="ma-watch"><i class="{"" if live else "off"}"></i>'
             f'<b style="font-weight:400">{"Watching Client.txt" if live else "Client.txt not found"}</b></span>')
    tabrow = f'<div class="ma-tabs">{tabs}{watch}</div>'

    league_page = tab in LEAGUE_PAGES
    left = _left(ctx, rec, state, c, cs, league_page)
    if not c and not league_page:
        page = ('<div class="pg"><div class="empty" style="margin:40px auto">No characters in this league yet. '
                'They appear here after their first level-up.</div></div>')
    else:
        page = PAGES[tab](ctx, rec, state, c)
    return f'<div class="ma">{top}{tabrow}<div class="ma-body">{left}{page}</div></div>'


def _kv(label: str, value: str, cls: str = "", click: str = "") -> str:
    on = f' onclick="{click}"' if click else ""
    return f'<div class="kv2 {cls}{" click" if click else ""}"{on}><span>{label}</span><span>{value}</span></div>'


def _sec(title: str, body: str, grow: bool = False, right: str = "") -> str:
    return (f'<div class="lp-sec{" grow" if grow else ""}"><div class="sh"><span>{title}</span><span>{right}</span></div>'
            f'<div class="card">{body}</div></div>')


def _tile(k: str, v: str, cls: str = "") -> str:
    return f'<div class="tile"><div class="k">{k}</div><div class="v {cls}">{v}</div></div>'


def _left(ctx, rec: Records, state, c, cs, league_page: bool) -> str:
    league = state["league"]
    out = []
    sessions = rec.sessions(league)
    if league_page or not c:
        out.append('<div class="lp-banner"><div class="lp-name gold">All characters</div>'
                   f'<div class="lp-sub">{len(cs)} character{"s" if len(cs) != 1 else ""} this league</div>'
                   f'<div class="lp-tags"><span class="tag dim">{esc(league)}</span></div></div>')
        out.append('<div class="tiles">'
                   + _tile("Played", hm(sum(x["played"] for x in cs)))
                   + _tile("Deaths", f'{sum(x["deaths"] for x in cs):,}', "neg")
                   + _tile("Maps", f'{sum(x["maps"] for x in cs):,}')
                   + _tile("Top level", str(max((x["level"] for x in cs), default=0) or "—")) + '</div>')
        first = min((x["first"] for x in cs), default=None)
        days = len({s["start"].date() for s in sessions})
        out.append(_sec("This league", _kv("Started", day(first)) + _kv("Days played", str(days))
                        + _kv("Sessions", str(len(sessions)))
                        + _kv("Ascended", f'{sum(1 for x in cs if x["ascended"])} of {len(cs)}')))
    else:
        asc = c["ascended"]
        tags = (f'<span class="tag gold">{esc(asc[1]) if asc else esc(c["base"])}</span>'
                f'<span class="tag dim">{esc(c["league"])}</span>')
        out.append(f'<div class="lp-banner"><div class="lp-name gold">{esc(c["name"])}</div>'
                   f'<div class="lp-sub">Level {c["level"]} {esc(c["base"])} · last played {_ago_l(c["last"])}</div>'
                   f'<div class="lp-tags">{tags}</div></div>')
        t = rec.timeline(c["name"])
        out.append('<div class="tiles">'
                   + _tile("Played", hm(c["played"]))
                   + _tile("Deaths", f'{c["deaths"]:,}', "neg" if c["deaths"] else "")
                   + _tile("Maps", f'{c["maps"]:,}')
                   + _tile("Campaign", hm(t["campaign"][2]) if t["campaign"] else "—") + '</div>')
        mine = [s for s in sessions if s["chars"].get(c["name"])]
        if mine:
            s = mine[0]
            gained = sum(1 for ts, lv, cls in c["levels"] if s["start"] <= ts <= s["end"])
            maps = sum(1 for m in rec.maps_of(c["name"]) if s["start"] <= m["start"] <= s["end"])
            title = "This session" if (datetime.now() - s["end"]).total_seconds() < 3600 else "Last session"
            out.append(_sec(title, _kv("Played", hm(s["chars"][c["name"]])) + _kv("Levels gained", str(gained))
                            + _kv("Maps", str(maps)) + _kv("Deaths", str(s["deaths"])), right=day(s["start"])))

    # personal bests (league wide)
    names = {x["name"] for x in cs}
    runs = [r for r in rec.runs() if r["full"] and r["character"] in names]
    best = min(runs, key=lambda r: r["total"], default=None)
    maps = [m for m in rec.maps_of(league=league) if m["seconds"] > 30 and m["character"] in names]
    fast = min(maps, key=lambda m: m["seconds"], default=None)
    days: dict = {}
    for m in maps:
        days[m["start"].date()] = days.get(m["start"].date(), 0) + 1
    bday = max(days.items(), key=lambda kv: kv[1], default=None)
    longest = max(sessions, key=lambda s: s["played"], default=None)
    out.append(_sec("Personal bests",
                    _kv("Best campaign", hm(best["total"]) if best else "—")
                    + _kv("Fastest map", f'{mmss(fast["seconds"])} · {esc(fast["name"])}' if fast else "—")
                    + _kv("Best map day", f'{bday[1]} maps · {bday[0]:%b} {bday[0].day}' if bday else "—")
                    + _kv("Longest session", hm(longest["played"]) if longest else "—")))

    rc = "".join(_kv(esc(x["name"]), f'{esc(x["class"])} {x["level"]}', "cur" if x["name"] == state["char"] and not league_page else "",
                     click=f"emitEvent('char', {js(x['name'])})") for x in cs)
    out.append(_sec("Characters", f'<div class="tbody">{rc}</div>', grow=True, right=str(len(cs))))
    out.append('<div class="lp-foot">Reads Client.txt only. Never writes game files. '
               'Not affiliated with Grinding Gear Games.</div>')
    return f'<div class="lp">{"".join(out)}</div>'


def _ago_l(ts) -> str:
    a = ago(ts)
    return a.lower() if a.endswith("ago") or a == "Just now" else a
