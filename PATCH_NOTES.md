# Reactive Markets - patch notes

## 1.4.0.5

- Fixed: `rmReset` left a load sold just before the reset waiting for its random price climb, so a few seconds later the rival buyers' prices rose again. The reset now cancels it.
- Fixed: the HISTORY tab's graph said "6 days ago" while the MARKET tab showed the same span in months. Both now use months (by the savegame's days per month), e.g. "6 months ago" at 1 day per month.

## 1.4.0.4

- Fixed: the shipped settings had the debug log on, so the log got a line for every sale and every random price climb. It is off now. A settings copy made by an earlier version keeps its value: set `<debug enabled="false"/>` in modSettings/FS25_ReactiveMarkets.xml (on a server: the server's copy), or delete that file to get the new default.
- Fixed: in multiplayer the ESC page's SETTINGS tab and allowance bars used the player's own settings file. A player who joins now gets the server's settings, so the page shows the numbers the server's market runs on.
- Fixed: the graphs on the MARKET and HISTORY tabs always spanned -15% to +15%. They now follow the price limits in the settings, and the HISTORY axis labels match them.
- Fixed: after leaving a savegame and loading another one in the same session, the Reactive Markets page could be missing from the ESC menu.
- Fixed: when one building has several selling points, their prices could swap after a reload. Each one now keeps its own; older savegames still load (such a building may swap one last time on the first load).

## 1.4.0.3

- ESC page: buyer names were cut to one letter ("G...", "P...") on ultrawide screens. Gaps and columns now keep the same size on every screen shape (16:9, 21:9, 32:9).

## 1.4.0.2

- Passes the GIANTS TestRunner: changelog added to the English and German descriptions, duplicate German title removed.

## 1.4.0.1

First test build. Buyers now react to each other:

- Selling at a buyer lowers its price a little, and every other buyer of that crop raises its price a little to win your next load.
- Each buyer takes 200,000 l of a crop before its price starts to move. That allowance refills over a few days.
- After each load past the allowance, the other buyers (except the one paying most) get a small random extra, so they overtake each other in a random order.
- Limits of -15% / +15%. Prices drift back to normal over about 6 in-game days.
- New page in the ESC menu, under Production Chains: the crops you have in stock, every buyer's price, the free allowance left, a 6-month graph and sell advice (sell now / consider selling / better wait / wait).
- Multiplayer: the server works out the prices and sends them to every player. Saved with the savegame.
- Do not use together with other price mods (Market Dynamics, Dynamic Market, Volatile Economy, Supply And Demand).
