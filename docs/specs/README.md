# Specs

What Reactive Markets must do, as numbered requirements. The offline tests in `tests/` name the IDs they check
(`python tests/run_all.py`); `spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github,
`ci/README.md`, section "Specs"), and the CI build runs it with `spec-check: strict`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**MKT-012**~~ Retired in 1.5.0.0, replaced by MKT-031.`); its number is never used again.

| File | Area | IDs |
|------|------|-----|
| [market.md](market.md) | Price reaction: buyers, allowance, steps, limits, random climb, recovery, debug log | `MKT-` |
| [settings.md](settings.md) | The settings file in modSettings, its values, defaults and limits | `SET-` |
| [savegame.md](savegame.md) | What is saved with the savegame and read back | `SAVE-` |
| [multiplayer.md](multiplayer.md) | Server to client sync of the factors and the settings | `MP-` |
| [console.md](console.md) | The console commands `rmShow` and `rmReset` | `CMD-` |
| [page.md](page.md) | The Reactive Markets page in the ESC menu | `PAGE-` |
| [stock.md](stock.md) | What counts as the farm's stock on the page | `STOCK-` |
| [package.md](package.md) | modDesc, shipped files, loading the scripts | `PKG-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, liter; cover crop, not `catch crop`):
the spec check reports British spellings and terms.
