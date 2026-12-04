"""ESC page (docs/specs/page.md, PAGE): adding the page, the crop list, the MARKET, HISTORY and SETTINGS tabs.

The page draws everything with renderText / drawFilledRect; the stand-in records each call, so the tests read
what the player would see: the texts, and for bars the rectangles.
"""
import xml.etree.ElementTree as ET

from harness import MOD_DIR, ROOT, check, near, new_game, test

# The ESC menu as far as the page uses it: Map, Calendar, Prices, Production Chains, Animals
MENU = r"""
function newMenu(withProduction, broken)
    local menu = {controlIDs = {}, pageFrames = {}, registered = {}, tabsAdded = {}}
    menu.pagingElement = {elements = {}, pages = {}}
    function menu.pagingElement:addElement(e)
        self.elements[#self.elements + 1] = e
        self.pages[#self.pages + 1] = {element = e}
    end
    function menu.pagingElement:updateAbsolutePosition() end
    function menu.pagingElement:updatePageMapping() end
    function menu:exposeControlsAsFields(name) end
    if not broken then
        function menu:registerPage(frame, position, predicate)
            self.registered[#self.registered + 1] = {frame = frame, position = position}
            self.pageFrames[#self.pageFrames + 1] = frame
        end
    end
    function menu:addPageTab(frame, icon, uvs) self.tabsAdded[#self.tabsAdded + 1] = {frame = frame, icon = icon} end
    function menu:rebuildTabList() end
    for _, name in ipairs({"map", "calendar", "prices", "production", "animals"}) do
        if name ~= "production" or withProduction then
            local e = {name = name}
            function e:isa(class) return self.name == "production" and class == InGameMenuProductionFrame end
            menu.pagingElement:addElement(e)
            menu.pageFrames[#menu.pageFrames + 1] = e
        end
    end
    g_gui = {screenControllers = {[InGameMenu] = menu}, loaded = {}}
    function g_gui:loadGui(path, name, frame, isFrame)
        self.loaded[#self.loaded + 1] = path
        frame.tabs = {newTabButton(), newTabButton(), newTabButton()}
        frame.content = {absPosition = {0.1, 0.1}, absSize = {0.8, 0.7}}
    end
    return menu
end

function addSilo(levels, farmId)
    local p = newPlaceable("silo" .. (#g_currentMission.placeableSystem.placeables + 1), {farmId = farmId or 1})
    p.spec_silo = {storages = {{fillLevels = levels}}}
    table.insert(g_currentMission.placeableSystem.placeables, p)
    return p
end

function openPage()
    menu = newMenu(true)
    Mission00.loadMission00Finished(g_currentMission)
    F = ReactiveMarketsFrame.instance
    F:onFrameOpen()
    return F
end

function rowNamed(name)
    for _, r in ipairs(F:getRows(F.selectedFt)) do if r.name == name then return r end end
end
"""

BUYERS = """
A = newStation("Grain Elevator", {[FT.WHEAT] = 0.5, [FT.BARLEY] = 0.4, [FT.OAT] = 0})
B = newStation("Mill", {[FT.WHEAT] = 0.45, [FT.FLOUR] = 0.9})
H = newStation("Pallet Depot", {[FT.CANOLA] = 0.9, [FT.WHEAT] = 0.9}, {hidden = true})
silo = addSilo({[FT.WHEAT] = 1000, [FT.OAT] = 500, [FT.CANOLA] = 300, [FT.SOYBEAN] = 200})
"""

U = 0.7 / 680  # one reference pixel of the page's content height


def page(extra="", open_page=True, aspect=None, server=True, setup=None):
    game = new_game(aspect=aspect, server=server, setup=setup)
    game.run(MENU + BUYERS + extra)
    if open_page:
        game.run("openPage()")
    return game


def draw(game):
    game.run("clearDrawn(); F:draw()")
    return list(game.ev("drawnTexts()").values())


def crops(game):
    return [c.title for c in game.ev("F.crops").values()]


def lin(r, g, b):
    return ((r / 255) ** 2.2, (g / 255) ** 2.2, (b / 255) ** 2.2)


def rects_of(game, color):
    return [r for r in game.ev("rects").values() if near(r.r, color[0]) and near(r.g, color[1]) and near(r.b, color[2])]


def wheel(game, down=True, times=1):
    button = "Input.MOUSE_BUTTON_WHEEL_DOWN" if down else "Input.MOUSE_BUTTON_WHEEL_UP"
    for _ in range(times):
        game.run(f"local b = F.listBox; F:mouseEvent(b.x + 0.01, b.y + b.h / 2, true, false, {button}, false)")


def click_row(game, i):
    game.run(f"local b, r = F.listBox, F.rowBoxes[{i}]; F:mouseEvent(b.x + 0.01, r.y + r.h / 2, true, false, Input.MOUSE_BUTTON_LEFT, false)")


# ---------------------------------------------------------------------------------------------------------------
# Adding the page
# ---------------------------------------------------------------------------------------------------------------

@test
def page_goes_under_production_chains():
    game = page(open_page=False)
    game.run("menu = newMenu(true); Mission00.loadMission00Finished(g_currentMission); F = ReactiveMarketsFrame.instance")
    check(game.ev("missionsFinished") == 1, "PKG-010 the game's own mission-finished function still runs")
    check(game.ev("menu.pagingElement.elements[5] == F and menu.pagingElement.pages[5].element == F and menu.pageFrames[5] == F"),
          "PAGE-001 the page goes right after Production Chains (position 5)")
    check(game.ev("menu.registered[1].position") == 5, "PAGE-001 registered at position 5")
    check(game.ev("menu.tabsAdded[1].icon") == MOD_DIR + "gui/rm_tabIcon.dds", "PAGE-001 with the mod's tab icon")
    check(game.ev("g_gui.loaded[1]") == MOD_DIR + "gui/ReactiveMarketsFrame.xml", "PAGE-001 from the mod's GUI file")
    check(game.logged("[ReactiveMarkets] ESC page added at position 5 (under Production Chains)") is not None,
          "PAGE-001 the log says where")
    game.run("Mission00.loadMission00Finished(g_currentMission)")
    check(game.ev("#menu.pagingElement.elements") == 6 and game.ev("#menu.registered") == 1, "PAGE-001 the page is added once")
    dedicated = page(open_page=False)
    dedicated.run("g_dedicatedServer = {}; menu = newMenu(true); Mission00.loadMission00Finished(g_currentMission)")
    check(dedicated.ev("ReactiveMarketsFrame.instance") is None and dedicated.ev("#menu.registered") == 0,
          "PAGE-001 a dedicated server gets no page")


