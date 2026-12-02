"""Farm stock (docs/specs/stock.md, STOCK): what counts as "you have" on the page."""
from harness import check, near, new_game, test

FARM = r"""
function place(spec, farmId, mod)
    local p = newPlaceable("p" .. (#g_currentMission.placeableSystem.placeables + 1), {farmId = farmId or 1, mod = mod})
    for k, v in pairs(spec) do p[k] = v end
    table.insert(g_currentMission.placeableSystem.placeables, p)
    return p
end
function vehicle(units, motorized, farmId)
    local v = {farmId = farmId or 1, spec_fillUnit = {fillUnits = units}, spec_motorized = motorized and {} or nil}
    function v:getOwnerFarmId() return self.farmId end
    table.insert(g_currentMission.vehicleSystem.vehicles, v)
    return v
end
function bale(ft, level, farmId)
    local b = {class = Bale, fillType = ft, fillLevel = level, farmId = farmId or 1, isa = isa}
    function b:getOwnerFarmId() return self.farmId end
    table.insert(g_currentMission.itemSystem.itemsToSave, {item = b})
    return b
end
function stock(farmId)
    local s = ReactiveMarketsFrame.getFarmStock(farmId == nil and 1 or farmId)
    local t = {}
    for ft, v in pairs(s) do t[FILL_TYPES[ft].name] = v end
    return t
end
"""


def farm(lua=""):
    game = new_game()
    game.run(FARM + lua)
    return dict(game.ev("stock()").items()), game


@test
def silos_count_everything():
    s, _ = farm("place({spec_silo = {storages = {{fillLevels = {[FT.WHEAT] = 1000, [FT.BARLEY] = 200}},"
                " {fillLevels = {[FT.WHEAT] = 500}}}}})"
                "place({spec_siloExtension = {storage = {fillLevels = {[FT.CANOLA] = 700}}}})")
    check(s == {"WHEAT": 1500, "BARLEY": 200, "CANOLA": 700}, f"STOCK-001 silos and silo extensions count: {s}")


@test
def productions_count_outputs_only():
    s, _ = farm("place({spec_productionPoint = {productionPoint = {outputFillTypeIds = {[FT.FLOUR] = true},"
                " storage = {fillLevels = {[FT.FLOUR] = 300, [FT.WHEAT] = 700}}}}})")
    check(s == {"FLOUR": 300}, f"STOCK-002 a production counts its outputs, not its inputs: {s}")


@test
def animal_pens_without_straw_water_food():
    s, _ = farm("place({spec_husbandry = {storage = {fillLevels = {[FT.MILK] = 2000, [FT.STRAW] = 100, [FT.WATER] = 50,"
                " [FT.HAY] = 30, [FT.MANURE] = 400, [FT.SLURRY] = 900}}},"
                " spec_husbandryStraw = {inputFillType = FT.STRAW}, spec_husbandryWater = {fillType = FT.WATER},"
                " spec_husbandryFood = {fillLevels = {[FT.HAY] = 30}}})")
    check(s == {"MILK": 2000, "MANURE": 400, "SLURRY": 900}, f"STOCK-003 a pen counts milk, manure, slurry, not straw, water, food: {s}")


@test
def vehicles_without_their_fuel():
    s, _ = farm("vehicle({{fillType = FT.DIESEL, fillLevel = 300}, {fillType = FT.DEF, fillLevel = 20},"
                " {fillType = FT.AIR, fillLevel = 10}, {fillType = FT.ELECTRICCHARGE, fillLevel = 5},"
                " {fillType = FT.METHANE, fillLevel = 7}, {fillType = FT.WHEAT, fillLevel = 9000}}, true)"
                "vehicle({{fillType = FT.DIESEL, fillLevel = 4000}, {fillType = FillType.UNKNOWN, fillLevel = 50},"
                " {fillType = nil, fillLevel = 0}}, false)"
                "vehicle({{fillType = FT.POTATO, fillLevel = 1000}}, false)")  # a pallet is a vehicle too
    check(s == {"WHEAT": 9000, "DIESEL": 4000, "POTATO": 1000},
          f"STOCK-004 vehicles, trailers and pallets count, a motorized vehicle's fuel and empty units don't: {s}")


@test
def bales_count():
    s, _ = farm("bale(FT.SILAGE, 4000); bale(FT.HAY, 2500); table.insert(g_currentMission.itemSystem.itemsToSave, {item = {fillType = FT.HAY, fillLevel = 99}})")
    check(s == {"SILAGE": 4000, "HAY": 2500}, f"STOCK-005 own bales count, other items don't: {s}")


@test
def other_farms_and_depots_do_not_count():
    s, game = farm("place({spec_silo = {storages = {{fillLevels = {[FT.WHEAT] = 1000}}}}}, 2)"
                   "place({spec_silo = {storages = {{fillLevels = {[FT.OAT] = 1000}}}}}, 1, 'FS25_PalletDepot')"
                   "vehicle({{fillType = FT.WHEAT, fillLevel = 500}}, false, 2)"
                   "bale(FT.SILAGE, 4000, 3)"
                   "place({spec_silo = {storages = {{fillLevels = {[FT.BARLEY] = 10}}}}})")
    check(s == {"BARLEY": 10}, f"STOCK-010 other farms and the Logistics Hub depots don't count: {s}")
    other = dict(game.ev("stock(2)").items())
    check(other == {"WHEAT": 1500}, f"STOCK-010 the stock is per farm: {other}")


@test
def tiny_amounts_and_adding_up():
    s, _ = farm("place({spec_silo = {storages = {{fillLevels = {[FT.WHEAT] = 1000, [FT.BARLEY] = 0.5, [FT.OAT] = 0.6}}}}})"
                "vehicle({{fillType = FT.WHEAT, fillLevel = 250.5}}, false)")
    check("BARLEY" not in s, "STOCK-011 0.5 l or less is left out")
    check(near(s.get("OAT"), 0.6), "STOCK-011 more than 0.5 l counts")
    check(near(s.get("WHEAT"), 1250.5), "STOCK-011 the same fill type in several places adds up")


@test
def no_mission_or_farm():
    _, game = farm("place({spec_silo = {storages = {{fillLevels = {[FT.WHEAT] = 1000}}}}})")
    check(game.ev("next(ReactiveMarketsFrame.getFarmStock(nil))") is None, "STOCK-012 without a farm the stock is empty")
    game.run("g_currentMission = nil")
    check(game.ev("next(ReactiveMarketsFrame.getFarmStock(1))") is None, "STOCK-012 without a mission the stock is empty")
