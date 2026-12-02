"""Multiplayer (docs/specs/multiplayer.md, MP): the server sends the factors, clients store them."""
import harness
from harness import check, near, new_game, test

# the same stations on server and client get the same network ids (created in the same order)
STATIONS = """
A = newStation("Grain Elevator", {[FT.WHEAT] = 0.5})
B = newStation("Mill", {[FT.WHEAT] = 0.45})
C = newStation("Farmers Market", {[FT.WHEAT] = 0.4, [FT.BARLEY] = 0.3})
"""


def machine(server):
    game = new_game(server=server)
    game.run(STATIONS)
    return game


def entry_map(game, event):
    """{(station name, fill type name): (factor, volume)} of an event in `game`."""
    t = game.ev(f"(function() local t = {{}} for _, e in ipairs({event}.entries) do "
                f"t[e.station.name .. '/' .. FILL_TYPES[e.fillType].name] = {{e.factor, e.volume}} end return t end)()")
    return {tuple(k.split("/")): (v[1], v[2]) for k, v in t.items()}


def transfer(server, event_expr, client, connection_is_server=True, stream=7):
    """Writes the server's event to a stream and lets the client read it."""
    harness.STREAMS.pop(stream, None)
    server.run(f"{event_expr}:writeStream({stream}, nil)")
    client.run(f"local e = ReactiveMarketsSyncEvent.emptyNew(); e:readStream({stream}, newConnection({'true' if connection_is_server else 'false'}))")


@test
def changes_are_sent_at_most_once_a_second():
    server = machine(True)
    server.sell("A", "WHEAT", 230000)
    server.run("ReactiveMarkets:update(500)")
    check(server.ev("#broadcasts") == 0, "MP-001 nothing is sent before a second has passed")
    server.run("ReactiveMarkets:update(500)")
    check(server.ev("#broadcasts") == 1, "MP-001 after 1,000 ms the changes go to every client in one event")
    check(server.ev("broadcasts[1].full") is False, "MP-001 a change event is not marked complete")
    got = entry_map(server, "broadcasts[1]")
    check(set(got) == {("Grain Elevator", "WHEAT"), ("Mill", "WHEAT"), ("Farmers Market", "WHEAT")},
          f"MP-001 every changed buyer and fill type is sent: {sorted(got)}")
    check(near(got[("Grain Elevator", "WHEAT")][0], server.hunger("A", "WHEAT"))
          and got[("Grain Elevator", "WHEAT")][1] == 230000, "MP-001 with factor and amount taken lately")
    server.run("ReactiveMarkets:update(1000); ReactiveMarkets:update(1000)")
    check(server.ev("#broadcasts") == 1, "MP-001 nothing more is sent without a change")
    server.run("ReactiveMarkets.recoverHour(); ReactiveMarkets:update(1000)")
    check(server.ev("#broadcasts") == 2, "MP-001 the hourly recovery is sent as a change")


@test
def a_joining_player_gets_the_whole_table():
    server = machine(True)
    server.sell("A", "WHEAT", 230000)
    server.run("ReactiveMarkets.volume[C] = {[FT.BARLEY] = 4000}; conn = newConnection(false);"
               "FSBaseMission.sendInitialClientState(g_currentMission, conn, {}, 1)")
    check(server.ev("#conn.sent") == 1 and server.ev("conn.sent[1].full") is True,
          "MP-002 a joining player gets one event marked complete")
    got = entry_map(server, "conn.sent[1]")
    check(set(got) == {("Grain Elevator", "WHEAT"), ("Mill", "WHEAT"), ("Farmers Market", "WHEAT"),
                       ("Farmers Market", "BARLEY")}, f"MP-002 every factor and amount is in it: {sorted(got)}")
    check(got[("Farmers Market", "BARLEY")] == (1.0, 4000), "MP-002 an amount without a factor is sent with factor 1.00")


@test
def buyers_without_network_id_are_not_sent():
    server = machine(True)
    server.run('L = newStation("Local only", {[FT.WHEAT] = 0.2}, {noNet = true})')
    server.sell("A", "WHEAT", 230000)
    server.run("ReactiveMarkets:update(1000)")
    got = entry_map(server, "broadcasts[1]")
    check(("Local only", "WHEAT") not in got and ("Mill", "WHEAT") in got, "MP-003 a buyer without object id is not sent")


@test
def warning_without_initial_state_hook():
    game = new_game(setup="FSBaseMission = {}")
    check(game.logged("WARNING: FSBaseMission.sendInitialClientState not found, joining players see normal prices "
                      "until the next change") is not None, "MP-004 the log warns about joining players")


