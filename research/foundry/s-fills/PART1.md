## 1. Real slippage: every live fill vs the backtest's entry price

Code: `measure.py` -> `fills_measured.csv` (one row per lane-fill), `measure.json`. Source: the public ledger
`tools/web_public/trading/trades.json` (36 live lane-fills, Oct 28 - Dec 22; no account ids) against TradingView NQ 1m bars
moved to the live contract (as d-review). **Backtest price = the open of the entry minute + 1 tick against us** (ATLAS: the
5m open after its signal bar; LIT: the open of the 1m bar after its CISD). Slip = fill vs that price, ticks, **+ = worse for us**.
1 tick = $0.50 a micro.

### How the bot enters (read from the code, nothing changed)
- **ATLAS: a MARKET order**, sent on the first poll after the 5m close (polls at +2 s and +32 s of each minute,
  `engine/live.next_wake`; `engine/account_b.entry` -> `engine/ninjatrader.place_line(..., "MARKET")`). Stop + target go in
  only after the fill. A limit entry exists only as the "late entry" E4 option (OFF) and the fast lane `engine/atlas_exec` (OFF).
- **Lanes are routed one after another in the same poll.** The only day whose PC order log reached the cloud (12-09,
  DEC9_AUTOPSY row 24): sent **3.2 s (50K), 5.0 s (ATLAS funded), 6.1 s (Rapid), 6.9 s (Rapid #2), 14.8 s (25K #2)** after the
  open; NinjaTrader acked in <= 0.25 s and filled 0.1-1.4 s after the send. So the broker is fast; the seconds are ours.
- **LIT: also a MARKET order** (`engine/live._route_primary`, "routed at market at once" on the 1m CISD close). Extra accounts
  are started first (`multi_account.begin`), then the bot's own 50K (`_route_primary`).
- Exits: stop = STOPMARKET, target = LIMIT (OCO). On 12-09 every stop filled AT its price (broker P&L matched within $0.40),
  i.e. 1 tick better than the backtest charges. That is the only measured exit day.

### The numbers
| set | fills (micros) | median slip | mean slip | worse than backtest | $ vs backtest (all micros) |
|---|---|---|---|---|---|
| **ATLAS, all** | 29 (37) | **0 ticks** | -11 ticks (better) | 48% | **+$155 in our favour** |
| ATLAS per signal (10 signals) | 10 | **+4 ticks** | -7 | 6 of 10 | - |
| ATLAS London 02-05 | 20 (26) | **+6.5** | +6.3 | 65% | -$80 |
| ATLAS NY 09:35-11 (12-04 S/R) | 5 (6) | -33 | -37.5 | 0% | +$109 |
| ATLAS NY open bar 09:30 (12-09 MACD) | 3 (3) | -86 | -91 | 0% | +$137 |
| ATLAS without those 2 fast-bar signals | 21 (28) | **+7** | +6.5 | 67% | -$91 ($3.25 a micro) |
| ATLAS EMA / MACD / S/R | 10 / 14 / 5 | +10.5 / -1 / -33 | +12 / -18 / -38 | 90% / 36% / 0% | -$75 / +$121 / +$109 |
| **LIT, all** | 7 (15) | **0** | +8.5 | 43% | -$36 |
| LIT without 12-22 50K | 6 (14) | 0 | +0.9 | 33% | -$9 |

Per lane (ATLAS, median ticks): ATLAS funded +5.5 (10 fills), 50K -1 (7), 25K #2 -2 (7), Rapid -3 (3), Rapid #2 -16.5 (2).
**No lane is systematically worse**; the funded account's median is highest because it holds the 3 early solo fills.
Inside one signal the lanes' fills spread a median **12 ticks (3 pts)** apart (12-09 03:05: 7-30 ticks; 12-04: 31-47).

### Where the ticks are lost (plain words, with the evidence)
1. **The bar-open assumption itself is the root.** The backtest buys the first trade of the minute. The bot cannot: it sees
   the bar close, waits for its poll (+2 s), computes, then routes lanes one by one (3-15 s). Whatever price moves in those
   seconds, we get. The fill tracks the entry minute's move almost exactly: correlation **0.95** between the slip and how far
   that minute ran against our entry vs for it.
2. **In London at a 5m boundary the first seconds usually run our way (= against the fill): median +6.5 ticks** (20 fills).
   That is the "everyone trades the same 5m close" effect atlas-fills found (Nov 6, 17, 18 = 9 / 11 / 15). It is real but
   smaller than those first 3 fills said: the 5 London signals since Dec 2 average **+4.7 ticks** (per-signal means 16, 7, 1, 0, -1).
3. **In fast NY bars that reverse, the delay pays us.** 12-04 10:15 (S/R long: price fell 45 pts in the minute) filled 31-47
   ticks better; 12-09 09:30 (MACD short at the open: price spiked 98 pts) filled 71-117 ticks better. These are not skill:
   it is the same delay with the other sign. The backtest's open price is simply not the price anyone gets.
4. **Not the broker, not size, not a stop order.** Ack <= 0.25 s, fill <= 1.4 s after send, 1-3 micros, market orders. And
   **not a clean "later = worse" rule**: on 12-09 03:05 the 3.2 s order paid 9.5 ticks, 5.0 s 30, 6.1 s 20, 6.9 s 14, 14.8 s
   7: the price swung inside those seconds.
5. **Late send is the one outlier on LIT: 12-22 50K, +54 ticks (13.75 pts).** Same signal: the 25K #2 filled at 27,912.75
   (at the 04:10 open), the 50K at 27,927.00. The 04:10 minute ran 20.5 pts up from its open, so the 50K's order reached the
   market several seconds to tens of seconds after the 25K's. The router starts the extra accounts before the bot's own 50K,
   which fits, but the timing is only on the PC. Cost: about $27 (and the 50K risked 55 pts while booking the 25K's $).

**Money so far:** across all 52 live micros the entries cost **$120 LESS than the backtest** (ATLAS +$155 better, LIT $36
worse). Real slippage has not been the leak in $ terms yet. But the honest planning number is the London one, where most
ATLAS trades are: **about +6-7 ticks on entries** (and stops ~0-1 tick, measured on one day). In d-pm's "ticks a side"
terms that is **roughly 3-4 ticks a side**, between d-pm's 3-tick row (ATLAS 2021-25 +$400) and its 6-tick row
(-$15,688). **ATLAS's long-run (2021-25) edge is still gone at realistic fills; 2026 is untouched.** The 10-16 tick figure
was 3 unlucky fills, not the norm.

### PC files that would settle the two open questions (on the PC only; none reached the cloud)
- **12-22 13.75-pt fill (50K LIT):** `logs/ninjatrader_oif.log` (every OIF line with its millisecond file stamp: the 25K #2's
  and the 50K's 04:10 PLACE lines, which came first and how far apart), `logs/exec_audit/orders.jsonl` (NinjaTrader's order
  state file times: working / filled), `logs/exec_audit/legs.json` (the leg's `ref` price, `sent_at`, `fill_mtime`), the
  datapipe day pack `logs/datapipe/days/2026-12-22/fills.jsonl.gz` (send_t / ack_t / fill_t / slip_ticks per lane, built
  from those three) and `decisions.jsonl.gz`, the bot log `logs/server-20261222.log` ("ROUTED" lines), and NinjaTrader's own
  `Documents\NinjaTrader 8\log\log.20261222.*.txt` + `trace\trace.20261222.*.txt` (order submitted / filled times).
  One check settles it: send time of the 50K's PLACE minus the 25K's.
- **12-04 moved stop (ATLAS funded S/R):** the same `logs/ninjatrader_oif.log` and `logs/exec_audit/ledger.jsonl` for 12-04:
  a bot move writes a `CHANGE` OIF line and a ledger row `side: "modify"` with reason `BE` / `STOP MOVE`
  (`engine/account_b._stop_move`). **No CHANGE line from the bot + a changed stop in NinjaTrader's
  `log.20261204.*.txt` = a hand move.** Also `data/brain/2026-12-04.jsonl` / `thoughts.jsonl` and `logs/server-20261204.log`.
