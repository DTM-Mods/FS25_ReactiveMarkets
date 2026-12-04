-- Reactive Markets (PropaineX): server -> client copy of the server's settings, sent to a player who joins.
-- Only the server works out prices, but a client's ESC page shows the settings (SETTINGS tab, allowance bars,
-- graph ranges): with this it shows the server's numbers, not the ones in the client's own settings file.
-- The fill type entries are not sent: only the server uses them.

ReactiveMarketsSettingsEvent = {}
local ReactiveMarketsSettingsEvent_mt = Class(ReactiveMarketsSettingsEvent, Event)
InitEventClass(ReactiveMarketsSettingsEvent, "ReactiveMarketsSettingsEvent")

-- the numbers sent, in stream order (float32 each), followed by debug (bool)
ReactiveMarketsSettingsEvent.FIELDS = { "minHunger", "maxHunger", "sellerStep", "rivalStep", "batchLiters",
    "allowanceLiters", "recoveryDays" }

function ReactiveMarketsSettingsEvent.emptyNew()
    return Event.new(ReactiveMarketsSettingsEvent_mt)
end

-- settings = ReactiveMarkets.settings on the server
function ReactiveMarketsSettingsEvent.new(settings)
    local self = ReactiveMarketsSettingsEvent.emptyNew()
    self.values = {}
    for _, name in ipairs(ReactiveMarketsSettingsEvent.FIELDS) do
        self.values[name] = settings[name] or 0
    end
    self.debug = settings.debug == true
    return self
end

function ReactiveMarketsSettingsEvent:writeStream(streamId, connection)
    for _, name in ipairs(ReactiveMarketsSettingsEvent.FIELDS) do
        streamWriteFloat32(streamId, self.values[name])
    end
    streamWriteBool(streamId, self.debug)
end

function ReactiveMarketsSettingsEvent:readStream(streamId, connection)
    self.values = {}
    for _, name in ipairs(ReactiveMarketsSettingsEvent.FIELDS) do
        self.values[name] = streamReadFloat32(streamId)
    end
    self.debug = streamReadBool(streamId)
    self:run(connection)
end

function ReactiveMarketsSettingsEvent:run(connection)
    -- only clients accept this, and only from the server
    if connection:getIsServer() and ReactiveMarkets ~= nil then
        ReactiveMarkets.applyServerSettings(self.values, self.debug)
    end
end
