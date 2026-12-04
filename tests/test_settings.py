"""Settings file (docs/specs/settings.md, SET): the modSettings copy, values, defaults, limits, fill types."""
import xml.etree.ElementTree as ET

from harness import ROOT, SETTINGS_PATH, Files, check, near, new_game, test

BUILT_IN = {"minHunger": 0.85, "maxHunger": 1.15, "sellerStep": 0.04, "rivalStep": 0.02, "batchLiters": 30000,
            "allowanceLiters": 200000, "recoveryDays": 6, "debug": False}


def with_settings(body):
    """A game whose modSettings copy holds `body` (inside <reactiveMarkets>)."""
    files = Files()
    files.write(SETTINGS_PATH, f"<reactiveMarkets>{body}</reactiveMarkets>")
    return new_game(files=files)


def settings(game):
    s = game.rm.settings
    return {k: s[k] for k in BUILT_IN}


@test
def first_start_copies_the_defaults():
    game = new_game(load_map=False)
    check(not game.files.exists(SETTINGS_PATH), "no copy before the savegame loads")
    game.load_map()
    check(game.files.vfs.get(SETTINGS_PATH) == (ROOT / "settings.xml").read_text(encoding="utf-8"),
          "SET-001 the mod's settings.xml is copied to modSettings/FS25_ReactiveMarkets.xml")
    check("/modSettings/" in game.files.folders, "SET-001 the modSettings folder is created")
    custom = with_settings('<allowance liters="5000"/>')
    check(custom.files.vfs[SETTINGS_PATH] == '<reactiveMarkets><allowance liters="5000"/></reactiveMarkets>',
          "SET-001 an existing copy is never overwritten")
    check(custom.rm.settings.allowanceLiters == 5000, "SET-002 the settings come from the modSettings copy")


@test
def fallback_to_mod_defaults_then_built_in():
    game = new_game(setup="copyFile = nil")  # the copy can't be made
    check(game.logged("settings loaded from mod defaults") is not None,
          "SET-002 without a readable copy the mod's settings.xml is read")
    check(game.ev("ReactiveMarkets.getBatch(FT.MILK)") == 20000, "SET-002 the mod's settings.xml values are used (MILK batch)")
    none = new_game(load_map=False, setup="copyFile = nil")
    none.run("ReactiveMarkets.MOD_DIR = '/nowhere/'")
    none.load_map()
    check(settings(none) == BUILT_IN, f"SET-002 with no file at all the built-in defaults stay: {settings(none)}")


@test
def read_when_the_savegame_loads():
    files = Files()
    files.write(SETTINGS_PATH, '<reactiveMarkets><allowance liters="5000"/></reactiveMarkets>')
    game = new_game(files=files)
    files.write(SETTINGS_PATH, '<reactiveMarkets><allowance liters="7000"/></reactiveMarkets>')
    game.start()
    game.run("ReactiveMarkets:update(16); g_messageCenter:publish(MessageType.HOUR_CHANGED)")
    check(game.rm.settings.allowanceLiters == 5000, "SET-003 a change in the file doesn't apply while playing")
    game.run("ReactiveMarkets:deleteMap()")
    game.load_map()
    check(game.rm.settings.allowanceLiters == 7000, "SET-003 the change applies at the next load")


@test
def log_lines_after_reading():
    game = new_game()
    check(game.logged("[ReactiveMarkets] settings loaded from /modSettings/FS25_ReactiveMarkets.xml") is not None,
          "SET-004 the log names the file read")
    line = game.logged("[ReactiveMarkets] limits ")
    check(line == "[ReactiveMarkets] limits 0.85-1.15, steps seller 0.04 rival 0.02 per 30000 l, allowance 200000 l, "
                  "recovery 6.0 days, debug false", f"SET-004 one line lists the values: {line}")


