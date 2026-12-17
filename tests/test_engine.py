"""Run with:  python -m pytest -q   (from the project folder)"""
from datetime import datetime

from aspirant.engine import Engine
from aspirant.parser import parse_line


def L(ts, body):
    return f"2026/12/11 {ts} 1 a {body}"


def feed(engine, lines):
    for line in lines:
        ev = parse_line(line)
        if ev:
            engine.feed(ev)


def zone(ts_gen, ts_arrive, area, name, level=1):
    return [L(ts_gen, f'[DEBUG Client 1] Generating level {level} area "{area}" with seed 1'),
            L(ts_arrive, f"[INFO Client 1] [SCENE] Set Source [{name}]")]


def test_parser_reads_only_known_lines():
    assert parse_line(L("10:00:00", "[INFO Client 1] : RagsToRage (Shadow) is now level 2")).kind == "level"
    assert parse_line(L("10:00:00", "[INFO Client 1] : RagsToRage has been slain.")).name == "RagsToRage"
    # chat lines never match, even when they quote a real line
    assert parse_line(L("10:00:00", "[INFO Client 1] #Bob: RagsToRage has been slain.")) is None
    assert parse_line(L("10:00:00", "[INFO Client 1] @From Bob: RagsToRage (Shadow) is now level 99")) is None
    assert parse_line(L("10:00:00", "[INFO Client 1] Bob: hello")) is None
    assert parse_line(L("10:00:00", "[INFO Client 1] [SCENE] Set Source [(null)]")) is None


def test_campaign_zones_loading_deaths_and_end():
    e = Engine()
    feed(e, zone("10:00:00", "10:00:05", "G1_1", "The Riverbank", 1))
    feed(e, [L("10:01:00", "[INFO Client 1] : RagsToRage (Shadow) is now level 2")])
    feed(e, zone("10:03:00", "10:03:04", "G1_2", "Clearfell", 2))
    feed(e, [L("10:04:00", "[INFO Client 1] : RagsToRage has been slain."),
             L("10:04:01", "[INFO Client 1] : PartyFriend has been slain.")])
    feed(e, zone("10:06:00", "10:06:03", "G1_1", "The Riverbank", 1))       # walking back: same zone row
    feed(e, zone("10:07:00", "10:07:02", "G1_2", "Clearfell", 2))
    r = e.run
    assert r.character == "RagsToRage" and r.deaths == 1
    assert e.deaths == {"RagsToRage": 1}                                    # the party member is ignored
    rows = r.zones_of("I", datetime(2026, 12, 11, 10, 8, 2))
    assert [z["name"] for z in rows] == ["The Riverbank", "Clearfell"]      # one row per zone, first-entered order
    riverbank = rows[0]["seconds"]
    assert riverbank == (175 + 57)                                         # 10:00:05-10:03:00 and 10:06:03-10:07:00
    assert r.loading() == 5 + 4 + 3 + 2
    feed(e, zone("10:30:00", "10:30:06", "MapCrypt", "Crypt", 65))
    assert r.status == "complete" and r.end == datetime(2026, 12, 11, 10, 30, 0)


def test_afk_and_closed_game_are_not_counted():
    e = Engine()
    feed(e, zone("10:00:00", "10:00:00", "G1_1", "The Riverbank", 1))
    feed(e, [L("10:05:00", '[INFO Client 1] : AFK mode is now ON. Autoreply "This player is AFK."'),
             L("10:15:00", "[INFO Client 1] : AFK mode is now OFF.")])
    feed(e, zone("10:20:00", "10:20:00", "G1_2", "Clearfell", 2))
    assert e.run.elapsed(datetime(2026, 12, 11, 10, 20, 0)) == 10 * 60      # 20 min wall clock - 10 min AFK
    feed(e, [L("10:25:00", "***** LOG FILE OPENING *****")])               # game restarted
    feed(e, zone("11:00:00", "11:00:00", "G1_2", "Clearfell", 2))           # back in game 35 min later
    assert e.run.elapsed(datetime(2026, 12, 11, 11, 0, 0)) == 10 * 60      # nothing logged 10:20-11:00: all paused


