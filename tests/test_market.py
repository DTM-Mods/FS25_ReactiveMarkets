"""Price reaction (docs/specs/market.md, MKT): buyers, prices, allowance, steps, limits, random climb, recovery."""
from harness import check, near, new_game, test

# three wheat buyers (Grain Elevator pays the most) and a dairy; prices per liter
MARKET = """
A = newStation("Grain Elevator", {[FT.WHEAT] = 0.5, [FT.BARLEY] = 0.4})
B = newStation("Mill", {[FT.WHEAT] = 0.45})
C = newStation("Farmers Market", {[FT.WHEAT] = 0.4})
E = newStation("Dairy", {[FT.MILK] = 0.6, [FT.BARLEY] = 0.3})
"""

ALLOWANCE = 200000


def market(server=True, debug=None):
    game = new_game(server=server)
    game.run(MARKET)
    if debug is not None:
        game.run(f"ReactiveMarkets.settings.debug = {'true' if debug else 'false'}")
    return game


def seller_after(batches, start=1.0, step=0.04, lo=0.85):
    return start + (lo - start) * (1 - (1 - step) ** batches)


def rival_after(batches, start=1.0, step=0.02, hi=1.15):
    return start + (hi - start) * (1 - (1 - step) ** batches)


# ---------------------------------------------------------------------------------------------------------------
# Buyers
# ---------------------------------------------------------------------------------------------------------------

@test
def what_is_a_buyer():
    game = market()
    rm = game.rm
    check(rm.isEligibleStation(game.g.A) is True, "MKT-001 a selling station with fill types and a price is a buyer")
    check(rm.isEligibleStation(game.ev("{acceptedFillTypes = {}}")) is False,
          "MKT-001 a table without a price function is no buyer")
    check(rm.isEligibleStation(game.ev("{getEffectiveFillTypePrice = function() return 1 end}")) is False,
          "MKT-001 a table without accepted fill types is no buyer")
    check(rm.isEligibleStation("station") is False, "MKT-001 a non-table is no buyer")
    game.run('P = newStation("Own Biogas", {[FT.SILAGE] = 0.1}, {placeable = newPlaceable("own1", {mod = "FS25_Other"})})')
    check(rm.isEligibleStation(game.g.P) is True, "MKT-001 a station of another mod's or the player's placeable is a buyer")


@test
def pallet_depot_is_never_a_buyer():
    game = market()
    game.run('D = newStation("Pallet Depot", {[FT.WHEAT] = 0.9}, {placeable = newPlaceable("pd1", {mod = "FS25_PalletDepot"})})')
    rm = game.rm
    check(rm.isEligibleStation(game.g.D) is False, "MKT-002 a FS25_PalletDepot station is not a buyer")
    check(game.ev("(function() for _, s in ipairs(ReactiveMarkets.getStations()) do if s == D then return true end end return false end)()") is False,
          "MKT-002 the depot is not in the buyer list")
    game.sell("D", "WHEAT", 500000)
    check(game.volume("D", "WHEAT") == 0 and game.hunger("D", "WHEAT") == 1.0,
          "MKT-002 selling at the depot moves nothing there")
    check(game.hunger("A", "WHEAT") == 1.0, "MKT-002 selling at the depot moves no other buyer")
    game.sell("A", "WHEAT", ALLOWANCE + 300000)
    check(game.hunger("D", "WHEAT") == 1.0, "MKT-002 the depot is never a rival")


@test
def buyers_come_from_every_source_once():
    game = new_game()
    game.run("""
        S1 = newStation("Economy method", {[FT.WHEAT] = 1}, {unlisted = true})
        S2 = newStation("Economy table", {[FT.WHEAT] = 1}, {unlisted = true})
        S3 = newStation("Storage selling", {[FT.WHEAT] = 1}, {unlisted = true})
        S4 = newStation("Storage unloading method", {[FT.WHEAT] = 1}, {unlisted = true})
        S5 = newStation("Storage unloading list", {[FT.WHEAT] = 1})
        S6 = newStation("Only priced", {[FT.WHEAT] = 1}, {unlisted = true})
        S7 = newStation("Only sold at", {[FT.WHEAT] = 1}, {unlisted = true})
        local em, ss = g_currentMission.economyManager, g_currentMission.storageSystem
        function em:getSellingStations() return {S1, S5} end
        em.sellingStations = {[S2] = true, [S1] = true}
        function ss:getSellingStations() return {S3} end
        function ss:getUnloadingStations() return {[S4] = S4} end
    """)
    names = sorted(game.ev("(function() local t = {} for _, s in ipairs(ReactiveMarkets.getStations()) do t[#t + 1] = s.name end return t end)()").values())
    check(names == sorted(["Economy method", "Economy table", "Storage selling", "Storage unloading method",
                           "Storage unloading list"]),
          f"MKT-003 every listed source counts, each station once: {names}")
    game.run("S6:getEffectiveFillTypePrice(FT.WHEAT); S7:sellFillType(1, -10, FT.WHEAT)")
    names = game.ev("(function() local t = {} for _, s in ipairs(ReactiveMarkets.getStations()) do t[s.name] = (t[s.name] or 0) + 1 end return t end)()")
    check(names["Only priced"] == 1 and names["Only sold at"] == 1,
          "MKT-003 a station the game asked a price of or sold at is added")
    check(all(v == 1 for v in names.values()), "MKT-003 no station is counted twice")


