"""The two windows' pages: /tracker (Campaign Tracker, compact) and /deaths (Death Counter).

Each page is one HTML block redrawn every half second from the engine's snapshot. Clicks come
back as small events (emitEvent), so redrawing never loses a button.
"""
from __future__ import annotations

import random
import time
from datetime import datetime

from nicegui import ui

from .. import __version__
from ..areas import act_order
from .theme import CSS, clock, diff, esc, short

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
ZOOM_JS = """<script>
(function () {
  var root = document.documentElement;
  function flag(name, on) { if (on) root.setAttribute(name, ''); else root.removeAttribute(name); }
  function fit() {
    // Zoom the 360px-wide layout to the window. The height term only kicks in for very short
    // windows, so the timer block and the Death Counter always fit at full size.
    var z = Math.min(window.innerWidth / 360, window.innerHeight / 268);
    z = Math.min(1.6, Math.max(0.3, z));   // always fit whole: never cut the bottom off
    root.style.setProperty('--z', z.toFixed(4));
    flag('data-short', window.innerHeight / z < 430);
    room();
  }
  var stripH = 52;
  function room() {
    var ar = document.querySelector('.ar');
    if (!ar) return;
    function h(sel) { var e = ar.querySelector(':scope > ' + sel); return e ? e.offsetHeight : 0; }
    flag('data-compact', false);       // measure the timer and counter at their normal size
    var strip = ar.querySelector(':scope > .strip');
    if (strip && strip.offsetHeight) stripH = strip.offsetHeight;
    var free = ar.clientHeight - h('.bar') - h('.hero') - h('.dpanel') - h('.foot');
    var hasStrip = !!strip, hasZones = !!ar.querySelector(':scope > .zones'), hasMsg = !!ar.querySelector(':scope > .msg');
    flag('data-nozones', hasZones && free - (hasStrip ? stripH : 0) < 44);
    flag('data-nostrip', hasStrip && free < stripH);
    var noZones = hasZones && free - (hasStrip ? stripH : 0) < 44, noMsg = hasMsg && free < 120;
    flag('data-nomsg', noMsg);
    // Nothing left between them: the timer and the Death Counter grow into the free room.
    flag('data-compact', noZones || noMsg);
  }
  window.addEventListener('resize', fit); window.addEventListener('load', fit); fit();
  new MutationObserver(room).observe(document.documentElement, { childList: true, subtree: true });
})();
</script>"""