def test_new_character_splits_off_a_new_run():
    e = Engine()
    feed(e, zone("10:00:00", "10:00:00", "G1_1", "The Riverbank", 1))
    feed(e, [L("10:01:00", "[INFO Client 1] : Old (Monk) is now level 2")])
    for i, area in enumerate(["G1_2", "G1_3", "G1_4", "G1_5"]):
        feed(e, zone(f"10:0{i + 2}:00", f"10:0{i + 2}:01", area, area, 3))
    feed(e, zone("10:30:00", "10:30:01", "G1_1", "The Riverbank", 1))       # a fresh character starts
    feed(e, [L("10:31:00", "[INFO Client 1] : Fresh (Witch) is now level 2")])
    assert e.run.character == "Fresh" and len(e.run.visits) == 1


def test_second_new_character_takes_over_the_run():
    """1.0 launch: make a character, level once, delete it, make another. The new one's run
    starts at its first Riverbank entry, and its zones keep counting past level 3."""
    from aspirant.parser import parse_line
    from aspirant.engine import Engine
    lines = [
        '2026/12/11 13:03:32 1 a [DEBUG Client 1] Generating level 1 area "G1_1" with seed 1',
        '2026/12/11 13:03:33 1 a [INFO Client 1] [SCENE] Set Source [The Riverbank]',
        '2026/12/11 13:06:37 1 a [INFO Client 1] : ShadowMule (Shadow) is now level 2',
        '2026/12/11 13:07:07 1 a [DEBUG Client 1] Generating level 15 area "G1_town" with seed 1',
        '2026/12/11 13:07:08 1 a [INFO Client 1] [SCENE] Set Source [Clearfell Encampment]',
        '2026/12/11 13:09:51 1 a [DEBUG Client 1] Generating level 1 area "G1_1" with seed 2',
        '2026/12/11 13:09:51 1 a [INFO Client 1] [SCENE] Set Source [The Riverbank]',
        '2026/12/11 13:12:14 1 a [INFO Client 1] : PackWalker has been slain.',
        '2026/12/11 13:12:16 1 a [DEBUG Client 1] Generating level 1 area "G1_1" with seed 2',
        '2026/12/11 13:12:16 1 a [INFO Client 1] [SCENE] Set Source [The Riverbank]',
        '2026/12/11 13:13:15 1 a [INFO Client 1] : PackWalker (Huntress) is now level 2',
        '2026/12/11 13:16:04 1 a [DEBUG Client 1] Generating level 2 area "G1_2" with seed 3',
        '2026/12/11 13:16:05 1 a [INFO Client 1] [SCENE] Set Source [Clearfell]',
        '2026/12/11 13:19:39 1 a [INFO Client 1] [SCENE] Set Source [Act 1]',
        '2026/12/11 13:19:40 1 a [INFO Client 1] [SCENE] Set Source [Clearfell]',
        '2026/12/11 13:30:00 1 a [INFO Client 1] : PackWalker (Huntress) is now level 5',
        '2026/12/11 13:31:26 1 a [DEBUG Client 1] Generating level 4 area "Conquerors_ForestCamp" with seed 4',
        '2026/12/11 13:31:27 1 a [INFO Client 1] [SCENE] Set Source [Forest Outpost]',
        '2026/12/11 13:40:00 1 a [DEBUG Client 1] Generating level 4 area "G1_4" with seed 5',
        '2026/12/11 13:40:01 1 a [INFO Client 1] [SCENE] Set Source [The Grelwood]',
    ]
    e = Engine()
    for ln in lines:
        ev = parse_line(ln)
        if ev:
            e.feed(ev)
    r = e.run
    assert r.character == "PackWalker" and not r.away
    assert r.start.strftime("%H:%M:%S") == "13:09:51"
    assert [v.name for v in r.visits] == ["The Riverbank", "The Riverbank", "Clearfell", "Forest Outpost", "The Grelwood"]
    assert r.visits[3].act == "I"        # league area counts toward the act you're in