@test
def page_without_production_chains_or_menu():
    game = page(open_page=False)
    game.run("menu = newMenu(false); Mission00.loadMission00Finished(g_currentMission); F = ReactiveMarketsFrame.instance")
    check(game.ev("menu.pagingElement.elements[#menu.pagingElement.elements] == F") and game.ev("menu.registered[1].position") == 5,
          "PAGE-002 without Production Chains the page goes at the end")
    check(game.logged("Production Chains page not found, added at the end") is not None, "PAGE-002 and the log says so")
    broken = page(open_page=False)
    broken.run("menu = newMenu(true, true); Mission00.loadMission00Finished(g_currentMission)")
    check(broken.ev("ReactiveMarketsFrame.instance") is None, "PAGE-002 an ESC menu that can't take pages gets none")
    check(broken.logged("the ESC menu can't take new pages, the Reactive Markets page is not added") is not None,
          "PAGE-002 with a log line")


@test
def header_and_tabs():
    root = ET.parse(ROOT / "gui" / "ReactiveMarketsFrame.xml").getroot()
    title = [e.get("text") for e in root.iter("Text") if e.get("profile") == "fs25_menuHeaderTitle"]
    check(title == ["REACTIVE MARKETS"], f"PAGE-003 the header reads REACTIVE MARKETS: {title}")
    tabs = [(b.get("id"), b.get("text"), b.get("onClick")) for b in root.iter("Button")]
    check(tabs == [("tabs[1]", "MARKET", "onClickTabMarket"), ("tabs[2]", "HISTORY", "onClickTabHistory"),
                   ("tabs[3]", "SETTINGS", "onClickTabSettings")], f"PAGE-003 the tabs MARKET, HISTORY, SETTINGS: {tabs}")
    game = page()
    check(game.ev("F.tab") == 1 and game.ev("F.tabs[1].selected") is True, "PAGE-003 the page opens on MARKET")
    game.run("F:onClickTabHistory()")
    check(game.ev("F.tab") == 2 and game.ev("F.tabs[2].selected") and not game.ev("F.tabs[1].selected"),
          "PAGE-003 a click on HISTORY shows it")
    game.run("F:onClickTabSettings()")
    check(game.ev("F.tab") == 3 and game.ev("F.tabs[3].selected"), "PAGE-003 a click on SETTINGS shows it")
    game.run("F:onClickTabMarket(); F:onClickTabHistory(); F:onFrameOpen()")
    check(game.ev("F.tab") == 2, "PAGE-003 the page opens again on the tab last shown")


@test
def header_icon():
    game = page(open_page=False)
    game.run("""
        menu = newMenu(true)
        local load = g_gui.loadGui
        function g_gui:loadGui(path, name, frame, isFrame)
            load(self, path, name, frame, isFrame)
            frame.headerIcon = {setImageFilename = function(self, f) self.file = f end,
                                setImageUVs = function(self, _, ...) self.uvs = {...} end}
        end
        local getUVs = GuiUtils.getUVs
        GuiUtils.getUVs = function(p, s) uvArgs = {p, s} return getUVs(p, s) end
        Mission00.loadMission00Finished(g_currentMission); F = ReactiveMarketsFrame.instance""")
    check(game.ev("F.headerIcon.file") == MOD_DIR + "gui/rm_tabIcon.dds", "PAGE-004 the header shows the mod's tab icon")
    check(list(game.ev("uvArgs[1]").values()) == [0, 0, 256, 256] and list(game.ev("uvArgs[2]").values()) == [256, 256]
          and list(game.ev("F.headerIcon.uvs").values()) == [0, 0, 1, 1], "PAGE-004 the whole 256 x 256 image")


# ---------------------------------------------------------------------------------------------------------------
# Bottom bar
# ---------------------------------------------------------------------------------------------------------------

@test
def bottom_bar_buttons():
    game = page()
    check(game.ev("#F.menuButtons") == 2 and game.ev("F.menuButtons[1].inputAction") == "MENU_BACK",
          "PAGE-010 MARKET has Back and one more button")
    check(game.ev("F.menuButtons[2].inputAction") == "MENU_EXTRA_3" and game.ev("F.menuButtons[2].text") == "SHOW ALL CROPS",
          "PAGE-010 SHOW ALL CROPS on MENU_EXTRA_3")
    game.run("F.menuButtons[2].callback()")
    check(game.ev("F.showAll") is True and game.ev("F.menuButtons[2].text") == "SHOW ONLY MY CROPS",
          "PAGE-010 the button switches to all crops and then reads SHOW ONLY MY CROPS")
    game.run("F:onClickTabHistory()")
    check(game.ev("#F.menuButtons") == 2, "PAGE-010 HISTORY has the button too")
    game.run("F:onClickTabSettings()")
    check(game.ev("#F.menuButtons") == 1 and game.ev("F.menuButtons[1].inputAction") == "MENU_BACK",
          "PAGE-010 SETTINGS has only Back")


@test
def switching_jumps_to_the_top_and_rereads():
    game = page()
    game.run("g_time = 500; F.listOffset = 3; F.allButtonInfo.callback()")
    check(game.ev("F.listOffset") == 0, "PAGE-011 the list jumps to the top")
    check(crops(game) == ["Barley", "Flour", "Wheat"], f"PAGE-011 the list is read again at once: {crops(game)}")


# ---------------------------------------------------------------------------------------------------------------
# Crop list
# ---------------------------------------------------------------------------------------------------------------

