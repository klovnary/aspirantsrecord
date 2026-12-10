"""The two windows' pages: /tracker (Campaign Tracker, compact) and /deaths (Death Counter).

Each page is one HTML block redrawn every half second from the engine's snapshot. Clicks come
back as small events (emitEvent), so redrawing never loses a button.
"""
from __future__ import annotations

import random
from datetime import datetime

from nicegui import ui

from .. import __version__
from ..areas import act_order
from .theme import CSS, clock, diff, esc, short

SKULL = ('<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="#d9a35a" stroke-width="1.6" '
         'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3c-4.4 0-8 3.2-8 7.4 '
         '0 2.4 1.2 4.2 3 5.3V19h2.2v-1.8h1.6V19h2.4v-1.8h1.6V19H17v-3.3c1.8-1.1 3-2.9 3-5.3C20 6.2 16.4 3 12 3z"/>'
         '<circle cx="8.8" cy="11" r="1.7"/><circle cx="15.2" cy="11" r="1.7"/><path d="M12 13.4l-.9 1.6h1.8z"/></svg>')
PIN = ('<svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true">'
       '<path d="M4 1.5h4M5 1.5v4L3 7.5h6L7 5.5v-4M6 7.5V11"/></svg>')

HOME = ('<svg width="13" height="13" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true">'
        '<path d="M1.5 6L6 2l4.5 4M3 5v5h2.2V7.6h1.6V10H9V5"/></svg>')


def _page_shell() -> ui.html:
    ui.add_head_html(CSS)
    ui.query("body").style("background:#0c0a08")
    return ui.html("", sanitize=False).classes("w-full")


def _game_running(ctx) -> bool:
    return ctx.game_running()


# ---------------------------------------------------------------- Campaign Tracker
def tracker_page(ctx) -> None:
    root = _page_shell()
    state = {"act": None, "zone_seen": None}

    def on_act(e):
        act = e.args
        state["act"] = None if state["act"] == act else act
        draw()

    ui.on("act", on_act)
    ui.on("deaths", lambda: ctx.windows.toggle_deaths())
    ui.on("pin", lambda: ctx.windows.set_on_top(not ctx.settings["keep_on_top"]))
    ui.on("update", lambda: ctx.updater and ctx.updater.install())
    ui.on("home", lambda: ctx.windows.show_launcher())

    def draw():
        root.set_content(render_tracker(ctx, state))

    draw()
    ui.timer(0.5, draw)