@test
def limits_are_held():
    game = with_settings('<limits min="0.8" max="1.2"/>')
    check(near(game.rm.settings.minHunger, 0.8) and near(game.rm.settings.maxHunger, 1.2), "SET-010 min and max are read")
    low = with_settings('<limits min="0.05" max="5"/>')
    check(low.rm.settings.minHunger == 0.1 and low.rm.settings.maxHunger == 3.0, "SET-010 min at least 0.1, max at most 3.0")
    high = with_settings('<limits min="1.2" max="0.9"/>')
    check(high.rm.settings.minHunger == 1.0 and high.rm.settings.maxHunger == 1.0, "SET-010 min at most 1.0, max at least 1.0")


@test
def steps_and_batch_are_held():
    game = with_settings('<steps seller="0.1" rival="0.05" batchLiters="10000"/>')
    s = game.rm.settings
    check(near(s.sellerStep, 0.1) and near(s.rivalStep, 0.05) and s.batchLiters == 10000, "SET-011 steps and batch are read")
    odd = with_settings('<steps seller="1.5" rival="-0.1" batchLiters="0"/>')
    s = odd.rm.settings
    check(s.sellerStep == 0.99 and s.rivalStep == 0 and s.batchLiters == 1, "SET-011 steps held to 0..0.99, batch at least 1")


@test
def allowance_is_held():
    game = with_settings('<allowance liters="50000"/>')
    game.run('A = newStation("A", {[FT.WHEAT] = 1}); B = newStation("B", {[FT.WHEAT] = 1})')
    game.sell("A", "WHEAT", 50000)
    check(game.hunger("A", "WHEAT") == 1.0, "SET-012 the allowance setting is free")
    game.sell("A", "WHEAT", 1000)
    check(game.hunger("A", "WHEAT") < 1.0, "SET-012 past the allowance setting prices move")
    neg = with_settings('<allowance liters="-5"/>')
    check(neg.rm.settings.allowanceLiters == 0, "SET-012 the allowance is at least 0")


@test
def recovery_is_held():
    game = with_settings('<recovery days="3"/>')
    check(game.rm.settings.recoveryDays == 3, "SET-013 recovery days are read")
    zero = with_settings('<recovery days="0"/>')
    check(near(zero.rm.settings.recoveryDays, 0.1), "SET-013 recovery is at least 0.1 days")


@test
def debug_switch():
    off = with_settings('<debug enabled="false"/>')
    check(off.rm.settings.debug is False, "SET-014 debug enabled=false turns the log off")
    on = with_settings('<debug enabled="true"/>')
    check(on.rm.settings.debug is True, "SET-014 debug enabled=true turns the log on")
    check(new_game(load_map=False).rm.settings.debug is False, "SET-014 built-in default: off")


@test
def missing_values_keep_the_defaults():
    game = with_settings('<limits min="0.9"/>')
    expected = dict(BUILT_IN, minHunger=0.9)
    got = settings(game)
    check(all(near(got[k], v) if isinstance(v, float) else got[k] == v for k, v in expected.items()),
          f"SET-015 a missing value keeps the built-in default: {got}")


@test
def fill_type_entries():
    game = with_settings('<fillTypes><fillType name="WHEAT" batchLiters="10000"/>'
                         '<fillType name="OAT" batchLiters="0"/>'
                         '<fillType name="BARLEY" enabled="false"/></fillTypes>')
    check(game.ev("ReactiveMarkets.getBatch(FT.WHEAT)") == 10000, "SET-020 batchLiters gives the fill type its own batch")
    check(game.ev("ReactiveMarkets.getBatch(FT.OAT)") == 30000, "SET-020 a batch of 0 is ignored")
    check(game.ev("ReactiveMarkets.isFillTypeEnabled(FT.BARLEY)") is False, "SET-020 enabled=false leaves the fill type out")
    check(game.ev("ReactiveMarkets.isFillTypeEnabled(FT.WHEAT)") is True, "SET-020 other fill types stay in")
    game.run('A = newStation("A", {[FT.BARLEY] = 1}); B = newStation("B", {[FT.BARLEY] = 1})')
    game.sell("A", "BARLEY", 900000)
    check(game.hunger("A", "BARLEY") == 1.0 and game.hunger("B", "BARLEY") == 1.0, "SET-020 its sales move nothing")