@test
def which_crops_are_listed():
    game = page()
    check(crops(game) == ["Wheat"], f"PAGE-020 only crops in stock that a listed buyer pays for: {crops(game)}")
    game.run("F.showAll = true; F:refreshData(true)")
    check(crops(game) == ["Barley", "Flour", "Wheat"],
          f"PAGE-020 all crops: every crop a listed buyer pays more than 0 for, sorted by name: {crops(game)}")


@test
def hidden_buyers_appear_nowhere():
    game = page()
    check("Canola" not in crops(game), "PAGE-021 a crop only a hidden buyer takes is not listed")
    names = [r.name for r in game.ev("F:getRows(FT.WHEAT)").values()]
    check(names == ["Grain Elevator", "Mill"], f"PAGE-021 a hidden buyer is not in the rows: {names}")
    texts = draw(game)
    check(not any("Pallet Depot" in t for t in texts), "PAGE-021 the hidden buyer is not drawn on MARKET")
    game.run("F:onClickTabHistory()")
    check(not any("Pallet Depot" in t for t in draw(game)), "PAGE-021 nor on HISTORY")


@test
def crop_list_rows():
    game = page()
    texts = draw(game)
    check("YOUR CROPS" in texts and "YOU HAVE" in texts, "PAGE-022 the headings YOUR CROPS and YOU HAVE")
    check("Wheat" in texts and "1,000 l" in texts, "PAGE-022 a row has the crop and its stock")
    check("icons/wheat.dds" in game.ev("icons").values(), "PAGE-022 a row has the crop's icon")
    check("Only crops you have and can sell (no robots, no production inputs)." in texts, "PAGE-022 the note under my crops")
    game.run("F.allButtonInfo.callback()")
    texts = draw(game)
    check("ALL CROPS" in texts and "Barley" in texts and "-" in texts, "PAGE-022 all crops: a crop without stock shows -")
    check("Every crop a buyer takes." in texts, "PAGE-022 the note under all crops")
    game.run("FILL_TYPES[FT.BARLEY].title = 'Barley of a quite extraordinarily long name for a crop list'; F:refreshData(true)")
    texts = draw(game)
    cut = [t for t in texts if t.startswith("Barley of") and t.endswith("...")]
    check(len(cut) == 1 and len(cut[0]) < 60, f"PAGE-022 a long name is cut with ...: {cut}")


@test
def eleven_rows_and_the_mouse_wheel():
    many = "\n".join(f"S{i} = newStation('Buyer {i}', {{[{i}] = 1}})" for i in range(1, 16))
    game = page("silo.spec_silo.storages[1].fillLevels = {}; for i = 1, 15 do silo.spec_silo.storages[1].fillLevels[i] = 100 end\n" + many)
    game.run("F:refreshData(true)")
    draw(game)
    check(len(crops(game)) == 15 and game.ev("#F.rowBoxes") == 11, "PAGE-023 the list shows 11 of 15 rows")
    check(len(rects_of(game, lin(150, 150, 150))) == 1, "PAGE-023 a scroll bar shows with more than 11 crops")
    wheel(game)
    check(game.ev("F.listOffset") == 1, "PAGE-023 the wheel scrolls one row")
    wheel(game, times=10)
    check(game.ev("F.listOffset") == 4, "PAGE-023 never past the end (15 - 11)")
    wheel(game, down=False, times=10)
    check(game.ev("F.listOffset") == 0, "PAGE-023 never past the top")
    game.run("F:mouseEvent(0.99, 0.99, true, false, Input.MOUSE_BUTTON_WHEEL_DOWN, false)")
    check(game.ev("F.listOffset") == 0, "PAGE-023 the wheel outside the list does nothing")
    few = page()
    draw(few)
    check(len(rects_of(few, lin(150, 150, 150))) == 0, "PAGE-023 no scroll bar with 11 crops or fewer")


@test
def click_selects_a_crop():
    game = page()
    game.run("F.allButtonInfo.callback()")
    draw(game)
    click_row(game, 2)
    check(game.ev("F.selectedFt == FT.FLOUR"), "PAGE-024 a left click selects the crop of the row")
    game.run("F:refreshData(true)")
    check(game.ev("F.selectedFt == FT.FLOUR"), "PAGE-024 the selection stays while the crop is listed")
    game.run("B.prices[FT.FLOUR] = 0; F:refreshData(true)")
    check(game.ev("F.selectedFt == FT.BARLEY"), "PAGE-024 otherwise the first crop is selected")


@test
def list_is_read_at_most_every_two_seconds():
    game = page()
    game.run("silo.spec_silo.storages[1].fillLevels[FT.BARLEY] = 800; g_time = 1000")
    draw(game)
    check(crops(game) == ["Wheat"], "PAGE-025 not read again within 2 seconds")
    game.run("g_time = 2100")
    draw(game)
    check(crops(game) == ["Barley", "Wheat"], f"PAGE-025 read again after 2 seconds: {crops(game)}")
    game.run("silo.spec_silo.storages[1].fillLevels[FT.FLOUR] = 10; g_time = 2200; F:onFrameOpen()")
    check(crops(game) == ["Barley", "Flour", "Wheat"], f"PAGE-025 read at once when the page opens: {crops(game)}")


@test
def nothing_to_show():
    game = page("silo.spec_silo.storages[1].fillLevels = {}")
    game.run("F:refreshData(true)")
    texts = draw(game)
    check("You have nothing in stock that a buyer takes. Press the button on the bottom bar to show all crops." in texts,
          "PAGE-026 the page says the farm has nothing a buyer takes")
    empty = new_game()
    empty.run(MENU + "openPage(); F.allButtonInfo.callback()")
    check("No buyers found yet." in draw(empty), "PAGE-026 all crops without buyers: No buyers found yet.")


def drawn_exact(game, text):
    return [t for t in game.ev("texts").values() if t.str == text]


def color_of(item):
    """(r, g, b) of a recorded rectangle or text."""
    if item.color is not None:
        return tuple(list(item.color.values())[:3])
    return (item.r, item.g, item.b)


def same(color, expected):
    return color is not None and all(near(a, b, 1e-4) for a, b in zip(color, expected))


