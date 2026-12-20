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
from .card import CARD_CSS, card_data, card_html
from .theme import CSS, clock, diff, esc, short

PIN = ('<svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true">'
       '<path d="M4 1.5h4M5 1.5v4L3 7.5h6L7 5.5v-4M6 7.5V11"/></svg>')

HOME = ('<svg width="13" height="13" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true">'
        '<path d="M1.5 6L6 2l4.5 4M3 5v5h2.2V7.6h1.6V10H9V5"/></svg>')


def _page_shell() -> ui.html:
    ui.add_head_html(CSS + "<style>" + CARD_CSS + "</style>")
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
    // windows, so the card always fits whole.
    var z = Math.min(window.innerWidth / 360, window.innerHeight / 300);
    z = Math.min(1.6, Math.max(0.3, z));
    root.style.setProperty('--z', z.toFixed(4));
    room();
  }
  // Sections under the card give way when the window gets short, lowest data-drop first.
  // Once they're all gone, the card grows into the room.
  function room() {
    var ar = document.querySelector('.ar');
    if (!ar) return;
    var secs = Array.prototype.slice.call(ar.querySelectorAll(':scope > [data-drop]'));
    secs.forEach(function (s) { s.classList.remove('gone'); });
    flag('data-compact', false);
    secs.sort(function (a, b) { return a.dataset.drop - b.dataset.drop; });
    for (var i = 0; i < secs.length && ar.scrollHeight > ar.clientHeight + 1; i++) secs[i].classList.add('gone');
    flag('data-compact', secs.length === 0 || secs.every(function (s) { return s.classList.contains('gone'); }));
    // Lists end on a whole row: no half-empty band under the last one.
    ar.querySelectorAll('.tk-list').forEach(function (l) {
      l.style.maxHeight = '';
      var row = l.querySelector('.tk-z'); if (!row) return;
      var h = row.offsetHeight, n = Math.max(1, Math.floor((l.clientHeight + 1) / h));
      l.style.maxHeight = (n * h + 2) + 'px';
    });
  }
  window.addEventListener('resize', fit); window.addEventListener('load', fit); fit();
  new MutationObserver(room).observe(document.documentElement, { childList: true, subtree: true });
})();
</script>"""


def tracker_page(ctx) -> None:
    ui.add_head_html(ZOOM_JS)
    root = _page_shell()
    state = {"act": None, "zone_seen": None, "deaths": {}, "view": None}

    def on_act(e):
        act = e.args
        state["act"] = None if state["act"] == act else act
        draw()

    def on_view(e):
        state["view"] = e.args if isinstance(e.args, str) else (e.args or [None])[0]
        draw()

    ui.on("act", on_act)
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


def _bar(ctx, switch: str = "") -> str:
    """Slim top bar. The buttons show while the mouse is over the window, so a capture stays clean;
    the Update button always shows."""
    pin_on = " on" if ctx.settings["keep_on_top"] else ""
    deaths_on = " on" if (ctx.windows.deaths_open or ctx.settings["deaths_mode"] == "attached") else ""
    return (f'<div class="tk-bar"><a class="btn hv" onclick="emitEvent(\'home\')" title="Open the launcher" aria-label="Launcher">{HOME}</a>'
            f'<span class="tk-title">Campaign Tracker</span>{_update_btn(ctx)}{switch}'
            f'<a class="btn hv{deaths_on}" onclick="emitEvent(\'deaths\')" title="Show or hide the Death Counter">Deaths</a>'
            f'<a class="btn hv{pin_on}" onclick="emitEvent(\'pin\')" title="Keep on top" aria-label="Keep on top">{PIN}</a></div>')


def _sec(head_l: str, head_r: str, body: str, drop: int, grow: bool = False) -> str:
    return (f'<div class="tk-sec{" grow" if grow else ""}" data-drop="{drop}">'
            f'<div class="tk-sh"><span>{head_l}</span><span>{head_r}</span></div>{body}</div>')


def render_tracker(ctx, state) -> str:
    snap = ctx.engine.snapshot(datetime.now(), _game_running(ctx))
    run, maps = snap["run"], snap.get("maps")

    w = ctx.watcher
    if w is None:
        return _wrap(_bar(ctx) + _message("Client.txt not found",
                                          "Start Path of Exile 2 once, or set the log's location in settings.json."))
    if not w.caught_up:
        pct = int(w.progress * 100)
        return _wrap(_bar(ctx) + _message("Reading your log…",
                                          f'{pct}%<div class="progress"><div style="width:{pct}%"></div></div>'
                                          '<span class="dim">First start only. Earlier campaigns become your comparisons.</span>'))

    live = bool(run and run["status"] == "live")
    complete = bool(run and run["status"] == "complete" and run["character"] == snap["deaths_char"])
    view = "campaign" if live else (state["view"] or ("maps" if maps else "campaign"))
    switch = ""
    if not live and maps and complete:
        other = "campaign" if view == "maps" else "maps"
        switch = (f'<a class="btn hv" onclick="emitEvent(\'view\', \'{other}\')" title="Switch view">'
                  f'{"Campaign" if other == "campaign" else "Maps"}</a>')

    _death_tick(ctx, state["deaths"], snap["deaths"])
    d = card_data(snap, state["deaths"].get("caption", ""), view=view, flash_until=state["deaths"].get("flash", 0))
    card = f'<div class="tk-card">{card_html(d, deaths=_deaths_attached(ctx), tracker=True)}</div>'
    head = _bar(ctx, switch) + card

    if d["view"] == "maps" and maps and not live:
        return _wrap(head + _maps_sections(snap))
    if live or complete:
        return _wrap(head + _campaign_sections(ctx, state, snap))
    # waiting for a new character
    last = snap["last"]
    body = '<div class="tk-msg">The timer starts when a new character enters The Riverbank.'
    if last:
        body += f'<br><span class="dim">Last campaign: {esc(last["character"])} · {clock(last["total"])}</span>'
    return _wrap(head + f'<div class="tk-sec" data-drop="1">{body}</div></div>')


def _campaign_sections(ctx, state, snap) -> str:
    run = snap["run"]
    live = run["status"] == "live"
    if state["zone_seen"] != run["zone"]:            # new zone: snap the list back to the current act
        state["zone_seen"], state["act"] = run["zone"], None

    acts = [a for a in run["acts"] if a["state"] != "future" or a["act"] != "Int."]
    acts.sort(key=lambda a: act_order(a["act"]))
    cells = ""
    for a in acts:
        sel = " sel" if state["act"] == a["act"] else ""
        if a["state"] == "live":
            cells += (f'<div class="tk-a now{sel}" onclick="emitEvent(\'act\', \'{a["act"]}\')">'
                      f'<div class="n">{a["act"]}</div><div class="d grey">now</div></div>')
        elif a["state"] == "done":
            dd, c = diff(a["diff"])
            shown = (dd or short(a["seconds"])) if live else short(a["seconds"])
            tip = f'Act {a["act"]} · {short(a["seconds"])}' + (f' ({dd} vs last)' if dd else "")
            cells += (f'<div class="tk-a{sel}" title="{tip}" onclick="emitEvent(\'act\', \'{a["act"]}\')">'
                      f'<div class="n">{a["act"]}</div><div class="d {c if dd else "white"}">{shown}</div></div>')
        else:
            cells += f'<div class="tk-a fut"><div class="n">{a["act"]}</div><div class="d">—</div></div>'
    strip = f'<div class="tk-acts" style="grid-template-columns:repeat({len(acts)},minmax(0,1fr))">{cells}</div>'
    acts_sec = _sec("Acts", f'Towns {short(run["town"])} · Loading {short(run["loading"])}', strip, drop=2)

    show_act = state["act"] or run["focus_act"]
    zones = run["zones"] if show_act == run["focus_act"] else ctx.engine.zones_for_act(show_act, snap["now"])
    zones = [z for z in zones if not z["live"]] + [z for z in zones if z["live"]]   # current zone last
    rows = ""                                         # newest first: the list is drawn bottom-up
    for z in zones:
        if z["live"]:
            other = f'last {short(z["last"])}' if z["last"] is not None else "new"
            rows = (f'<div class="tk-z here"><span class="nm">{esc(z["name"])}</span><span class="t">{short(z["seconds"])}</span>'
                    f'<span class="df dim">{other}</span></div>') + rows
        else:
            dd, c = diff(z["diff"])
            if z["last"] is None:
                dd, c = "new", "dim"
            rows = (f'<div class="tk-z{" town" if z["town"] else ""}"><span class="nm">{esc(z["name"])}</span>'
                    f'<span class="t">{short(z["seconds"])}</span><span class="df {c}">{dd}</span></div>') + rows
    title = f'Act {esc(show_act)} · {"Viewing" if state["act"] else "Zones"}' if show_act else "Zones"
    zones_sec = _sec(title, f'{len(zones)} zone{"s" if len(zones) != 1 else ""}',
                     f'<div class="tk-list"><div class="tk-rows">{rows}</div></div>', drop=1, grow=True)
    return acts_sec + zones_sec


def _maps_sections(snap) -> str:
    m, run = snap["maps"], snap["run"]
    today = m["today"]
    camp = (f'Campaign {clock(run["elapsed"])}'
            if run and run["status"] == "complete" and run["character"] == snap["deaths_char"] else "")
    cell = lambda k, v, cls="white": f'<div><div class="k">{k}</div><div class="v {cls}">{v}</div></div>'
    tot = ('<div class="tk-tot">' + cell("Maps", today["count"]) + cell("Time", short(today["seconds"]))
           + cell("Deaths", today["deaths"], "neg" if today["deaths"] else "white") + '</div>')
    rows = ""                                         # newest first: drawn bottom-up like the zones
    for r in m["recent"]:
        dd = f'<span class="df neg" title="Deaths">{r["deaths"]}</span>' if r["deaths"] else '<span class="df dim">—</span>'
        rows = (f'<div class="tk-z{" here" if r["live"] else ""}"><span class="nm">{esc(r["name"])}<i>{esc(r["tier"])}</i></span>'
                f'<span class="t">{short(r["seconds"])}</span>{dd}</div>') + rows
    return (_sec("Today", camp, tot, drop=1)
            + _sec("Recent maps", "Time · Deaths", f'<div class="tk-list"><div class="tk-rows">{rows}</div></div>', drop=2, grow=True))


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
    ui.on("main", lambda: ctx.windows.open_main())
    ui.on("menu", menu)
    ui.on("tick", tick)
    ui.on("deaths", deaths)
    def tray():
        ctx.settings["close_to_tray"] = not ctx.settings["close_to_tray"]
        ctx.settings.save()
        draw()

    ui.on("tray", tray)

    def shortcut():
        from ..shortcut import set_enabled
        set_enabled(ctx.settings, not ctx.settings["start_menu_shortcut"])
        draw()

    ui.on("shortcut", shortcut)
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
             '<a class="pick" onclick="emitEvent(\'main\')"><span class="t">Main App</span>'
             '<span class="s">Characters, Progress and Endgame</span></a>'
             '<a class="pick" onclick="emitEvent(\'tracker\')"><span class="t">Campaign Tracker</span>'
             '<span class="s">Live Timer and Act Progress</span></a></div>')
    menu = ""
    if state["menu"]:
        later = lambda n, d: f'<div class="mi later"><span><span class="n">{n}</span><span class="d">{d}</span></span><span class="go">Later</span></div>'
        menu = ('<div class="menu"><div class="mt">TOOLS</div>'
                '<a class="mi" onclick="emitEvent(\'deaths\')"><span><span class="n">Death Counter</span>'
                '<span class="d">Its own window, beside the tracker</span></span><span class="go">Open ›</span></a>'
                + _copy_item("Stream overlay", "Card · drag onto OBS, or click to copy", f"{ctx.base}/stream", 400, 380, "Aspirant's Record – card")
                + _copy_item("Stream strip", "Wide bar · drag onto OBS, or click to copy", f"{ctx.base}/stream?layout=strip", 880, 120, "Aspirant's Record – strip")
                + f'<a class="mi" onclick="emitEvent(\'tray\')"><span><span class="n">Close to the tray</span>'
                f'<span class="d">Closing keeps it running for OBS · after a restart</span></span>'
                f'<span class="go">{"On ✓" if ctx.settings["close_to_tray"] else "Off"}</span></a>'
                + f'<a class="mi" onclick="emitEvent(\'shortcut\')"><span><span class="n">Start menu shortcut</span>'
                f'<span class="d">So Windows Search finds it</span></span>'
                f'<span class="go">{"On ✓" if ctx.settings["start_menu_shortcut"] else "Off"}</span></a>'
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
    warn = ""
    if getattr(ctx, "port_warning", ""):
        warn = (f'<div style="position:absolute;left:16px;right:16px;top:12px;z-index:5;padding:8px 12px;border:1px solid #e07a64;'
                f'border-radius:5px;background:rgba(40,14,10,.94);color:#ffd2c8;font:12px DejaVu Sans,sans-serif">{esc(ctx.port_warning)}</div>')
    return f'<div class="lnfit"><div class="ln">{art}<div class="frame"></div>{head}{picks}{warn}{menu}{foot}</div></div>'