@test
def unknown_fill_type_is_skipped():
    game = with_settings('<fillTypes><fillType name="NOPE" batchLiters="10"/>'
                         '<fillType name="WHEAT" batchLiters="12000"/></fillTypes>')
    check(game.logged("[ReactiveMarkets] settings: unknown fill type 'NOPE' ignored") is not None,
          "SET-021 an unknown fill type is logged")
    check(game.ev("ReactiveMarkets.getBatch(FT.WHEAT)") == 12000, "SET-021 the entries after it are still read")


@test
def a_new_read_replaces_fill_types():
    files = Files()
    files.write(SETTINGS_PATH, '<reactiveMarkets><fillTypes><fillType name="WHEAT" batchLiters="10000"/>'
                               '<fillType name="OAT" enabled="false"/></fillTypes></reactiveMarkets>')
    game = new_game(files=files)
    files.write("/other.xml", "<reactiveMarkets/>")
    game.run("ReactiveMarkets.readSettingsFile('/other.xml')")
    check(game.ev("ReactiveMarkets.getBatch(FT.WHEAT)") == 30000 and game.ev("ReactiveMarkets.isFillTypeEnabled(FT.OAT)"),
          "SET-022 reading a file replaces the earlier fill type entries")


@test
def shipped_settings_match_the_built_in_defaults():
    root = ET.parse(ROOT / "settings.xml").getroot()
    check(root.find("limits").get("min") == "0.85" and root.find("limits").get("max") == "1.15", "SET-030 limits 0.85 / 1.15")
    steps = root.find("steps")
    check((steps.get("seller"), steps.get("rival"), steps.get("batchLiters")) == ("0.04", "0.02", "30000"),
          "SET-030 steps 0.04 / 0.02 per 30,000 l")
    check(root.find("allowance").get("liters") == "200000", "SET-030 allowance 200,000 l")
    check(root.find("recovery").get("days") == "6", "SET-030 recovery 6 days")
    check(root.find("debug").get("enabled") == "false", "SET-030 the shipped file has debug off")
    fts = {f.get("name"): f.get("batchLiters") for f in root.find("fillTypes")}
    check(fts == {"MILK": "20000"}, f"SET-030 MILK has a 20,000 l batch, nothing else: {fts}")
    built_in = settings(new_game(load_map=False))
    shipped = settings(new_game())
    check(shipped["debug"] is False and all(near(built_in[k], shipped[k]) for k in BUILT_IN),
          f"SET-030 the shipped numbers are the built-in ones: {built_in} / {shipped}")


@test
def leaving_puts_the_built_in_values_back():
    files = Files()
    files.write(SETTINGS_PATH, '<reactiveMarkets><limits min="0.8" max="1.2"/><allowance liters="5000"/><debug enabled="true"/>'
                               '<fillTypes><fillType name="WHEAT" batchLiters="10000"/><fillType name="OAT" enabled="false"/>'
                               '</fillTypes></reactiveMarkets>')
    game = new_game(files=files)
    check(settings(game) != BUILT_IN, "the first savegame runs on its own file")
    game.run("ReactiveMarkets:deleteMap()")
    check(settings(game) == BUILT_IN, f"SET-016 leaving puts the built-in values back: {settings(game)}")
    check(game.ev("ReactiveMarkets.getBatch(FT.WHEAT)") == 30000 and game.ev("ReactiveMarkets.isFillTypeEnabled(FT.OAT)"),
          "SET-016 and drops the fill type entries")
    files.write(SETTINGS_PATH, '<reactiveMarkets><recovery days="3"/></reactiveMarkets>')
    game.load_map()
    expected = dict(BUILT_IN, recoveryDays=3)
    check(settings(game) == expected, f"SET-016 the next savegame reads its file on top of the built-in values: {settings(game)}")
    client = new_game(server=False)
    client.run("ReactiveMarkets.applyServerSettings({allowanceLiters = 1000, maxHunger = 1.5}, true); ReactiveMarkets:deleteMap()")
    check(settings(client) == BUILT_IN, f"SET-016 a server's numbers don't carry over either: {settings(client)}")