# ---------------------------------------------------------------------------------------------------------------
# Prices
# ---------------------------------------------------------------------------------------------------------------

@test
def price_is_game_price_times_factor():
    game = market()
    game.run("ReactiveMarkets.setHunger(A, FT.WHEAT, 1.1)")
    check(near(game.ev("A:getEffectiveFillTypePrice(FT.WHEAT)"), 0.55), "MKT-010 0.50 x factor 1.10 = 0.55")
    check(near(game.ev("B:getEffectiveFillTypePrice(FT.WHEAT)"), 0.45), "MKT-010 a buyer without a factor pays the game price")
    game.run("A.prices[FT.WHEAT] = 0.6")  # the game's own price moved (season, great demand)
    check(near(game.ev("A:getEffectiveFillTypePrice(FT.WHEAT)"), 0.66), "MKT-010 the factor applies on top of the game's price")
    check(near(game.ev("A:getEffectiveFillTypePrice(FT.BARLEY)"), 0.4), "MKT-010 the factor is per fill type")


@test
def zero_or_odd_prices_pass_unchanged():
    game = market()
    game.run("ReactiveMarkets.setHunger(A, FT.WHEAT, 1.1); A.prices[FT.WHEAT] = 0")
    check(game.ev("A:getEffectiveFillTypePrice(FT.WHEAT)") == 0, "MKT-011 a price of 0 stays 0")
    game.run("A.prices[FT.WHEAT] = -1")
    check(game.ev("A:getEffectiveFillTypePrice(FT.WHEAT)") == -1, "MKT-011 a negative price stays as it is")
    game.run("A.prices[FT.WHEAT] = 'n/a'")
    check(game.ev("A:getEffectiveFillTypePrice(FT.WHEAT)") == "n/a", "MKT-011 a price that isn't a number is passed on")


@test
def sale_is_paid_before_the_market_reacts():
    game = market()
    result = game.sell("A", "WHEAT", ALLOWANCE + 300000)
    check(near(result[1], (ALLOWANCE + 300000) * 0.5), "MKT-012 the whole load is paid at the price before the sale")
    check(result[2] == "gameResult", "MKT-012 the game's sale result is passed back")
    check(game.hunger("A", "WHEAT") < 1.0, "MKT-012 the factor reacts after the sale")


@test
def only_the_server_reacts():
    client = market(server=False)
    client.sell("A", "WHEAT", ALLOWANCE + 300000)
    check(client.hunger("A", "WHEAT") == 1.0 and client.hunger("B", "WHEAT") == 1.0,
          "MKT-013 a sale on a client moves no factor")
    check(client.volume("A", "WHEAT") == 0, "MKT-013 a sale on a client takes no allowance")
    server = market()
    server.sell("A", "WHEAT", 1234)  # the game passes a negative delta
    check(server.volume("A", "WHEAT") == 1234, "MKT-013 the amount counts without its sign")


# ---------------------------------------------------------------------------------------------------------------
# Allowance
# ---------------------------------------------------------------------------------------------------------------

@test
def allowance_is_free():
    game = market()
    game.sell("A", "WHEAT", ALLOWANCE)
    check(game.hunger("A", "WHEAT") == 1.0 and game.hunger("B", "WHEAT") == 1.0,
          "MKT-020 200,000 l inside the allowance move no factor")
    check(game.volume("A", "WHEAT") == ALLOWANCE, "MKT-021 every liter counts as taken lately")
    game.sell("A", "WHEAT", 1)
    check(game.hunger("A", "WHEAT") < 1.0, "MKT-020 the next liter past the allowance moves the factor")


