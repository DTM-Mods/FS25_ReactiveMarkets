# ESC page (PAGE)
The "Reactive Markets" page in the ESC menu, right after Production Chains: the crops the farm has (or all crops),
every buyer's price for the selected crop, its change from normal, the free allowance left and a graph of the last
6 in-game days, plus the settings the market runs on. Everything in the content area is drawn by the script;
prices are shown in the game's money format, amounts as `<n> l` in the game's number format.

## Adding the page
- **PAGE-001** Once the mission has loaded, on every machine except a dedicated server, the page is added to the
  ESC menu once, right after the Production Chains page, with the mod's tab icon (`gui/rm_tabIcon.dds`); the log
  says `ESC page added at position <n> (under Production Chains)`.
- **PAGE-002** Without a Production Chains page the page goes at the end and the log says so; an ESC menu that
  can't take new pages gets no page and a log line.
- **PAGE-003** The page has the header REACTIVE MARKETS and the tabs MARKET, HISTORY and SETTINGS; it opens on
  MARKET, a click on a tab shows that tab, and the page opens again on the tab last shown.
- **PAGE-004** The page header shows the mod's tab icon (`gui/rm_tabIcon.dds`, the whole 256 x 256 image).
- **PAGE-005** Every savegame gets the page, also the second one loaded in the same session: leaving a savegame
  forgets the page, and the next one adds it again unless its ESC menu already holds it (never twice) (1.4.0.4).

## Bottom bar
- **PAGE-010** The bottom bar has Back, and on MARKET and HISTORY the button SHOW ALL CROPS (the game's
  MENU_EXTRA_3 action, D on the keyboard), which switches to all crops and then reads SHOW ONLY MY CROPS; on
  SETTINGS only Back.
- **PAGE-011** Switching between my crops and all crops jumps the list to the top and reads it again at once.

## Crop list
- **PAGE-020** The list has every crop that a listed buyer pays more than 0 for and the farm has in stock; with
  all crops, every crop a listed buyer pays for. It is sorted by name.
- **PAGE-021** Buyers the game hides from its own Prices page (`hideFromPricesMenu`, such as the Logistics Hub
  depots) appear nowhere on the page.
- **PAGE-022** The headings read YOUR CROPS (ALL CROPS) and YOU HAVE; a row shows the crop's icon, its name (cut
  with "..." when too long) and the farm's stock as `<n> l`, or `-` for none. Under the list: "Only crops you have
  and can sell (no robots, no production inputs)." or, with all crops, "Every crop a buyer takes."
- **PAGE-023** The list shows 11 rows; the mouse wheel over the list scrolls it one row at a time, never past
  either end, and a scroll bar shows when there are more than 11 crops.
- **PAGE-024** A left click on a row selects that crop. The selection stays while the crop is in the list;
  otherwise the first crop is selected.
- **PAGE-025** While the page is open the list is read again at most every 2 seconds, and at once when the page
  opens.
- **PAGE-026** With no crop to show, the page says "You have nothing in stock that a buyer takes. Press the button
  on the bottom bar to show all crops." (with all crops: "No buyers found yet.").
- **PAGE-027** The selected crop's row is the game's highlight green with black text, the row under the mouse
  pointer is a lighter gray, and the other rows alternate the game's two list stripes.

## Selected crop
- **PAGE-030** The top line shows the crop's icon and name and "you have <n> l" or "you have none".
- **PAGE-031** Under it: `BEST PLACE TO SELL:  <buyer>  -  <price> / 1,000 l  (<change>)` for the buyer paying
  the most; the change only when that buyer is 0.05 % or more off normal. The buyer's name is cut to fit.
- **PAGE-032** On the right: `NORMAL PRICE TODAY:  <price>  (<n>%)`: the best buyer's price without its factor,
  and n = this month's point on the game's yearly price line as a share of the year's highest point (at most
  100). The line is the game's price history, or the seasonal factors times the base price without a history.
- **PAGE-033** Under it the advice, in the band's color: SELL NOW from 95 %, CONSIDER SELLING from 90 %, BETTER
  WAIT from 75 %, WAIT under 75 %. Without a yearly price line or a current month there is no percentage and no
  advice.

