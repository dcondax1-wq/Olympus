# s-fills RESULT (lane s-fills, wave 5, 12-23). Research only.

Nothing in engine/, server.py, live_model*.json or config/ touched; no orders, no arming. Trading stays OFF to Tue 01-05.
Files: `measure.py` (task 1), `cards.py` + `cards_note.md` (task 2), `rerun/` (task 3 re-runs), `limit_entry.py` +
`limit_note.md` (task 4). Re-run: each script runs in about 1 minute.

## Blunt answer first
1. **Real slippage is smaller than we feared, and it goes both ways.** ATLAS's 29 live fills (10 signals): median **0 ticks**
   vs the backtest price over all fills, **+4 ticks per signal**, **+6.5 ticks in London** (where most ATLAS trades are). The
   "10-16 ticks" was the first 3 fills. Two fast NY bars filled 31-117 ticks BETTER. Across all 52 live micros the entries
   came out **$120 better than the backtest**. LIT: median 0; one outlier (12-22 50K +13.75 pts, a late send).
   **Where the ticks go:** market orders sent 3-15 s after the open, accounts routed one after another. The fill follows
   whatever price does in those seconds (correlation 0.95). The broker is fast (ack <= 0.25 s). The root is the backtest's
   "fill at the exact open" assumption. Planning number: **about 7-8 ticks on entries, ~1 on stops = roughly 3-4 ticks a side.**
   ATLAS's 2021-25 edge is still gone at that cost; 2026 still makes money.
2. **Both approved cards hold at every slippage tested (1, 3, 6 ticks a side and the measured 8/1), in every period**, on
   $/month and blow-ups. atlas-funded-room-02 gets stronger as slippage rises (0 funded accounts lost in 2026 at every level).
   rapid-atlas-075 wins on $ and safety everywhere; at 3/3 it only misses its strict significance bar in 2021-25
   (+$6 a month, Holm p 0.091). **Land both as approved.**
3. **Fixed at source:** the 16 double ATLAS entries are gone from `research/anatomy/trades_atlas.json` (1,288 -> 1,272, the
   writer `tools/win_loss_anatomy.py` now keeps one position per bar, EMA > MACD > S/R as live). The 3 holiday half-days are in
   s-prop / s-funded's calendar. Earlier results move by a few $ a month; **no verdict changes** (table in section 3).
4. **Limit entry at the signal price: NO for ATLAS and for IBX.** It fills 92-98% of trades and saves the slippage, but the
   few it misses are the runners. ATLAS: $224-383 a month worse in Jan-Jun at the measured cost, Jul-Dec a tie at best.
   No proposal.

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

## 2. The two approved cards at realistic slippage (cards.py; full tables in cards_note.md)
Deduplicated ATLAS trades + half-day calendar, 2,000 paths, owner prices, costs in. Slippage on ATLAS only. LIT stays at its
backtest cost: it enters at market too (not with a limit), but its measured median slip is 0 ticks (section 1).
Reproduction check: with the old trade lists `cards.py` gives the published numbers exactly.
"a/b" = entry ticks / exit ticks. 8/1 = measured (entry 8 past the open, exits as the backtest).

**atlas-funded-room-02** (ATLAS funded 25K from $0, 20% of room vs 40% today). Owner $/month new / today; lost = funded
accounts lost per 6 months new / today.
| slippage | 2026 H1 $ | 2026 H2 $ | 2021-25 $ | lost H1 | lost H2 | lost 2021-25 | verdict |
|---|---|---|---|---|---|---|---|
| 1/1 (backtest) | 323 / 292 | 137 / 113 | 3 / -4 | 0.00 / 0.24 | 0.00 / 0.26 | 0.52 / 1.19 | holds |
| 3/3 | 300 / 273 | 123 / 97 | 0 / -7 | 0.00 / 0.30 | 0.00 / 0.31 | 0.66 / 1.20 | holds |
| 6/6 | 273 / 244 | 104 / 81 | -3 / -11 | 0.00 / 0.38 | 0.00 / 0.40 | 0.80 / 1.22 | holds |
| **8/1 measured** | **284 / 255** | **112 / 87** | **-2 / -9** | 0.00 / 0.34 | 0.00 / 0.36 | 0.73 / 1.20 | **holds** |
Holm p < 1e-30 at every level. Small note: 2021-25 first-payout odds at 6/6 and 8/1 are 5-6% new vs 6-7% today (not in the rule).

**rapid-atlas-075** (Rapid EOD 25K, ATLAS x0.75 vs x1.0 today). Owner $/month new / today; eval deaths % (60 sessions).
| slippage | 2026 H1 $ | Jul-Oct $ | 2021-25 $ | deaths H1 | deaths Jul-Oct | deaths 2021-25 | verdict |
|---|---|---|---|---|---|---|---|
| 1/1 (backtest) | 3,264 / 3,032 | 1,275 / 1,207 | -34 / -46 | 3.0 / 4.0 | 2.8 / 3.2 | 78.3 / 80.5 | holds |
| 3/3 | 3,082 / 2,828 | 1,170 / 1,101 | -49 / -56 | 3.6 / 4.6 | 3.4 / 4.7 | 82.3 / 84.2 | $ and safety better; 2021-25 Holm p 0.091 |
| 6/6 | 2,773 / 2,579 | 1,033 / 969 | -64 / -71 | 4.7 / 6.0 | 5.5 / 6.2 | 87.2 / 89.1 | holds |
| **8/1 measured** | **2,899 / 2,673** | **1,090 / 1,020** | **-55 / -64** | 3.8 / 4.5 | 3.8 / 5.5 | 84.1 / 87.0 | **holds** |
Nov 1 - Dec 11 (info): new +$37-47 a month at every level. Note: 2021-25 still loses on the Rapid at every size (as before).
At the measured cost slippage costs the funded 25K about $40 a month and the Rapid about $365 a month vs the backtest.