@test
def only_the_part_past_the_allowance_moves():
    game = market()
    game.sell("A", "WHEAT", 150000)
    game.sell("A", "WHEAT", 80000)  # crosses the allowance by 30,000 l
    check(near(game.hunger("A", "WHEAT"), seller_after(1)), "MKT-021 only the 30,000 l past the allowance count (one batch)")
    check(game.volume("A", "WHEAT") == 230000, "MKT-021 taken lately adds up every sale")
    check(game.volume("B", "WHEAT") == 0, "MKT-021 the allowance is per buyer")
    game.sell("A", "BARLEY", 1000)
    check(game.volume("A", "BARLEY") == 1000 and game.hunger("A", "BARLEY") == 1.0,
          "MKT-021 the allowance is per fill type")


@test
def nothing_changes_for_zero_disabled_or_non_buyer():
    game = market()
    game.sell("A", "WHEAT", 0)
    check(game.ev("ReactiveMarkets.volume[A]") is None, "MKT-022 a sale of 0 l takes no allowance")
    game.run("ReactiveMarkets.settings.disabled[FT.WHEAT] = true")
    game.sell("A", "WHEAT", ALLOWANCE + 100000)
    check(game.volume("A", "WHEAT") == 0 and game.hunger("A", "WHEAT") == 1.0 and game.hunger("B", "WHEAT") == 1.0,
          "MKT-022 a fill type the settings leave out changes nothing")
    game.run('X = {name = "not a buyer"}; ReactiveMarkets.registerSale(X, FT.MILK, 500000)')
    check(game.ev("ReactiveMarkets.volume[X]") is None and game.hunger("E", "MILK") == 1.0,
          "MKT-022 a sale at a station that is no buyer changes nothing")


# ---------------------------------------------------------------------------------------------------------------
# Steps and limits
# ---------------------------------------------------------------------------------------------------------------

@test
def seller_and_rival_steps():
    game = market()
    game.sell("A", "WHEAT", ALLOWANCE + 30000)
    check(near(game.hunger("A", "WHEAT"), 1 - 0.15 * 0.04), "MKT-030 one 30,000 l batch closes 4 % of the gap to 0.85")
    check(near(game.hunger("B", "WHEAT"), 1 + 0.15 * 0.02) and near(game.hunger("C", "WHEAT"), 1 + 0.15 * 0.02),
          "MKT-031 every rival closes 2 % of the gap to 1.15")
    check(game.hunger("E", "MILK") == 1.0 and game.hunger("E", "BARLEY") == 1.0,
          "MKT-031 a buyer that doesn't take the fill type is no rival")
    check(game.hunger("A", "BARLEY") == 1.0, "MKT-031 other fill types of the same buyer stay")
    game.sell("E", "MILK", ALLOWANCE + 20000)  # the shipped settings give MILK 20,000 l batches
    check(near(game.hunger("E", "MILK"), 1 - 0.15 * 0.04), "MKT-030 the fill type's own batch (MILK 20,000 l) counts")


@test
def chunks_equal_one_load():
    one = market()
    one.sell("A", "WHEAT", ALLOWANCE + 120000)
    many = market()
    many.sell("A", "WHEAT", ALLOWANCE)
    many.run("for i = 1, 1200 do A:sellFillType(1, -100, FT.WHEAT) end")
    check(near(one.hunger("A", "WHEAT"), many.hunger("A", "WHEAT"), 1e-9),
          "MKT-032 one load and 1,200 chunks give the same seller factor")
    check(near(one.hunger("B", "WHEAT"), many.hunger("B", "WHEAT"), 1e-9),
          "MKT-032 one load and 1,200 chunks give the same rival factor")
    half = market()
    half.sell("A", "WHEAT", ALLOWANCE + 15000)
    check(near(half.hunger("A", "WHEAT"), seller_after(0.5)), "MKT-032 half a batch counts as half")


@test
def factors_stay_inside_the_limits():
    game = market()
    game.sell("A", "WHEAT", ALLOWANCE + 30000)
    first = 1 - game.hunger("A", "WHEAT")
    game.sell("A", "WHEAT", 30000)
    second = first - (1 - game.hunger("A", "WHEAT"))
    check(second < first, "MKT-033 the steps get smaller toward the limit")
    game.sell("A", "WHEAT", 50000000)
    a, b = game.hunger("A", "WHEAT"), game.hunger("B", "WHEAT")
    check(a >= 0.85 and near(a, 0.85, 1e-3), f"MKT-033 the seller stops at the lower limit 0.85 ({a})")
    check(b <= 1.15 and near(b, 1.15, 1e-3), f"MKT-033 a rival stops at the upper limit 1.15 ({b})")
    game.run("ReactiveMarkets.setHunger(C, FT.WHEAT, 2.0); ReactiveMarkets.setHunger(B, FT.WHEAT, 0.1)")
    check(game.hunger("C", "WHEAT") == 1.15 and game.hunger("B", "WHEAT") == 0.85,
          "MKT-033 no factor is ever set past a limit")