def render_tracker(ctx, state) -> str:
    snap = ctx.engine.snapshot(datetime.now(), _game_running(ctx))
    run = snap["run"]
    pin_on = " on" if ctx.settings["keep_on_top"] else ""
    deaths_on = " on" if ctx.windows.deaths_open else ""
    bar = (f'<div class="bar"><a class="btn" onclick="emitEvent(\'home\')" title="Back to the launcher" aria-label="Launcher">{HOME}</a>'
           f'<span class="title gold">Campaign Tracker</span><span style="flex:1"></span>{_update_btn(ctx)}'
           f'<a class="btn{deaths_on}" onclick="emitEvent(\'deaths\')" title="Open or close the Death Counter">Deaths</a>'
           f'<a class="btn{pin_on}" onclick="emitEvent(\'pin\')" title="Keep on top" aria-label="Keep on top">{PIN}</a></div>')

    w = ctx.watcher
    if w is None:
        return _wrap(bar + _message("Client.txt not found",
                                    "Start Path of Exile 2 once, or set the log's location in settings.json."))
    if not w.caught_up:
        pct = int(w.progress * 100)
        return _wrap(bar + _message("Reading your log…",
                                    f'{pct}%<div class="progress"><div style="width:{pct}%"></div></div>'
                                    '<span class="dim">First start only. Earlier campaigns become your comparisons.</span>'))
    if not run or run["status"] != "live":
        return _wrap(bar + _waiting(snap))

    # current zone change: snap the act strip back to the current act
    if state["zone_seen"] != run["zone"]:
        state["zone_seen"], state["act"] = run["zone"], None

    paused = snap["paused"] or run.get("away")
    label = "PAUSED" if paused else "CAMPAIGN TIME"
    vs, vs_cls = diff(run["vs_last"])
    vs_html = f'<span class="{vs_cls}">{vs} vs last</span>' if vs else '<span class="dim">first run to compare</span>'
    where = f'Act {esc(run["zone_act"])} · <span class="white">{esc(run["zone"])}</span>' if run["zone_act"] \
        else f'<span class="white">{esc(run["zone"] or "")}</span>'
    hero = (f'<div class="hero"><div class="row"><span class="label">{label}</span>'
            f'<span class="flav">Wraeclast, one zone at a time.</span></div>'
            f'<div class="big gold{" pulse" if paused else ""}">{clock(run["elapsed"])}</div>'
            f'<div class="sub"><span>{where}</span>{vs_html}</div></div>')

    acts = [a for a in run["acts"] if a["state"] != "future" or a["act"] != "Int."]
    acts.sort(key=lambda a: act_order(a["act"]))
    cells = ""
    for a in acts:
        sel = " sel" if state["act"] == a["act"] else ""
        if a["state"] == "live":
            cells += f'<div class="cell live{sel}" onclick="emitEvent(\'act\', \'{a["act"]}\')"><div class="n hi">{a["act"]}</div><div class="d grey">now</div></div>'
        elif a["state"] == "done":
            d, c = diff(a["diff"])
            cells += (f'<div class="cell{sel}" onclick="emitEvent(\'act\', \'{a["act"]}\')"><div class="n white">{a["act"]}</div>'
                      f'<div class="d {c}">{d or short(a["seconds"])}</div></div>')
        else:
            cells += f'<div class="cell future"><div class="n">{a["act"]}</div><div class="d">—</div></div>'
    strip = f'<div class="strip" style="grid-template-columns:repeat({len(acts)},minmax(0,1fr))">{cells}</div>'

    show_act = state["act"] or run["focus_act"]
    zones = run["zones"] if show_act == run["focus_act"] else ctx.engine.zones_for_act(show_act, snap["now"])
    zones = [z for z in zones if not z["live"]] + [z for z in zones if z["live"]]   # current zone always last
    rows = ""
    for z in zones:
        if z["live"]:
            last = f'last {short(z["last"])}' if z["last"] is not None else "new"
            rows += (f'<div class="z here"><span class="nm">{esc(z["name"])}</span><span class="t">{short(z["seconds"])}</span>'
                     f'<span class="df dim" style="font-size:12px">{last}</span></div>')
        else:
            d, c = diff(z["diff"])
            if z["last"] is None:
                d, c = "new", "dim"
            rows += (f'<div class="z{" town" if z["town"] else ""}"><span class="nm">{esc(z["name"])}</span>'
                     f'<span class="t">{short(z["seconds"])}</span><span class="df {c}">{d}</span></div>')
    head = (f'<div class="head"><span>Act {esc(show_act)}{" · viewing" if state["act"] else ""}</span>'
            f'<span>{len(zones)} zone{"s" if len(zones) != 1 else ""}</span></div>')
    zone_block = f'<div class="zones">{head}<div class="zlist">{rows}</div></div>'

    foot_left = "" if ctx.windows.deaths_open else f'<span>Deaths <span class="neg">{run["deaths"]}</span></span>'
    status = ('<span><span class="dot" style="background:#7a6e5a"></span>Paused</span>' if paused else
              '<span><span class="dot" style="background:#8fcc7a"></span>Live</span>')
    foot = (f'<div class="foot">{foot_left}<span>Loading {short(run["loading"])}</span>'
            f'<span>In towns {short(run["town"])}</span>{status}</div>')
    return _wrap(bar + hero + strip + zone_block + foot)


def _update_btn(ctx) -> str:
    u = ctx.updater
    if not u or u.status == "idle":
        return ""
    if u.status == "downloading":
        return '<span class="btn upd">Updating…</span>'
    if u.status == "error":
        return f'<a class="btn upd" onclick="emitEvent(\'update\')" title="{esc(u.error)} Click to open the download page.">Update ↗</a>'
    return (f'<a class="btn upd" onclick="emitEvent(\'update\')" '
            f'title="Version {esc(u.latest)} is out. Click to update and restart.">Update</a>')


