# Console commands (CMD)
Two console commands for checking and resetting the market: `rmShow` and `rmReset`.

## Commands
- **CMD-001** `rmShow` and `rmReset` are added to the console when a savegame loads, with a short description
  each, and removed when leaving it.
- **CMD-002** `rmShow` without a fill type prints one line per buyer and fill type whose factor isn't 1.00: fill
  type name, buyer name, the factor with 3 decimals and the price per 1000 l; the lines are sorted. It answers
  `<n> entries (only changed factors; add a fill type to see all)`.
- **CMD-003** `rmShow <fillType>` (upper or lower case) prints every buyer of that fill type, changed or not, and
  answers `<n> entries (all buyers)`.
- **CMD-004** `rmShow` with an unknown fill type answers `Unknown fill type: <name>` and prints nothing else.
- **CMD-005** `rmReset` on the server or host clears every factor, allowance and pending change, sends an empty
  complete table so every client is reset too, and answers `All buyer factors reset to 1.00 and allowances
  refilled`.
- **CMD-006** `rmReset` on a client answers `rmReset only works on the server / host` and changes nothing.
- **CMD-007** `rmReset` on the server or host also drops the loads still waiting to be finished (MKT-040), so no
  random climb lands on the reset prices a few seconds later, and the debug sale lines still waiting to be
  written (MKT-060) (1.4.0.5; before, a load sold just before the reset still gave its rivals a random climb).
