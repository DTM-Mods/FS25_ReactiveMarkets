# Multiplayer (MP)
The server works out every factor; clients only receive them, so the prices every player sees are the prices the
server pays. One event, `ReactiveMarketsSyncEvent`, carries either the changes or the whole table; a second one,
`ReactiveMarketsSettingsEvent`, gives a joining player the server's settings.

## Sending
- **MP-001** The server collects every buyer and fill type whose factor or "taken lately" amount changed, and
  sends them to every client together, at most once a second (1,000 ms of update time).
- **MP-002** A player who joins gets the whole table (every buyer and fill type with a factor or an amount),
  marked as complete.
- **MP-003** A buyer the network doesn't know (no object id) is not sent.
- **MP-004** Without the game's `FSBaseMission.sendInitialClientState` the log warns that joining players see
  normal prices until the next change.
- **MP-005** A player who joins also gets the server's settings, after the table: the limits, the steps, the
  batch, the allowance, the recovery days and debug. The fill type entries are not sent (only the server uses
  them) (1.4.0.4).

## The event
- **MP-010** The event is written as: complete (bool), the number of entries (int32), then per entry the buyer
  (node object), the fill type (`FillTypeManager.SEND_NUM_BITS` bits), the factor (float32) and the amount taken
  lately (float32).
- **MP-011** An entry whose buyer the client doesn't know is read past and skipped; the entries after it still
  arrive.
- **MP-012** A client accepts the event only from the server.
- **MP-013** The settings event is written as: min and max limit, seller and rival step, batch, allowance and
  recovery days (float32 each, in that order), then debug (bool). A client accepts it only from the server.

## On the client
- **MP-020** A complete table first clears the client's own factors and amounts.
- **MP-021** A received factor is stored as it is (the server already held it to the limits); a factor within
  0.0001 of 1.00 removes the entry, and an amount under 1 l removes the amount.
- **MP-022** A client's prices are the game's prices times the received factors (MKT-010), so the prices screen
  shows what the server pays.
- **MP-023** A client uses the server's settings in place of its own settings file's, so its ESC page shows the
  server's numbers: the SETTINGS tab (PAGE-070), the allowance left and its bar (PAGE-042) and the graph ranges
  (PAGE-046, PAGE-050). The log says `settings received from the server` and lists them like SET-004.
