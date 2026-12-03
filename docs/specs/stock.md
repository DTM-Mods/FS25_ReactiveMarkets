# Farm stock (STOCK)
The page's "you have" amounts: only what the player's farm can load out and sell. It is read on the player's own
machine for the farm the player is in.

## What counts
- **STOCK-001** Own silos and silo extensions count with everything in them.
- **STOCK-002** Own production points count with their outputs only, not their inputs.
- **STOCK-003** Own animal pens count with their storage (milk, slurry, manure ...), except straw, water and animal
  food.
- **STOCK-004** Own vehicles, trailers and pallets count with the content of every fill unit, except the fuel of a
  motorized vehicle (diesel, DEF, air, electric charge, methane) and empty units.
- **STOCK-005** Own bales count with their fill type and amount.
- **STOCK-006** The page shows the stock of the farm the local player is in (the mission's farm id); "own" in
  STOCK-001 to STOCK-005 means owned by that farm.

## What doesn't
- **STOCK-010** Other farms' placeables, vehicles and bales don't count, nor do placeables from FS25_PalletDepot
  (the Logistics Hub depots).
- **STOCK-011** Amounts of 0.5 l or less are left out; the same fill type in several places adds up.
- **STOCK-012** Without a mission or a farm the stock is empty.
