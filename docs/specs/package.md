# Mod package (PKG)
What the mod ships and how its scripts hook into the game: modDesc.xml, the shipped files and the hooks the
scripts put on the game's classes when they load.

## modDesc
- **PKG-001** modDesc.xml has the English title "Reactive Markets", the icon `icon_ReactiveMarkets.dds`, supports
  multiplayer and loads `scripts/ReactiveMarketsSyncEvent.lua`, `scripts/ReactiveMarketsSettingsEvent.lua`,
  `scripts/ReactiveMarkets.lua` and `scripts/ReactiveMarketsFrame.lua`, in that order.
- **PKG-002** The English and German descriptions state the shipped numbers: 200,000 l allowance, -15 % / +15 %
  limits, about -2 % / +1 % per 120,000 l, a random +0.5 % to +1.5 %, about 6 in-game days to recover.
- **PKG-003** Every file the mod loads ships with it: the scripts, `settings.xml`, `gui/ReactiveMarketsFrame.xml`,
  `gui/rm_tabIcon.dds` and the icon.

## Hooks
- **PKG-010** Loading the scripts hooks the game's selling station price and sale functions, the career save, the
  join of a player and the end of mission loading, and registers the mod's event listener.
- **PKG-011** Without the game's SellingStation class the log says `ERROR: SellingStation not found, mod inactive`;
  the rest of the mod still loads without a script error.
