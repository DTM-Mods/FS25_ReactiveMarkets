"""A small stand-in for Farming Simulator 25, enough to run the mod's real scripts offline.

The four shipped scripts (scripts/*.lua, in the modDesc order) are loaded unchanged into Lua 5.1 (the lupa package)
on top of stubs for the engine globals they touch: selling stations, the mission, XML files, network streams,
text and rectangle drawing. Files the scripts read or write (modSettings, the savegame) live in memory; only the
mod's own files (settings.xml) are read from the repository.

Tests use `test` to register themselves, `check` to assert, and `new_game()` for a fresh game with the mod loaded.
"""
import os
import pathlib
import re
import struct
import xml.etree.ElementTree as ET

try:
    import lupa.lua51 as lupa_lua  # lupa 2.x ships several Lua versions; the game runs 5.1
except ImportError:  # pragma: no cover - older lupa with one embedded Lua
    import lupa as lupa_lua

ROOT = pathlib.Path(__file__).resolve().parent.parent
MOD_DIR = ROOT.as_posix() + "/"
SCRIPTS = ["scripts/ReactiveMarketsSyncEvent.lua", "scripts/ReactiveMarketsSettingsEvent.lua", "scripts/ReactiveMarkets.lua",
           "scripts/ReactiveMarketsFrame.lua"]
SETTINGS_PATH = "/modSettings/FS25_ReactiveMarkets.xml"
SAVEGAME_DIR = "/savegame1"

# GIANTS Lua has `continue`, Lua 5.1 doesn't: the copy the tests load turns it into an empty `do end`, the way
# DTM-Mods/.github ci/fs25_mod.py does in its Lua check. The shipped files are never changed.
CONTINUE_RE = re.compile(r"(?<![\w.:'\"])continue(?![\w])")

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def near(a, b, tol=1e-6):
    return a is not None and b is not None and abs(a - b) <= tol


# ---------------------------------------------------------------------------------------------------------------
# Files: an in-memory file system for modSettings and the savegame, XML in GIANTS' path syntax
# ---------------------------------------------------------------------------------------------------------------

class Files:
    def __init__(self):
        self.vfs = {}          # path -> text
        self.folders = []
        self.handles = {}      # handle -> [path, root element]
        self.next_handle = 1

    def exists(self, path):
        if path in self.vfs:
            return True
        return path.startswith(MOD_DIR) and os.path.isfile(path)

    def read(self, path):
        if path in self.vfs:
            return self.vfs[path]
        return pathlib.Path(path).read_text(encoding="utf-8")

    def write(self, path, text):
        self.vfs[path] = text

    def xml(self, path):
        return ET.fromstring(self.read(path))

    # engine functions -----------------------------------------------------------------------------------------
    def fileExists(self, path):
        return path is not None and self.exists(path)

    def createFolder(self, path):
        self.folders.append(path)

    def copyFile(self, src, dst, overwrite):
        if overwrite or dst not in self.vfs:
            self.vfs[dst] = self.read(src)

    def _new_handle(self, path, root):
        h = self.next_handle
        self.next_handle += 1
        self.handles[h] = [path, root]
        return h

    def loadXMLFile(self, name, path):
        if not self.exists(path):
            return 0
        return self._new_handle(path, ET.fromstring(self.read(path)))

    def createXMLFile(self, name, path, root_name):
        return self._new_handle(path, ET.Element(root_name))

    def _node(self, handle, key, create=False):
        root = self.handles[int(handle)][1]
        path, _, attr = key.partition("#")
        parts = path.split(".")
        if parts[0] != root.tag:
            return None, attr
        node = root
        for part in parts[1:]:
            m = re.fullmatch(r"(\w+)(?:\((\d+)\))?", part)
            name, idx = m.group(1), int(m.group(2) or 0)
            children = [c for c in node if c.tag == name]
            while create and len(children) <= idx:
                child = ET.SubElement(node, name)
                children.append(child)
            if idx >= len(children):
                return None, attr
            node = children[idx]
        return node, attr

    def _get(self, handle, key):
        node, attr = self._node(handle, key)
        if node is None:
            return None
        return node.get(attr) if attr else node.text

    def getXMLString(self, handle, key):
        return self._get(handle, key)

    def getXMLFloat(self, handle, key):
        v = self._get(handle, key)
        return float(v) if v is not None else None

    def getXMLInt(self, handle, key):
        v = self._get(handle, key)
        return int(v) if v is not None else None

    def getXMLBool(self, handle, key):
        v = self._get(handle, key)
        return None if v is None else v.strip().lower() == "true"

    def hasXMLProperty(self, handle, key):
        node, attr = self._node(handle, key)
        return node is not None and (not attr or node.get(attr) is not None)

    def setXMLString(self, handle, key, value):
        node, attr = self._node(handle, key, create=True)
        node.set(attr, str(value))

    def setXMLFloat(self, handle, key, value):
        node, attr = self._node(handle, key, create=True)
        node.set(attr, repr(float(value)))

    def saveXMLFile(self, handle):
        path, root = self.handles[int(handle)]
        self.vfs[path] = ET.tostring(root, encoding="unicode")

    def delete(self, handle):
        self.handles.pop(int(handle), None)