## MARKET tab
- **PAGE-040** The columns are BUYER, PRICE / 1,000 l, VS NORMAL, ALLOWANCE LEFT and the graph's span.
- **PAGE-041** Up to 8 buyers that take the crop and pay more than 0, best price first (the same price: by name),
  each with its name, its price per 1,000 l, its change from normal (`+1.2%`, `-0.6%`, or `-` under 0.05 %), the
  allowance left as a bar and as `<n> l`, and a graph of the last 6 in-game days.
- **PAGE-042** The allowance left is the allowance setting minus the liters taken lately, never below 0; the bar
  is full at the whole allowance.
- **PAGE-043** The graph's span heading says the 6 in-game days in months by the savegame's days per month:
  1 day = 6 MONTHS, 3 days = 2 MONTHS, 4 days = 1.5 MONTHS, 6 days = 1 MONTH; without a days-per-month value
  6 DAYS. It is made smaller when it doesn't fit.
- **PAGE-044** Under the table: "Prices move when one buyer takes more than its free allowance (<n> l)." and
  "Rival buyers of the same crop then pay a little more. Back to normal in about <d> in-game days.", then the key
  "NORMAL PRICE TODAY vs. the highest monthly price this year:" with the four bands: 95% or more Sell now,
  90 - 95% Consider selling, 75 - 90% Better wait, under 75% Wait.
- **PAGE-045** A buyer name that fits its column at 16:9 is shown whole at 21:9 and 32:9 too: gaps and columns
  keep their size on every screen shape (1.4.0.3).
- **PAGE-046** The best buyer's row is the game's highlight green with black text. On the other rows a price
  above normal (its price, its change and its graph) is green, one below normal red, and one at normal white with
  a gray graph. A row's graph has a middle line at the normal price and spans -R to +R from bottom to top, where R
  is the larger distance of the two price limits from 1.00 (at least 1 %; 15 % with the shipped limits), so a
  buyer at a limit reaches the graph's edge (1.4.0.4; before, always -15 % to +15 %).

## HISTORY tab
- **PAGE-050** One big graph with a line per buyer (up to 8, in the MARKET order, each in its own color), the
  span's "... ago" label (PAGE-052) on the left and "now" on the right; beside it each buyer's name and current change, and "+ <n> more" for
  the buyers past 8.
- **PAGE-051** The HISTORY graph spans -R to +R (R as in PAGE-046) plus a fifteenth of R for room; its axis has a
  line and a label (`+10%`) every 5 %, or every 10, 25, 50 or 100 % when that keeps it to 3 a side, only within
  the price limits. With the shipped limits that is -15% to +15% in 5 % steps (1.4.0.4; before, always that).
- **PAGE-052** The HISTORY graph's left label names the same span as the MARKET tab's heading (PAGE-043), in
  lower case with "ago": "6 months ago" at 1 day per month, "1.5 months ago" at 4, "1 month ago" at 6, and "6 days
  ago" without a days-per-month value (1.4.0.5; before, always "6 days ago" while MARKET said months).

## Graph history
- **PAGE-060** Every machine records, once per in-game hour, the factor of every buyer and fill type that has a
  factor or a recorded history, and keeps the last 144 hours (6 days); a history all at 1.00 is dropped.
- **PAGE-061** A graph has 145 points: the recorded hours, padded with 1.00 in front up to 144, then the factor
  right now.
- **PAGE-062** The history is not saved: after loading or joining, the graphs start flat.

## SETTINGS tab
- **PAGE-070** The SETTINGS tab shows the numbers the market runs on (on a client: the server's, MP-023),
  read-only: "Free allowance per buyer and
  crop" (`200,000 l`), "Price limits" (`-15%  to  +15%`), "Step at the buyer you sell to" (`4% of the gap per
  30,000 l`), "Step at every rival buyer" (`2% of the gap per 30,000 l`), "Back to normal after" (`about 6 in-game
  days`) and "Debug log" (`on` / `off`), then "These are read when a savegame loads, from
  modSettings/FS25_ReactiveMarkets.xml (on a server: the server's copy)."
- **PAGE-071** The SETTINGS tab has no crop list; clicks and the mouse wheel do nothing there.
- **PAGE-072** The page looks like the game's own menu pages (header, tabs, list stripes, green highlight) and
  fits the screen at 16:9, 21:9 and 32:9. [manual]
