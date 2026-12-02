# Multiplayer (MP)
The server works out every factor; clients only receive them, so the prices every player sees are the prices the
server pays. One event, `ReactiveMarketsSyncEvent`, carries either the changes or the whole table.

## Sending
- **MP-001** The server collects every buyer and fill type whose factor or "taken lately" amount changed, and
  sends them to every client together, at most once a second (1,000 ms of update time).
- **MP-002** A player who joins gets the whole table (every buyer and fill type with a factor or an amount),
  marked as complete.
- **MP-003** A buyer the network doesn't know (no object id) is not sent.
- **MP-004** Without the game's `FSBaseMission.sendInitialClientState` the log warns that joining players see
  normal prices until the next change.

## The event
- **MP-010** The event is written as: complete (bool), the number of entries (int32), then per entry the buyer
  (node object), the fill type (`FillTypeManager.SEND_NUM_BITS` bits), the factor (float32) and the amount taken
  lately (float32).
- **MP-011** An entry whose buyer the client doesn't know is read past and skipped; the entries after it still
  arrive.
- **MP-012** A client accepts the event only from the server.

## On the client
- **MP-020** A complete table first clears the client's own factors and amounts.
- **MP-021** A received factor is stored as it is (the server already held it to the limits); a factor within
  0.0001 of 1.00 removes the entry, and an amount under 1 l removes the amount.
- **MP-022** A client's prices are the game's prices times the received factors (MKT-010), so the prices screen
  shows what the server pays.