GREEN, ROW1, ROW2, HOVER = lin(130, 171, 13), lin(43, 43, 43), lin(52, 52, 52), lin(62, 62, 62)
BLACK, WHITE, UP, DOWN = (0, 0, 0), (0.92, 0.92, 0.90), (0.59, 0.84, 0.16), (0.92, 0.33, 0.27)


def list_row_color(game, i):
    """The background color of the crop list's row i (the rectangle at the list's left edge, 2 u above the row bottom)."""
    box = game.ev(f"F.rowBoxes[{i}]")
    found = [r for r in game.ev("rects").values() if near(r.x, 0.1) and near(r.y, box.y + 2 * U)]
    return color_of(found[0]) if len(found) == 1 else None


@test
def crop_list_colors():
    game = page()
    game.run("F.allButtonInfo.callback()")  # Barley, Flour, Wheat; Wheat stays selected
    draw(game)
    check(same(list_row_color(game, 3), GREEN), f"PAGE-027 the selected crop's row is green: {list_row_color(game, 3)}")
    check(same(color_of(drawn_exact(game, "Wheat")[0]), BLACK), "PAGE-027 with black text")
    check(same(color_of(drawn_exact(game, "Barley")[0]), WHITE), "PAGE-027 the other rows have white text")
    check(same(list_row_color(game, 1), ROW1) and same(list_row_color(game, 2), ROW2),
          f"PAGE-027 the other rows alternate the two stripes: {list_row_color(game, 1)} {list_row_color(game, 2)}")
    game.run("local b, r = F.listBox, F.rowBoxes[1]; F:mouseEvent(b.x + 0.01, r.y + r.h / 2, false, false, 0, false)")
    draw(game)
    check(same(list_row_color(game, 1), HOVER), f"PAGE-027 the row under the mouse is lighter: {list_row_color(game, 1)}")
    check(same(list_row_color(game, 2), ROW2) and same(list_row_color(game, 3), GREEN), "PAGE-027 only that row")
    check(game.ev("F.selectedFt == FT.WHEAT"), "PAGE-027 hovering doesn't select")


@test
def page_shows_the_local_farm():
    game = page("g_currentMission.farmId = 2; addSilo({[FT.BARLEY] = 700}, 2)")
    check(crops(game) == ["Barley"], f"STOCK-006 the page lists the stock of the local player's farm: {crops(game)}")
    check("you have 700 l" in draw(game), "STOCK-006 and shows that farm's amount")


# ---------------------------------------------------------------------------------------------------------------
# Selected crop
# ---------------------------------------------------------------------------------------------------------------

@test
def crop_header_line():
    game = page()
    texts = draw(game)
    check("Wheat" in texts and "you have 1,000 l" in texts, "PAGE-030 the crop's name and how much the farm has")
    check(list(game.ev("icons").values()).count("icons/wheat.dds") == 2, "PAGE-030 the crop's icon in the header too")
    game.run("F.allButtonInfo.callback(); F.selectedFt = FT.BARLEY")
    check("you have none" in draw(game), "PAGE-030 you have none without stock")


@test
def best_place_to_sell():
    game = page("ReactiveMarkets.setHunger(A, FT.WHEAT, 0.98)")
    texts = draw(game)
    check("BEST PLACE TO SELL:  Grain Elevator  -  $490 / 1,000 l  (-2.0%)" in texts,
          f"PAGE-031 the best buyer, its price and its change: {[t for t in texts if 'BEST' in t]}")
    game.run("ReactiveMarkets.setHunger(A, FT.WHEAT, 0.999)")
    texts = draw(game)
    check("BEST PLACE TO SELL:  Grain Elevator  -  $500 / 1,000 l  (-0.1%)" in texts,
          f"PAGE-031 a change of 0.1 % is shown: {[t for t in texts if 'BEST' in t]}")
    game.run("ReactiveMarkets.setHunger(A, FT.WHEAT, 1.0003)")
    texts = draw(game)
    check("BEST PLACE TO SELL:  Grain Elevator  -  $500 / 1,000 l" in texts,
          f"PAGE-031 no change shown under 0.05 %: {[t for t in texts if 'BEST' in t]}")
    game.run("A.name = string.rep('Very Long Buyer Name ', 8)")
    best = [t for t in draw(game) if t.startswith("BEST PLACE TO SELL:")]
    check(len(best) == 1 and "...  -  $500 / 1,000 l" in best[0], f"PAGE-031 a long buyer name is cut to fit: {best}")


YEAR = "FILL_TYPES[FT.WHEAT].economy = {history = {0.4, 0.5, 0.45, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3}}"


@test
def normal_price_today():
    game = page("ReactiveMarkets.setHunger(A, FT.WHEAT, 0.98); " + YEAR)
    texts = draw(game)
    check("NORMAL PRICE TODAY:  $500  (80%)" in texts,
          f"PAGE-032 the best buyer's price without its factor and this month vs the year's best: {[t for t in texts if 'NORMAL' in t]}")
    game.run("FILL_TYPES[FT.WHEAT].economy = {factors = {0.9, 1.2, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0}}")
    check(near(game.ev("ReactiveMarketsFrame.getYearBand(FT.WHEAT).percent"), 75), "PAGE-032 without a history: the seasonal factors")
    game.run("FILL_TYPES[FT.WHEAT].economy = {history = {2, 1}}; g_currentMission.environment.currentPeriod = 1")
    check(game.ev("ReactiveMarketsFrame.getYearBand(FT.WHEAT).percent") == 100, "PAGE-032 at most 100")


