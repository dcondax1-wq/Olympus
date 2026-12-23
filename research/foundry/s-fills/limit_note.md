# s-fills TASK 4: limit at the SIGNAL price vs today's market entry (ATLAS, IBX). Research only.

## Pre-declared verdict rule (written 2026-12-23 11:50 UTC, BEFORE any run)
- Option L (resting limit at the signal price, placed at the 5m close, fills only on a 1-tick trade-through, AT the limit;
  timeouts 1 / 5 / 15 min; cancelled if the stop or target trades first) becomes a yes/no PROPOSAL for a strategy only if,
  for at least one timeout, it beats Option M (market at the 5m open) at the MEASURED cost in $/month in BOTH 2026 halves
  (H1 = Jan-Jun, H2 = Jul-data end), for that strategy:
  - ATLAS: M at 11 ticks entry slippage (median of the real ATLAS fills).
  - IBX: M at 6 ticks entry slippage (IBX has no measured real fills).
- Shown beside it (never the gate): whether L beats M at 3 and 6 ticks (ATLAS) / 3 and 11 ticks (IBX).
- Missed L trades count as $0. Their would-have-made $ (at the M 1-tick fill) is reported.
- If no timeout passes in both halves: "no" for that strategy. If one passes, the best one is a proposal for the owner,
  not a change (strategy changes still need the full CLAUDE.md proof protocol, incl. 2021-25, which 1m data cannot cover).
- Sanity gate first: Option M at 1 tick walked on 1m bars must reproduce the stored trade lists' outcomes for most 2026
  trades (match rate reported, differences explained). If it does not, the tables are not trusted.

- AMENDMENT 2026-12-23 ~12:00 UTC (lane lead, before any run): measured ATLAS slippage over all 29 live fills (10 signals)
  is lower than the first 3 fills suggested: MEASURED = entry 8 ticks past the 5m open. Option M levels become 1 (backtest),
  3, 6, 8 (measured) and 11 (stress row). ATLAS gate = L vs M at 8 ticks (IBX stays at 6); also shown: 3 and 6 (and 11).


## Result (run 2026-12-23, `python -X utf8 research/foundry/s-fills/limit_entry.py` -> `limit_entry.json`, ~1 min)

**Blunt verdict: NO for both. A limit at the signal price does not beat today's market entry, even at the measured cost.**
- ATLAS: L loses to M at 8 ticks in H1 by $224-383 a month (every timeout); in H2 it ties at best ($1,368 vs $1,368 at 1 min).
  It does not even beat M at 11 ticks in H1. The limit fills 92-96% of trades, but the 4-8% it misses are the winners
  (missed trades would have made +$2,752 to +$3,664 in H1, +$730 to +$993 in H2; 0-1 losers among them).
- IBX: L loses to M at 6 ticks in H1 at every timeout ($259-318 vs $368 a month). IBX trades 1-2 micros (wide stops), so
  even 11 ticks only costs it ~$38 a month vs the backtest: there is little to save and the 1-3 misses are winners.

### Method
- Data: data/NQ_1m.csv (TradingView NQ1! futures), 2025-12-28 18:00 ET .. 2026-12-22. H1 = Jan 1-Jun 30 2026 (5.95 months),
  H2 = Jul 1-Dec 22 2026 (5.75 months).
- ATLAS trades: research/anatomy/trades_atlas.json 2026 rows (3 duplicate entries in 2026 dropped, EMA kept; 16 in the whole
  file) + s-book atlas_refresh trades after 10-13 = 193 trades (111 H1, 82 H2). Prices (entry/stop/target) from
  research/second/ema_best / md_best / sr_best.json and the refresh file. **The member files' prices sit exactly -276.75 pts off
  the 1m file before 2026-10-14 (back-adjusted 5m bars); every stored price was shifted by that measured per-trade offset.**
  Management walked on 1m: EMA breakeven (+1R -> entry + 1.25, from the next minute), MACD / S-R 15-minute check (never +0.5R
  and > 0.3R against at +15 min -> out), flat 15:55 ET, HEDGE (closed at an opposite LIT entry) at its stored time.