## 3. Fixed at source, and what moved
- `tools/win_loss_anatomy.py`: new `one_per_entry()` (first member per entry bar in live order EMA > MACD > S/R, as
  `engine/account_b.py` routes one order per bar). `research/anatomy/trades_atlas.json`: the 16 doubles removed, nothing else
  (not regenerated: the bars now run past its 11-19 build and would add new trades). The 16 = exactly d-pm's set (13 MACD,
  3 S/R copies; they netted +3.3R; some pairs had different outcomes, e.g. EMA breakeven vs MACD stop). Is research-only
  (read by engine/market_learn seed, tools/build_strats, the why page). `tests/test_why_page.py` count -> 1,272.
- `research/foundry/s-prop/run.py` + identical `s-funded/sprop/run.py`: `HALF_DAYS` 2023-04-07, 2025-01-09, 2026-04-03 added
  to `calendar()` (1,337 -> 1,340 days). `test_mffu_sim.py`: all ok. (The calendar lives in run.py, not mffu_sim.py.)
  s-size and atlassize already had those days; d-business has no calendar.
- Lead to do: `tools/web_public/nq/strats/atlas.json` still says 1,288 and `tests/test_strats.py` lines 54-56 hard-code 1288:
  after the next `tools/build_strats.py` rebuild both need 1272 (strats was already "stale: lit, atlas" before this change).
- Also found: atlasmore's late-2026 twin rows hold 2 trades flagged `one_position_skip` (11-17 S/R, 11-30 S/R) that
  `fleet.load` still uses; `cards.py` drops them, `fleet.py` untouched.

What moved ($/month, same seeds and paths; published results.json files left as they were, re-runs in `rerun/`):
| result | before | after |
|---|---|---|
| s-prop ATLAS net at $250 (2021-25 / 2026) | $15,156 / $37,649 | $14,728 / $37,245 |
| s-prop owner $/mo RECENT B50 / B25 / R25 / F25 | 596 / 293 / 903 / 364 | 592 / 287 / 847 / 358 |
| s-prop LIT RECENT B50 / R25 | 522 / 754 | 509 / 740 |
| s-funded P5 RECENT R25 / F25 | 1,176 / 345 | 1,104 / 337 |
| s-funded January P5: first payout / owner $ | 58.4% / $415 | 56.4% / $394 |
| d-business 5 accounts, 6 months: H1 / Jul-Oct / 2021-25 | $7,384 / $4,092 / -$200 | $7,298 / $4,254 / -$188 |
| s-size F25 LIVE (H1/H2/21-25) | 297 / 119 / -4 | 292 / 113 / -4 |
| s-size F25 A20 | 326 / 142 / 3 | 323 / 137 / 3 |
| s-size R25 LIVE | 2,821 / 579 / -41 | 2,777 / 609 / -41 |
No label or verdict flips anywhere. The Rapid seats move most (-$56 to -$72 a month in s-prop / s-funded RECENT).

## 4. Limit entry at the signal price vs today's market entry (limit_entry.py; rule written before the run: limit_note.md)
1m walk, 2026 only (1m data starts 2025-12-28). Fill only on a 1-tick trade-through, misses count as 0. Sanity: the 1m walk
matched the stored entries 193/193 (ATLAS) and 90/90 (IBX); H1 net $20,569 vs d-pm $20,578.
| ATLAS | $/month H1 / H2 | fill rate | PF H1 / H2 |
|---|---|---|---|
| market, backtest 1 tick | $3,459 / $1,496 | 100% | 2.97 / 2.09 |
| market, 6 ticks | $3,311 / $1,405 | 100% | 2.79 / 1.98 |
| **market, 8 ticks (measured)** | **$3,252 / $1,368** | 100% | 2.72 / 1.94 |
| limit, 1 min | $2,869 / $1,368 | 92% / 94% | 2.68 / 2.03 |
| limit, 5 min | $3,025 / $1,329 | 96% / 96% | 2.74 / 1.98 |
| limit, 15 min | $3,028 / $1,329 | 96% / 96% | 2.74 / 1.98 |
Misses are the winners: at 5 min, 5 of 5 (H1, +$2,752) and 3 of 3 (H2, +$993) missed trades were winners.

| IBX | $/month H1 / H2 | fill rate |
|---|---|---|
| market, backtest 1 tick | $387 / $696 | 100% |
| **market, 6 ticks** | **$368 / $676** | 100% |
| limit, 1 or 5 min | $318 / $593 | 96% / 98% |
| limit, 15 min | $259 / $701 | 98% / 100% |
**Verdict: no for both** (the rule needs better $/month in both halves). IBX barely feels slippage (1-2 micros, wide stops:
11 ticks costs ~$38 a month), so one missed winner outweighs months of savings.

## Proposals for the owner (none made here)
- None from this lane beyond what he already approved. The two approved cards stand at realistic fills.
- One thing worth a future yes/no (not tested here, needs PC fills): the fast lane `engine/atlas_exec` (built, OFF) sends
  ATLAS first in the poll; the slip tracks the seconds of delay, so it aims at the cause. Sim-only per its own rule.

## Limits (honest)
- 29 ATLAS fills / 10 signals, 7 LIT fills. Exit slippage measured on one day (12-09). The median can still move.
- Model price = TradingView NQ 1m open moved to the live contract, not the PC's MNQ bars (checked on 12-09 against them).
- 1m bars cannot show whether a limit's trade-through came before or after the first seconds' run.
