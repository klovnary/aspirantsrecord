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