@test
def stream_format():
    server = machine(True)
    server.run("ev = ReactiveMarketsSyncEvent.new({{station = A, fillType = FT.WHEAT, factor = 0.97, volume = 210000},"
               "{station = B, fillType = FT.WHEAT, factor = 1.01}}, true)")
    harness.STREAMS.pop(3, None)
    server.run("ev:writeStream(3, nil)")
    items = harness.STREAMS[3]
    kinds = [(i[0],) + tuple(i[2:]) for i in items]
    entry = [("node",), ("uintN", 8), ("float32",), ("float32",)]
    check(kinds == [("bool",), ("int32",)] + entry * 2,
          f"MP-010 complete, count, then per entry node, fill type in SEND_NUM_BITS, factor, volume: {kinds}")
    check(items[0][1] is True and items[1][1] == 2, "MP-010 the complete flag and the entry count are written")
    check(items[2][1] == server.ev("A.netId") and items[3][1] == server.ev("FT.WHEAT"), "MP-010 the buyer and fill type")
    check(near(items[4][1], 0.97, 1e-6) and items[5][1] == 210000, "MP-010 the factor and the amount taken lately")
    check(items[9][1] == 0, "MP-010 an entry without an amount is sent as 0")


@test
def unknown_buyers_are_read_past():
    server = machine(True)
    client = machine(False)
    client.run("netObjects[B.netId] = nil")  # the client doesn't know the Mill
    server.run("ev = ReactiveMarketsSyncEvent.new({{station = A, fillType = FT.WHEAT, factor = 0.97, volume = 0},"
               "{station = B, fillType = FT.WHEAT, factor = 1.02, volume = 0},"
               "{station = C, fillType = FT.WHEAT, factor = 1.03, volume = 0}}, false)")
    transfer(server, "ev", client)
    check(near(client.hunger("A", "WHEAT"), 0.97, 1e-6) and near(client.hunger("C", "WHEAT"), 1.03, 1e-6),
          "MP-011 the entries around an unknown buyer arrive")
    check(client.hunger("B", "WHEAT") == 1.0, "MP-011 the unknown buyer's entry is skipped")
    check(not harness.STREAMS[7], "MP-011 the whole event was read")


@test
def only_the_server_is_heard():
    server = machine(True)
    client = machine(False)
    server.run("ev = ReactiveMarketsSyncEvent.new({{station = A, fillType = FT.WHEAT, factor = 0.9, volume = 0}}, false)")
    transfer(server, "ev", client, connection_is_server=False)
    check(client.hunger("A", "WHEAT") == 1.0, "MP-012 an event from another client is ignored")
    transfer(server, "ev", client, connection_is_server=True)
    check(near(client.hunger("A", "WHEAT"), 0.9, 1e-6), "MP-012 the same event from the server is applied")


@test
def complete_table_replaces_the_clients():
    server = machine(True)
    client = machine(False)
    client.run("ReactiveMarkets.hunger[C] = {[FT.BARLEY] = 1.1}; ReactiveMarkets.volume[C] = {[FT.BARLEY] = 9000}")
    server.run("ev = ReactiveMarketsSyncEvent.new({{station = A, fillType = FT.WHEAT, factor = 0.95, volume = 0}}, true)")
    transfer(server, "ev", client)
    check(client.hunger("C", "BARLEY") == 1.0 and client.volume("C", "BARLEY") == 0,
          "MP-020 a complete table clears the client's own factors and amounts")
    check(near(client.hunger("A", "WHEAT"), 0.95, 1e-6), "MP-020 and stores the table")
    partial = machine(False)
    partial.run("ReactiveMarkets.hunger[C] = {[FT.BARLEY] = 1.1}")
    server.run("ev2 = ReactiveMarketsSyncEvent.new({{station = A, fillType = FT.WHEAT, factor = 0.95, volume = 0}}, false)")
    transfer(server, "ev2", partial)
    check(near(partial.hunger("C", "BARLEY"), 1.1), "MP-020 a change event keeps the other entries")


@test
def client_stores_as_received():
    client = machine(False)
    client.run("ReactiveMarkets.applySync({{station = A, fillType = FT.WHEAT, factor = 0.5, volume = 300000}}, false)")
    check(client.hunger("A", "WHEAT") == 0.5, "MP-021 a received factor is stored as it is (no limits on the client)")
    check(client.volume("A", "WHEAT") == 300000, "MP-021 the amount taken lately is stored")
    client.run("ReactiveMarkets.applySync({{station = A, fillType = FT.WHEAT, factor = 1.00005, volume = 0.5}}, false)")
    check(client.ev("ReactiveMarkets.hunger[A]") is None, "MP-021 a factor within 0.0001 of 1.00 removes the entry")
    check(client.ev("ReactiveMarkets.volume[A]") is None, "MP-021 an amount under 1 l removes the amount")


@test
def client_prices_match_the_server():
    server = machine(True)
    client = machine(False)
    server.sell("A", "WHEAT", 290000)
    server.run("ReactiveMarkets:update(1000)")
    transfer(server, "broadcasts[1]", client)
    for st in ("A", "B", "C"):
        check(near(client.ev(f"{st}:getEffectiveFillTypePrice(FT.WHEAT)"),
                   server.ev(f"{st}:getEffectiveFillTypePrice(FT.WHEAT)"), 1e-6),
              f"MP-022 the client's price at {st} is the server's")
    check(client.ev("A:getEffectiveFillTypePrice(FT.WHEAT)") < 0.5, "MP-022 the client's price includes the factor")
