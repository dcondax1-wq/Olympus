# Verify of-filter: ATLAS F4 "skip when leg delta runs against the trade" (skeptic lane, 2026-12-01, paper only)

**Verdict: REFUTED as a signal.** The numbers are real (both scripts re-run to identical output), but the "one consistent sign"
is not a stable effect. It comes down to 2-3 trades whose order-flow reading is basically zero, and the history proxy loses in
2024 and 2025. Logging it on future tick days does no harm, but it should not be called an edge or a watch candidate.

## What I re-ran (read-only copies in this folder)
- `run_copy.py` = the lane's run.py with OUT moved here: results.json identical to the lane's, all 15 rows.
- `proxy_copy.py` = proxy_f4.py: proxy_f4.json identical.
- `stress_real.py` -> `stress_real.json`, `stress_proxy.py` -> `stress_proxy.json`: my checks.
- (The B-half "+$518" in the DESIGN addendum is net $, and "+$473" in the table is $ a month. Same number, not an error.)

## Why it is refuted
| check | result |
|---|---|
| Size of the "against" reading on the 4 skipped trades (real ticks) | 10-01: -2 contracts of 2,956 (0.07%, a 0R trade); 10-21: -41 of 9,715 (0.4%, over 14 bars); 11-06: +10 of 682 (1.5%); 11-18: +54 of 790 (6.8%). Three of four are a coin-flip sign on almost no imbalance |
| Dead band of 1% of leg volume (skip only if delta is against by at least 1%) | first half **+$257 -> $0 a month**, second half +$473 (2 skips). Fails the lane's own "better in both halves" bar |
| Leave one out | drop 10-21 (the -0.4% reading): first half $0. Drop 11-06 or 11-18: second half +$473 -> ~+$236 |
| Sweep bar match on 10-21 | the matched bar is 4.75 pts (19 ticks) below the stop's extreme, 14 bars before entry: wrong leg. The first-half gain rests on this one mismatch |
| Neighbouring definitions (information only, not new picks) | include the sweep bar: -$762 / -$170 a month (A / B). Last closed bar only: -$1,367 / -$168. The sign flips with a one-bar change in the window |
| Eval effect, real ticks (Builder 50K, 44 sessions) | 56.8% pass / 43.2% fail **before and after**: no change |
| Multiple testing | raw p 0.068 (my exact count over all 35,960 ways to skip 4 of 32: 0.068), Holm 0.82 over 12 tests |
| Costs +1 / +2 ticks each side | +$262/+$480 and +$267/+$487 a month: a skip filter always looks a bit better with higher costs, so this proves nothing either way |
| Proxy agrees with real ticks | 1 of 4 real skips; it skipped 11-11, where real flow was WITH the trade |
| Proxy on 2021-25, year by year | 2021 +$733, 2022 +$1,804, 2023 +$164, **2024 -$1,021** (skipped a +8R winner), **2025 -$157**. The 5-year +$1,523 (+$30 a month) is all 2022, and the two most recent full years lose |
| Proxy 2026 H1 | 2 skips (both -1R, +$520 = +$86 a month). One +2R winner skipped instead would erase it. 2026-02-16 was a holiday session |
| Proxy 2026 Jul-Nov | both skips (11-11, 11-18) are inside the tick window where F4 was chosen: not an independent check |
| What the proxy really measures | BVC comes from bar bodies, so "proxy delta against" is just "the bars after the low closed down": price action, not order flow. It fires on only 1.6% of trades |
| Look-ahead | none found. Only bars that had closed before entry_t are used, and the ATLAS entry is the next 5m open |
| Already rejected? | Not on ATLAS. The same idea on LIT (S4', delta from the extreme to entry) was rejected 2026-11-23, and LIT F4 here adds $0 in the first half |
| Live path | the ATLAS engine (engine/second.py, account_b.py) reads no tick delta today. engine/oflive.live_read could supply it, but nothing is wired |

## Adjusted numbers ($250 a trade, ATLAS)
- Real ticks, with a 1% dead band so a near-zero reading doesn't count: **$0 a month** first half, **+$473 a month** second half (2 trades).
- Real ticks without the mismatched 10-21 trade: $0 / +$473.
- Proxy 2021-25: +$30 a month, but **-$1,021 in 2024 and -$157 in 2025**. 2026 H1: +$86 a month from 2 trades.
- Eval pass/fail: unchanged (56.8 / 43.2).

## Recommendation
- Don't make a card, and don't call it a watch candidate. If the nightly tick journal logs leg delta per ATLAS trade at no cost,
  fine. Any future look needs the rule frozen with a dead band (for example |delta| >= 5% of leg volume) and 20+ flagged trades.
- TESTED_AND_REJECTED line (for the lead): "2026-12-01 ATLAS skip on reversal-leg delta against (of-filter F4, verify-of-filter):
  real ticks +$256/+$473 a month from 4 skips, 3 with |delta| <= 1.5% of volume. A 1% dead band leaves A $0. Neighbouring windows lose
  in both halves. Bar proxy +$30 a month 2021-25 but -$1,021 in 2024 and -$157 in 2025; 2 trades in H1. Eval unchanged. Refuted."
