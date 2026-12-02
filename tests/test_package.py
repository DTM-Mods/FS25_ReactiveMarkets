"""Mod package (docs/specs/package.md, PKG): modDesc.xml, the shipped files and the hooks the scripts set."""
import xml.etree.ElementTree as ET

from harness import ROOT, SCRIPTS, check, new_game, test

MODDESC = ET.parse(ROOT / "modDesc.xml").getroot()


@test
def moddesc_basics():
    check(MODDESC.findtext("title/en") == "Reactive Markets", "PKG-001 the English title is Reactive Markets")
    check(MODDESC.findtext("iconFilename") == "icon_ReactiveMarkets.dds", "PKG-001 the icon")
    check(MODDESC.find("multiplayer").get("supported") == "true", "PKG-001 multiplayer is supported")
    files = [f.get("filename") for f in MODDESC.find("extraSourceFiles")]
    check(files == SCRIPTS, f"PKG-001 the three scripts, the sync event first: {files}")


@test
def descriptions_state_the_shipped_numbers():
    settings = ET.parse(ROOT / "settings.xml").getroot()
    allowance = int(settings.find("allowance").get("liters"))
    lo, hi = float(settings.find("limits").get("min")), float(settings.find("limits").get("max"))
    days = int(settings.find("recovery").get("days"))
    game = new_game(load_map=False)
    extra_min, extra_max = game.rm.RANDOM_EXTRA_MIN * 100, game.rm.RANDOM_EXTRA_MAX * 100
    en = MODDESC.findtext("description/en")
    for text in (f"{allowance:,} l", f"-{round((1 - lo) * 100)}% / +{round((hi - 1) * 100)}%", "about -2%", "+1%",
                 f"+{extra_min:.1f}% to +{extra_max:.1f}%", f"about {days} in-game days"):
        check(text in en, f"PKG-002 the English description says {text}")
    de = MODDESC.findtext("description/de")
    for text in (f"{allowance:,} l".replace(",", "."), f"-{round((1 - lo) * 100)} % / +{round((hi - 1) * 100)} %",
                 "etwa -2 %", "+1 %", f"+{extra_min:.1f} % bis +{extra_max:.1f} %".replace(".", ","), f"etwa {days} Spieltagen"):
        check(text in de, f"PKG-002 the German description says {text}")


@test
def every_loaded_file_ships():
    game = new_game(load_map=False)
    paths = SCRIPTS + ["settings.xml", "gui/ReactiveMarketsFrame.xml", game.rmf.ICON_FILENAME,
                       MODDESC.findtext("iconFilename")]
    for rel in paths:
        check((ROOT / rel).is_file(), f"PKG-003 {rel} ships with the mod")
    check(game.rmf.ICON_FILENAME == "gui/rm_tabIcon.dds", "PKG-003 the tab icon is gui/rm_tabIcon.dds")


@test
def hooks_are_set_and_keep_the_game_running():
    game = new_game()
    check(game.ev("listeners[1] == ReactiveMarkets"), "PKG-010 the mod's event listener is registered")
    game.run('A = newStation("A", {[FT.WHEAT] = 0.5}); ReactiveMarkets.setHunger(A, FT.WHEAT, 1.1)')
    check(abs(game.ev("A:getEffectiveFillTypePrice(FT.WHEAT)") - 0.55) < 1e-9, "PKG-010 the price function is hooked")
    game.run("A:sellFillType(1, -10, FT.WHEAT)")
    check(game.volume("A", "WHEAT") == 10, "PKG-010 the sale function is hooked")
    game.run("FSCareerMissionInfo.saveToXMLFile(g_currentMission.missionInfo)")
    check(game.ev("savedCareers") == 1 and game.files.exists("/savegame1/reactiveMarkets.xml"),
          "PKG-010 the career save is hooked and the game's own save still runs")
    game.run("conn = newConnection(false); FSBaseMission.sendInitialClientState(g_currentMission, conn, {}, 1)")
    check(game.ev("joinedClients") == 1 and game.ev("#conn.sent") == 1,
          "PKG-010 a joining player is hooked and the game's own join still runs")
    game.run("Mission00.loadMission00Finished(g_currentMission)")
    check(game.ev("missionsFinished") == 1, "PKG-010 the end of mission loading is hooked and still runs")


@test
def without_selling_station_the_mod_is_inactive():
    game = new_game(setup="SellingStation = nil")
    check(game.logged("[ReactiveMarkets] ERROR: SellingStation not found, mod inactive") is not None,
          "PKG-011 the log says the mod is inactive")
    check(game.ev("listeners[1] == ReactiveMarkets") and game.ev("consoleCommands.rmShow") is not None,
          "PKG-011 the rest of the mod still loads and the savegame starts without a script error")
