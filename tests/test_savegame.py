"""Savegame (docs/specs/savegame.md, SAVE): reactiveMarkets.xml in the savegame folder, written and read back."""
from harness import SAVEGAME_DIR, Files, check, near, new_game, test

SAVE_PATH = SAVEGAME_DIR + "/reactiveMarkets.xml"

# a placeable with two stations, one with its own placeable, one without any
STATIONS = """
P1 = newPlaceable("map.sellPoint1")
A = newStation("Grain Elevator", {[FT.WHEAT] = 0.5, [FT.BARLEY] = 0.4}, {placeable = P1})
A2 = newStation("Grain Elevator Annex", {[FT.WHEAT] = 0.5}, {placeable = P1})
B = newStation("Mill", {[FT.WHEAT] = 0.45}, {placeable = newPlaceable("map.mill")})
C = newStation("Farmers Market", {[FT.WHEAT] = 0.4})
"""


def game_with_stations(server=True, files=None, debug=None):
    game = new_game(server=server, files=files)
    game.run(STATIONS)
    if debug is not None:
        game.run(f"ReactiveMarkets.settings.debug = {'true' if debug else 'false'}")
    return game


def save(game):
    game.run("FSCareerMissionInfo.saveToXMLFile(g_currentMission.missionInfo)")


def entries(game):
    root = game.files.xml(SAVE_PATH)
    return {(e.get("station"), e.get("fillType")): (float(e.get("factor")), float(e.get("volume")))
            for e in root.findall("entry")}


@test
def saving_writes_one_entry_per_buyer_and_fill_type():
    game = game_with_stations()
    game.sell("A", "WHEAT", 260000)
    save(game)
    check(game.files.exists(SAVE_PATH), "SAVE-001 the server writes reactiveMarkets.xml into the savegame folder")
    got = entries(game)
    check(set(got) == {("map.sellPoint1", "WHEAT"), ("map.sellPoint1#2", "WHEAT"), ("map.mill", "WHEAT"),
                       ("name_Farmers Market", "WHEAT")},
          f"SAVE-001 one entry per buyer and fill type with a factor or an amount: {sorted(got)}")
    factor, volume = got[("map.sellPoint1", "WHEAT")]
    check(near(factor, game.hunger("A", "WHEAT")) and volume == 260000, "SAVE-001 the entry has factor and volume")
    check(got[("map.mill", "WHEAT")][1] == 0, "SAVE-001 the volume is 0 when nothing was taken")


@test
def station_keys():
    game = game_with_stations()
    keys = game.ev("(function() local k = ReactiveMarkets.buildStationKeys() local t = {} for s, key in pairs(k) do t[s.name] = key end return t end)()")
    check(keys["Mill"] == "map.mill", "SAVE-002 the key is the placeable's unique id")
    check(sorted([keys["Grain Elevator"], keys["Grain Elevator Annex"]]) == ["map.sellPoint1", "map.sellPoint1#2"],
          "SAVE-002 a second station of the same placeable gets #2")
    check(keys["Farmers Market"] == "name_Farmers Market", "SAVE-002 a station without a placeable is keyed by its name")


@test
def clients_write_nothing():
    game = game_with_stations(server=False)
    game.run("ReactiveMarkets.hunger[A] = {[FT.WHEAT] = 0.9}")
    save(game)
    check(not game.files.exists(SAVE_PATH), "SAVE-003 a client writes no file")


@test
def debug_logs_the_save():
    game = game_with_stations(debug=True)
    game.sell("A", "WHEAT", 230000)
    save(game)
    check(game.logged("[ReactiveMarkets] saved 4 factors") is not None, f"SAVE-004 saving logs the count: {game.logs()[-2:]}")
    quiet = game_with_stations(debug=False)
    quiet.sell("A", "WHEAT", 230000)
    save(quiet)
    check(quiet.logged("saved ") is None, "SAVE-004 without debug nothing is logged")


def saved_file(rows):
    body = "".join(f'<entry station="{s}" fillType="{f}" factor="{h}" volume="{v}"/>' for s, f, h, v in rows)
    files = Files()
    files.write(SAVE_PATH, f"<reactiveMarkets>{body}</reactiveMarkets>")
    return files


