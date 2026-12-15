# HERMES: what must be verified on the PC (NinjaTrader 8 + Tradovate SIM account only)

Nothing here can be proven in the cloud: NinjaTrader's ATI and the broker decide these behaviours. Run on a **Sim101 / Tradovate
sim** account with `{"nt_exec": "hermes"}`, never on an MFFU account. Each line: what to do, what to look for in
`Documents\NinjaTrader 8\outgoing\` and the NinjaTrader Orders / Positions tabs.

| # | Behaviour | How to check | HERMES assumes |
|---|---|---|---|
| 1 | Atomic publish | Bot log shows `oif_le_hm_*` files; `le_outbox\` stays empty; no "Unknown OIF file" in NinjaTrader's log | NinjaTrader accepts a file **moved** (renamed) into incoming\ on the same volume (help guide: "move or directly write") |
| 2 | Order-state file per ORDER ID | after an entry, `outgoing\LE...E.txt` = `FILLED;n;price` | every PLACE with an ORDER ID gets `<ORDER ID>.txt` |
| 3 | State spellings | collect every first field seen (Accepted, Working, PartFilled, Filled, Cancelled, Rejected, ChangePending, ...) | engine/hermes/states.from_nt maps them; an unknown spelling = no transition (logged) |
| 4 | Duplicate ORDER ID | send the same PLACE line twice (Sim) | does NinjaTrader reject a reused ORDER ID or place a second order? HERMES never reuses an id, but its overfill guard is the backstop |
| 5 | Partial fill report | 4+ micro market in a thin minute (night) or a LIMIT for 4 at a level that partly trades | `PARTFILLED;k;avg` with cumulative k; HERMES protects k at once and CHANGEs the OCO qty as fills grow |
| 6 | OCO cancel | let target fill on Sim | partner goes `Cancelled` within ~1 s; HERMES cancels it itself after 5 s if not |
| 7 | OCO id after one member dies | reject / cancel the target by hand, watch the stop | does NinjaTrader/Tradovate cancel the stop too? HERMES then flattens; if the stop survives it is kept + owner told |
| 8 | Stop CHANGE through the market | on a long, CHANGE the stop above the last price | Tradovate: rejects the change (stop keeps old price) or kills the order? HERMES: no new report in 10 s = alert, old stop kept; order REJECTED/CANCELLED = flatten |
| 9 | CHANGE confirmation | any accepted CHANGE | outgoing `<id>.txt` is rewritten (Working/Accepted) after a CHANGE: HERMES treats a rewrite after the CHANGE as "taken" (the file carries no price) |
| 10 | CLOSEPOSITION cancels working orders | close with stop + target working | both go `Cancelled` (help guide). HERMES does not cancel the stop before FLAT |
| 11 | CLOSEPOSITION instrument spelling | if step 10 leaves the position | set `nt_close_suffix " Globex"` (same as the file bridge) |
| 12 | Position file on FLAT | after a close | `..._Sim101_Position.txt` = `FLAT;0;0` (it must EXIST to reconcile an UNKNOWN) |
| 13 | NinjaTrader restart | restart NT with a Sim position open | outgoing\ wiped; does NT rewrite the position file on reconnect? HERMES marks orders UNKNOWN after 10 s, blocks entries until a FLAT position file or the owner's confirm |
| 14 | Disconnect | disconnect the Sim connection, send an entry | file not picked up in 4 s → withdrawn (deleted) → never runs. Check NT does not run a file it had half-read |
| 15 | Rejected protective | Sim: set a stop on the wrong side by hand? (or Tradovate risk setting) | `REJECTED;0;0` for the stop id → HERMES flattens |
| 16 | Latency | `le_hermes\*.jsonl`: submitted_at → consumed_at → ack_at → fill_at per order | compare with the file bridge's legs (send_at / ack_at / fill_seen_at) over the Sim week |

Do not switch HERMES on any MFFU account before items 1-13 are checked and the Sim week is clean; that is a lead / owner decision.
