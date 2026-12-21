"""The card: timer, where you are and deaths, in one box.

The Campaign Tracker shows it at the top of its window, and /stream/data hands the same card to
Circus Entertainment Stream Gear, which draws it on stream with CARD_CSS (keep the kc-* class names
stable). Reading order is top-down: what you're doing, where, how long, then deaths.
"""
from __future__ import annotations

import time

from .theme import clock, diff, esc, short

CARD_CSS = """
.kc { position: relative; padding: 12px 16px 13px; border: 1px solid rgba(176,130,64,.72); border-radius: 5px;
      background: linear-gradient(180deg, rgba(22,16,10,.96), rgba(12,9,7,.96)); box-shadow: inset 0 1px 0 rgba(255,222,165,.10);
      font-family: 'DejaVu Sans', 'Segoe UI', Verdana, sans-serif; color: #e8dcc0; }
.kc-hd { display: flex; justify-content: space-between; align-items: center; gap: 10px; }
.kc-label { font-family: 'Cinzel', serif; font-weight: 700; font-size: 14px; letter-spacing: 2px; text-transform: uppercase; color: #f2c47a;
      display: flex; align-items: center; gap: 7px; white-space: nowrap; }
.kc-dot { width: 7px; height: 7px; border-radius: 50%; background: #8fcc7a; box-shadow: 0 0 6px rgba(143,204,122,.7); }
.kc-dot.p { background: #7a6e5a; box-shadow: none; }
.kc-side { font-family: 'Cinzel', serif; font-weight: 700; font-size: 14px; letter-spacing: .5px; white-space: nowrap; }
.kc .pos { color: #9fe08a; } .kc .neg { color: #ff8a72; } .kc .grey { color: #e6dbc4; } .kc .dim { color: #8f8068; }
.kc-gold { background: linear-gradient(180deg, #fffaf0, #f6dfa8 50%, #dcae62); -webkit-background-clip: text; background-clip: text;
      color: transparent; filter: drop-shadow(0 2px 2px rgba(0,0,0,.9)); }
.kc-where { font-family: 'Cinzel', serif; font-weight: 700; font-size: 18px; color: #fff; margin-top: 3px;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kc-where span { color: #c9bca4; font-weight: 600; }
.kc-time { font-family: 'Cinzel', serif; font-weight: 700; font-size: 60px; line-height: 1; margin: 1px 0 0 -2px; font-variant-numeric: tabular-nums; }
.kc.paused .kc-time { opacity: .8; }
.kc-rule { height: 1px; margin: 10px 0 9px; background: linear-gradient(to right, rgba(176,130,64,.75), rgba(176,130,64,.12)); }
.kc-rh { font-family: 'Cinzel', serif; font-size: 11px; letter-spacing: 1.5px; color: #a08a5c; text-transform: uppercase; margin-bottom: 2px; }
.kc-r { display: flex; align-items: center; gap: 8px; height: 22px; line-height: 22px; }
.kc-r .n { flex: 1; min-width: 0; font-family: 'Cinzel', serif; font-weight: 700; font-size: 13.5px; color: #d8ccb2;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kc-r .n i { font-style: normal; font-family: 'DejaVu Sans', sans-serif; font-weight: 400; font-size: 11.5px; color: #8f8068; margin-left: 4px; }
.kc-r .v { font-family: 'Cinzel', serif; font-weight: 700; font-size: 14px; text-align: right; white-space: nowrap; }
.kc-r .d { width: 24px; text-align: right; font-size: 12.5px; color: #ff8a72; } .kc-r .d.z { color: #5f5446; }
.kc-dead { display: flex; align-items: center; gap: 12px; }
.kc-dnum { font-family: 'Cinzel', serif; font-weight: 700; font-size: 44px; line-height: 1; min-width: 26px; text-align: center; }
.kc-dmid { min-width: 0; flex: 1; }
.kc-dlab { font-family: 'Cinzel', serif; font-weight: 700; font-size: 13px; letter-spacing: 1.2px; color: #f2c47a; text-transform: uppercase;
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kc-dlab b { color: #fff0c4; letter-spacing: .3px; text-transform: none; }
.kc-cap { font-family: 'Cormorant', Georgia, serif; font-style: italic; font-weight: 700; font-size: 18px; color: #fff; line-height: 1.15;
      margin-top: 1px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.kc-stat { font-size: 11.5px; color: #a89a80; margin-top: 2px; white-space: nowrap; }
.kc-stat b { color: #e8dcc0; font-weight: 400; } .kc-stat b.n { color: #ff8a72; }
.kc-dnum.hot { filter: drop-shadow(0 0 12px rgba(224,122,100,.95)) drop-shadow(0 0 3px rgba(224,122,100,.9)); }
.kc-pop { position: absolute; right: 8px; bottom: 10px; width: 20px; height: 20px; display: flex; align-items: center; justify-content: center;
      color: #7a6e5a; border: 1px solid transparent; cursor: pointer; opacity: 0; transition: opacity .2s; }
.kc:hover .kc-pop { opacity: 1; } .kc-pop:hover { color: #eed490; border-color: #8a6431; background: #15110c; }
"""