@test
def advice_bands():
    game = page()
    expected = [(100, "SELL NOW"), (95, "SELL NOW"), (94, "CONSIDER SELLING"), (90, "CONSIDER SELLING"),
                (89, "BETTER WAIT"), (75, "BETTER WAIT"), (74, "WAIT"), (10, "WAIT")]
    for percent, advice in expected:
        game.run(f"FILL_TYPES[FT.WHEAT].economy = {{history = {{{percent}, 100}}}}")
        got = game.ev("ReactiveMarketsFrame.getYearBand(FT.WHEAT).advice")
        check(got == advice, f"PAGE-033 {percent} % gives {advice}, not {got}")
    game.run("FILL_TYPES[FT.WHEAT].economy = {history = {80, 100}}")
    draw(game)
    t = game.ev("drawnText('BETTER WAIT')")
    band = game.ev("ReactiveMarketsFrame.BANDS[3].color")
    check(t is not None and all(near(t.color[i], band[i]) for i in range(1, 5)), "PAGE-033 the advice is drawn in the band's color")
    game.run("FILL_TYPES[FT.WHEAT].economy = nil")
    texts = draw(game)
    check(game.ev("ReactiveMarketsFrame.getYearBand(FT.WHEAT)") is None and "NORMAL PRICE TODAY:  $500" in texts,
          "PAGE-033 without a yearly price line: no percentage")
    check(not any(a in texts for a in ("SELL NOW", "CONSIDER SELLING", "BETTER WAIT", "WAIT")), "PAGE-033 and no advice")
    game.run(YEAR + "; g_currentMission.environment.currentPeriod = nil")
    check(game.ev("ReactiveMarketsFrame.getYearBand(FT.WHEAT)") is None, "PAGE-033 without a current month: no advice")


# ---------------------------------------------------------------------------------------------------------------
# MARKET tab
# ---------------------------------------------------------------------------------------------------------------

@test
def market_columns():
    texts = draw(page())
    for heading in ("BUYER", "PRICE / 1,000 l", "VS NORMAL", "ALLOWANCE LEFT", "6 MONTHS"):
        check(heading in texts, f"PAGE-040 the column {heading}")


TEN = "\n".join(f"W{i} = newStation('Buyer {i:02d}', {{[FT.WHEAT] = {0.2 + i * 0.01:.2f}}})" for i in range(1, 11))


@test
def market_rows():
    game = page(TEN + "\nT1 = newStation('Beta', {[FT.WHEAT] = 0.33}); T2 = newStation('Alpha', {[FT.WHEAT] = 0.33})"
                "\nZ = newStation('Closed', {[FT.WHEAT] = 0})")
    names = [r.name for r in game.ev("F:getRows(FT.WHEAT)").values()]
    check(names[:3] == ["Grain Elevator", "Mill", "Alpha"] and names[3] == "Beta",
          f"PAGE-041 best price first, the same price by name: {names}")
    check("Closed" not in names, "PAGE-041 a buyer paying 0 is left out")
    texts = draw(game)
    shown = [n for n in names if n in texts]
    check(shown == names[:8], f"PAGE-041 up to 8 buyers are shown: {shown}")
    check("$500" in texts and "$450" in texts, "PAGE-041 each row has its price per 1,000 l")
    game.run("ReactiveMarkets.setHunger(A, FT.WHEAT, 1.012); ReactiveMarkets.setHunger(B, FT.WHEAT, 0.994)")
    texts = draw(game)
    check("+1.2%" in texts and "-0.6%" in texts and "-" in texts, "PAGE-041 the change from normal: +1.2%, -0.6%, -")
    game.run("ReactiveMarkets.setHunger(A, FT.WHEAT, 1.001); ReactiveMarkets.setHunger(B, FT.WHEAT, 1.0004)")
    texts = draw(game)
    check("+0.1%" in texts and "+0.0%" not in texts, "PAGE-041 a change of 0.05 % or more is shown, a smaller one is -")
    check(game.ev("#F:getRows(FT.WHEAT)[1].history") == 145, "PAGE-041 each row has its 6-day graph")


@test
def allowance_left():
    game = page("C = newStation('Farmers Market', {[FT.WHEAT] = 0.4})")
    game.run("ReactiveMarkets.volume[B] = {[FT.WHEAT] = 150000}; ReactiveMarkets.volume[A] = {[FT.WHEAT] = 300000}")
    check(game.ev("rowNamed('Mill').allowanceLeft") == 50000, "PAGE-042 allowance minus liters taken lately")
    check(game.ev("rowNamed('Grain Elevator').allowanceLeft") == 0, "PAGE-042 never below 0")
    texts = draw(game)
    check("50,000 l" in texts and "0 l" in texts and "200,000 l" in texts, "PAGE-042 the allowance left as <n> l")
    tracks = {round(r.y, 9): r.w for r in rects_of(game, lin(80, 80, 80))}
    fills = {round(r.y, 9): r.w for r in rects_of(game, lin(22, 175, 210))}
    ratios = sorted(round(fills[y] / tracks[y], 6) for y in fills)
    check(ratios == [0.25, 1.0], f"PAGE-042 the bar is a quarter full at 50,000 l and full at 200,000 l: {ratios}")


@test
def graph_span_heading():
    game = page()
    for per_month, text in ((1, "6 MONTHS"), (3, "2 MONTHS"), (4, "1.5 MONTHS"), (6, "1 MONTH"), (2, "3 MONTHS")):
        game.run(f"g_currentMission.environment.daysPerPeriod = {per_month}")
        check(game.ev("ReactiveMarketsFrame.getGraphSpanText()") == text, f"PAGE-043 {per_month} days per month: {text}")
    game.run("g_currentMission.environment.daysPerPeriod = nil")
    check(game.ev("ReactiveMarketsFrame.getGraphSpanText()") == "6 DAYS", "PAGE-043 without days per month: 6 DAYS")
    game.run("g_currentMission.environment.daysPerPeriod = 1; clearDrawn(); F:draw()")
    check(near(game.ev("drawnText('6 MONTHS').size"), 16 * U), "PAGE-043 the heading at full size when it fits")
    game.run("g_currentMission.environment.daysPerPeriod = 4; F.content.absSize = {0.3, 0.7}; clearDrawn(); F:draw()")
    check(game.ev("drawnText('1.5 MONTHS').size") < 16 * U * 0.99, "PAGE-043 made smaller when it doesn't fit")