def test_maps_count_time_inside_only_and_merge_portals():
    from aspirant.parser import parse_line
    from aspirant.engine import Engine
    from aspirant import areas
    L = lambda t, rest: f"2026/12/12 {t} 1 a [INFO Client 1] {rest}"
    lines = [
        L("14:00:00", ': PackWalker (Spirit Walker) is now level 65'),
        L("14:04:53", 'Generating level 65 area "HideoutChaos" with seed 1'),
        L("14:04:53", '[SCENE] Set Source [Chaos Hideout]'),
        L("14:25:29", 'Generating level 65 area "MapOrnateChambers" with seed 871127886'),
        L("14:25:29", '[SCENE] Set Source [Ornate Chambers]'),
        L("14:29:23", ': PackWalker has been slain.'),
        L("14:30:34", 'Generating level 65 area "HideoutChaos" with seed 1'),       # 5:05 inside
        L("14:30:34", '[SCENE] Set Source [Chaos Hideout]'),
        L("14:37:04", '[SCENE] Set Source [Atlas]'),                                 # world map: ignored
        L("14:37:15", 'Generating level 65 area "MapOrnateChambers" with seed 871127886'),
        L("14:37:15", '[SCENE] Set Source [Ornate Chambers]'),                       # same seed: same map
        L("14:37:17", 'Generating level 65 area "HideoutChaos" with seed 1'),       # +0:02
        L("14:37:17", '[SCENE] Set Source [Chaos Hideout]'),
        L("14:37:34", 'Generating level 70 area "MapBackwash" with seed 5'),
        L("14:37:34", '[SCENE] Set Source [Backwash]'),
        L("14:43:22", 'Generating level 65 area "HideoutChaos" with seed 1'),
    ]
    e = Engine()
    for ln in lines:
        ev = parse_line(ln)
        if ev:
            e.feed(ev)
    a, b = e.maps
    assert (a.name, a.seconds, a.deaths, a.entries) == ("Ornate Chambers", 307.0, 1, 2)
    assert (b.name, b.seconds, areas.map_tier(b.area_id, b.level)) == ("Backwash", 348.0, "T6")
    assert areas.map_tier("MapUberBoss_Monolith", 74) == "Boss"


def test_a_new_characters_death_before_its_first_level_counts():
    """1.0 launch: PackWalker died at 13:12, before levelling (13:13), while the old character was
    still 'current'. That death belongs to PackWalker; a party member's death never gets counted."""
    from aspirant.parser import parse_line
    from aspirant.engine import Engine
    L = lambda t, rest: f"2026/12/11 {t} 1 a [INFO Client 1] {rest}"
    lines = [
        L("13:03:32", 'Generating level 1 area "G1_1" with seed 1'), L("13:03:33", "[SCENE] Set Source [The Riverbank]"),
        L("13:06:37", ": ShadowMule (Shadow) is now level 2"),
        L("13:09:51", 'Generating level 1 area "G1_1" with seed 2'), L("13:09:51", "[SCENE] Set Source [The Riverbank]"),
        L("13:10:30", ": SomeoneElse has been slain."),
        L("13:12:14", ": PackWalker has been slain."),
        L("13:12:16", 'Generating level 1 area "G1_1" with seed 2'), L("13:12:16", "[SCENE] Set Source [The Riverbank]"),
        L("13:13:15", ": PackWalker (Huntress) is now level 2"),
        L("13:20:00", ": PackWalker has been slain."),
        L("13:21:00", ": You have died 2 times."),
    ]
    e = Engine()
    for ln in lines:
        ev = parse_line(ln)
        if ev:
            e.feed(ev)
    assert e.deaths == {"PackWalker": 2}          # SomeoneElse is never counted or kept
    assert e.run.character == "PackWalker" and e.run.deaths == 2
    assert e.death_adjust == {}                    # the game's /deaths agreed, nothing to correct


def test_rewards_and_keys_are_parsed():
    from aspirant.parser import parse_line
    e = parse_line("2026/12/11 15:12:26 1 a [INFO Client 1] : You have received 2 Passive Skill Points.")
    assert e and e.kind == "reward" and e.name == "2 Passive Skill Points"
    k = parse_line("2025/08/29 20:44:16 1 a [INFO Client 1] : Collected a Silver Key")
    assert k and k.kind == "key" and k.name == "Silver"
    # chat that mentions the words is never parsed
    assert parse_line("2026/12/11 15:12:26 1 a [INFO Client 1] #Someone: You have received 2 Passive Skill Points") is None