def tracker_page(ctx) -> None:
    ui.add_head_html(ZOOM_JS)
    root = _page_shell()
    state = {"act": None, "zone_seen": None, "deaths": {}}

    def on_act(e):
        act = e.args
        state["act"] = None if state["act"] == act else act
        draw()

    ui.on("act", on_act)

    def on_view(e):
        state["view"] = e.args if isinstance(e.args, str) else (e.args or [None])[0]
        draw()

    ui.on("view", on_view)
    ui.on("deaths", lambda: ctx.windows.toggle_deaths())
    ui.on("popout", lambda: ctx.windows.open_deaths())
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
    deaths_on = " on" if (ctx.windows.deaths_open or ctx.settings["deaths_mode"] == "attached") else ""
    bar = (f'<div class="bar"><a class="btn" onclick="emitEvent(\'home\')" title="Back to the launcher" aria-label="Launcher">{HOME}</a>'
           f'<span class="title gold">Campaign Tracker</span><span style="flex:1"></span>{_update_btn(ctx)}{{VIEW}}'
           f'<a class="btn{deaths_on}" onclick="emitEvent(\'deaths\')" title="Show or hide the Death Counter">Deaths</a>'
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
    maps = snap.get("maps")
    live = bool(run and run["status"] == "live")
    complete = bool(run and run["status"] == "complete" and run["character"] == snap["deaths_char"])
    view = "campaign" if live else (state.get("view") or ("maps" if maps else "campaign"))
    switch = ""
    if not live and maps and complete:
        other = "campaign" if view == "maps" else "maps"
        switch = (f'<a class="btn" onclick="emitEvent(\'view\', \'{other}\')" '
                  f'title="Switch view">{"Campaign" if other == "campaign" else "Maps"}</a>')
    bar = bar.replace("{VIEW}", switch)
    if not live and view == "maps" and maps:
        return _wrap(bar + _mapping(ctx, state, snap))
    if not live and not complete:
        panel = _deaths_panel(ctx, state, snap) if _deaths_attached(ctx) else ""
        return _wrap(bar + _waiting(snap, panel))

    # current zone change: snap the act strip back to the current act
    if state["zone_seen"] != run["zone"]:
        state["zone_seen"], state["act"] = run["zone"], None

    paused = live and (snap["paused"] or run.get("away"))
    label = "PAUSED" if paused else ("CAMPAIGN TIME" if live else "CAMPAIGN COMPLETE")
    if live:
        vs, vs_cls = diff(run["vs_last"])
        vs_html = f'<span class="{vs_cls}">{vs} vs last</span>' if vs else '<span class="dim">first run to compare</span>'
        where = f'Act {esc(run["zone_act"])} · <span class="white">{esc(run["zone"])}</span>' if run["zone_act"] \
            else f'<span class="white">{esc(run["zone"] or "")}</span>'
    else:
        last = snap["last"]
        vs, vs_cls = diff(run["elapsed"] - last["total"]) if last else ("", "")
        vs_html = f'<span class="{vs_cls}">{vs} vs last</span>' if vs else '<span class="dim">first campaign</span>'
        where = (f'<span class="white">{esc(run["character"])}</span> · '
                 f'{esc(run["char_class"] or "")} {run["level"] or ""}')
    flav = "Wraeclast, one zone at a time." if live else "The record keeps score."
    hero = (f'<div class="hero"><div class="row"><span class="label">{label}</span>'
            f'<span class="flav">{flav}</span></div>'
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
            shown = short(a["seconds"]) if not live else (d or short(a["seconds"]))
            tip = f'Act {a["act"]} · {short(a["seconds"])}' + (f' ({d} vs last)' if d else "")
            cells += (f'<div class="cell{sel}" title="{tip}" onclick="emitEvent(\'act\', \'{a["act"]}\')"><div class="n white">{a["act"]}</div>'
                      f'<div class="d {c if d else "white"}">{shown}</div></div>')
        else:
            cells += f'<div class="cell future"><div class="n">{a["act"]}</div><div class="d">—</div></div>'
    strip = f'<div class="strip" style="grid-template-columns:repeat({len(acts)},minmax(0,1fr))">{cells}</div>'

    show_act = state["act"] or run["focus_act"]
    zones = run["zones"] if show_act == run["focus_act"] else ctx.engine.zones_for_act(show_act, snap["now"])
    zones = [z for z in zones if not z["live"]] + [z for z in zones if z["live"]]   # current zone always last
    rows = ""                           # newest first: the list is drawn bottom-up (see .zlist)
    for z in zones:
        if z["live"]:
            last = f'last {short(z["last"])}' if z["last"] is not None else "new"
            rows = (f'<div class="z here"><span class="nm">{esc(z["name"])}</span><span class="t">{short(z["seconds"])}</span>'
                     f'<span class="df dim" style="font-size:12px">{last}</span></div>') + rows
        else:
            d, c = diff(z["diff"])
            if z["last"] is None:
                d, c = "new", "dim"
            rows = (f'<div class="z{" town" if z["town"] else ""}"><span class="nm">{esc(z["name"])}</span>'
                     f'<span class="t">{short(z["seconds"])}</span><span class="df {c}">{d}</span></div>') + rows
    head = (f'<div class="head"><span>Act {esc(show_act)}{" · viewing" if state["act"] else ""}</span>'
            f'<span>{len(zones)} zone{"s" if len(zones) != 1 else ""}</span></div>')
    zone_block = f'<div class="zones">{head}<div class="zlist">{rows}</div></div>'

    attached = _deaths_attached(ctx)
    panel = _deaths_panel(ctx, state, snap) if attached else ""
    shown = attached or ctx.windows.deaths_open
    readout = f'<span>Deaths <span class="neg">{run["deaths"]}</span></span>'
    foot_left = "" if shown else readout
    status = ('<span><span class="dot" style="background:#7a6e5a"></span>Paused</span>' if paused else
              '<span><span class="dot" style="background:#8fcc7a"></span>Live</span>' if live else
              '<span><span class="dot" style="background:#d9a35a"></span>Complete</span>')
    foot = (f'<div class="foot">{foot_left}<span>Loading {short(run["loading"])}</span>'
            f'<span>In towns {short(run["town"])}</span>{status}</div>')
    return _wrap(bar + hero + panel + strip + zone_block + foot)   # counter sits right under the timer


def _mapping(ctx, state, snap) -> str:
    """After the campaign: the map you're in (or the last one), today's totals and recent maps."""
    m = snap["maps"]
    cur, today = m["cur"], m["today"]
    label = "IN MAP" if m["in_map"] else "LAST MAP"
    avg = f'avg {short(today["avg"])}' if today["avg"] else ""
    hero = (f'<div class="hero"><div class="row"><span class="label">{label}</span>'
            '<span class="flav">One map at a time.</span></div>'
            f'<div class="big gold">{clock(cur["seconds"])}</div>'
            f'<div class="sub"><span><span class="white">{esc(cur["name"])}</span> · {esc(cur["tier"])}</span>'
            f'<span class="dim">{avg}</span></div></div>')
    panel = _deaths_panel(ctx, state, snap) if _deaths_attached(ctx) else ""
    cell = lambda n, d, cls="white": f'<div class="cell future-free"><div class="n grey">{n}</div><div class="d {cls}">{d}</div></div>'
    strip = ('<div class="strip" style="grid-template-columns:repeat(3,minmax(0,1fr))">'
             + cell("Maps today", today["count"])
             + cell("Time", short(today["seconds"]))
             + cell("Deaths", today["deaths"], "neg" if today["deaths"] else "white") + '</div>')
    rows = ""                                     # newest first: drawn bottom-up like the zones
    for r in m["recent"]:
        dd = f'<span class="df neg" title="Deaths">{r["deaths"]}</span>' if r["deaths"] else '<span class="df dim">—</span>'
        rows = (f'<div class="z{" here" if r["live"] else ""}"><span class="nm">{esc(r["name"])} '
                f'<span class="tier">{esc(r["tier"])}</span></span><span class="t">{short(r["seconds"])}</span>{dd}</div>') + rows
    head = (f'<div class="head"><span>Recent maps</span><span>Time · Deaths</span></div>')
    zone_block = f'<div class="zones">{head}<div class="zlist">{rows}</div></div>'
    run = snap["run"]
    camp = (f'<span>Campaign {clock(run["elapsed"])}</span>'
            if run and run["status"] == "complete" and run["character"] == snap["deaths_char"] else "")
    paused = snap["paused"]
    status = ('<span><span class="dot" style="background:#7a6e5a"></span>Paused</span>' if paused else
              '<span><span class="dot" style="background:#8fcc7a"></span>In map</span>' if m["in_map"] else
              '<span><span class="dot" style="background:#d9a35a"></span>Between maps</span>')
    foot = f'<div class="foot">{camp}<span>{m["total"]} maps</span>{status}</div>'
    return hero + panel + strip + zone_block + foot


POPOUT = ('<svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true">'
          '<path d="M7 1.5h3.5V5M10.5 1.5L6 6M9 7.5v3H1.5V3h3"/></svg>')


def _deaths_panel(ctx, state, snap) -> str:
    """The Death Counter inside the tracker. Pop it out into its own window with the corner button."""
    count = snap["deaths"]
    _death_tick(ctx, state["deaths"], count)
    hot = " hot" if time.monotonic() < state["deaths"].get("flash", 0) else ""
    last = _ago((snap["now"] - snap["last_death"]).total_seconds()) if snap["last_death"] else "—"
    char = snap["deaths_char"]
    return ('<div class="dpanel">'
            f'<div class="dp-num gold{hot}">{count}</div>'
            '<div class="dp-mid">'
            f'<div class="dp-label">Deaths<span class="dp-char">{" · " + esc(char) if char else ""}</span></div>'
            f'<div class="dp-cap">{esc(state["deaths"].get("caption", ""))}</div>'
            f'<div class="dp-stats">Session <b class="neg">{snap["session_deaths"]}</b><span class="sep"></span>Last <b>{last}</b></div>'
            '</div>'
            f'<a class="dp-pop" onclick="emitEvent(\'popout\')" title="Pop out into its own window" aria-label="Pop out">{POPOUT}</a>'
            '</div>')


def _deaths_attached(ctx) -> bool:
    return ctx.settings["deaths_mode"] == "attached" and not ctx.windows.deaths_open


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


def _waiting(snap, panel: str = "") -> str:
    last = snap["last"]
    run = snap["run"]
    hint = ""
    if run and run["status"] == "complete":
        vs = ""
        if last:
            d, c = diff(run["elapsed"] - last["total"])
            vs = f'<br><span class="{c}">{d}</span> <span class="dim">vs last</span>'
        title, body = "Campaign complete", f'{esc(run["character"])} · <span class="hi">{clock(run["elapsed"])}</span>{vs}'
    else:
        title, body = "Waiting for a new character", "The timer starts when a new character enters The Riverbank."
        hint = " hint"
    extra = ""
    if last:
        extra = f'<div class="t2 dim">Last campaign: {esc(last["character"])} · {clock(last["total"])}</div>'
    hero = ('<div class="hero"><div class="row"><span class="label">CAMPAIGN TIME</span>'
            '<span class="flav">The record keeps score.</span></div>'
            f'<div class="big gold">{clock(run["elapsed"]) if run and run["status"] == "complete" else "0:00:00"}</div></div>')
    return hero + panel + f'<div class="msg"><div class="t1">{title}</div><div class="t2{hint}">{body}</div>{extra}</div>' + \
        '<div class="foot"><span><span class="dot" style="background:#7a6e5a"></span>Waiting</span></div>'


def _message(t1: str, t2: str) -> str:
    return f'<div class="msg"><div class="t1">{t1}</div><div class="t2">{t2}</div></div>'


def _wrap(inner: str) -> str:
    return f'<div class="ar">{inner}</div>'


# ---------------------------------------------------------------- Death Counter
def deaths_page(ctx) -> None:
    root = _page_shell()
    state = {"count": None, "caption": "", "html": "", "flash": 0}
    ui.on("tracker", lambda: ctx.windows.focus_tracker())
    ui.on("attach", lambda: ctx.windows.attach_deaths())
    ui.on("pin", lambda: ctx.windows.set_on_top(not ctx.settings["keep_on_top"]))

    def draw():
        html = render_deaths(ctx, state)
        if html != state["html"]:       # only redraw on change, so the death flash plays once
            state["html"] = html
            root.set_content(html)

    draw()
    ui.timer(0.5, draw)


def _new_caption(ctx, current: str) -> str:
    pool = [c for c in (ctx.settings["captions"] or [""]) if c != current] or [current]
    return random.choice(pool)


def _ago(seconds: float) -> str:
    m = int(seconds // 60)
    if m < 1:
        return "Just now"
    if m < 60:
        return f"{m}m ago"
    h, m = divmod(m, 60)
    if h < 24:
        return f"{h}h {m}m ago"
    return f"{h // 24}d ago"


def _death_tick(ctx, state, count: int) -> None:
    """New caption on every death (never the same twice in a row), and mark the moment for the flash."""
    if state.get("count") != count:
        if state.get("count") is not None and count > state["count"]:
            state["caption"] = _new_caption(ctx, state.get("caption", ""))
            state["flash"] = time.monotonic() + 1.5
        elif not state.get("caption"):
            state["caption"] = random.choice(ctx.settings["captions"] or [""])
        state["count"] = count


def render_deaths(ctx, state) -> str:
    """Stream-friendly: the number scales with the window, nothing touches the edges, and the
    buttons only show while the mouse is over the window (so a window capture stays clean)."""
    snap = ctx.engine.snapshot(datetime.now(), _game_running(ctx))
    count = snap["deaths"]
    _death_tick(ctx, state, count)
    char = snap["deaths_char"]
    last = _ago((snap["now"] - snap["last_death"]).total_seconds()) if snap["last_death"] else "—"
    flash = " flash" if time.monotonic() < state["flash"] else ""
    pin_on = " on" if ctx.settings["keep_on_top"] else ""
    tools = ('<div class="dc-tools">'
             '<a class="btn" onclick="emitEvent(\'attach\')" title="Put the counter back inside the Campaign Tracker">Attach</a>'
             '<a class="btn" onclick="emitEvent(\'tracker\')" title="Show the Campaign Tracker">Tracker</a>'
             f'<a class="btn{pin_on}" onclick="emitEvent(\'pin\')" title="Keep on top" aria-label="Keep on top">{PIN}</a></div>')
    chat = ""
    if ctx.settings["show_chat_strip"]:
        chat = '<div class="dc-chat">Type <b>!deaths</b> in chat</div>'
    body = (f'<div class="dc">{tools}'
            '<div class="dc-main"><div class="dc-label"><i></i><span>Deaths</span><i></i></div>'
            f'<div class="dc-num gold{flash}">{count}</div>'
            f'<div class="dc-char">{esc(char) if char else "No character yet"}</div>'
            f'<div class="dc-cap">{esc(state["caption"])}</div>'
            f'{chat}</div>'
            f'<div class="dc-foot"><span>This session <b class="neg">{snap["session_deaths"]}</b></span>'
            f'<span class="sep"></span><span>Last death <b>{last}</b></span></div></div>')
    return body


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


def _copy_item(name: str, desc: str, url: str, w: int, h: int, layer: str) -> str:
    """Tools menu row for an overlay link. Drag it onto OBS and OBS makes the Browser Source
    itself (OBS reads layer-name / layer-width / layer-height from the link and drops them).
    Clicking copies the plain link instead."""
    from urllib.parse import quote
    sep = "&" if "?" in url else "?"
    drop = f"{url}{sep}layer-name={quote(layer)}&layer-width={w}&layer-height={h}"
    js = (f"navigator.clipboard.writeText('{url}').then(function(){{"
          "var g=this.querySelector('.go');g.textContent='Copied';"
          "setTimeout(function(){g.textContent='Drag';},1500);}.bind(this));return false;")
    drag = ("event.dataTransfer.setData('text/uri-list',this.href);"
            "event.dataTransfer.setData('text/plain',this.href);")
    return (f'<a class="mi drag" href="{drop}" draggable="true" ondragstart="{drag}" onclick="{js}" '
            f'title="Drag onto OBS to add it, or click to copy the link"><span><span class="n">{name}</span>'
            f'<span class="d">{desc}</span></span><span class="go">Drag</span></a>')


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
                + _copy_item("Stream overlay", "Card · drag onto OBS, or click to copy", f"{ctx.base}/stream", 400, 250, "Aspirant's Record – card")
                + _copy_item("Stream strip", "Wide bar · drag onto OBS, or click to copy", f"{ctx.base}/stream?layout=strip", 880, 110, "Aspirant's Record – strip")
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
