"""The rest of the Main App: Rewards and Ascendancy (character), Overview and Atlas (league),
Loot Filter (tool). Everything comes from Client.txt, except the Loot Filter page, which reads the
game's filter files and config (skipping its [LOGIN] section)."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime

from .. import areas
from ..ui.theme import esc
from .data import ALL, LEAGUES
from .fmt import ago, day, hm, js, mmss, signed, stamp
from .pages import box, cols, header, kv, row, table, tile

ORDINAL = ["First", "Second", "Third", "Fourth"]


def _act_label(area_id: str) -> str:
    a = areas.act_of(area_id)
    if a:
        return f"Act {a}" if a != "Int." else "Interlude"
    return "Endgame" if area_id.startswith("G_Endgame") else "—"


def _act_key(area_id: str) -> int:
    a = areas.act_of(area_id)
    return areas.act_order(a) if a else 99


def _source(area_id: str) -> str:
    return "Town" if areas.is_town(area_id) or area_id.startswith("G_Endgame") else "Zone"


# ---------------------------------------------------------------- Rewards
def _passives(rec, name):
    return [r for r in rec.rewards_of(name) if r["type"] == "passive"]


def _reached(rec, c) -> int:
    """Furthest point of the campaign this character got to (act order; 99 once mapping)."""
    t = rec.timeline(c["name"])
    if t["campaign"] or t["first_map"]:
        return 99
    return max((areas.act_order(a) for a in t["acts"]), default=0)


def _reward_places(rec, league) -> dict[str, tuple]:
    """Every zone where any of your characters this league got campaign skill points: area_id -> (name, points)."""
    out: dict[str, tuple] = {}
    for c in rec.characters(league, include_tests=True):
        for r in _passives(rec, c["name"]):
            if areas.kind_of(r["area_id"]) in ("campaign", "town") or r["area_id"].startswith("G_Endgame"):
                out.setdefault(r["area_id"], (r["area"], r["points"]))
    return out


def _missed(rec, c, places) -> list[tuple]:
    mine = {r["area_id"] for r in _passives(rec, c["name"])}
    far = _reached(rec, c)
    out = []
    for aid, (nm, pts) in places.items():
        if aid in mine:
            continue
        if _act_key(aid) < far or (far == 99 and aid.startswith("G_Endgame") and c["maps"]):
            out.append((aid, nm, pts))
    return sorted(out, key=lambda x: _act_key(x[0]))


def rewards(ctx, rec, state, c) -> str:
    league = state["league"]
    mine = _passives(rec, c["name"])
    weapon = sum(r["points"] for r in rec.rewards_of(c["name"]) if r["type"] == "weapon")
    places = _reward_places(rec, league)
    missed = _missed(rec, c, places)
    earned = sum(r["points"] for r in mine)
    best = max(sum(r["points"] for r in _passives(rec, x["name"])) for x in rec.characters(league, include_tests=True)) if places else 0
    chips = [("Skill points", str(earned)), ("Missed", str(len(missed)), "neg" if missed else "pos"), ("Weapon set", str(weapon))]
    hdr = header("Rewards", "The skill points the campaign owes you.", chips)

    rc = "minmax(0,1fr) 74px 52px 50px 52px"
    rows = []
    items = [(r["ts"], r["area_id"], r["area"], r["points"], False) for r in mine]
    items += [(None, aid, nm, pts, True) for aid, nm, pts in missed]
    items.sort(key=lambda x: (_act_key(x[1]), x[0] or datetime.max))
    for ts, aid, nm, pts, miss in items:
        rows.append(row(rc, [esc(nm), _act_label(aid), _source(aid),
                             '<span class="neg">Missed</span>' if miss else f'<span class="pos">+{pts}</span>',
                             day(ts) if ts else "—"], {3, 4}, cls="miss" if miss else ""))
    list_box = box("Campaign skill points", table(rc, ["Zone", "Act", "Where", "Points", "Date"], rows, {3, 4},
                                                  "No skill point rewards logged for this character yet."),
                   grow=True, right=f"{earned} earned" + (f" · best {best}" if best else ""))

    by_act: dict[str, list] = defaultdict(lambda: [0, 0])
    for r in mine:
        by_act[_act_label(r["area_id"])][0] += r["points"]
    for aid, (nm, pts) in places.items():
        by_act[_act_label(aid)][1] += pts
    order = sorted(by_act, key=lambda a: (a == "Endgame", areas.act_order(a.replace("Act ", "")) if a.startswith("Act") else 50))
    ac = "minmax(0,1fr) 60px 70px"
    arows = [row(ac, [a, f'<span class="{"neg" if by_act[a][0] < by_act[a][1] else ""}">{by_act[a][0]}</span>', str(by_act[a][1])], {1, 2})
             for a in order]
    act_box = box("By act", table(ac, ["Act", "Earned", "Known"], arows, {1, 2}), note="known = seen on any character")

    if missed:
        mb = "".join(f'<div class="kv"><span>{esc(nm)}</span><span class="neg">{_act_label(aid)} · {pts} points</span></div>'
                     for aid, nm, pts in missed)
    else:
        mb = '<div class="msg">Nothing missed. Every reward your characters found this league, this one has too.</div>'
    miss_box = box("Missed", mb)

    bonuses = [r for r in rec.rewards_of(c["name"]) if r["type"] == "bonus"]
    bb = "".join(f'<div class="kv"><span>{esc(r["text"])}</span><span class="grey">{esc(r["area"])}</span></div>' for r in bonuses)
    bonus_box = box("Other bonuses", bb or '<div class="msg">No other quest bonuses in the log for this character.</div>')

    xc = "minmax(0,1fr) 50px 52px"
    xrows = []
    for x in rec.characters(league):
        pts = sum(r["points"] for r in _passives(rec, x["name"]))
        if not pts and not x["runs"]:
            continue
        ms = len(_missed(rec, x, places))
        xrows.append(row(xc, [esc(x["name"]), str(pts), f'<span class="{"neg" if ms else "dim"}">{ms}</span>'], {1, 2},
                         cls="sel" if x["name"] == c["name"] else "", click=f"emitEvent('char', {js(x['name'])})"))
    all_box = box("All characters", table(xc, ["Character", "Points", "Missed"], xrows, {1, 2}), grow=True)

    return (f'<div class="pg">{hdr}'
            f'{cols(list_box, act_box + miss_box + bonus_box, all_box, template="minmax(0,1.35fr) minmax(0,1fr) minmax(0,.9fr)")}</div>')


# ---------------------------------------------------------------- Ascendancy
def ascendancy(ctx, rec, state, c) -> str:
    league = state["league"]
    t = rec.timeline(c["name"])
    marks = (ctx.store.get("ascension_marks", {}) or {}).get(c["name"], {})
    trials = rec.trials_of(c["name"])
    won = (1 if t["ascended"] else 0) + sum(1 for k in ("2", "3", "4") if k in marks)
    asc_name = c["ascended"][1] if c["ascended"] else None
    chips = [("Ascensions", f"{won} of 4"), ("Trial runs", str(len(trials)))]
    hdr = header("Ascendancy", "Trials taken and ascensions earned.", chips)

    slots = []
    for i in range(4):
        pts = f"Points {i * 2 + 1}–{i * 2 + 2}"
        if i == 0:
            if t["ascended"]:
                p, ts, cls = t["ascended"]
                slots.append(f'<div class="slot won"><div class="ring"></div><div class="n">First</div><div class="p">{pts}</div>'
                             f'<div class="d">{stamp(ts)}</div><div class="p">at {hm(p)} played</div></div>')
            else:
                slots.append(f'<div class="slot"><div class="ring"></div><div class="n">First</div><div class="p">{pts}</div>'
                             f'<div class="d dim">Not yet</div><div class="p">From the log</div></div>')
            continue
        k = str(i + 1)
        on = k in marks
        when = datetime.fromisoformat(marks[k]) if on else None
        slots.append(f'<div class="slot{" won" if on else ""}"><div class="ring"></div><div class="n">{ORDINAL[i]}</div>'
                     f'<div class="p">{pts}</div><div class="d">{stamp(when) if on else "&nbsp;"}</div>'
                     f'<span class="tick" onclick="emitEvent(\'mark\', {i + 1})"><b>{"✓" if on else ""}</b>{"Done" if on else "Mark done"}</span></div>')
    slot_box = box(f"Ascensions · {esc(asc_name or c['base'])}", f'<div class="slots">{"".join(slots)}</div>'
                   '<div class="msg" style="padding-top:0">The game only logs the first ascension, as a class change. '
                   'Tick the later ones yourself and they’re saved to the record.</div>')

    bc = "minmax(0,1fr) minmax(0,1fr) 78px"
    brows = []
    for x in sorted(rec.characters(league), key=lambda x: (not x["ascended"], -x["level"])):
        if x["ascended"]:
            p = rec.timeline(x["name"])["ascended"][0]
            brows.append(row(bc, [esc(x["name"]), esc(x["ascended"][1]), hm(p)], {2},
                             cls="sel" if x["name"] == c["name"] else "", click=f"emitEvent('char', {js(x['name'])})"))
        else:
            brows.append(row(bc, [esc(x["name"]), '<span class="dim">Not yet</span>', '<span class="dim">—</span>'], {2},
                             cls="dimrow" + (" sel" if x["name"] == c["name"] else ""), click=f"emitEvent('char', {js(x['name'])})"))
    by_box = box("Ascendancy by character", table(bc, ["Character", "Ascendancy", "First at"], brows, {2}), grow=True)

    lt = rec.trials_of(league=league)
    tot = []
    for name in ("Sekhemas", "Chaos"):
        runs = [r for r in lt if r["trial"] == name]
        fast = min((r["seconds"] for r in runs if r["rooms"] > 1), default=None)
        tot.append((f"Trial of {'the ' if name == 'Sekhemas' else ''}{name} runs", str(len(runs))))
        if fast:
            tot.append((f"Longest {name} run", mmss(max(r["seconds"] for r in runs))))
    tot.append(("Characters ascended", f'{sum(1 for x in rec.characters(league) if x["ascended"])} of {len(rec.characters(league))}'))
    tot_box = box("Trial totals", kv(tot), note="this league")

    tc = "minmax(0,1fr) 48px minmax(0,1fr)"
    trows = []
    for name in ("Sekhemas", "Chaos"):
        runs = [r for r in trials if r["trial"] == name]
        if runs:
            first = runs[0]
            trows.append(row(tc, [f"Trial of {'the ' if name == 'Sekhemas' else ''}{name}", str(len(runs)),
                                  f'{day(first["start"])} · area {first["level"]}'], {1, 2}))
    run_box = box("Trial runs", table(tc, ["Trial", "Runs", "First entered"], trows, {1, 2}, "No trials in the log for this character yet."))

    keys = Counter(r["group"] for r in rec.rewards_of(c["name"]) if r["type"] == "key")
    kb = "".join(f'<div class="kv"><span>{k} keys</span><span>{keys.get(k, 0)}</span></div>' for k in ("Bronze", "Silver", "Gold"))
    key_box = box("Sekhemas keys", kb, note="collected")

    rc = "52px minmax(0,1fr) 40px 44px 60px 34px"
    rrows = [row(rc, [day(r["start"]), r["trial"], str(r["level"] or "—"), str(r["rooms"]), mmss(r["seconds"]),
                      f'<span class="{"neg" if r["deaths"] else "dim"}">{r["deaths"]}</span>'], {2, 3, 4, 5})
             for r in reversed(trials)]
    recent_box = box("Recent trial runs", table(rc, ["Date", "Trial", "Area", "Zones", "Time", "Dth"], rrows, {2, 3, 4, 5},
                                                "No trial runs yet."), grow=True)

    return (f'<div class="pg">{hdr}'
            f'{cols(slot_box + by_box + tot_box, run_box + key_box + recent_box, template="minmax(0,1.25fr) minmax(0,1fr)")}</div>')


# ---------------------------------------------------------------- Overview (league)
def _league_start(league: str) -> datetime | None:
    return next((s for n, s in LEAGUES if n == league), None)


def overview(ctx, rec, state, c) -> str:
    league = state["league"]
    cs = rec.characters(league)
    sessions = rec.sessions(league)
    start = _league_start(league)
    if league == ALL or not start:
        start = min((x["first"] for x in cs), default=None)
    now = datetime.now()
    newer = [s for n, s in LEAGUES if start and s > start]
    end = min(newer) if newer else None
    dayn = ((min(now, end) if end else now) - start).days + 1 if start else 0
    played = sum(x["played"] for x in cs)
    n_maps, n_deaths = sum(x["maps"] for x in cs), sum(x["deaths"] for x in cs)

    hero = (f'<div class="hero"><div class="in"><div class="who"><div class="nm gold">{esc(league)}</div>'
            f'<div class="sub">{"Started " + day(start) + (", " + str(start.year) if start and start.year != now.year else "") if start else ""}'
            f'{" · ended " + day(end) if end else ""}</div>'
            f'<div class="tags"><span class="tag gold">{len(cs)} characters</span><span class="tag">{len(sessions)} sessions</span>'
            f'<span class="tag dim">{len({s["start"].date() for s in sessions})} days played</span></div></div>'
            f'<div class="big">{tile("Day" if not end else "Days", f"<span class=gold>{dayn}</span>", sub="of the league" if not end else "it ran")}'
            f'{tile("Played", hm(played), sub="all characters")}'
            f'{tile("Maps", f"{n_maps:,}", sub=f"{n_deaths:,} deaths")}'
            f'</div></div></div>')

    # firsts across the league
    firsts = []
    runs = sorted([r for r in rec.runs() if r["full"] and r["character"] in {x["name"] for x in cs}], key=lambda r: r["finished"] or now)
    if sessions:
        firsts.append(("First session", stamp(sessions[-1]["start"])))
    if runs:
        r = runs[0]
        firsts.append(("First campaign", f'{day(r["finished"])} · {esc(r["character"])}'))
    asc = sorted([x for x in cs if x["ascended"]], key=lambda x: x["ascended"][0])
    if asc:
        firsts.append(("First ascension", f'{day(asc[0]["ascended"][0])} · {esc(asc[0]["ascended"][1])}'))
    ms = rec.maps_of(league=league)
    if ms:
        firsts.append(("First map", f'{day(ms[0]["start"])} · {esc(ms[0]["name"])}'))
    boss = next((m for m in ms if m["area_id"].startswith("MapUberBoss")), None)
    if boss:
        firsts.append(("First pinnacle", f'{day(boss["start"])} · {esc(boss["name"])}'))
    top = max(cs, key=lambda x: x["level"], default=None)
    if top:
        firsts.append(("Highest level", f'{top["level"]} · {esc(top["name"])}'))
    time_box = box("Timeline", kv(firsts) or '<div class="msg">Nothing yet.</div>')

    # days
    per: dict = defaultdict(lambda: {"played": 0.0, "levels": 0, "maps": 0, "deaths": 0})
    for s in sessions:
        d = per[s["start"].date()]
        d["played"] += s["played"]; d["levels"] += s["levels"]; d["maps"] += s["maps"]; d["deaths"] += s["deaths"]
    top_day = max((v["played"] for v in per.values()), default=1) or 1
    dc = "52px minmax(0,1fr) 62px 40px 40px"
    drows = [row(dc, [f'{d:%a} {d:%b} {d.day}'.replace(f" {d:%b} ", " "), f'<span class="bar gold" style="display:block"><i style="width:{v["played"] / top_day * 100:.0f}%"></i></span>',
                      hm(v["played"]), str(v["levels"]), str(v["maps"])], {2, 3, 4})
             for d, v in sorted(per.items(), reverse=True)]
    days_box = box("Your days", table(dc, ["Day", "", "Played", "Lvls", "Maps"], drows, {2, 3, 4}), grow=True)

    # last campaign vs the one before
    lc = runs[-1] if runs else None
    if lc:
        prev = runs[-2] if len(runs) > 1 else None
        at, pt = rec.act_totals(lc), (rec.act_totals(prev) if prev else {})
        ac = "40px minmax(0,1fr) 70px"
        arows = [row(ac, [f'<span class="cz">{a}</span>', mmss(at[a]), signed(at[a] - pt[a]) if a in pt else "—"], {1, 2})
                 for a in sorted(at, key=areas.act_order)]
        arows.append(row(ac, ["All", mmss(lc["total"]), signed(lc["total"] - prev["total"]) if prev else "—"], {1, 2}, cls="tot"))
        camp_box = box("Last campaign", table(ac, ["Act", "Time", "vs before"], arows, {1, 2}),
                       right=f'{esc(lc["character"])} · {day(lc["finished"])}')
    else:
        camp_box = box("Last campaign", '<div class="msg">No full campaign this league yet.</div>')

    classes: dict = defaultdict(lambda: [0, 0.0])
    for x in cs:
        classes[x["base"]][0] += 1
        classes[x["base"]][1] += x["played"]
    cc = "minmax(0,1fr) 50px 62px"
    crows = [row(cc, [esc(k), str(v[0]), hm(v[1])], {1, 2}) for k, v in sorted(classes.items(), key=lambda kv: -kv[1][1])]
    class_box = box("Classes you played", table(cc, ["Class", "Chars", "Played"], crows, {1, 2}), grow=True)

    # the league before
    others = [l for l in rec.leagues() if l not in (league, ALL)]
    prev_l = next((l for l in others if (_league_start(l) or now) < (start or now)), None)
    if prev_l:
        pcs = rec.characters(prev_l)
        ptop = max(pcs, key=lambda x: x["level"], default=None)
        pb = kv([("Characters", str(len(pcs))), ("Time played", hm(sum(x["played"] for x in pcs))),
                 ("Maps run", f'{sum(x["maps"] for x in pcs):,}'), ("Deaths", f'{sum(x["deaths"] for x in pcs):,}'),
                 ("Highest level", f'{ptop["level"]} · {esc(ptop["name"])}' if ptop else "—")])
        prev_box = box(f"Last league: {esc(prev_l)}", pb)
    else:
        prev_box = ""

    return (f'<div class="pg">{hero}'
            f'{cols(time_box + days_box, camp_box + class_box, prev_box + _top_box(rec, league, cs), template="minmax(0,1.15fr) minmax(0,1fr) minmax(0,1fr)")}</div>')


def _top_box(rec, league, cs) -> str:
    tc = "minmax(0,1fr) 34px 62px"
    rows = [row(tc, [esc(x["name"]), str(x["level"]), hm(x["played"])], {1, 2}, click=f"emitEvent('char', {js(x['name'])})")
            for x in sorted(cs, key=lambda x: -x["played"])]
    return box("Most played", table(tc, ["Character", "Lv", "Played"], rows, {1, 2}), grow=True)


# ---------------------------------------------------------------- Atlas (league)
def atlas(ctx, rec, state, c) -> str:
    league = state["league"]
    rw = rec.rewards_of(league=league)
    atl = [r for r in rw if r["type"] == "atlas"]
    gen = [r for r in rw if r["type"] == "genesis"]
    mech: Counter = Counter()
    for r in atl:
        mech[r["group"]] += r["points"]
    branch: Counter = Counter()
    for r in gen:
        branch[r["group"]] += r["points"]
    total_atlas = sum(mech.values())
    chips = [("Atlas points", str(total_atlas)), ("Genesis", str(sum(branch.values())))]
    hdr = header("Atlas", "Points earned across the Atlas.", chips, note="From the reward lines in Client.txt; points from before logging started aren’t counted.")

    mc = "minmax(0,1fr) 60px"
    mrows = [row(mc, [esc(k if k != "General" else "Atlas (general)"), str(v)], {1}) for k, v in mech.most_common()]
    mech_box = box("Atlas points by source", table(mc, ["Source", "Points"], mrows, {1}, "No Atlas points logged this league yet."))

    # points over time (by day, running total)
    perday: dict = defaultdict(int)
    for r in atl:
        perday[r["ts"].date()] += r["points"]
    run, prow = 0, []
    pc = "minmax(0,1fr) 60px 60px"
    for d in sorted(perday):
        run += perday[d]
        prow.append(row(pc, [f"{d:%b} {d.day}", str(run), f'<span class="pos">+{perday[d]}</span>'], {1, 2}))
    time_box = box("Atlas points over time", table(pc, ["Date", "Total", "Gained"], list(reversed(prow)), {1, 2}), grow=True)

    ms = rec.maps_of(league=league)
    deaths = rec.deaths_of(league=league)
    bosses: dict = {}
    for m in ms:
        if m["area_id"].startswith("MapUberBoss"):
            b = bosses.setdefault(m["name"], {"n": 0, "deaths": 0, "first": m["start"], "best": None})
            b["n"] += 1
            b["deaths"] += m["deaths"] or 0
            if m["seconds"] > 0 and (b["best"] is None or m["seconds"] < b["best"]):
                b["best"] = m["seconds"]
    bc = "minmax(0,1fr) 40px 44px 54px 52px"
    brows = [row(bc, [esc(n), str(b["n"]), f'<span class="{"neg" if b["deaths"] else "dim"}">{b["deaths"]}</span>',
                      mmss(b["best"]) if b["best"] else "—", day(b["first"])], {1, 2, 3, 4})
             for n, b in sorted(bosses.items(), key=lambda kv: kv[1]["first"])]
    boss_box = box("Boss arenas", table(bc, ["Arena", "Runs", "Dth", "Fastest", "First"], brows, {1, 2, 3, 4},
                                        "No pinnacle or citadel arenas yet."), grow=True, right="entries, not kills")

    gc = "minmax(0,1fr) 60px"
    grows = [row(gc, [esc(k), str(v)], {1}) for k, v in branch.most_common()]
    gen_box = box("Genesis Tree", table(gc, ["Branch", "Points"], grows, {1}, "No Genesis Tree points yet."))

    groups = [("T1–T5", 1, 5), ("T6–T10", 6, 10), ("T11–T15", 11, 15), ("T16+", 16, 99)]
    tiers = Counter()
    special = Counter()
    for m in ms:
        t = m["tier"]
        if t.startswith("T") and t[1:].isdigit():
            n = int(t[1:])
            tiers[next(g for g, lo, hi in groups if lo <= n <= hi)] += 1
        else:
            special[t] += 1
    tb = kv([(g, f"{tiers.get(g, 0):,}") for g, lo, hi in groups] + [(k, f"{v:,}") for k, v in special.items()])
    tier_box = box("Maps by tier", tb, right=f"{len(ms):,} maps")

    content: dict = defaultdict(lambda: [0.0, 0])
    for st in rec.stints_of(league):
        lc = areas.league_content(st[1])
        if lc:
            content[lc][0] += st[5]
            content[lc][1] += 1
    cc = "minmax(0,1fr) 62px 48px"
    crows = [row(cc, [k, hm(v[0]), str(v[1])], {1, 2}) for k, v in sorted(content.items(), key=lambda kv: -kv[1][0])]
    content_box = box("League content", table(cc, ["Mechanic", "Time", "Zones"], crows, {1, 2}, "None yet."), grow=True)

    return (f'<div class="pg">{hdr}'
            f'{cols(mech_box + time_box, boss_box + gen_box, tier_box + content_box, template="minmax(0,1fr) minmax(0,1.25fr) minmax(0,1fr)")}</div>')


# ---------------------------------------------------------------- Loot Filter (tool)
BEAM = {"Red": "#ff6b5e", "Orange": "#ff9f43", "Yellow": "#ffe066", "Green": "#8fe07a", "Blue": "#6fa8ff", "Cyan": "#6fe7ff",
        "Purple": "#b48cff", "Pink": "#ff8ad8", "White": "#f2f2f2", "Brown": "#c08a5a", "Grey": "#a0a0a0"}


def loot_filter(ctx, rec, state, c) -> str:
    from ..filters import find_filters
    res = find_filters(ctx.settings)
    act = res["active"]
    _remember(ctx, act)
    if not res["dir"]:
        hdr = header("Loot Filter", "What drops, and what stays hidden.")
        return (f'<div class="pg">{hdr}<div class="empty">Couldn’t find Documents\\My Games\\Path of Exile 2. '
                'If yours is somewhere else, set "game_docs" in settings.json to that folder.</div></div>')
    chips = [("Rules", str(act["rules"]) if act else "—"),
             ("Health", "OK" if act and res["loaded_ok"] and not act["errors"] else "Check", "pos" if act and res["loaded_ok"] and not act["errors"] else "neg")]
    hdr = header("Loot Filter", "What drops, and what stays hidden.", chips)

    fc = "minmax(0,1fr) 84px 50px 56px"
    frows = [row(fc, [esc(f["name"]),
                      esc(f["strictness"] or "—"), esc(f["version"] or "—"), day(f["updated"] or f["mtime"])], {2, 3},
                 cls="sel" if f["active"] else "")
             for f in sorted(res["filters"], key=lambda f: (not f["active"], -(f["updated"] or f["mtime"] or datetime.min).timestamp()))]
    files_box = box("Your filters", table(fc, ["Filter", "Strictness", "Game", "Updated"], frows, {2, 3}, "No filters found."),
                    right='<a class="ma-btn sm" onclick="emitEvent(\'link\', \'filterblade\')">FilterBlade ↗</a>')

    health = []
    if act:
        health.append(("Loaded by the game", '<span class="pos">Yes, no errors</span>' if res["loaded_ok"] and not act["errors"]
                       else f'<span class="neg">{esc(act["errors"] or "Not loaded")}</span>'))
        lstart = next((s for n, s in LEAGUES if datetime.now() >= s), None)
        upd = act["updated"] or act["mtime"]
        if upd and lstart and upd < lstart:
            health.append(("Up to date for the league", f'<span class="neg">No, last synced {day(upd)}</span>'))
        else:
            health.append(("Up to date for the league", '<span class="pos">Yes</span>'))
        health.append(("Built for game version", esc(act["version"] or "—")))
        health.append(("Strictness", esc(act["strictness"] or "—")))
        health.append(("Hides filtered items", "Yes" if res["config"]["hide_all"] == "true" else "No"))
        health.append(("Filter sound volume", f'{res["config"]["volume"] or "—"}%'))
    else:
        health.append(("Active filter", '<span class="neg">None set in the game</span>'))
    health_box = box("Health check", kv(health))

    sc = "minmax(0,1fr) 50px 46px"
    srows = [row(sc, [esc(s["title"].title() if s["title"].isupper() else s["title"]), str(s["show"]),
                      f'<span class="{"neg" if s["hide"] else "dim"}">{s["hide"]}</span>'], {1, 2})
             for s in sorted(act["sections"], key=lambda s: -(s["show"] + s["hide"]))] if act else []
    sec_box = box("Active filter sections", table(sc, ["Section", "Show", "Hide"], srows, {1, 2}, "No active filter."), grow=True,
                  right=f'{act["rules"]} rules · {len(act["sections"])} sections' if act else "")

    bb = ""
    if act:
        for colr, n in act["effects"].most_common():
            bb += (f'<div class="kv"><span><i style="display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:8px;'
                   f'background:{BEAM.get(colr, "#ccc")};box-shadow:0 0 6px {BEAM.get(colr, "#ccc")}"></i>{colr} beam</span><span>{n} rules</span></div>')
        bb += f'<div class="kv"><span>Rules with a drop sound</span><span>{act["sounds"]}</span></div>'
    beam_box = box("Sounds & beams", bb or '<div class="msg">—</div>', grow=True)

    hist = ctx.store.get("filter_history", []) or []
    hc = "minmax(0,1fr) 54px 54px"
    hrows = [row(hc, [esc(h["name"]), esc(h["version"] or "—"), day(datetime.fromisoformat(h["seen"]))], {1, 2}) for h in reversed(hist)]
    hist_box = box("Version history", table(hc, ["Filter", "Game", "Seen"], hrows, {1, 2}, "Starts filling as you update your filter."),
                   grow=True, note="as seen by this app")

    return (f'<div class="pg">{hdr}'
            f'{cols(files_box + health_box + hist_box, sec_box, beam_box, template="minmax(0,1.2fr) minmax(0,1fr) minmax(0,.8fr)")}</div>')


def _remember(ctx, act) -> None:
    """Keep a small list of the filter versions this app has seen (the game keeps no history)."""
    if not act:
        return
    hist = ctx.store.get("filter_history", []) or []
    key = f'{act["name"]}|{act["version"]}|{act["updated"] or act["mtime"]}'
    if hist and hist[-1].get("key") == key:
        return
    hist.append({"key": key, "name": act["name"], "version": act["version"],
                 "seen": (act["updated"] or act["mtime"] or datetime.now()).isoformat(timespec="minutes")})
    ctx.store.put("filter_history", hist[-30:])


PAGES = {"rewards": rewards, "ascendancy": ascendancy, "overview": overview, "atlas": atlas, "filter": loot_filter}