def test_reward_text_is_understood():
    from aspirant.mainapp.data import parse_reward
    assert parse_reward("x", None, "reward", "3 Breach Atlas Skill Points", "", "")["group"] == "Breach"
    assert parse_reward("x", None, "reward", "a Genesis Tree Ring Skill Point", "", "")["points"] == 1
    assert parse_reward("x", None, "reward", "+10% to [Resistances|Cold Resistance]", "", "")["text"] == "+10% to Cold Resistance"


def test_config_login_section_is_never_read(tmp_path):
    from aspirant.filters import read_config
    p = tmp_path / "poe2_production_Config.ini"
    p.write_text("[LOGIN]\naccount_name=secret\n[UI]\nitem_filter=abc\n", encoding="utf-8")
    cfg = read_config(p)
    assert "LOGIN" not in cfg and "secret" not in str(cfg)
    assert cfg["UI"]["item_filter"] == "abc"


def test_a_reused_name_is_a_new_character():
    """ReservationStacking (Mercenary 24) was deleted and remade as a Shadow with the same name."""
    from aspirant.parser import parse_line
    from aspirant.engine import Engine
    from aspirant.mainapp.data import _split_reused_names
    from datetime import datetime
    L = lambda d, t, rest: f"2026/12/{d} {t} 1 a [INFO Client 1] {rest}"
    lines = [
        L(15, "01:00:00", 'Generating level 1 area "G1_1" with seed 1'), L(15, "01:00:01", "[SCENE] Set Source [The Riverbank]"),
        L(15, "01:05:00", ": ReservationStacking (Mercenary) is now level 2"),
        L(15, "02:00:00", ": ReservationStacking (Mercenary) is now level 24"),
        L(15, "02:05:00", ": ReservationStacking has been slain."),
        L(17, "17:00:00", 'Generating level 1 area "G1_1" with seed 2'), L(17, "17:00:01", "[SCENE] Set Source [The Riverbank]"),
        L(17, "17:08:00", ": ReservationStacking (Shadow) is now level 2"),
    ]
    e = Engine()
    for ln in lines:
        ev = parse_line(ln)
        if ev:
            e.feed(ev)
    assert e.run.char_class == "Shadow" and e.run.start == datetime(2026, 12, 17, 17, 0, 1)
    assert e.deaths.get("ReservationStacking", 0) == 0
    lv = [("ReservationStacking", "Mercenary", 2, datetime(2026, 12, 15, 1, 5)),
          ("ReservationStacking", "Mercenary", 24, datetime(2026, 12, 15, 2)),
          ("ReservationStacking", "Shadow", 2, datetime(2026, 12, 17, 17, 8))]
    _, levels, deaths, *_ = _split_reused_names([], lv, [("ReservationStacking", datetime(2026, 12, 15, 2, 5), "", "")], [], [])
    assert [c for c, *_ in levels] == ["ReservationStacking (Mercenary)"] * 2 + ["ReservationStacking"]
    assert deaths[0][0] == "ReservationStacking (Mercenary)"


def test_a_fresh_character_after_a_left_behind_run_starts_a_new_run():
    """A throwaway character's run was left (someone else levelled past 3), then a new character starts."""
    from aspirant.parser import parse_line
    from aspirant.engine import Engine
    L = lambda d, t, rest: f"2026/12/{d} {t} 1 a [INFO Client 1] {rest}"
    lines = [
        L(15, "00:53:00", 'Generating level 1 area "G1_1" with seed 1'), L(15, "00:53:01", "[SCENE] Set Source [The Riverbank]"),
        L(15, "00:55:00", ": Throwaway (Shadow) is now level 2"),
        L(15, "01:30:00", ": Main (Mercenary) is now level 20"),
        L(17, "17:04:00", 'Generating level 1 area "G1_1" with seed 2'), L(17, "17:04:01", "[SCENE] Set Source [The Riverbank]"),
        L(17, "17:08:00", ": Fresh (Shadow) is now level 2"),
    ]
    e = Engine()
    for ln in lines:
        ev = parse_line(ln)
        if ev:
            e.feed(ev)
    assert e.run.character == "Fresh" and e.run.status == "live" and not e.run.away