@test
def load_once_on_the_server_when_started():
    files = saved_file([("map.mill", "WHEAT", 1.1, 5000)])
    game = game_with_stations(files=files)
    game.run("ReactiveMarkets:update(16)")
    check(game.hunger("B", "WHEAT") == 1.0, "SAVE-010 nothing is read before the mission has started")
    check(game.logged("found ") is None, "SAVE-013 the buyers are counted when the mission has started, not before")
    game.start()
    check(game.logged("[ReactiveMarkets] found 4 buyers at start (more are added as the game asks their prices)")
          is not None, "SAVE-013 the server logs how many buyers it found, with a file")
    check(near(game.hunger("B", "WHEAT"), 1.1), "SAVE-010 the file is read when the mission has started")
    game.run("ReactiveMarkets.setHunger(B, FT.WHEAT, 1.0, true); ReactiveMarkets:update(16)")
    check(game.hunger("B", "WHEAT") == 1.0, "SAVE-010 the file is read only once")
    client = game_with_stations(server=False, files=saved_file([("map.mill", "WHEAT", 1.1, 5000)]))
    client.start()
    check(client.hunger("B", "WHEAT") == 1.0 and client.ev("ReactiveMarkets.loaded") is True,
          "SAVE-010 a client reads nothing")


@test
def entries_restored_or_skipped():
    files = saved_file([
        ("map.mill", "WHEAT", 1.1, 5000),
        ("map.sellPoint1", "WHEAT", 0.5, 0.5),        # below the limit, volume under 1 l
        ("map.sellPoint1", "BARLEY", 1.0003, 3000),   # within 0.0005 of normal
        ("map.gone", "WHEAT", 0.9, 0),                # unknown buyer
        ("map.mill", "NOPE", 0.9, 0),                 # unknown fill type
        ("map.mill", "BARLEY", 0.9, 0),               # the buyer doesn't take barley
    ])
    game = game_with_stations(files=files)
    game.start()
    check(near(game.hunger("B", "WHEAT"), 1.1) and game.volume("B", "WHEAT") == 5000, "SAVE-011 factor and volume restored")
    check(game.hunger("A", "WHEAT") == 0.85, "SAVE-011 a factor is held to the current limits")
    check(game.volume("A", "WHEAT") == 0, "SAVE-011 a volume under 1 l is not restored")
    check(game.ev("(ReactiveMarkets.hunger[A] or {})[FT.BARLEY]") is None and game.volume("A", "BARLEY") == 3000,
          "SAVE-011 a factor within 0.0005 of 1.00 is normal; its volume is restored")
    check(game.hunger("B", "BARLEY") == 1.0, "SAVE-011 an entry for a fill type the buyer doesn't take is skipped")
    check(game.logged("[ReactiveMarkets] loaded 3 factors (3 skipped)") is not None,
          f"SAVE-011 the log counts loaded and skipped: {game.logs()[-1]}")


@test
def round_trip():
    first = game_with_stations()
    first.sell("A", "WHEAT", 320000)
    save(first)
    files = Files()
    files.write(SAVE_PATH, first.files.vfs[SAVE_PATH])
    second = game_with_stations(files=files)
    second.start()
    for st in ("A", "A2", "B", "C"):
        check(near(second.hunger(st, "WHEAT"), first.hunger(st, "WHEAT")), f"SAVE-011 {st} gets its saved factor back")
    check(second.volume("A", "WHEAT") == 320000, "SAVE-011 the liters taken lately come back")


@test
def new_savegame_starts_normal():
    game = game_with_stations()
    game.start()
    check(game.ev("next(ReactiveMarkets.hunger)") is None and game.ev("next(ReactiveMarkets.volume)") is None,
          "SAVE-012 without a file every buyer is normal with its full allowance")
    check(game.logged("] loaded ") is None, "SAVE-012 no factor is loaded")
    check(game.logged("[ReactiveMarkets] found 4 buyers at start (more are added as the game asks their prices)")
          is not None, "SAVE-013 the server logs how many buyers it found, without a file too")


@test
def leaving_clears_everything():
    game = game_with_stations()
    game.start()
    game.run("g_time = 0")
    game.sell("A", "WHEAT", 260000)
    game.run("g_messageCenter:publish(MessageType.HOUR_CHANGED); A:getEffectiveFillTypePrice(FT.WHEAT)")
    game.run("ReactiveMarkets:deleteMap()")
    for table in ("hunger", "volume", "history", "dirty", "unloads", "saleLog", "known"):
        check(game.ev(f"next(ReactiveMarkets.{table})") is None, f"SAVE-020 leaving clears {table}")
    check(game.ev("ReactiveMarkets.loaded") is False, "SAVE-020 the next savegame reads its own file again")
    game.files.write(SAVE_PATH, '<reactiveMarkets><entry station="map.mill" fillType="WHEAT" factor="1.05" volume="0"/></reactiveMarkets>')
    game.load_map()
    game.start()
    check(near(game.hunger("B", "WHEAT"), 1.05), "SAVE-020 the next savegame's file is read")