@test
def readme_numbers_per_120000_liters():
    game = market()
    game.sell("A", "WHEAT", ALLOWANCE + 120000)
    seller = (game.hunger("A", "WHEAT") - 1) * 100
    rival = (game.hunger("B", "WHEAT") - 1) * 100
    check(-2.4 < seller < -2.1, f"MKT-034 120,000 l past the allowance: about -2.3 % at the buyer ({seller:.2f} %)")
    check(1.0 < rival < 1.3, f"MKT-034 and about +1.2 % at every rival ({rival:.2f} %)")


# ---------------------------------------------------------------------------------------------------------------
# Random climb
# ---------------------------------------------------------------------------------------------------------------

RIVALS = """
F = newStation("Feed Store", {[FT.WHEAT] = 0.35})
G = newStation("Bakery", {[FT.WHEAT] = 0.30})
Z = newStation("Closed Buyer", {[FT.WHEAT] = 0})
"""


def climb_game(random_value=None):
    game = market(debug=True)
    game.run(RIVALS)
    if random_value is not None:
        game.run(f"math.random = function() return {random_value} end")
    game.run("g_time = 10000")
    game.sell("A", "WHEAT", ALLOWANCE + 30000)
    return game


@test
def random_climb_after_a_finished_load():
    game = climb_game(random_value=0)
    base = 1 + 0.15 * 0.02
    game.run("g_time = 12000; ReactiveMarkets:update(16)")
    check(near(game.hunger("C", "WHEAT"), base), "MKT-040 no climb while the load may still go on (2 s)")
    game.run("g_time = 13100; ReactiveMarkets:update(16)")
    check(near(game.hunger("C", "WHEAT"), base + 0.005), "MKT-040 3 s after the last part every rival gets the extra (min +0.005)")
    check(near(game.hunger("F", "WHEAT"), base + 0.005) and near(game.hunger("G", "WHEAT"), base + 0.005),
          "MKT-040 each rival with a price gets the extra")
    check(near(game.hunger("Z", "WHEAT"), base), "MKT-040 a rival paying 0 gets no extra")

    top = climb_game(random_value=0.9999999)
    top.run("g_time = 14000; ReactiveMarkets:update(16)")
    check(near(top.hunger("C", "WHEAT"), base + 0.015, 1e-6), "MKT-040 the extra is at most +0.015")
    capped = climb_game(random_value=0.5)
    capped.run("ReactiveMarkets.setHunger(G, FT.WHEAT, 1.149); g_time = 14000; ReactiveMarkets:update(16)")
    check(capped.hunger("G", "WHEAT") == 1.15, "MKT-040 the extra never goes past the upper limit")

    real = climb_game()
    real.run("g_time = 14000; ReactiveMarkets:update(16)")
    for name in ("C", "F", "G"):
        extra = real.hunger(name, "WHEAT") - base
        check(0.005 - 1e-9 <= extra <= 0.015 + 1e-9, f"MKT-040 a random extra lies in +0.005..+0.015 ({extra})")


@test
def top_rival_and_seller_get_no_extra():
    game = climb_game(random_value=0.5)
    seller = game.hunger("A", "WHEAT")
    game.run("g_time = 14000; ReactiveMarkets:update(16)")
    check(near(game.hunger("B", "WHEAT"), 1 + 0.15 * 0.02), "MKT-041 the rival paying the most (Mill) gets no extra")
    check(game.hunger("A", "WHEAT") == seller, "MKT-041 the buyer sold to gets no extra")
    after = game.hunger("C", "WHEAT")
    game.run("g_time = 30000; ReactiveMarkets:update(16)")
    check(game.hunger("C", "WHEAT") == after, "MKT-041 one extra per finished load, not one per update")


@test
def no_climb_inside_the_allowance():
    game = market()
    game.run(RIVALS + "g_time = 0")
    game.sell("A", "WHEAT", 100000)
    game.run("g_time = 10000; ReactiveMarkets:update(16)")
    check(all(game.hunger(s, "WHEAT") == 1.0 for s in ("A", "B", "C", "F", "G")),
          "MKT-042 a load inside the allowance gives no random climb")
    check(game.ev("next(ReactiveMarkets.unloads)") is None, "MKT-042 no unload is waiting for a climb")


# ---------------------------------------------------------------------------------------------------------------
# Recovery
# ---------------------------------------------------------------------------------------------------------------