- IBX trades: research/foundry/s-ibext/trades_main.csv 2026 rows = 90 (45 / 45). Stop IB mid, target signal close + 2R.
- Sizing: whole micros at $250 from the backtest's own stop distance (ATLAS cap 20 as d-pm, IBX cap 40 as s-ibext); the
  "resized" rows re-size L from its new distance. Costs $1.90 a micro round trip. Exits: stop / BE / flat / cut / hedge 1 tick
  worse; targets exact (ATLAS) or 1 tick (IBX harness). Stop first when stop and target share a minute.
- **Limit price used = the signal bar's close** for both. For IBX that is the intended price: its stop distance, target (2R)
  and micro count are all computed from the signal close, not from the IB high/low it broke. A limit back at the IB level
  would be a different strategy (a retest entry with a different R), so it was not used.
- How far the signal close sits from the 5m open: median 0 ticks (ATLAS: equal 19%, limit better 43%, worse 39%; IBX 16 /
  49 / 36%). So a limit at the signal price is, in practice, a limit at about the open: its only gain is skipping the
  market-order slippage, and its cost is the trades that run without coming back.
- L fill rule: buy fills only if a later 1m low is >= 1 tick below the limit (sell mirror), at the limit; a target trade
  before or in the fill minute = miss (worst case); a stop in the fill minute = filled and stopped (worst case). 179 of 193
  ATLAS fills and 87 of 90 IBX fills happen in the first minute.

### Sanity check (Option M at 1 tick vs the stored lists)
- ATLAS: entry price 193 / 193 exact, exit type 193 / 193, exit price within 1 tick 179 / 193. The 14 others: 11 HEDGE exits
  (the member file stores the member's own exit, not the hedge close; against trades_atlas.json's hedge R the walk matches to
  ~0.02 R on 10 of 11, 2026-10-27 2.55 R vs 2.81 R) and 3 EOD exits 1-14 ticks apart (5m close vs 1m 15:55 open).
  2026 H1 M-1t net $20,569 vs d-pm's $20,578 for the same period. Trusted.
- IBX: entry 90 / 90, exit type 90 / 90, exit price within 1 tick 69 / 90; the 21 others are all EOD exits 2-5 ticks apart
  (harness books the 15:50 5m close, the walk the 15:55 1m open), total difference -$6. H1 net $2,301 = d-pm's $2,303. Trusted.

### Tables ($ per month = net / months; max DD = closed-trade, within the half)
ATLAS (193 signals: 111 H1, 82 H2)
| option | H1 fill | H1 trades | H1 PF | H1 net | H1 $/mo | H1 max DD | H2 fill | H2 trades | H2 PF | H2 net | H2 $/mo | H2 max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M 1 tick (backtest) | 100% | 111 | 2.97 | $20,569 | $3,459 | $1,205 | 100% | 82 | 2.09 | $8,603 | $1,496 | $1,207 |
| M 3 ticks | 100% | 111 | 2.90 | $20,217 | $3,400 | $1,216 | 100% | 82 | 2.05 | $8,392 | $1,460 | $1,223 |
| M 6 ticks | 100% | 111 | 2.79 | $19,689 | $3,311 | $1,233 | 100% | 82 | 1.98 | $8,075 | $1,405 | $1,258 |
| **M 8 ticks (measured)** | 100% | 111 | 2.72 | $19,337 | **$3,252** | $1,260 | 100% | 82 | 1.94 | $7,864 | **$1,368** | $1,291 |
| M 11 ticks (stress) | 100% | 111 | 2.62 | $18,809 | $3,163 | $1,371 | 100% | 82 | 1.88 | $7,548 | $1,313 | $1,341 |
| L 1 min | 92% | 102 | 2.68 | $17,061 | $2,869 | $1,202 | 94% | 77 | 2.03 | $7,864 | $1,368 | $1,202 |
| L 1 min resized | 92% | 102 | 2.76 | $18,044 | $3,034 | $1,202 | 94% | 77 | 1.97 | $7,443 | $1,294 | $1,202 |
| L 5 min | 96% | 106 | 2.74 | $17,990 | $3,025 | $1,202 | 96% | 79 | 1.98 | $7,644 | $1,329 | $1,202 |
| L 5 min resized | 96% | 106 | 2.81 | $18,973 | $3,191 | $1,202 | 96% | 79 | 1.90 | $7,167 | $1,247 | $1,202 |
| L 15 min | 96% | 107 | 2.74 | $18,006 | $3,028 | $1,202 | 96% | 79 | 1.98 | $7,644 | $1,329 | $1,202 |
| L 15 min resized | 96% | 107 | 2.81 | $18,991 | $3,194 | $1,202 | 96% | 79 | 1.90 | $7,167 | $1,247 | $1,202 |