# ---------------------------------------------------------------------------------------------------------------
# Network streams: a shared Python list per stream id, typed, so a reader that reads in another order fails
# ---------------------------------------------------------------------------------------------------------------

STREAMS = {}


def _f32(v):
    return struct.unpack("<f", struct.pack("<f", float(v)))[0]


def _writer(kind, convert=lambda v: v):
    def write(sid, value, *extra):
        STREAMS.setdefault(int(sid), []).append((kind, convert(value)) + tuple(extra))
    return write


def _reader(kind):
    def read(sid, *extra):
        items = STREAMS[int(sid)]
        if not items:
            raise AssertionError(f"stream {sid}: read {kind} past the end")
        item = items.pop(0)
        if item[0] != kind or tuple(item[2:]) != tuple(extra):
            raise AssertionError(f"stream {sid}: read {kind}{extra} but {item} was written")
        return item[1]
    return read


STREAM_FUNCS = {
    "streamWriteBool": _writer("bool", bool), "streamReadBool": _reader("bool"),
    "streamWriteInt32": _writer("int32", int), "streamReadInt32": _reader("int32"),
    "streamWriteUIntN": _writer("uintN", int), "streamReadUIntN": _reader("uintN"),
    "streamWriteFloat32": _writer("float32", _f32), "streamReadFloat32": _reader("float32"),
    "streamWriteNodeId": _writer("node"), "streamReadNodeId": _reader("node"),
}


# ---------------------------------------------------------------------------------------------------------------
# The game, as far as the scripts use it
# ---------------------------------------------------------------------------------------------------------------