@test
def market_footer_and_key():
    texts = draw(page())
    check("Prices move when one buyer takes more than its free allowance (200,000 l)." in texts, "PAGE-044 the allowance line")
    check("Rival buyers of the same crop then pay a little more. Back to normal in about 6 in-game days." in texts,
          "PAGE-044 the rivals and recovery line")
    check("NORMAL PRICE TODAY vs. the highest monthly price this year:" in texts, "PAGE-044 the key's title")
    for item in ("95% or more", "Sell now", "90 - 95%", "Consider selling", "75 - 90%", "Better wait", "under 75%", "Wait"):
        check(item in texts, f"PAGE-044 the key has {item}")


@test
def buyer_names_fit_on_every_screen_shape():
    for aspect in (16 / 9, 21 / 9, 32 / 9):
        # on a wider screen the menu keeps its 16:9 size in the middle: a smaller share of the screen width
        game = page(aspect=aspect)
        game.run(f"F.content.absSize = {{0.8 * (16 / 9) / {aspect}, 0.7}}; ReactiveMarkets.setHunger(A, FT.WHEAT, 0.99)")
        texts = draw(game)
        rows = [t for t in texts if t.startswith("Grain") and "BEST" not in t]
        check(rows == ["Grain Elevator"], f"PAGE-045 the buyer name is whole at {aspect:.2f}: {rows}")


@test
def market_colors_and_graphs():
    game = page("C = newStation('Farmers Market', {[FT.WHEAT] = 0.4}); D = newStation('Bakery', {[FT.WHEAT] = 0.3})")
    game.run("ReactiveMarkets.setHunger(A, FT.WHEAT, 1.012); ReactiveMarkets.setHunger(B, FT.WHEAT, 1.075);"
             "ReactiveMarkets.setHunger(C, FT.WHEAT, 0.95)")
    draw(game)
    rx, rw = 0.1 + 0.8 * 0.31 + 0.8 * 0.025, 0.8 - 0.8 * 0.31 - 0.8 * 0.025
    rows = [r for r in game.ev("rects").values() if near(r.x, rx) and near(r.w, rw) and near(r.h, 45 * U)]
    check(len(rows) == 4 and same(color_of(rows[0]), GREEN) and not any(same(color_of(r), GREEN) for r in rows[1:]),
          f"PAGE-046 only the best buyer's row is green: {[color_of(r) for r in rows]}")
    for text in ("Grain Elevator", "$506", "+1.2%"):
        got = drawn_exact(game, text)
        check(len(got) == 1 and same(color_of(got[0]), BLACK), f"PAGE-046 the best row's {text} is black")
    for text, color, what in (("$484", UP, "a price above normal is green"), ("+7.5%", UP, "its change is green"),
                              ("$380", DOWN, "a price below normal is red"), ("-5.0%", DOWN, "its change is red"),
                              ("$300", WHITE, "a price at normal is white")):
        got = drawn_exact(game, text)
        check(len(got) == 1 and same(color_of(got[0]), color), f"PAGE-046 {what}: {text}")

    def row_cy(i):
        return 0.8 - 82 * U - 20 * U - (i - 1) * 48 * U - 24 * U

    def dots(color, i):
        """Graph points of row i in `color`: their center's height above the row's center."""
        cy = row_cy(i)
        return [r.y + r.h / 2 - cy for r in game.ev("rects").values()
                if same(color_of(r), color) and near(r.h, 2.5 * U) and abs(r.y + r.h / 2 - cy) < 20 * U]

    up, down, flat = dots(lin(150, 215, 40), 2), dots(lin(235, 85, 70), 3), dots(lin(95, 95, 95), 4)
    check(up and down and flat, "PAGE-046 the graphs are green above normal, red below, gray at normal")
    mids = [r for r in game.ev("rects").values() if same(color_of(r), lin(95, 95, 95)) and near(r.h, U)
            and near(r.y, row_cy(2))]
    check(len(mids) == 1, "PAGE-046 a graph has its middle line at the row's center")
    check(near(min(up), 0, 1e-9), f"PAGE-046 a factor of 1.00 is on the middle line: {min(up)}")
    check(near(max(up), 0.075 / 0.15 * 18 * U, 1e-9), f"PAGE-046 +7.5 % is halfway up to +15 %: {max(up) / U} u")
    check(near(min(down), -0.05 / 0.15 * 18 * U, 1e-9), f"PAGE-046 -5 % is a third of the way down to -15 %: {min(down) / U} u")
    # max limit 1.30: the graphs span -30 % to +30 %; the Bakery at 1.30 (0.39 / l) moves to the third row
    game.run("ReactiveMarkets.settings.maxHunger = 1.3; ReactiveMarkets.setHunger(D, FT.WHEAT, 1.3)")
    draw(game)
    up2, top3 = dots(lin(150, 215, 40), 2), dots(lin(150, 215, 40), 3)
    check(near(max(up2), 0.075 / 0.30 * 18 * U, 1e-9), f"PAGE-046 with a +30 % limit, +7.5 % is a quarter of the way up: {max(up2) / U} u")
    check(near(max(top3), 18 * U, 1e-9), f"PAGE-046 a buyer at the +30 % limit reaches the top: {max(top3) / U} u")
    # min limit 0.50 (the larger distance): -50 % to +50 %; the Farmers Market at -5 % is a tenth of the way down
    game.run("ReactiveMarkets.settings.minHunger = 0.5")
    draw(game)
    down4 = dots(lin(235, 85, 70), 4)
    check(near(min(down4), -0.05 / 0.50 * 18 * U, 1e-9), f"PAGE-046 the lower limit sets the range when it is wider: {min(down4) / U} u")
    game.run("ReactiveMarkets.settings.minHunger = 1.0; ReactiveMarkets.settings.maxHunger = 1.0")
    check(near(game.ev("ReactiveMarketsFrame.getGraphRange()"), 0.01), "PAGE-046 the range is at least 1 %")


# ---------------------------------------------------------------------------------------------------------------
# HISTORY tab and the graph history
# ---------------------------------------------------------------------------------------------------------------