ATLAS missed trades (what they would have made at M 1 tick / at M 8 ticks):
| timeout | H1 missed | H1 would make | winners / losers | H2 missed | H2 would make | winners / losers | why |
|---|---|---|---|---|---|---|---|
| 1 min | 9 | +$3,664 / +$3,541 | 8 / 1 | 5 | +$730 / +$670 | 4 / 1 | 13 never traded back through, 1 target first |
| 5 min | 5 | +$2,752 / +$2,668 | 5 / 0 | 3 | +$993 / +$979 | 3 / 0 | 7 never back, 1 target first |
| 15 min | 4 | +$2,752 / +$2,689 | 4 / 0 | 3 | +$993 / +$979 | 3 / 0 | 6 never back, 1 target first |

IBX (90 signals: 45 H1, 45 H2)
| option | H1 fill | H1 trades | H1 PF | H1 net | H1 $/mo | H1 max DD | H2 fill | H2 trades | H2 PF | H2 net | H2 $/mo | H2 max DD |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M 1 tick (backtest) | 100% | 45 | 1.51 | $2,301 | $387 | $930 | 100% | 45 | 2.00 | $4,000 | $696 | $1,256 |
| M 3 ticks | 100% | 45 | 1.50 | $2,256 | $379 | $933 | 100% | 45 | 1.98 | $3,954 | $688 | $1,273 |
| **M 6 ticks (gate)** | 100% | 45 | 1.48 | $2,188 | **$368** | $937 | 100% | 45 | 1.95 | $3,885 | **$676** | $1,298 |
| M 8 ticks | 100% | 45 | 1.47 | $2,143 | $360 | $940 | 100% | 45 | 1.94 | $3,839 | $668 | $1,315 |
| M 11 ticks | 100% | 45 | 1.45 | $2,076 | $349 | $945 | 100% | 45 | 1.91 | $3,770 | $656 | $1,341 |
| L 1 min (= 5 min) | 96% | 43 | 1.45 | $1,890 | $318 | $945 | 98% | 44 | 1.85 | $3,410 | $593 | $1,764 |
| L 15 min | 98% | 44 | 1.34 | $1,540 | $259 | $945 | 100% | 45 | 2.01 | $4,033 | $701 | $1,242 |
(IBX resized rows = the same: its micros come from the signal close, which is the limit price.)
IBX misses (1 / 5 min): H1 2 trades (+$426: 1 winner +$778, 1 loser), H2 1 trade (+$622, a target). 15 min: 1 miss, +$778.
L 15 min fills the H2 winner late and the H1 loser (-$350), and still misses the H1 +$778 winner.

### Verdict against the rule
| strategy | gate | any L timeout beats it in both halves? | also vs 3 / 6 ticks | answer |
|---|---|---|---|---|
| ATLAS | M 8 ticks | no (H1 -$224 to -$383 a month; H2 tie at 1 min, -$39 at 5/15 min) | no / no (and no vs 11) | **NO** |
| IBX | M 6 ticks | no (H1 -$50 to -$109 a month; H2 only the 15-min version wins, +$25) | no / no (and no vs 8, 11) | **NO** |

### Why, in one line each
- ATLAS: price comes back to the signal price on ~95% of trades, so the limit saves the 7 extra ticks there (about
  $200 a month), but the ~5% that never come back are exactly the fast winners (BE / TARGET runs), worth $450-620 a month.
- IBX: wide stops = 1-2 micros, so slippage is cheap ($19 a month between 1 and 6 ticks); one missed winner costs more than
  a year of slippage savings.
- Same lesson as atlas-fills 2026-11-20's F1 (limit at the open): price that runs away is the edge. This run differs from F1
  by using the signal close, a trade-through fill, the full 1m walk with the better entry, and three timeouts; the answer is
  the same.

Limits of this test: 1m bars cannot show whether the minute-0 trade-through came before or after the first-seconds run
(it assumes the fill if the minute traded 1 tick through); no queue position beyond the 1-tick rule; 2026 only (no 1m bars
for 2021-25), so even a pass would only have been a proposal. Missed signals do not free ATLAS's slot for a later signal
(small, ignored).