POPOUT = ('<svg width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true">'
          '<path d="M7 1.5h3.5V5M10.5 1.5L6 6M9 7.5v3H1.5V3h3"/></svg>')


def _ago(seconds: float) -> str:
    m = int(seconds // 60)
    if m < 1:
        return "Just now"
    if m < 60:
        return f"{m}m ago"
    h, m = divmod(m, 60)
    return f"{h}h {m}m ago" if h < 24 else f"{h // 24}d ago"


def card_data(snap: dict, caption: str, recent: int = 0, view: str | None = None, flash_until: float = 0.0) -> dict:
    """What the card shows, worked out once and shared by the tracker and the overlay.
    view: None picks automatically (campaign while one is live, else maps if you have any)."""
    run, maps = snap["run"], snap.get("maps")
    live = bool(run and run["status"] == "live")
    complete = bool(run and run["status"] == "complete" and run["character"] == snap["deaths_char"])
    if not view:
        view = "campaign" if live else ("maps" if maps else "campaign")
    d = {"view": view, "rows": [], "rows_head": ""}

    if live:
        paused = bool(snap["paused"] or run.get("away"))
        vs, c = diff(run["vs_last"])
        d.update(label="Paused" if paused else "Campaign", dot="p" if paused else "live",
                 side=f"{vs} vs last" if vs else "", side_cls=c,
                 pre=f'Act {run["zone_act"]} ·' if run["zone_act"] else "", where=run["zone"] or "", post="",
                 time=run["elapsed"], paused=paused)
        if recent:
            done = [z for z in run["zones"] if not z["live"]][::-1][:recent]
            compared = False
            for z in done:
                dd, dc = diff(z["diff"])
                compared = compared or bool(dd)
                d["rows"].append((z["name"], "", dd or short(z["seconds"]), dc if dd else "grey", None))
            d["rows_head"] = (f"Last {len(done)} zones" + (" · vs last" if compared else "")) if done else ""
    elif view == "maps" and maps:
        cur, avg = maps["cur"], maps["today"]["avg"]
        d.update(label="In map" if maps["in_map"] else "Last map", dot=("p" if snap["paused"] else "live") if maps["in_map"] else None,
                 side=f"avg {short(avg)}" if avg else "", side_cls="grey",
                 pre="", where=cur["name"], post=f'· {cur["tier"]}', time=cur["seconds"], paused=bool(snap["paused"]))
        if recent:
            done = maps["recent"][:-1][::-1][:recent]    # the ones before the map shown above, newest first
            for m in done:
                cls = "grey" if not avg else ("pos" if m["seconds"] <= avg else "neg")
                d["rows"].append((m["name"], m["tier"], short(m["seconds"]), cls, m["deaths"]))
            d["rows_head"] = f"Last {len(done)} maps" if done else ""
    elif complete:
        last = snap["last"]
        vs, c = diff(run["elapsed"] - last["total"]) if last else ("", "grey")
        d.update(label="Campaign complete", dot=None, side=f"{vs} vs last" if vs else "", side_cls=c,
                 pre="", where=run["character"] or "", post=f'· {run["char_class"] or ""} {run["level"] or ""}'.rstrip(),
                 time=run["elapsed"], paused=False)
    else:
        d.update(label="Campaign", dot=None, side="", side_cls="grey", pre="", where="Waiting for a new character",
                 post="", time=0, paused=False)

    last_death = snap["last_death"]
    d["deaths"] = {"count": snap["deaths"], "char": snap["deaths_char"] or "", "caption": caption,
                   "session": snap["session_deaths"],
                   "last": _ago((snap["now"] - last_death).total_seconds()) if last_death else "—",
                   "hot": time.monotonic() < flash_until}
    return d


def card_html(d: dict, *, deaths: bool = True, tracker: bool = False) -> str:
    """tracker=True adds the live dot, the session line and the pop-out arrow; the overlay leaves them off."""
    dot = f'<span class="kc-dot{" p" if d["dot"] == "p" else ""}"></span>' if (tracker and d["dot"]) else ""
    side = f'<span class="kc-side {d["side_cls"]}">{esc(d["side"])}</span>' if d["side"] else ""
    where = ((f'<span>{esc(d["pre"])}</span> ' if d["pre"] else "") + esc(d["where"])
             + (f' <span>{esc(d["post"])}</span>' if d["post"] else ""))
    html = (f'<div class="kc-hd"><span class="kc-label">{dot}{esc(d["label"])}</span>{side}</div>'
            f'<div class="kc-where">{where}</div>'
            f'<div class="kc-time kc-gold">{clock(d["time"])}</div>')
    if d["rows"]:
        rows = "".join(
            f'<div class="kc-r"><span class="n">{esc(n)}{f"<i>{esc(t)}</i>" if t else ""}</span>'
            f'<span class="v {c}">{esc(v)}</span>'
            + ("" if dn is None else f'<span class="d{" z" if not dn else ""}">{dn or "—"}</span>') + '</div>'
            for n, t, v, c, dn in d["rows"])
        html += f'<div class="kc-rule"></div><div class="kc-rh">{esc(d["rows_head"])}</div>{rows}'
    if deaths:
        x = d["deaths"]
        stat = (f'<div class="kc-stat">Session <b class="n">{x["session"]}</b> · Last <b>{esc(x["last"])}</b></div>'
                if tracker else "")
        pop = (f'<a class="kc-pop" onclick="emitEvent(\'popout\')" title="Pop out into its own window" '
               f'aria-label="Pop out">{POPOUT}</a>') if tracker else ""
        html += ('<div class="kc-rule"></div><div class="kc-dead">'
                 f'<div class="kc-dnum kc-gold{" hot" if x["hot"] else ""}">{x["count"]}</div>'
                 f'<div class="kc-dmid"><div class="kc-dlab">Deaths{" · <b>" + esc(x["char"]) + "</b>" if x["char"] else ""}</div>'
                 f'<div class="kc-cap">{esc(x["caption"])}</div>{stat}</div>{pop}</div>')
    return f'<div class="kc{" paused" if d["paused"] else ""}">{html}</div>'


def strip_html(d: dict, recent_rows: int = 2) -> str:
    """The wide overlay bar: timer block | last maps or zones | deaths."""
    side = f'<span class="kc-side {d["side_cls"]}">{esc(d["side"])}</span>' if d["side"] else ""
    where = ((f'<span>{esc(d["pre"])}</span> ' if d["pre"] else "") + esc(d["where"])
             + (f' <span>{esc(d["post"])}</span>' if d["post"] else ""))
    left = (f'<div class="ks-left"><div class="kc-hd"><span class="kc-label">{esc(d["label"])}</span>{side}</div>'
            f'<div class="kc-where">{where}</div><div class="kc-time kc-gold">{clock(d["time"])}</div></div>')
    mid = ""
    rows = d["rows"][:recent_rows]
    if rows:
        mid = ('<div class="ks-vr"></div><div class="ks-mid">'
               f'<div class="kc-rh">{esc(d["rows_head"].replace(str(len(d["rows"])), str(len(rows)), 1))}</div>'
               + "".join(f'<div class="kc-r"><span class="n">{esc(n)}{f"<i>{esc(t)}</i>" if t else ""}</span>'
                         f'<span class="v {c}">{esc(v)}</span>'
                         + ("" if dn is None else f'<span class="d{" z" if not dn else ""}">{dn or "—"}</span>') + '</div>'
                         for n, t, v, c, dn in rows) + '</div>')
    x = d["deaths"]
    dead = ('<div class="ks-vr"></div><div class="kc-dead ks-dead">'
            f'<div class="kc-dnum kc-gold{" hot" if x["hot"] else ""}">{x["count"]}</div>'
            f'<div class="kc-dmid"><div class="kc-dlab">Deaths{" · <b>" + esc(x["char"]) + "</b>" if x["char"] else ""}</div>'
            f'<div class="kc-cap">{esc(x["caption"])}</div></div></div>')
    return f'<div class="kc ks{" paused" if d["paused"] else ""}">{left}{mid}{dead}</div>'