GAME = r"""
logs = {}
function print(s) logs[#logs + 1] = tostring(s) end
function logged(pattern)
    for _, l in ipairs(logs) do if string.find(l, pattern, 1, true) then return l end end
    return nil
end

g_currentModName = "FS25_ReactiveMarkets"
g_modSettingsDirectory = "/modSettings/"
g_time = 0
g_screenAspectRatio = 16 / 9
isServer = true

Utils = {
    overwrittenFunction = function(old, new) return function(self, ...) return new(self, old, ...) end end,
    appendedFunction = function(old, new)
        return function(...) if old ~= nil then old(...) end return new(...) end
    end,
}

-- classes and events
function Class(members, baseClass)
    members = members or {}
    if baseClass ~= nil then setmetatable(members, {__index = baseClass}) end
    members.superClass = function() return baseClass end
    return {__index = members}
end
Event = {new = function(mt) return setmetatable({}, mt) end}
function InitEventClass(cls, name) cls.eventName = name end

-- the game's classes the mod hooks
SellingStation = {}
function SellingStation.getEffectiveFillTypePrice(self, ft) return self.prices[ft] or 0 end
function SellingStation.sellFillType(self, farmId, fillDelta, ft, toolType)
    local price = self:getEffectiveFillTypePrice(ft)
    local paid = math.abs(fillDelta) * price
    self.paid = (self.paid or 0) + paid
    return paid, "gameResult"
end
savedCareers = 0
FSCareerMissionInfo = {saveToXMLFile = function(self) savedCareers = savedCareers + 1 end}
joinedClients = 0
FSBaseMission = {sendInitialClientState = function(self, connection, user, farm) joinedClients = joinedClients + 1 end}
missionsFinished = 0
Mission00 = {loadMission00Finished = function(self) missionsFinished = missionsFinished + 1 end}
listeners = {}
function addModEventListener(l) listeners[#listeners + 1] = l end
consoleCommands = {}
function addConsoleCommand(name, description, functionName, target)
    consoleCommands[name] = {description = description, functionName = functionName, target = target}
end
function removeConsoleCommand(name) consoleCommands[name] = nil end
function runConsole(name, ...)
    local c = consoleCommands[name]
    return c.target[c.functionName](c.target, ...)
end
MessageType = {HOUR_CHANGED = "HOUR_CHANGED"}
g_messageCenter = {subs = {}}
function g_messageCenter:subscribe(t, fn, target) self.subs[#self.subs + 1] = {t = t, fn = fn, target = target} end
function g_messageCenter:unsubscribeAll(target)
    local keep = {}
    for _, s in ipairs(self.subs) do if s.target ~= target then keep[#keep + 1] = s end end
    self.subs = keep
end
function g_messageCenter:publish(t)
    for _, s in ipairs(self.subs) do if s.t == t then s.fn(s.target) end end
end

-- fill types
FillType = {UNKNOWN = 0}
FillTypeManager = {SEND_NUM_BITS = 8}
FILL_TYPES, FT = {}, {}
local names = {"WHEAT", "BARLEY", "MILK", "DIESEL", "DEF", "AIR", "ELECTRICCHARGE", "METHANE", "STRAW", "WATER",
    "CANOLA", "FORAGE", "SLURRY", "MANURE", "OAT", "SOYBEAN", "SUNFLOWER", "POTATO", "SUGARBEET", "GRASS_WINDROW",
    "HAY", "SILAGE", "WOODCHIPS", "FLOUR"}
for i, name in ipairs(names) do
    local title = string.upper(string.sub(name, 1, 1)) .. string.lower(string.sub(name, 2))
    FILL_TYPES[i] = {index = i, name = name, title = title, pricePerLiter = 1,
        hudOverlayFilename = "icons/" .. string.lower(name) .. ".dds"}
    FT[name] = i
end
g_fillTypeManager = {}
function g_fillTypeManager:getFillTypeIndexByName(name) return FT[name] end
function g_fillTypeManager:getFillTypeNameByIndex(i) local f = FILL_TYPES[i] return f ~= nil and f.name or nil end
function g_fillTypeManager:getFillTypeByIndex(i) return FILL_TYPES[i] end

-- the mission
g_currentMission = {
    isMissionStarted = false,
    missionInfo = {savegameDirectory = "/savegame1"},
    environment = {currentPeriod = 1, daysPerPeriod = 1},
    economyManager = {},
    storageSystem = {unloadingStations = {}},
    placeableSystem = {placeables = {}},
    vehicleSystem = {vehicles = {}},
    itemSystem = {itemsToSave = {}},
    farmId = 1,
}
function g_currentMission:getIsServer() return isServer end
function g_currentMission:getFarmId() return self.farmId end

-- network
broadcasts, sent = {}, {}
g_server = {broadcastEvent = function(self, event) broadcasts[#broadcasts + 1] = event end}
netObjects, nextNetId = {}, 1
NetworkUtil = {
    getObjectId = function(object) return object.netId end,
    writeNodeObject = function(streamId, object) streamWriteNodeId(streamId, object.netId) end,
    readNodeObject = function(streamId) return netObjects[streamReadNodeId(streamId)] end,
}
function newConnection(isServer)
    return {sent = {}, getIsServer = function(self) return isServer end,
        sendEvent = function(self, event) self.sent[#self.sent + 1] = event end}
end

-- selling stations: prices are per liter; a station takes every fill type it has a price for (0 included)
function newStation(name, prices, opts)
    opts = opts or {}
    local s = setmetatable({name = name, prices = prices, acceptedFillTypes = {}}, {__index = SellingStation})
    for ft, _ in pairs(prices) do s.acceptedFillTypes[ft] = true end
    s.owningPlaceable = opts.placeable
    s.hideFromPricesMenu = opts.hidden
    if not opts.noNet then
        s.netId = opts.netId or nextNetId
        nextNetId = math.max(nextNetId, s.netId) + 1
        netObjects[s.netId] = s
    end
    function s:getName() return self.name end
    if not opts.unlisted then
        local list = g_currentMission.storageSystem.unloadingStations
        list[#list + 1] = s
    end
    return s
end
function newPlaceable(uniqueId, opts)
    opts = opts or {}
    local p = {uniqueId = uniqueId, customEnvironment = opts.mod, farmId = opts.farmId or 1}
    function p:getUniqueId() return self.uniqueId end
    function p:getOwnerFarmId() return self.farmId end
    return p
end

-- GUI and drawing
InputAction = {MENU_BACK = "MENU_BACK", MENU_EXTRA_3 = "MENU_EXTRA_3"}
Input = {MOUSE_BUTTON_LEFT = 1, MOUSE_BUTTON_WHEEL_UP = 4, MOUSE_BUTTON_WHEEL_DOWN = 5}
RenderText = {ALIGN_LEFT = 0, ALIGN_CENTER = 1, ALIGN_RIGHT = 2, VERTICAL_ALIGN_MIDDLE = 1, VERTICAL_ALIGN_BASELINE = 0}
rects, texts, icons = {}, {}, {}
local cur = {color = {1, 1, 1, 1}, align = 0, bold = false}
function drawFilledRect(x, y, w, h, r, g, b, a) rects[#rects + 1] = {x = x, y = y, w = w, h = h, r = r, g = g, b = b, a = a} end
function setTextBold(b) cur.bold = b end
function setTextColor(r, g, b, a) cur.color = {r, g, b, a} end
function setTextAlignment(a) cur.align = a end
function setTextVerticalAlignment(a) end
function renderText(x, y, size, str)
    texts[#texts + 1] = {x = x, y = y, size = size, str = str, color = cur.color, align = cur.align, bold = cur.bold}
end
-- a glyph is half as wide as high; x is a share of the screen width, sizes a share of its height
function getTextWidth(size, str) return #str * size * 0.5 / g_screenAspectRatio end
function clearDrawn() rects, texts, icons = {}, {}, {} end
function drawnText(pattern)
    for _, t in ipairs(texts) do if string.find(t.str, pattern, 1, true) then return t end end
    return nil
end
function drawnTexts()
    local out = {}
    for _, t in ipairs(texts) do out[#out + 1] = t.str end
    return out
end
Overlay = {new = function(filename, x, y, w, h)
    local o = {filename = filename}
    function o:setPosition(x, y) self.x, self.y = x, y end
    function o:setDimension(w, h) self.w, self.h = w, h end
    function o:render() icons[#icons + 1] = self.filename end
    return o
end}
GuiUtils = {getUVs = function(p, s) return {p[1] / s[1], p[2] / s[2], p[3] / s[1], p[4] / s[2]} end}
g_i18n = {}
function g_i18n:formatNumber(v, precision)
    local s = string.format("%d", math.floor(v + 0.5))
    local out = s
    while true do
        local k
        out, k = string.gsub(out, "^(-?%d+)(%d%d%d)", "%1,%2")
        if k == 0 then break end
    end
    return out
end
function g_i18n:formatMoney(v, precision, withCurrency, prefix) return "$" .. self:formatNumber(v, 0) end

TabbedMenuFrameElement = {}
function TabbedMenuFrameElement.new(target, mt) return setmetatable({visible = true, opened = 0}, mt) end
function TabbedMenuFrameElement:onFrameOpen() self.opened = self.opened + 1 end
function TabbedMenuFrameElement:draw() end
function TabbedMenuFrameElement:mouseEvent(posX, posY, isDown, isUp, button, eventUsed) return false end
function TabbedMenuFrameElement:getIsVisible() return self.visible end
function TabbedMenuFrameElement:setMenuButtonInfo(buttons) self.menuButtons = buttons end
function TabbedMenuFrameElement:setMenuButtonInfoDirty() end
function newTabButton()
    return {selected = false, setSelected = function(self, s) self.selected = s end}
end

InGameMenu = {}
InGameMenuProductionFrame = {}
Bale = {}
function isa(object, class) return object.class == class end
"""