def _waiting(snap) -> str:
    last = snap["last"]
    run = snap["run"]
    if run and run["status"] == "complete":
        vs = ""
        if last:
            d, c = diff(run["elapsed"] - last["total"])
            vs = f'<br><span class="{c}">{d}</span> <span class="dim">vs last</span>'
        title, body = "Campaign complete", f'{esc(run["character"])} · <span class="hi">{clock(run["elapsed"])}</span>{vs}'
    else:
        title, body = "Waiting for a new character", "The timer starts when a new character enters The Riverbank."
    extra = ""
    if last:
        extra = f'<div class="t2 dim">Last campaign: {esc(last["character"])} · {clock(last["total"])}</div>'
    hero = ('<div class="hero"><div class="row"><span class="label">CAMPAIGN TIME</span>'
            '<span class="flav">The record keeps score.</span></div>'
            f'<div class="big gold">{clock(run["elapsed"]) if run and run["status"] == "complete" else "0:00:00"}</div></div>')
    return hero + f'<div class="msg"><div class="t1">{title}</div><div class="t2">{body}</div>{extra}</div>' + \
        '<div class="foot"><span><span class="dot" style="background:#7a6e5a"></span>Waiting</span><span class="dim">Reads Client.txt only</span></div>'


def _message(t1: str, t2: str) -> str:
    return f'<div class="msg"><div class="t1">{t1}</div><div class="t2">{t2}</div></div>'


def _wrap(inner: str) -> str:
    return f'<div class="ar">{inner}</div>'


# ---------------------------------------------------------------- Death Counter
def deaths_page(ctx) -> None:
    root = _page_shell()
    state = {"count": None, "caption": ""}
    ui.on("tracker", lambda: ctx.windows.focus_tracker())

    def draw():
        root.set_content(render_deaths(ctx, state))

    draw()
    ui.timer(0.5, draw)


def render_deaths(ctx, state) -> str:
    snap = ctx.engine.snapshot(datetime.now(), _game_running(ctx))
    count = snap["deaths"]
    if state["count"] != count:
        if state["count"] is not None and count > state["count"]:
            state["caption"] = random.choice(ctx.settings["captions"] or [""])
        elif not state["caption"]:
            state["caption"] = random.choice(ctx.settings["captions"] or [""])
        state["count"] = count
    char = snap["deaths_char"] or "No character yet"
    ago = "—"
    if snap["last_death"]:
        ago = short((snap["now"] - snap["last_death"]).total_seconds()) + " ago"
        if (snap["now"] - snap["last_death"]).days >= 1:
            ago = f'{(snap["now"] - snap["last_death"]).days}d ago'
    bar = ('<div class="bar"><span class="title gold">Death Counter</span><span style="flex:1"></span>'
           '<a class="btn" onclick="emitEvent(\'tracker\')">Tracker</a></div>')
    hero = (f'<div class="hero" style="background: radial-gradient(ellipse at 85% 20%, rgba(150,40,25,.28), transparent 60%), '
            f'linear-gradient(90deg, rgba(12,10,8,.96), rgba(28,18,10,.9))">'
            f'<div class="row"><span class="label">DEATHS</span><span class="grey" style="font-size:12px">'
            f'<span class="hi">{esc(char)}</span> · this character</span></div>'
            f'<div style="display:flex;align-items:center;gap:10px"><span class="big gold">{count}</span>{SKULL}</div>'
            f'<div class="flav" style="overflow:hidden;text-overflow:ellipsis">{esc(state["caption"])}</div></div>')
    chat = ""
    if ctx.settings["show_chat_strip"]:
        chat = ('<div class="sec"><span class="st">Stream chat</span><span class="sr">viewers can ask</span>'
                '<div style="display:flex;align-items:center;gap:8px"><span class="cin hi" style="border:1px solid #d9a35a;'
                'background:rgba(217,163,90,.14);padding:1px 8px;font-weight:700">!deaths</span><span style="color:#8a6431">→</span>'
                f'<span class="flav" style="flex:1;min-width:0;font-family:Cormorant,serif;font-style:italic;font-size:16px;color:#e2d6be;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">'
                f'{esc(char)} has fallen {count} times</span></div></div>')
    foot = (f'<div class="foot"><span>This session <span class="neg">{snap["session_deaths"]}</span></span>'
            f'<span>Last <span class="white">{ago}</span></span>'
            f'<span class="dim"><span class="dot" style="background:{"#8fcc7a" if not snap["paused"] else "#7a6e5a"}"></span>Client.txt</span></div>')
    return _wrap(bar + hero + chat + '<div style="flex:1"></div>' + foot)


