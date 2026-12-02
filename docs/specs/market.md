# Price reaction (MKT)
Every buyer keeps a hidden price factor per fill type (1.00 = the game's own price). Selling past a buyer's free
allowance lowers that buyer's factor and raises the factor of every rival buyer of the same fill type; factors and
allowances drift back to normal every in-game hour. The numbers below are the defaults of the shipped
`settings.xml` (see SET).

## Buyers
- **MKT-001** A buyer is any selling station that has accepted fill types and a price function
  (`getEffectiveFillTypePrice`), whoever owns it (map, player, production); anything else is never a buyer.
- **MKT-002** Stations of placeables from FS25_PalletDepot (the Logistics Hub depots) are never a buyer and never a
  rival: selling there moves no factor.
- **MKT-003** The buyers are the economy manager's selling stations, the storage system's selling and unloading
  stations (as a list or as table keys), and every station the game has asked a price of or sold at since the
  map loaded; each station counts once.

## Prices
- **MKT-010** The price the game shows and pays at a buyer is the game's own price (seasons and great demand
  included) times that buyer's factor for the fill type; a buyer without a factor pays the game's price.
- **MKT-011** A price of zero or less, or a price that isn't a number, is passed on unchanged.
- **MKT-012** A sale is paid at the price before the sale; the factors react after it, and the game's sale result
  is passed back unchanged.
- **MKT-013** Only the server reacts to a sale; a sale on a client moves no factor and no allowance. The amount
  counts without its sign (the game passes negative fill deltas).

## Allowance
- **MKT-020** Each buyer takes 200,000 l of each fill type for free: liters inside the free allowance move no
  factor.
- **MKT-021** Every liter sold counts as "taken lately" at that buyer; only the part of a sale past the free
  allowance moves factors (a sale that crosses the allowance moves them by the part past it).
- **MKT-022** A sale of 0 l, a sale of a fill type the settings leave out, and a sale at a station that is not a
  buyer change nothing, not even the allowance.

## Steps and limits
- **MKT-030** Past the allowance, every batch of 30,000 l (the fill type's own batch when the settings give one)
  closes 4 % of the gap between the selling buyer's factor and the lower limit 0.85.
- **MKT-031** With the same batches every other buyer that takes the fill type closes 2 % of the gap between its
  factor and the upper limit 1.15.
- **MKT-032** Part batches count in proportion, so one 120,000 l load and the same amount in many small chunks
  give the same factors.
- **MKT-033** A factor never leaves the limits (0.85 to 1.15 by default); the steps get smaller near a limit.
- **MKT-034** With the defaults, 120,000 l past the allowance lowers the buyer by about 2.3 % and raises every
  rival by about 1.2 % (the README's "about -2 % / +1 % per 120,000 l").

## Random climb
- **MKT-040** A load is finished when no part of it arrived for 3 seconds of game time. Once per finished load
  that went past the allowance, every rival buyer of that fill type with a price above zero gets an extra random
  +0.005 to +0.015 on its factor (+0.5 % to +1.5 %), never past the upper limit.
- **MKT-041** The rival paying the most at that moment gets no extra, and neither does the buyer sold to.
- **MKT-042** A load that stayed inside the free allowance gives no random climb.

## Recovery
- **MKT-050** Every in-game hour the server moves each factor and each "taken lately" amount back toward normal,
  by the same share each hour, so that after 6 in-game days (the recovery setting) 95 % of the difference is gone.
- **MKT-051** A factor within 0.0005 of 1.00 after an hour's recovery is back to exactly normal, and a "taken
  lately" amount under 1 l is gone.
- **MKT-052** Only the server recovers factors; a client's factors change only by what the server sends (MP).

## Debug log
- **MKT-060** With debug on, every finished unload (no new part for 3 s) writes one line to log.txt: liters sold,
  fill type, buyer, liters over the allowance, liters taken lately, the factor before and after, and the number
  of rivals with their average factor.
- **MKT-061** With debug on, every random climb writes one line with the buyer sold to, the number of rivals that
  climbed and the top buyer left out.
- **MKT-062** With debug off, sales write nothing to the log.