@test
def history_tab():
    game = page(TEN + "\nReactiveMarkets.setHunger(A, FT.WHEAT, 1.012)")
    game.run("F:onClickTabHistory()")
    texts = draw(game)
    for label in ("+15%", "+10%", "+5%", "+0%", "-5%", "-10%", "-15%", "6 months ago", "now"):
        check(label in texts, f"PAGE-050 the axis and time labels: {label}")
    names = [r.name for r in game.ev("F:getRows(FT.WHEAT)").values()]
    legend = [t for t in texts if t in names]
    check(legend == names[:8], f"PAGE-050 up to 8 buyers in the MARKET order: {legend}")
    colors = {tuple(round(c, 4) for c in t.color.values()) for t in game.ev("texts").values() if t.str in names}
    check(len(colors) == 8, f"PAGE-050 each buyer in its own color: {len(colors)} colors")
    check("+ 4 more" in texts, "PAGE-050 + <n> more for the buyers past 8")
    check("+1.2%" in texts, "PAGE-050 each buyer's current change")
    check(not any(t.startswith("BUYER") or t.startswith("ALLOWANCE") for t in texts), "PAGE-050 no MARKET table on HISTORY")


@test
def history_span_label():
    game = page(TEN)
    game.run("F:onClickTabHistory()")
    for per_month, label in ((1, "6 months ago"), (4, "1.5 months ago"), (6, "1 month ago"), (None, "6 days ago")):
        game.run(f"g_currentMission.environment.daysPerPeriod = {'nil' if per_month is None else per_month}")
        texts = draw(game)
        check(label in texts, f"PAGE-052 {per_month} days per month: the left label is {label!r}")
        others = [t for t in texts if t.endswith(" ago") and t != label]
        check(others == [], f"PAGE-052 and no other span label: {others}")
    game.run("g_currentMission.environment.daysPerPeriod = 1; F:onClickTabMarket()")
    check("6 MONTHS" in draw(game), "PAGE-052 the same span as the MARKET heading")


@test
def history_is_recorded_every_hour():
    game = page("ReactiveMarkets.setHunger(A, FT.WHEAT, 0.9)")
    game.run("g_messageCenter:publish(MessageType.HOUR_CHANGED)")
    check(game.ev("#ReactiveMarkets.history[A][FT.WHEAT]") == 1, "PAGE-060 one point per in-game hour")
    check(game.ev("ReactiveMarkets.history[B]") is None, "PAGE-060 a buyer at normal without history records nothing")
    game.run("for i = 1, 200 do g_messageCenter:publish(MessageType.HOUR_CHANGED) end")
    check(game.ev("#ReactiveMarkets.history[A][FT.WHEAT]") == 144, "PAGE-060 the last 144 hours are kept")
    game.run("ReactiveMarkets.hunger = {}; for i = 1, 144 do g_messageCenter:publish(MessageType.HOUR_CHANGED) end")
    check(game.ev("ReactiveMarkets.history[A]") is None, "PAGE-060 a history all at 1.00 is dropped")
    client = page(server=False)
    client.run("ReactiveMarkets.hunger[A] = {[FT.WHEAT] = 1.05}; g_messageCenter:publish(MessageType.HOUR_CHANGED)")
    check(client.ev("ReactiveMarkets.history[A][FT.WHEAT][1]") == 1.05, "PAGE-060 a client records its own history")


@test
def graph_points():
    game = page("ReactiveMarkets.setHunger(A, FT.WHEAT, 0.9)")
    game.run("g_messageCenter:publish(MessageType.HOUR_CHANGED); ReactiveMarkets.setHunger(A, FT.WHEAT, 0.95)")
    values = list(game.ev("ReactiveMarkets.getHistory(A, FT.WHEAT)").values())
    check(len(values) == 145, "PAGE-061 a graph has 145 points")
    check(values[:143] == [1.0] * 143 and near(values[143], 0.9 + 0.1 * (1 - 0.05 ** (1 / 144)))
          and values[144] == 0.95, f"PAGE-061 padded with 1.00, the recorded hour, then the factor now: {values[-3:]}")


@test
def history_is_not_saved():
    game = page("ReactiveMarkets.setHunger(A, FT.WHEAT, 0.9)")
    game.run("g_messageCenter:publish(MessageType.HOUR_CHANGED); FSCareerMissionInfo.saveToXMLFile(g_currentMission.missionInfo)")
    saved = game.files.vfs["/savegame1/reactiveMarkets.xml"]
    check("history" not in saved, "PAGE-062 the savegame file has no history")
    game.run("ReactiveMarkets:deleteMap(); ReactiveMarkets:loadMap('map'); g_currentMission.isMissionStarted = true; ReactiveMarkets:update(16)")
    values = list(game.ev("ReactiveMarkets.getHistory(A, FT.WHEAT)").values())
    check(values[:144] == [1.0] * 144, "PAGE-062 after loading the graph starts flat")


# ---------------------------------------------------------------------------------------------------------------
# SETTINGS tab
# ---------------------------------------------------------------------------------------------------------------

@test
def settings_tab():
    game = page()
    game.run("F:onClickTabSettings()")
    texts = draw(game)
    pairs = [("Free allowance per buyer and crop", "200,000 l"), ("Price limits", "-15%  to  +15%"),
             ("Step at the buyer you sell to", "4% of the gap per 30,000 l"),
             ("Step at every rival buyer", "2% of the gap per 30,000 l"),
             ("Back to normal after", "about 6 in-game days"), ("Debug log", "off")]
    for label, value in pairs:
        check(label in texts and value in texts, f"PAGE-070 the SETTINGS tab shows {label}: {value}")
    check("These are read when a savegame loads, from modSettings/FS25_ReactiveMarkets.xml (on a server: the server's copy)."
          in texts, "PAGE-070 the note under the settings")
    game.run("ReactiveMarkets.settings.debug = true")
    check("on" in draw(game), "PAGE-070 Debug log on")


@test
def settings_tab_has_no_list():
    game = page()
    game.run("F.allButtonInfo.callback(); F:onClickTabSettings()")
    texts = draw(game)
    check("ALL CROPS" not in texts and "YOUR CROPS" not in texts and game.ev("F.listBox") is None,
          "PAGE-071 no crop list on SETTINGS")
    selected = game.ev("F.selectedFt")
    game.run("F.listOffset = 0; F:mouseEvent(0.15, 0.5, true, false, Input.MOUSE_BUTTON_WHEEL_DOWN, false);"
             "F:mouseEvent(0.15, 0.5, true, false, Input.MOUSE_BUTTON_LEFT, false)")
    check(game.ev("F.listOffset") == 0 and game.ev("F.selectedFt") == selected, "PAGE-071 clicks and the wheel do nothing")