# ---------------------------------------------------------------- Launcher
FIT_JS = """<script>
(function () {
  function fit() {
    var s = Math.min(window.innerWidth / 640, window.innerHeight / 410);
    document.documentElement.style.setProperty('--s', Math.max(0.5, s).toFixed(4));
  }
  window.addEventListener('resize', fit); window.addEventListener('load', fit); fit();
})();
</script>"""


def launcher_page(ctx) -> None:
    ui.add_head_html(FIT_JS)
    root = _page_shell()
    state = {"menu": False}

    def draw():
        root.set_content(render_launcher(ctx, state))

    def menu():
        state["menu"] = not state["menu"]
        draw()

    def tick():
        ctx.settings["auto_open"] = not ctx.settings["auto_open"]
        ctx.settings.save()
        draw()

    def deaths():
        state["menu"] = False
        draw()
        ctx.windows.open_deaths()

    ui.on("tracker", lambda: ctx.windows.open_tracker())
    ui.on("menu", menu)
    ui.on("tick", tick)
    ui.on("deaths", deaths)
    ui.on("settings", lambda: ctx.open_data_folder())
    ui.on("update", lambda: ctx.updater and ctx.updater.install())
    draw()
    ui.timer(1.0, draw)


def render_launcher(ctx, state) -> str:
    art_url = ctx.launcher_art()
    art = (f'<img class="art" src="{art_url}" alt=""><div class="shade"></div>' if art_url else '<div class="noart"></div>')
    head = ('<div class="head"><div class="name gold">Aspirant’s Record</div><div class="rule"><i></i><b></b><i></i></div>'
            '<div class="tag">Promise is cheap.<br>The record keeps score.</div></div>')
    picks = ('<div class="picks">'
             '<div class="pick off" title="The Main App is being built. It arrives in a later update.">'
             '<span class="soon">COMING SOON</span><span class="t">Main App</span>'
             '<span class="s">Characters, Progress and Endgame</span></div>'
             '<a class="pick" onclick="emitEvent(\'tracker\')"><span class="t">Campaign Tracker</span>'
             '<span class="s">Live Timer and Act Progress</span></a></div>')
    menu = ""
    if state["menu"]:
        later = lambda n, d: f'<div class="mi later"><span><span class="n">{n}</span><span class="d">{d}</span></span><span class="go">Later</span></div>'
        menu = ('<div class="menu"><div class="mt">TOOLS</div>'
                '<a class="mi" onclick="emitEvent(\'deaths\')"><span><span class="n">Death Counter</span>'
                '<span class="d">Its own window, beside the tracker</span></span><span class="go">Open ›</span></a>'
                + later("Loot Filter", "Your active filter at a glance")
                + later("Watchlist", "Track items you are hunting for")
                + later("Crafting", "Plan and log your crafts") + '</div>')
    box = "✓" if ctx.settings["auto_open"] else ""
    u = ctx.updater
    upd = ""
    if u and u.status == "available":
        upd = f'<a class="lbtn on" onclick="emitEvent(\'update\')" title="Version {esc(u.latest)} is out. Click to update and restart.">Update</a>'
    elif u and u.status == "downloading":
        upd = '<span class="lbtn on">Updating…</span>'
    credit = " · Art © GGG" if art_url else ""
    foot = ('<div class="lfoot">'
            '<span class="tick" onclick="emitEvent(\'tick\')" title="Skip this screen and open the Campaign Tracker straight away. '
            f'Use the tracker\'s home button to come back here."><span class="box">{box}</span>Auto-open my pick</span>'
            f'<span style="flex:1"></span><span class="ver">Not affiliated with GGG{credit} · v{__version__}</span>{upd}'
            f'<a class="lbtn{" on" if state["menu"] else ""}" onclick="emitEvent(\'menu\')">Tools <span style="font-size:9px;color:#8a7350">▾</span></a>'
            '<a class="lbtn" onclick="emitEvent(\'settings\')" title="Opens the folder with settings.json. A Settings screen comes later.">Settings</a>'
            '</div>')
    return f'<div class="lnfit"><div class="ln">{art}<div class="frame"></div>{head}{picks}{menu}{foot}</div></div>'
