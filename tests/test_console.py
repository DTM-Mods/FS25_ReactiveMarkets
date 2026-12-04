"""Console commands (docs/specs/console.md, CMD): rmShow and rmReset."""
from harness import check, new_game, test

STATIONS = """
A = newStation("Grain Elevator", {[FT.WHEAT] = 0.5, [FT.BARLEY] = 0.4})
B = newStation("Mill", {[FT.WHEAT] = 0.45})
C = newStation("Farmers Market", {[FT.WHEAT] = 0.4})
"""


def game_with_stations(server=True):
    game = new_game(server=server)
    game.run(STATIONS)
    return game


def printed(game, before):
    return [l for l in game.logs()[before:]]


@test
def commands_come_and_go_with_the_savegame():
    game = new_game(load_map=False)
    check(game.ev("consoleCommands.rmShow") is None, "no commands before the savegame loads")
    game.load_map()
    show, reset = game.ev("consoleCommands.rmShow"), game.ev("consoleCommands.rmReset")
    check(show is not None and reset is not None, "CMD-001 rmShow and rmReset are added when a savegame loads")
    check(show.description == "Reactive Markets: list buyer factors [fillType]"
          and reset.description == "Reactive Markets: reset all buyer factors to 1.00", "CMD-001 each with a description")
    game.run("ReactiveMarkets:deleteMap()")
    check(game.ev("consoleCommands.rmShow") is None and game.ev("consoleCommands.rmReset") is None,
          "CMD-001 both are removed when leaving")


@test
def show_changed_factors():
    game = game_with_stations()
    game.run("ReactiveMarkets.setHunger(A, FT.WHEAT, 0.9); ReactiveMarkets.setHunger(C, FT.WHEAT, 1.05)")
    before = len(game.logs())
    answer = game.ev("runConsole('rmShow')")
    lines = printed(game, before)
    check(answer == "2 entries (only changed factors; add a fill type to see all)", f"CMD-002 the answer counts: {answer}")
    check(lines == sorted(lines) and len(lines) == 2, f"CMD-002 one sorted line per changed factor: {lines}")
    expected = "%-12s %-35s factor %.3f  price %8.0f /1000 l" % ("WHEAT", "Grain Elevator", 0.9, 450)
    check(expected in lines, f"CMD-002 fill type, buyer, factor and price per 1000 l: {lines}")
    check(not any("Mill" in l for l in lines), "CMD-002 unchanged factors are left out")


@test
def show_one_fill_type():
    game = game_with_stations()
    game.run("ReactiveMarkets.setHunger(A, FT.WHEAT, 0.9); ReactiveMarkets.setHunger(A, FT.BARLEY, 0.95)")
    before = len(game.logs())
    answer = game.ev("runConsole('rmShow', 'wheat')")
    lines = printed(game, before)
    check(answer == "3 entries (all buyers)", f"CMD-003 every buyer of the fill type, lower case accepted: {answer}")
    check(any("Mill" in l and "factor 1.000" in l for l in lines), "CMD-003 unchanged buyers are listed too")
    check(not any(l.startswith("BARLEY") for l in lines), "CMD-003 only that fill type")


@test
def show_unknown_fill_type():
    game = game_with_stations()
    before = len(game.logs())
    check(game.ev("runConsole('rmShow', 'nope')") == "Unknown fill type: nope", "CMD-004 an unknown fill type is named")
    check(printed(game, before) == [], "CMD-004 nothing else is printed")


@test
def reset_on_the_server():
    game = game_with_stations()
    game.sell("A", "WHEAT", 300000)
    answer = game.ev("runConsole('rmReset')")
    check(answer == "All buyer factors reset to 1.00 and allowances refilled", f"CMD-005 the answer: {answer}")
    check(game.ev("next(ReactiveMarkets.hunger)") is None and game.ev("next(ReactiveMarkets.volume)") is None,
          "CMD-005 every factor and allowance is reset")
    check(game.ev("next(ReactiveMarkets.dirty)") is None, "CMD-005 pending changes are dropped")
    check(game.ev("#broadcasts") == 1 and game.ev("broadcasts[1].full") is True and game.ev("#broadcasts[1].entries") == 0,
          "CMD-005 an empty complete table goes to every client")


@test
def reset_on_a_client():
    game = game_with_stations(server=False)
    game.run("ReactiveMarkets.hunger[A] = {[FT.WHEAT] = 0.9}")
    check(game.ev("runConsole('rmReset')") == "rmReset only works on the server / host", "CMD-006 a client is told no")
    check(game.hunger("A", "WHEAT") == 0.9 and game.ev("#broadcasts") == 0, "CMD-006 and nothing changes")


@test
def reset_drops_pending_loads():
    game = game_with_stations()
    game.run("ReactiveMarkets.settings.debug = true; math.random = function() return 0.5 end; g_time = 10000")
    game.sell("A", "WHEAT", 300000)   # past the 200,000 l allowance: the load waits 3 s for its random climb
    check(game.ev("next(ReactiveMarkets.unloads)") is not None and game.ev("next(ReactiveMarkets.saleLog)") is not None,
          "a load past the allowance is waiting to be finished")
    game.ev("runConsole('rmReset')")
    check(game.ev("next(ReactiveMarkets.unloads)") is None, "CMD-007 the load waiting to be finished is dropped")
    check(game.ev("next(ReactiveMarkets.saleLog)") is None, "CMD-007 the debug sale line waiting to be written is dropped")
    before = len(game.logs())
    game.run("g_time = 20000; ReactiveMarkets:update(16)")
    check(game.ev("next(ReactiveMarkets.hunger)") is None,
          f"CMD-007 no random climb lands on the reset prices: {game.hunger('C', 'WHEAT')}")
    check(not any("random climb" in l or "] sold " in l for l in printed(game, before)),
          "CMD-007 and nothing about the old load is logged")
