"""The Main App's pages.

Every page is built from sections (a label row, then a rounded card) holding tables. Tables never scroll:
rows that don't fit drop out whole.
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from datetime import datetime

from .. import areas
from ..ui.theme import esc
from .data import ALL
from .fmt import ago, day, hm, js, mmss, signed, stamp

ROMAN = ["I", "II", "III", "IV", "V", "VI"]


# ---------------------------------------------------------------- building blocks
def box(title: str, body: str, grow: bool = False, note: str = "", right: str = "", style: str = "", pad: bool = False) -> str:
    """A section: small label row (title, note, right-hand text), then a rounded card."""
    n = f"<i>{note}</i>" if note else ""
    return (f'<div class="sec{" grow" if grow else ""}" style="{style}"><div class="sh"><span>{title}{n}</span><span>{right}</span></div>'
            f'<div class="card{" pad" if pad else ""}">{body}</div></div>')


def tile(k: str, v: str, cls: str = "", sub: str = "") -> str:
    s = f'<div class="s">{sub}</div>' if sub else ""
    return f'<div class="tile"><div class="k">{k}</div><div class="v {cls}">{v}</div>{s}</div>'


def table(cols: str, head: list[str], rows: list[str], right: set[int] = frozenset(), empty: str = "Nothing yet.") -> str:
    """rows are already-built cell lists joined by the caller; see row()."""
    hd = "".join(f'<span class="{"r" if i in right else ""}">{h}</span>' for i, h in enumerate(head))
    body = "".join(rows) if rows else f'<div class="empty">{empty}</div>'
    return (f'<div class="tbl" style="--cols:{cols}"><div class="th" style="grid-template-columns:{cols}">{hd}</div>'
            f'<div class="tbody">{body}</div></div>')


def row(cols: str, cells: list[str], right: set[int] = frozenset(), cls: str = "", click: str = "") -> str:
    cs = "".join(f'<span class="{"r" if i in right else ""}">{c}</span>' for i, c in enumerate(cells))
    on = f' onclick="{click}"' if click else ""
    return f'<div class="tr {cls}{" click" if click else ""}" style="grid-template-columns:{cols}"{on}>{cs}</div>'


def kv(pairs: list[tuple[str, str]]) -> str:
    return "".join(f'<div class="kv"><span>{k}</span><span>{v}</span></div>' for k, v in pairs)


def header(title: str, subtitle: str, chips=(), note: str = "") -> str:
    """Page title + italic subtitle, summary tiles on the right. A chip may be (label, value) or (label, value, class)."""
    ch = "".join(tile(c[0], c[1], c[2] if len(c) > 2 else "") for c in chips)
    nt = f'<span class="note">{note}</span>' if note else ""
    return (f'<div class="ph"><div class="tt"><h1 class="gold">{title}</h1><span class="it">{subtitle}</span>{nt}</div>'
            f'<div class="chips">{ch}</div></div>')


def cols(*columns: str, template: str = "repeat(3, minmax(0,1fr))") -> str:
    return (f'<div class="cols" style="grid-template-columns:{template}">'
            + "".join(f'<div class="col">{c}</div>' for c in columns) + "</div>")


def _ago_l(ts) -> str:
    a = ago(ts)
    return a.lower() if a.endswith("ago") or a == "Just now" else a


# ---------------------------------------------------------------- Journey
def journey(ctx, rec, state, c) -> str:
    t = rec.timeline(c["name"])
    art = ctx.launcher_art()
    img = f'<img src="{art}" alt="">' if art else ""
    asc = c["ascended"]
    cls = asc[1] if asc else c["base"]
    since = c["levels"][-1][0] if c["levels"] else None
    sub = f'Level {c["level"]} {esc(cls)}'
    tags = (f'<span class="tag gold">{esc(asc[1]) if asc else esc(c["base"])}</span>'
            + (f'<span class="tag">{esc(c["base"])}</span>' if asc else "")
            + f'<span class="tag dim">{esc(c["league"])}</span>')
    lvl_tile = tile("Level", f'<span class="gold">{c["level"]}</span>', sub="Reached " + day(since))
    hdr = (f'<div class="hero">{img}<div class="in"><div class="who"><div class="nm gold">{esc(c["name"])}</div>'
           f'<div class="sub">{sub}</div><div class="tags">{tags}</div></div>'
           f'<div class="big">{lvl_tile}'
           f'{tile("Played", hm(c["played"]), sub=str(len(c["levels"])) + " level-ups")}'
           f'{tile("Deaths", str(c["deaths"]), sub=str(c["maps"]) + " maps")}</div></div></div>')

    # milestones
    ms = []
    if t["ascended"]:
        ms.append(f'First ascension at<b>{hm(t["ascended"][0])}</b>')
    if t["campaign"]:
        ms.append(f'Campaign done at<b>{hm(t["campaign"][0])}</b>')
    elif t["first_map"]:
        ms.append(f'First map at<b>{hm(t["first_map"][0])}</b>')
    l90 = next((p for p, lv, ts in t["levels"] if lv >= 90), None)
    if l90 is not None:
        ms.append(f'Level 90 at<b>{hm(l90)}</b>')
    if not ms:
        ms.append('<span class="grey">Milestones appear here as you reach them.</span>')
    where = f' · {esc(c["last_area"])}' if c["last_area"] else ""
    mile = (f'<div class="mile"><span class="h">Milestones</span>{"<span class=gap>·</span>".join(ms)}'
            f'<span class="last">Last seen {_ago_l(c["last"])}{where}</span></div>')

    graph = box("Levelling", _graph(t, c), note="level by hours played (log scale)", grow=True, style="flex:0 0 200px")
    return (f'<div class="pg">{hdr}{mile}<div style="display:flex;flex-direction:column;gap:14px;flex:1;min-height:0">'
            f'{graph}{cols(box("Chronicle", _chronicle(t, c), grow=True), box("Level pace", _pace(t), grow=True, note="every 10 levels"), box("Feats", _feats(rec, t, c), grow=True), template="minmax(0,1.45fr) minmax(0,1fr) minmax(0,1fr)")}'
            f'</div></div>')


def _graph(t, c) -> str:
    pts = t["levels"]
    if len(pts) < 2:
        return '<div class="empty">The graph fills in as you level.</div>'
    h0 = 0.2
    hmax = max(t["played"] / 3600, 1.0) * 1.04
    lo, hi = math.log(h0), math.log(hmax + h0)

    def x(sec):  # 0..100 (%)
        return (math.log(sec / 3600 + h0) - lo) / (hi - lo) * 100

    def y(lv):   # 0..100 (%), level 1 at the bottom
        return 100 - (lv - 1) / 99 * 100

    W, H = 1000, 100
    path = [(x(0), y(1))] + [(x(p), y(lv)) for p, lv, ts in pts]
    d = "M" + " L".join(f"{px * W / 100:.1f},{py:.2f}" for px, py in path)
    fill = d + f" L{path[-1][0] * W / 100:.1f},100 L{path[0][0] * W / 100:.1f},100 Z"
    lines, labels = [], []
    for act, (p, ts, nm) in t["acts"].items():
        if act in ("I",):
            continue
        xp = x(p)
        lines.append(f'<line x1="{xp * W / 100:.1f}" x2="{xp * W / 100:.1f}" y1="0" y2="100" stroke="#5a4528" stroke-dasharray="2 3" vector-effect="non-scaling-stroke"/>')
        labels.append(f'<span class="gl act" style="left:{xp:.2f}%">{act}</span>')
    for hrs in (1, 2, 5, 10, 20, 50, 100, 200, 500):
        if hrs <= hmax:
            labels.append(f'<span class="gl tick" style="left:{x(hrs * 3600):.2f}%">{hrs}h</span>')
    marks = []
    if t["ascended"]:
        p = t["ascended"][0]
        lv = max((lv for pp, lv, ts in pts if pp <= p), default=1)
        marks.append((p, lv, "Ascendancy"))
    if t["first_map"]:
        p = t["first_map"][0]
        lv = max((lv for pp, lv, ts in pts if pp <= p), default=1)
        marks.append((p, lv, "First Map"))
    if t["first_boss"]:
        p = t["first_boss"][0]
        lv = max((lv for pp, lv, ts in pts if pp <= p), default=1)
        marks.append((p, lv, "Pinnacle"))
    l90 = next(((p, lv) for p, lv, ts in pts if lv >= 90), None)
    if l90:
        marks.append((l90[0], 90, "Level 90"))
    prev = -99.0
    for p, lv, name in sorted(marks):
        flip = " below" if x(p) - prev < 9 else ""
        prev = -99.0 if flip else x(p)
        labels.append(f'<span class="gm{flip}" style="left:{x(p):.2f}%;top:{y(lv):.2f}%"><i></i><b>{name}</b></span>')
    last = pts[-1]
    labels.append(f'<span class="gm now" style="left:{x(last[0]):.2f}%;top:{y(last[1]):.2f}%"><i></i><b>{last[1]}</b></span>')
    for lv in (25, 50, 75, 100):
        labels.append(f'<span class="gl lv" style="top:{y(lv):.2f}%">{lv}</span>')
    svg = (f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="none">'
           '<defs><linearGradient id="gf" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#efc87a" stop-opacity=".3"/>'
           '<stop offset="1" stop-color="#efc87a" stop-opacity="0"/></linearGradient></defs>'
           + "".join(f'<line x1="0" x2="{W}" y1="{y(lv):.2f}" y2="{y(lv):.2f}" stroke="#2a2016" vector-effect="non-scaling-stroke"/>' for lv in (25, 50, 75, 100))
           + "".join(lines)
           + f'<path d="{fill}" fill="url(#gf)"/>'
           f'<path d="{d}" fill="none" stroke="#efc87a" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>')
    return f'<div class="graph"><div class="plot">{svg}{"".join(labels)}</div></div>'


def _chronicle(t, c) -> str:
    ev = []
    if c["levels"]:
        ev.append((0.0, c["first"], f'Woke on the shore as a {esc(c["base"])}'))
    for act, (p, ts, nm) in t["acts"].items():
        if act != "I":
            ev.append((p, ts, f"Reached Act {act} · {esc(nm)}"))
    if t["ascended"]:
        p, ts, cls = t["ascended"]
        ev.append((p, ts, f"Ascended as a {esc(cls)}"))
    if t["campaign"]:
        p, ts, total = t["campaign"]
        ev.append((p, ts, f"Finished the campaign in {hm(total)}"))
    if t["first_map"]:
        p, ts, nm = t["first_map"]
        ev.append((p, ts, f"Entered the Atlas · {esc(nm)}"))
    if t["first_boss"]:
        p, ts, nm = t["first_boss"]
        ev.append((p, ts, f"Faced a pinnacle · {esc(nm)}"))
    for p, lv, ts in t["levels"]:
        if lv in (50, 75, 90, 95, 98, 100):
            ev.append((p, ts, f"Reached level {lv}"))
    ev.sort(key=lambda e: e[1], reverse=True)
    cs = "16px minmax(0,1fr) 46px 64px"
    rows = [f'<div class="tr" style="grid-template-columns:{cs}"><span class="dot{" new" if i == 0 else ""}"></span>'
            f'<span class="ev">{text}</span><span class="dt r">{day(ts)}</span><span class="r grey">{hm(p)}</span></div>'
            for i, (p, ts, text) in enumerate(ev)]
    return f'<div class="tbl chron"><div class="tbody">{"".join(rows)}</div></div>'


def _pace(t) -> str:
    pts = t["levels"]
    cs = "minmax(0,1fr) 54px 64px 46px"
    rows, prev = [], (0.0, 1)
    marks = {}
    for p, lv, ts in pts:
        if lv % 10 == 0 or lv in (95, 98, 100) and lv not in marks:
            marks.setdefault(lv, (p, ts))
    for lv in sorted(marks):
        p, ts = marks[lv]
        took = p - prev[0]
        rows.append(row(cs, [f"{prev[1]}–{lv}", hm(took), hm(p), day(ts)], {1, 2, 3}))
        prev = (p, lv)
    rows.reverse()
    return table(cs, ["Levels", "Took", "At", "Date"], rows, {1, 2, 3}, "Level 10 is the first mark.")


TIER = {"gold": "#e8c04a", "silver": "#c8c8c8", "bronze": "#c08850", "red": "#e07a64"}


def _feats(rec, t, c) -> str:
    feats = []
    if t["campaign"]:
        tot = t["campaign"][2]
        tier = "gold" if tot < 8 * 3600 else "silver" if tot < 12 * 3600 else "bronze"
        feats.append((tier, "Campaign complete", hm(tot)))
    if t["ascended"]:
        p = t["ascended"][0]
        feats.append(("gold" if p < 4 * 3600 else "silver" if p < 6 * 3600 else "bronze", "Ascended", f"at {hm(p)}"))
    for lv, tier in ((100, "gold"), (95, "silver"), (90, "bronze")):
        hit = next((p for p, l, ts in t["levels"] if l >= lv), None)
        if hit is not None:
            feats.append((tier, f"Level {lv}", f"at {hm(hit)}"))
            break
    maps = rec.maps_of(c["name"])
    n = len(maps)
    for need, tier in ((500, "gold"), (100, "silver"), (10, "bronze")):
        if n >= need:
            feats.append((tier, f"{need} maps", f"{n:,} run"))
            break
    bosses = {m["name"] for m in maps if m["area_id"].startswith("MapUberBoss")}
    if bosses:
        feats.append(("gold" if len(bosses) >= 4 else "silver", "Pinnacle bosses", f"{len(bosses)} faced"))
    clean = [m for m in maps if not m["deaths"]]
    if maps:
        streak = best = 0
        for m in maps:
            streak = streak + 1 if not m["deaths"] else 0
            best = max(best, streak)
        if best >= 10:
            feats.append(("gold" if best >= 100 else "silver" if best >= 30 else "bronze", "Deathless streak", f"{best} maps"))
    ds = Counter(nm for ch, ts, aid, nm in rec.deaths_of(c["name"]) if nm)
    if ds:
        nm, k = ds.most_common(1)[0]
        if k >= 3:
            feats.append(("red", "Nemesis", f"{esc(nm)} · {k} deaths"))
    cs = "16px auto minmax(0,1fr)"
    rows = [f'<div class="tr" style="grid-template-columns:{cs}"><span class="ring" style="border-color:{TIER[tier]}"></span>'
            f'<span class="fn" style="color:{TIER[tier]}">{name}</span><span class="r grey">{detail}</span></div>'
            for tier, name, detail in feats]
    body = "".join(rows) or '<div class="empty">Feats are earned as you play.</div>'
    return f'<div class="tbl feat"><div class="tbody">{body}</div></div>'


# ---------------------------------------------------------------- Campaign
def campaign(ctx, rec, state, c) -> str:
    runs = sorted(c["runs"], key=lambda r: r["started"], reverse=True)
    if not runs:
        return (f'<div class="pg">{header("Campaign", "Act by act, zone by zone.")}'
                '<div class="empty">No campaign runs for this character. A run starts when a new character '
                'enters the first zone.</div></div>')
    by_id = {r["id"]: r for r in rec.runs(complete_only=False)}
    run = by_id.get(state["run"]) or next((r for r in runs if r["full"]), runs[0])
    full = [r for r in rec.runs() if r["full"] and r["id"] != run["id"]]
    before = [r for r in full if r["started"] < run["started"]]
    cmp_run = by_id.get(state["compare"]) or (max(before, key=lambda r: r["started"]) if before
                                              else min(full, key=lambda r: r["total"], default=None))

    at = rec.act_totals(run)
    ct = rec.act_totals(cmp_run) if cmp_run else {}
    da = rec.death_acts(run)
    acts = sorted(at, key=areas.act_order)
    sel = state["act"] if state["act"] in at else (acts[-1] if acts else None)

    best = min((r["total"] for r in rec.runs() if r["full"]), default=None)
    chips = [("Best", hm(best) if best else "—"), ("Runs", str(sum(1 for r in rec.runs() if r["full"])))]
    hdr = header("Campaign", "Act by act, zone by zone.", chips)

    opts = "".join(f'<option value="{esc(r["id"])}"{" selected" if cmp_run and r["id"] == cmp_run["id"] else ""}>'
                   f'{esc(r["character"])} · {hm(r["total"])} · {day(r["started"])}</option>'
                   for r in sorted(full, key=lambda r: r["total"]))
    picker = (f'<div class="sel-in"><span class="k">COMPARE WITH</span>'
              f'<select onchange="this.blur(); emitEvent(\'compare\', this.value)">{opts or "<option>No other full runs yet</option>"}</select>'
              f'<span class="dim">Diffs are this run minus the one you pick. Green is faster.</span></div>')

    # campaign runs of this character
    rc = "64px minmax(0,1fr) 76px 48px"
    rrows = []
    for r in runs:
        status = "Full" if r["full"] else ("Complete" if r["status"] == "complete" else "Stopped" if r["finished"] else "Live")
        rrows.append(row(rc, [day(r["started"]), status, hm(r["total"]), str(r["deaths"] or 0)], {2, 3},
                         cls="sel" if r["id"] == run["id"] else "", click=f"emitEvent('run', {js(r['id'])})"))
    runs_box = box("Campaign runs", table(rc, ["Date", "Run", "Time", "Dth"], rrows, {2, 3}), note="click to open")

    ac = "26px minmax(64px,1fr) minmax(0,1fr) 50px 36px"
    arows = []
    for a in acts:
        d = at[a] - ct[a] if a in ct else None
        arows.append(row(ac, [f'<span class="cz">{a}</span>', mmss(at[a]), mmss(ct.get(a)), signed(d), str(da.get(a, 0))],
                         {1, 2, 3, 4}, cls="sel" if a == sel else "", click=f"emitEvent('act', {js(a)})"))
    tot_d = (run["total"] - cmp_run["total"]) if cmp_run and run["full"] else None
    arows.append(row(ac, ["All", mmss(run["total"]), mmss(cmp_run["total"]) if cmp_run else "—", signed(tot_d),
                          str(sum(da.values()))], {1, 2, 3, 4}, cls="tot"))
    acts_box = box("Acts", table(ac, ["Act", "This run", "Compared", "Diff", "Dth"], arows, {1, 2, 3, 4}), grow=True)

    # zones of the chosen act
    def agg(r):
        out: dict[str, list] = {}
        for z in rec.run_zones(r):
            e = out.setdefault(z["area_id"], [z["name"], 0.0, z["act"], 0])
            e[1] += z["seconds"]
            e[3] += 1
        return out
    mine = agg(run)
    other = agg(cmp_run) if cmp_run else {}
    zc = "minmax(0,1fr) 62px 62px"
    zrows = []
    for aid, (nm, secs, act, n) in mine.items():
        if act != sel or areas.is_town(aid):
            continue
        d = secs - other[aid][1] if aid in other else None
        zrows.append(row(zc, [esc(nm) + (f' <span class="dim">×{n}</span>' if n > 1 else ""), mmss(secs), signed(d)], {1, 2}))
    zones_box = box(f"Act {sel or ''} zones", table(zc, ["Zone", "Time", "Diff"], zrows, {1, 2}), grow=True,
                    note="towns left out")

    # this run
    zones = rec.run_zones(run)
    town = sum(z["seconds"] for z in zones if areas.is_town(z["area_id"]))
    level_end = max((lv for ts, lv, cls in c["levels"] if not run["finished"] or ts <= run["finished"]), default=None)
    total = run["total"] or 0
    pairs = [("Time", mmss(total)), ("Compared", signed(tot_d) if tot_d is not None else "—"),
             ("Loading", f'{mmss(run["loading"])} ({(run["loading"] or 0) / total * 100:.1f}%)' if total else "—"),
             ("In towns", mmss(town)), ("Deaths", str(run["deaths"] or 0)), ("Level at the end", str(level_end or "—")),
             ("Zones", str(len(mine))), ("Started", stamp(run["started"]))]
    this_box = box("This run", kv(pairs))

    # best splits across all full runs
    bests: dict[str, tuple] = {}
    for r in rec.runs():
        if not r["full"]:
            continue
        for a, s in rec.act_totals(r).items():
            if a not in bests or s < bests[a][0]:
                bests[a] = (s, r["character"])
    bc = "26px minmax(0,1fr) 62px 62px"
    brows = [row(bc, [f'<span class="cz">{a}</span>', esc(bests[a][1]), mmss(bests[a][0]),
                      signed(at[a] - bests[a][0]) if a in at else "—"], {2, 3}) for a in sorted(bests, key=areas.act_order)]
    best_box = box("Best splits", table(bc, ["Act", "Character", "Best", "This run"], brows, {2, 3}), grow=True)

    return (f'<div class="pg">{hdr}{picker}'
            f'{cols(runs_box + acts_box, zones_box, this_box + best_box)}</div>')


# ---------------------------------------------------------------- Maps
def maps(ctx, rec, state, c) -> str:
    every = rec.maps_of(c["name"])
    ms = [m for m in every if m["seconds"] >= 1]       # the map you're in right now has no time yet
    if not every:
        return (f'<div class="pg">{header("Maps", "Every waystone, one by one.")}'
                '<div class="empty">No maps for this character yet. They show up from the first map on.</div></div>')
    if not ms:
        ms = every
    last_day = every[-1]["start"].date()
    live = ctx.game_running()
    shown = [m for m in every if m["start"].date() == last_day and (m["seconds"] >= 1 or live)]
    today = [m for m in shown if m["seconds"] >= 1] or shown
    if not shown:
        shown = today = [m for m in ms if m["start"].date() == ms[-1]["start"].date()]
    tiers: dict[str, list] = defaultdict(list)
    for m in ms:
        tiers[m["tier"]].append(m)
    avg_tier = {t: sum(m["seconds"] for m in v) / len(v) for t, v in tiers.items()}
    chips = [("Maps", f"{len(every):,}"), ("Avg", mmss(sum(m["seconds"] for m in ms) / len(ms))),
             ("Deaths", str(sum(m["deaths"] or 0 for m in ms)))]
    hdr = header("Maps", "Every waystone, one by one.", chips).replace(
        '<span class="chips">', '<span class="dim" style="font-size:11.5px">Maps go to the last character seen levelling, a best guess.</span><span class="chips">')

    mc = "minmax(0,1fr) 48px 50px 44px 56px"
    def map_row(m):
        if m["seconds"] < 1:
            return row(mc, [esc(m["name"]), m["tier"], '<span class="hi">Now</span>', str(m["deaths"] or 0), "—"],
                       {1, 2, 3, 4}, cls="sel")
        vs = signed(m["seconds"] - avg_tier[m["tier"]]) if len(tiers.get(m["tier"], ())) > 1 else "—"
        return row(mc, [esc(m["name"]), m["tier"], mmss(m["seconds"]), str(m["deaths"] or 0), vs], {1, 2, 3, 4})
    rows = [map_row(m) for m in reversed(shown)]
    label = "Today's maps" if last_day == datetime.now().date() else f"Maps · {day(shown[-1]['start'])}"
    today_box = box(label, table(mc, ["Map", "Tier", "Time", "Deaths", "vs avg"], rows, {1, 2, 3, 4}), grow=True,
                    note="newest first")

    tm = sum(m["seconds"] for m in today)
    fast = min(today, key=lambda m: m["seconds"])
    day_box = box("That day" if label.startswith("Maps") else "Today",
                  kv([("Maps", str(len(today))), ("Time mapping", hm(tm)), ("Average", mmss(tm / len(today))),
                      ("Fastest", f'{mmss(fast["seconds"])} · {esc(fast["name"])}'),
                      ("Deaths", str(sum(m["deaths"] or 0 for m in today))),
                      ("Deathless", f'{sum(1 for m in today if not m["deaths"])} of {len(today)}')]))

    def tier_key(t):
        return (0, int(t[1:])) if t.startswith("T") and t[1:].isdigit() else (1, t)
    tc = "minmax(0,1fr) 36px 50px 50px 44px"
    trows = [row(tc, [t, str(len(v)), mmss(avg_tier[t]), mmss(min(m["seconds"] for m in v)),
                      str(sum(m["deaths"] or 0 for m in v))], {1, 2, 3, 4})
             for t, v in sorted(tiers.items(), key=lambda kv: tier_key(kv[0]), reverse=True)]
    tier_box = box("By tier", table(tc, ["Tier", "Maps", "Avg", "Best", "Deaths"], trows, {1, 2, 3, 4}), grow=True)

    names: dict[str, list] = defaultdict(list)
    for m in ms:
        names[m["name"]].append(m)
    nc = "minmax(0,1fr) 36px 50px"
    nrows = [row(nc, [esc(n), str(len(v)), mmss(sum(m["seconds"] for m in v) / len(v))], {1, 2})
             for n, v in sorted(names.items(), key=lambda kv: (-len(kv[1]), kv[0]))]
    most_box = box("Most run", table(nc, ["Map", "Runs", "Avg"], nrows, {1, 2}), grow=True)

    return (f'<div class="pg">{hdr}'
            f'{cols(today_box, day_box + tier_box, most_box, template="minmax(0,1.3fr) minmax(0,1fr) minmax(0,.85fr)")}</div>')


# ---------------------------------------------------------------- Characters (league)
def characters(ctx, rec, state, c) -> str:
    league = state["league"]
    cs = rec.characters(league)
    sessions = rec.sessions(league)
    played = sum(x["played"] for x in cs)
    chips = [("Characters", str(len(cs))), ("Played", hm(played)), ("Deaths", f'{sum(x["deaths"] for x in cs):,}')]
    hdr = header("Characters", "Everyone who walked Wraeclast this league." if league != ALL else "Everyone, every league.", chips)

    cc = "minmax(0,1fr) minmax(0,.85fr) 26px 62px 44px 56px"
    crows = [row(cc, [esc(x["name"]), esc(x["class"]), str(x["level"]), hm(x["played"]), str(x["deaths"]), ago(x["last"])],
                 {2, 3, 4, 5}, cls="sel" if x["name"] == state["char"] else "", click=f"emitEvent('char', {js(x['name'])})")
             for x in cs]
    list_box = box("Character list", table(cc, ["Name", "Class", "Lv", "Played", "Deaths", "Last"], crows, {2, 3, 4, 5}),
                   grow=True, note="click to open")

    sc = "50px 40px minmax(0,1fr) 56px 32px"
    srows = [row(sc, [day(s["start"]), f'{s["start"]:%H:%M}', esc(s["character"] or "—"), hm(s["played"]), str(s["maps"])],
                 {3, 4}) for s in sessions]
    sess_box = box("Recent sessions", table(sc, ["Date", "Start", "Mostly", "Played", "Maps"], srows, {3, 4}), grow=True)

    kinds = Counter()
    for st in rec.stints_of(league):
        kinds[st[3]] += st[5]
    tot = sum(kinds.values()) or 1
    names = {"campaign": "Campaign", "map": "Maps", "hideout": "Hideout", "town": "Towns", "trial": "Trials",
             "league": "League content", "other": "Other"}
    wc = "minmax(0,1fr) 66px 40px"
    wrows = [row(wc, [names.get(k, k), hm(v), f"{v / tot * 100:.0f}%"], {1, 2}) for k, v in kinds.most_common() if v >= 60]
    where_box = box("Where the time went", table(wc, ["Place", "Time", "Share"], wrows, {1, 2}))

    wd = [0.0] * 7
    for s in sessions:
        wd[s["start"].weekday()] += s["played"]
    top = max(wd) or 1
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    bars = "".join(f'<div class="wk"><span class="grey">{d}</span><span class="b"><i style="width:{v / top * 100:.0f}%"></i></span>'
                   f'<span>{hm(v)}</span></div>' for d, v in zip(days, wd))
    week_box = box("Hours by weekday", bars)

    deaths = Counter(nm for ch, ts, aid, nm in rec.deaths_of(league=league) if nm)
    dc = "minmax(0,1fr) 50px"
    drows = [row(dc, [esc(nm), str(k)], {1}) for nm, k in deaths.most_common()]
    dead_box = box("Deadliest places", table(dc, ["Area", "Deaths"], drows, {1}, "No deaths with a place yet."), grow=True)

    return (f'<div class="pg">{hdr}'
            f'{cols(list_box, sess_box + where_box, week_box + dead_box, template="minmax(0,1.5fr) minmax(0,1fr) minmax(0,.85fr)")}</div>')


PAGES = {"journey": journey, "campaign": campaign, "maps": maps, "characters": characters}
