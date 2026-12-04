# Savegame (SAVE)
The factors and the "taken lately" amounts are saved in the mod's own file `reactiveMarkets.xml` in the savegame
folder, written by the server whenever the game saves and read back once when the savegame has started.

## Saving
- **SAVE-001** When the game saves, the server writes `reactiveMarkets.xml` into the savegame folder with one
  `entry` per buyer and fill type that has a factor or a "taken lately" amount: `station` key, `fillType` name,
  `factor` and `volume` (liters taken lately, 0 when none).
- **SAVE-002** A buyer's key is the unique id of the placeable it belongs to; a second, third ... station of the
  same placeable gets `#2`, `#3` ...; a station without a placeable is keyed `name_<station name>`.
- **SAVE-005** The stations of one placeable get their keys in a fixed order, whatever order the game lists them
  in: by the position of the station's root node (x, then z, then y, to the centimeter), then by name, then by the
  names of the fill types it takes. So `#2` is the same station after every reload. The keys keep their form, so
  older savegames still load; a placeable with several stations may swap their factors one last time on the
  first load with 1.4.0.4.
- **SAVE-003** Clients write no file.
- **SAVE-004** With debug on, saving logs `saved <n> factors`.

## Loading
- **SAVE-010** The file is read once, on the server, as soon as the mission has started; a client reads nothing.
- **SAVE-011** An entry is restored when its buyer key and fill type are known and the buyer takes that fill type:
  its factor (held to the current limits; within 0.0005 of 1.00 it is normal) and its volume when 1 l or more.
  Other entries are skipped, and the log says `loaded <n> factors (<m> skipped)`.
- **SAVE-012** Without the file (a new savegame) every buyer starts at normal with its full allowance.
- **SAVE-013** When the mission has started the server logs `found <n> buyers at start (more are added as the game
  asks their prices)`, with or without a file.

## Leaving
- **SAVE-020** Leaving the savegame clears every factor, allowance, graph history, pending sync and unload, so
  the next savegame starts clean and reads its own file again.