# ---------------------------------------------------------------------------------------------------------------
# 1.4.0.4: the HISTORY axis follows the limits, a page per savegame, a client shows the server's settings
# ---------------------------------------------------------------------------------------------------------------

def axis_labels(game):
    """The HISTORY axis labels drawn (whole percentages) with their heights, lowest first."""
    import re
    return [(t.str, t.y) for t in game.ev("texts").values() if re.fullmatch(r"[+-]\d+%", t.str)]


@test
def history_axis_follows_the_limits():
    game = page()
    game.run("F:onClickTabHistory()")
    gh = 0.7 - 150 * U  # the HISTORY graph's height
    for lo, hi, labels in ((0.85, 1.15, ["-15%", "-10%", "-5%", "+0%", "+5%", "+10%", "+15%"]),
                           (0.85, 1.30, ["-10%", "+0%", "+10%", "+20%", "+30%"]),
                           (0.50, 1.50, ["-50%", "-25%", "+0%", "+25%", "+50%"]),
                           (0.95, 1.05, ["-5%", "+0%", "+5%"]),
                           (0.40, 3.00, ["+0%", "+100%", "+200%"])):
        game.run(f"ReactiveMarkets.settings.minHunger = {lo}; ReactiveMarkets.settings.maxHunger = {hi}")
        draw(game)
        got = axis_labels(game)
        check([s for s, _ in got] == labels, f"PAGE-051 limits {lo} / {hi}: the axis labels {labels}: {got}")
        zero = [y for s, y in got if s == "+0%"][0]
        r = max(hi - 1, 1 - lo)
        top = [y for s, y in got if s == labels[-1]][0]
        level = int(labels[-1][1:-1]) / 100
        check(near((top - zero) / (gh / 2), level / (r * 16 / 15), 1e-9),
              f"PAGE-051 limits {lo} / {hi}: the graph spans the range plus a fifteenth: {(top - zero) / (gh / 2)}")
    game.run("ReactiveMarkets.settings.minHunger = 0.85; ReactiveMarkets.settings.maxHunger = 1.15")
    draw(game)
    top = [y for s, y in axis_labels(game) if s == "+15%"][0]
    zero = [y for s, y in axis_labels(game) if s == "+0%"][0]
    check(near((top - zero) / (gh / 2), 15 / 16, 1e-9), "PAGE-051 with the shipped limits +15 % is 15/16 of the way up")


@test
def every_savegame_gets_the_page():
    game = page()
    draw(game)
    check(game.ev("next(F.cropIcons)") is not None, "the page has made its crop icons")
    game.run("ReactiveMarkets:deleteMap()")
    check(game.ev("ReactiveMarketsFrame.instance") is None, "PAGE-005 leaving a savegame forgets the page")
    check(game.ev("F.cropIcons") is None, "PAGE-005 and its crop icons (fill types can differ on the next map)")
    # the second savegame of the session, with a new ESC menu
    game.run("ReactiveMarkets:loadMap('map'); menu2 = newMenu(true); Mission00.loadMission00Finished(g_currentMission)")
    check(game.ev("#menu2.registered") == 1 and game.ev("menu2.registered[1].frame == ReactiveMarketsFrame.instance")
          and game.ev("ReactiveMarketsFrame.instance ~= F"), "PAGE-005 the second savegame's ESC menu gets the page")
    check(game.ev("#menu2.tabsAdded") == 1 and game.ev("#menu.registered") == 1,
          "PAGE-005 with its tab, and the old menu is left alone")
    # a third savegame whose ESC menu the game kept: it holds the page already
    game.run("F2 = ReactiveMarketsFrame.instance; ReactiveMarkets:deleteMap(); ReactiveMarkets:loadMap('map');"
             "Mission00.loadMission00Finished(g_currentMission)")
    check(game.ev("#menu2.registered") == 1 and game.ev("#menu2.pagingElement.elements") == 6,
          "PAGE-005 an ESC menu that holds the page doesn't get a second one")
    check(game.ev("ReactiveMarketsFrame.instance == F2"), "PAGE-005 the page it holds is used")


@test
def a_client_page_shows_the_servers_settings():
    game = page(server=False)
    game.run("ReactiveMarkets.applyServerSettings({minHunger = 0.7, maxHunger = 1.3, sellerStep = 0.05, rivalStep = 0.03,"
             "batchLiters = 25000, allowanceLiters = 100000, recoveryDays = 4}, true)")
    game.run("ReactiveMarkets.volume[B] = {[FT.WHEAT] = 50000}")
    check(game.ev("rowNamed('Mill').allowanceLeft") == 50000 and game.ev("rowNamed('Grain Elevator').allowanceLeft") == 100000,
          "MP-023 PAGE-042 the allowance left is the server's allowance minus the liters taken")
    texts = draw(game)
    tracks = {round(r.y, 9): r.w for r in rects_of(game, lin(80, 80, 80))}
    fills = {round(r.y, 9): r.w for r in rects_of(game, lin(22, 175, 210))}
    ratios = sorted(round(fills[y] / tracks[y], 6) for y in fills)
    check(ratios == [0.5], f"MP-023 PAGE-042 the bar is full at the server's allowance: {ratios}")
    check("Prices move when one buyer takes more than its free allowance (100,000 l)." in texts,
          "MP-023 the MARKET footer names the server's allowance")
    game.run("F:onClickTabSettings()")
    texts = draw(game)
    for value in ("100,000 l", "-30%  to  +30%", "5% of the gap per 25,000 l", "3% of the gap per 25,000 l",
                  "about 4 in-game days", "on"):
        check(value in texts, f"MP-023 PAGE-070 the SETTINGS tab shows the server's {value}")
    check(near(game.ev("ReactiveMarketsFrame.getGraphRange()"), 0.3), "MP-023 PAGE-046 the graphs span the server's limits")
