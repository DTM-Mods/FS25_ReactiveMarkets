# Settings file (SET)
The numbers the market runs on come from `modSettings/FS25_ReactiveMarkets.xml`, a copy of the mod's own
`settings.xml` made on first start. There is no in-game editor: the player edits the copy, and it is read when a
savegame loads.

## The file
- **SET-001** When a savegame loads and `modSettings/FS25_ReactiveMarkets.xml` doesn't exist, the modSettings
  folder is created and the mod's `settings.xml` is copied there; an existing copy is never overwritten.
- **SET-002** The settings are read from that copy; when it can't be read, from the mod's `settings.xml`; when
  neither can be read, the built-in defaults stay.
- **SET-003** The file is read when a savegame loads; a change in the file takes effect at the next load.
- **SET-004** After reading, one log line names the file (or "mod defaults") and one lists the limits, the steps,
  the batch, the allowance, the recovery days and debug.

## Values
- **SET-010** `limits#min` and `limits#max` are the lowest and highest factor (built-in 0.85 and 1.15); min is
  held to 0.1 to 1.0, max to 1.0 to 3.0.
- **SET-011** `steps#seller` and `steps#rival` are the share of the gap closed per batch (built-in 0.04 and 0.02,
  held to 0 to 0.99); `steps#batchLiters` is the batch (built-in 30,000 l, at least 1).
- **SET-012** `allowance#liters` is the free allowance per buyer and fill type (built-in 200,000 l, at least 0).
- **SET-013** `recovery#days` is the time until a buyer is about 95 % back to normal (built-in 6, at least 0.1).
- **SET-014** `debug#enabled` turns the debug log on or off (built-in off).
- **SET-015** A value missing from the file keeps the built-in default.
- **SET-016** Leaving a savegame puts the built-in values back (and drops the fill type entries), so the next
  savegame reads its file on top of the built-in defaults, never on top of the last savegame's or a server's
  numbers (1.4.0.4).

## Fill types
- **SET-020** A `fillTypes/fillType` entry names a fill type: `batchLiters` above 0 gives it its own batch,
  `enabled="false"` leaves it out (its sales move nothing, MKT-022).
- **SET-021** An unknown fill type name is skipped with the log line `settings: unknown fill type '<name>' ignored`.
- **SET-022** Reading a file replaces the fill type entries of an earlier read.

## The shipped settings.xml
- **SET-030** The mod's `settings.xml` has the built-in numbers (limits 0.85 / 1.15, steps 0.04 / 0.02 per
  30,000 l, allowance 200,000 l, recovery 6 days), debug off like the built-in default (it was on up to 1.4.0.3;
  a copy made then keeps its value, SET-001), and MILK with a 20,000 l batch.