class Game:
    """One machine (server or client) with the mod loaded."""

    def __init__(self, lua, files):
        self.lua = lua
        self.files = files
        self.g = lua.globals()
        self.rm = self.g.ReactiveMarkets
        self.rmf = self.g.ReactiveMarketsFrame

    def run(self, code):
        return self.lua.execute(code)

    def ev(self, expr):
        return self.lua.eval(expr)

    def logs(self):
        return list(self.ev("logs").values())

    def logged(self, text):
        return self.g.logged(text)

    def load_map(self):
        self.run("ReactiveMarkets:loadMap('map')")

    def start(self):
        """The mission starts: the first update loads the savegame file on the server."""
        self.run("g_currentMission.isMissionStarted = true; ReactiveMarkets:update(16)")

    def hunger(self, station, ft):
        return self.ev(f"ReactiveMarkets.getHunger({station}, FT.{ft})")

    def volume(self, station, ft):
        return self.ev(f"(ReactiveMarkets.volume[{station}] or {{}})[FT.{ft}] or 0")

    def sell(self, station, ft, liters, farm=1):
        return self.ev(f"{{{station}:sellFillType({farm}, -({liters}), FT.{ft})}}")


def load_script(lua, rel):
    src = (ROOT / rel).read_text(encoding="utf-8")
    src = CONTINUE_RE.sub("do end", src)
    run = lua.eval("function(src, name) local fn, err = loadstring(src, name) if fn == nil then error(err, 0) end fn() end")
    run(src, "@" + rel)


def new_game(server=True, load_map=True, aspect=None, setup=None, files=None):
    """A fresh game with the mod loaded. `setup` is Lua run after the stubs and before the mod's scripts."""
    files = files if files is not None else Files()
    lua = lupa_lua.LuaRuntime(unpack_returned_tuples=True)
    g = lua.globals()
    for name in ("fileExists", "createFolder", "copyFile", "loadXMLFile", "createXMLFile", "getXMLString",
                 "getXMLFloat", "getXMLInt", "getXMLBool", "hasXMLProperty", "setXMLString", "setXMLFloat",
                 "saveXMLFile", "delete"):
        g[name] = getattr(files, name)
    for name, fn in STREAM_FUNCS.items():
        g[name] = fn
    lua.execute(GAME)
    g.g_currentModDirectory = MOD_DIR
    g.isServer = server
    if aspect is not None:
        g.g_screenAspectRatio = aspect
    if setup:
        lua.execute(setup)
    for rel in SCRIPTS:
        load_script(lua, rel)
    game = Game(lua, files)
    if load_map:
        game.load_map()
    return game