@test
def recovery_95_percent_in_6_days():
    game = market()
    game.run("ReactiveMarkets.setHunger(A, FT.WHEAT, 0.9); ReactiveMarkets.setHunger(B, FT.WHEAT, 1.1);"
             "ReactiveMarkets.volume[A] = {[FT.WHEAT] = 100000}")
    game.run("g_messageCenter:publish(MessageType.HOUR_CHANGED)")
    keep = 0.05 ** (1 / 144)
    check(near(game.hunger("A", "WHEAT"), 1 - 0.1 * keep), "MKT-050 one hour moves the factor by the same share")
    game.run("for i = 1, 143 do g_messageCenter:publish(MessageType.HOUR_CHANGED) end")
    check(near(game.hunger("A", "WHEAT"), 0.995), "MKT-050 after 6 days (144 hours) 95 % of a fall is gone")
    check(near(game.hunger("B", "WHEAT"), 1.005), "MKT-050 after 6 days 95 % of a rise is gone")
    check(near(game.volume("A", "WHEAT"), 5000, 1e-3), "MKT-050 the liters taken lately drain the same way")
    fast = market()
    fast.run("ReactiveMarkets.settings.recoveryDays = 3; ReactiveMarkets.setHunger(A, FT.WHEAT, 0.9);"
             "for i = 1, 72 do g_messageCenter:publish(MessageType.HOUR_CHANGED) end")
    check(near(fast.hunger("A", "WHEAT"), 0.995), "MKT-050 the recovery setting (3 days) sets the time")


@test
def recovery_snaps_back_to_normal():
    game = market()
    game.run("ReactiveMarkets.setHunger(A, FT.WHEAT, 1.0004); ReactiveMarkets.volume[A] = {[FT.WHEAT] = 1.02}")
    game.run("ReactiveMarkets.recoverHour()")
    check(game.ev("ReactiveMarkets.hunger[A]") is None, "MKT-051 a factor within 0.0005 of 1.00 is back to normal")
    check(game.ev("ReactiveMarkets.volume[A]") is None, "MKT-051 an amount under 1 l is gone")


@test
def clients_do_not_recover():
    client = market(server=False)
    client.run("ReactiveMarkets.hunger[A] = {[FT.WHEAT] = 0.9}; ReactiveMarkets.volume[A] = {[FT.WHEAT] = 5000}")
    client.run("for i = 1, 24 do g_messageCenter:publish(MessageType.HOUR_CHANGED) end")
    check(client.hunger("A", "WHEAT") == 0.9 and client.volume("A", "WHEAT") == 5000,
          "MKT-052 a client's factors don't recover on their own")


# ---------------------------------------------------------------------------------------------------------------
# Debug log
# ---------------------------------------------------------------------------------------------------------------

@test
def debug_logs_each_finished_unload():
    game = market(debug=True)
    game.run("g_time = 0")
    game.sell("A", "WHEAT", 150000)
    game.sell("A", "WHEAT", 80000)
    game.run("g_time = 2000; ReactiveMarkets:update(16)")
    check(game.logged("sold ") is None, "MKT-060 no line while the unload goes on")
    game.run("g_time = 3500; ReactiveMarkets:update(16)")
    line = game.logged("sold 230000 l WHEAT at 'Grain Elevator'")
    check(line is not None, f"MKT-060 one line per finished unload: {game.logs()[-3:]}")
    check("(30000 l over the allowance, 230000 l taken lately)" in line, f"MKT-060 the line has the liters: {line}")
    check("factor 1.000 -> 0.994" in line and "2 rivals avg" in line, f"MKT-060 the line has factors and rivals: {line}")
    check(sum(1 for l in game.logs() if l.startswith("[ReactiveMarkets] sold ")) == 1, "MKT-060 exactly one line")


@test
def debug_logs_each_random_climb():
    game = climb_game(random_value=0.5)
    game.run("g_time = 14000; ReactiveMarkets:update(16)")
    line = game.logged("random climb after a load at 'Grain Elevator'")
    check(line is not None and "3 rivals got +0.5..1.5%" in line and "top buyer 'Mill' left out" in line,
          f"MKT-061 the climb line names the buyer, the rivals and the top buyer: {line}")


@test
def no_debug_no_sale_lines():
    game = market(debug=False)
    game.run(RIVALS + "g_time = 0")
    game.sell("A", "WHEAT", ALLOWANCE + 50000)
    game.run("g_time = 5000; ReactiveMarkets:update(16)")
    check(game.logged("sold ") is None and game.logged("random climb") is None, "MKT-062 debug off: no sale lines")
    check(game.hunger("C", "WHEAT") > rival_after(50000 / 30000), "MKT-062 the market still reacts with debug off")
