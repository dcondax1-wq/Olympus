# BLITZ lab 2026-12-02: what it is, its record, the graduation gate, one fix

Research and reports only. Nothing armed, no live file, no live size changed. BLITZ stays PAPER (Sim101 practice lane).
Numbers: `lab.py` -> `lab.json`, `gate_design.py` -> `gate_design.json`, `recent.py` (the day filter on the newest bars).
Source trades: the stored BLITZ backtest (`research/runs/blitz_2026_backtest.json`, 2,164 trades, parity 2,164/2,164 in
`research/strats_refresh/blitz.json`) + its refresh to 2026-11-26 (67 trades). The rule is never opposite LIT / ATLAS. Sized at
$150 a trade, which in practice is 1 micro most days because the stop is wide. Costs are in: $1.90 a micro plus 1 tick on every
market or stop fill. 2026 runs on 1m bars, 2021-25 on 5m.

## Money first

| What | Answer |
|---|---|
| Backtest $/month at $150 a trade | **2026 H1 +$963** (doc figure; +$1,072 counted from its first trade), **2026 H2 (Jul-Nov 26) +$881**, **2021-25 +$74** |
| Paper / Sim record so far | **0 forward trades.** The Sim lane is ON (Sim101). Dec 1 was a **filtered day** (Nov 30's range was 0.50x its 14-day mean; the rule needs 0.8x), so the backtest also takes **0**: it is behaving like its backtest. Dec 2 had 0 trades by the 12:30 ET check |
| Current graduation gate (40 trades, PF 1.30...) | **Not sound.** It graduates a **no-edge** BLITZ 23% of the time. It also **shelves the real 2026 edge 39%** of the time, because it re-checks after every trade |
| Proposed gate (below) | Graduates the 2026 edge **87%** of the time, no edge **16%**, and the 2021-25 edge (+$74/month, not worth it) **20%**. Decides at 80 or 160 trades (about 9 or 18 weeks) |
| Upside if it graduates | Best place: **Rapid EOD 25K next to LIT + ATLAS**, about **+$110-270/month at $150** and **+$490-620/month at $300** (allstrats 2026-11-28, 2026-like markets). In a 2021-25-like market about $0 (-$2 to -$9/month). On the ATLAS funded 25K, the code's default, it is only **+$17 to +$129/month** |
| Bug fixed | The status post dropped BLITZ's `bzl` block in **8 of 12 posts on Dec 2** (every post after 08:26 ET). The graduation card could never reach the cloud. Fixed in `tools/pc_report.py` EXT_ORDER, test `tests/test_blitz_lane` f4/f5 |

## 1. BLITZ in plain words

**What it trades:** NQ, traded as MNQ micros, during New York hours only. It is a noise-band momentum scalp:
- **Day filter.** It only trades a day if yesterday's 09:30-16:00 range was at least 0.8x the 14-day average. That is about
  1 day in 3 filtered.
- **Signal.** At ten checks (11:00, 11:30 ... 15:30 ET), a 1-minute close outside today's noise band is a buy (above) or a
  sell (below). The band is the 09:30 open ± the average move at that minute.
- **Trade.** Enter at market. The stop is 1.5x the 5-minute ATR (about 60-150 points). After +1R it trails 1.5R behind the best
  price. Out after 30 minutes, always flat by 15:55.
- **Limits.** Max 6 trades a day, no new trade after -3R on the day.

It is a **trend-day machine**: it trades about half of all days, takes 5-6 trades on a trend day, and quiet weeks lose a little.

**Backtest, costs in, $150 a trade:**

| Span | Trades | /week | Win % | PF | PF +1 tick | Avg R | Net $ | $/month | Max DD | Worst day |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026 H1 (pick) | 217 | 8.5* | 56.7 | **1.70** | 1.66 | +0.164 | +$5,873 | **+$963*** | -$1,152 | -$392 |
| 2026 H2 Jul-Nov 26 (check) | 173 | 9.4 | 54.3 | **1.49** | 1.47 | +0.150 | +$3,860 | **+$881** | -$1,254 | -$662 |
| 2021-25 (5m) | 1,841 | 8.7 | 50.1 | **1.05** | 1.01 | +0.013 | +$3,765 | **+$74** | **-$5,512** | -$447 |
| Fresh: Oct 17-Nov 26 | 67 | 13.4 | 50.7 | 1.36 | 1.34 | +0.072 | +$1,381 | +$1,160 | -$1,254 | -$662 |

\* BLITZ_STRATEGY.md's figure for the whole half. The 1m run needs 14 sessions to warm up, so its first H1 trade is mid-January;
counted from that first trade it is 9.4 a week and +$1,072 a month.

By year: 2022 +$245/month, 2023 +$136, **2024 -$199**, 2025 +$143, 2026 +$938. So **2026 is the outlier.** The edge is real in
trending 2026 and close to zero in 2021-25. One extra tick each way barely matters (1 micro = $1 a trade). Costs are not
BLITZ's problem; the market regime is.

**Overlap with LIT and ATLAS (daily $, every weekday):**

| | LIT 2026 H1 / H2 / 2021-25 | ATLAS 2026 H1 / H2 / 2021-25 |
|---|---|---|
| BLITZ days that the other also trades | 60% / 44% / 49% | 58% / 53% / 71% |
| Shared days with every trade the same direction | 16 of 36 / 7 of 20 / 111 of 246 | 17 of 35 / 7 of 24 / 140 of 358 |
| BLITZ enters while the other is in a trade (same side / opposite) | 9 / 0, 1 / 0, 36 / 8 | 1 / 0, 0 / 2, 66 / 7 |
| Daily $ correlation | **-0.06 / -0.07 / +0.01** | **-0.01 / +0.17 / -0.01** |
| BLITZ $ on the other's losing days | +$704 / +$1,703 / +$732 | +$852 / -$733 / +$3,598 |

The same days often, but **uncorrelated $**, usually not in a trade at the same time, and it never holds the opposite side
(the never-against rule closes or skips it). The few "opposite" rows above are 5m-bar timing in 2021-25, where the rule
closes BLITZ at the other's entry. As a **diversifier** it is good. As a **stand-alone earner** it only works in a 2026-like market.

**MFFU 25K fit:**
- **Daily loss ($600 soft):** worst day -$392 / -$662 / -$447. The $600 cap was touched once in 2026 (Nov 17, 5 losers in a row).
  Its own -3R day stop sits under the cap. OK.
- **$1,000 EOD trailing max loss:** 2026's max drawdown at $150 a trade was -$1,152 to -$1,254, **bigger than a fresh 25K's
  $1,000 room**. Funded at a flat $150 from any traded day: H1 88% reach a first payout / 0% breach; H2 69% / 18%;
  **2021-25 45% / 53% breach**. That is why the funded size must follow the room (account C: 10% of the room, max $150).
- **Consistency (best day <= 50% of the payout cycle):** this is BLITZ's real MFFU problem. The best day is **97% of a month's
  net (median)** in 2026 and 117% in 2021-25. Most months are one trend day. On a Builder funded account the payout waits for
  more traded days. It is not a breach, but it is slow: about 21 traded days (H1) / 15 (H2) / 38 (2021-25) to the first payout.
- Eval (from BLITZ_STRATEGY.md, live eval size): 2-week pass / fail is 36 / 35-38% in 2026 and 20 / 50% in 2021-25. The whole
  25K slot pays +$270 / +$37 / -$40 a month, which makes a 25K of its own an eval lottery.

## 2. Forward / paper record vs the backtest

- **Sim lane (the graduation counter):** ON, Sim101, **0 forward trades** (public status 2026-12-02 12:34 ET: "practice on Sim101:
  0 trades today, 0 of 40 to graduate"). `SIM_FROM` = 2026-12-01.
- **Backtest on the same days:** Dec 1 was **filtered** (the rule's own check, `recent.py`: Nov 30's range was 346 pts vs a
  14-day mean of 686 = **0.50 < 0.8**), so 0 trades expected. Nov 27 (the half day after Thanksgiving) was filtered too (0.15).
  Nov 30 passed the filter but had no band break. The repo's 1m data ends on Nov 30, so Dec 2 can't be replayed here.
- **Paper lane (since 2026-11-27, `data/blitz_paper/` on the PC, not published):** the same three days and 0 trades in the
  backtest. Its last replay check was 102/102 model trades = backtest over 25 sessions (STATE 2026-11-27).
- **Verdict:** **matches the backtest so far, but there is no information yet.** The first real test is the next wide day.
  The fresh Oct 17-Nov 26 backtest (67 trades, PF 1.36, +$1,381) is in-pattern with 2026 H2 (PF 1.49).

## 3. Audit of the graduation rule (`engine/blitz_grad.py`)

The rule today: n >= 40, PF >= 1.30, PF +1 tick >= 1.15, mean >= +0.08R, both halves >= $0, DD <= $1,500, slippage <= 2
ticks. It is checked **after every closed trade** from trade 40 on. Shelve after 15+ trades if PF < 0.90 or net <= -$900,
at any time if DD > $1,800, after 10+ trades if slippage > 4 ticks.

Replayed on day-block resampled BLITZ trade streams (2,000 runs each, up to 200 trades, `lab.json` "gate"):

| True market | Graduates | Shelved | Note |
|---|---:|---:|---|
| 2026 edge (PF ~1.6) | **60%** | **39%** | a real edge is killed 4 times in 10 |
| 2021-25 edge (PF 1.05, +$74/month) | 26% | 73% | |
| **No edge (mean 0R)** | **23%** | 76% | **the false-pass rate is about 1 in 4** |
| 2026 edge + 2 ticks slippage each way | 0% | 50% | the 2-tick budget is a plumbing check, worth $2 a trade at 1 micro |

Why:
1. **Too few trades.** R per trade has a standard deviation of 0.85R and the 2026 mean is +0.16R. Telling +0.16R from 0 at 5%
   error / 80% power needs about **220 trades**. 40 trades decide a coin flip, as the card's own text says.
2. **Repeated looks.** Checking at 40, 41, 42 ... raises the false-pass rate. A checked-only-once 40 gives 16% (no edge) vs
   51% (2026 edge). The every-trade version gives 23% vs 60%.
3. **Early shelving is too twitchy for a trend-day scalper.** PF < 0.90 after 15 trades is 2-3 bad days. Wins come in clumps
   (one trend day = a month's profit), so a real edge often sits below 0.9 for 15-30 trades.
4. **Slippage realism.** Sim101 fills are NinjaTrader's simulator (no queue, no real liquidity), so measured slippage there is
   optimistic and only proves the plumbing. At 1 micro a tick is $0.50, so slippage is economically minor for BLITZ (PF +1
   tick: 1.66 / 1.47 / 1.01). The model already charges 1 tick per fill. Keep the slippage check as a plumbing check (orders go
   where the model says), not as the money test.
5. **The money test should be in R and against the regime.** The risk isn't execution. It's that the next months look like
   2021-25 (PF 1.05), where BLITZ is worth about $0.

**Proposed pre-registered gate (G2, register before the first forward trade counts; numbers fixed now):**
- Count: closed Sim trades with a real fill (`blitz_grad.counted`), in **R** (sizing-free).
- **Look 1 at exactly 80 trades** (about 9 weeks at 9 a week): **graduate** if mean >= **+0.12R** and PF(R) >= **1.30**.
  **Shelve** if mean <= **-0.05R**. Otherwise continue.
- **Look 2 at exactly 160 trades** (about 18 weeks): **graduate** if mean >= **+0.08R** and PF(R) >= **1.20**, else **shelve**.
- **Any time: shelve** if the drawdown is over **12R** ($1,800 at $150).
- **Plumbing (must hold to graduate, never shelves by itself):** average slippage <= 2 ticks a trade vs the model, every
  routed order filled or explained, and Sim $ within $20 a trade of the model at the same size (test a11's standard).
- **Only two looks.** No peeking in between (the tracker can show progress, but the verdict is computed only at 80 and 160).

Measured (`gate_design.json`, 4,000 runs): 2026 edge **87% graduate**, half the 2026 edge 55%, 2021-25 edge 20%, **no edge
16%**. One look at 150 trades (design C) is cleaner (no edge 11%, 2026 edge 84%) but takes about 4 months. Nothing reaches 5%
false-pass inside 6 months. The downside of a false pass is capped by the account it goes on, which is why the account choice
matters.

**Which account and the $:** graduate onto the **Rapid EOD 25K at $150 a trade** (allstrats M05: paid by Jan 31 31 -> 40% /
24 -> 34%, +$113 / +$267 a month, eval fail +1.2 / +1.0 pts). Step to $300 (M06: +$620 / +$493 a month, the pre-set rule's
pick) only after 40 more real-money trades hold mean >= +0.08R. The code's default `grad_account` (ATLAS funded 25K) adds only
+$17 to +$129 a month, and it puts ATLAS's paying funded account at risk for that. 2021-25-like market: -$2 to -$9 a month either way.

The gate change is a strategy-process decision for the owner (the 40-trade gate was pre-registered 2026-11-27 and is pinned
equal to `tools/blitz_ladder.GATE` by tests). **Not changed in code here.** The proposal is above.

## 4. Bugs found and fixed (this branch)

1. **`bzl` crowded out of the status post (fixed).** `tools/pc_report.EXT_ORDER` put `bzl` near the end. Once the 2 ext posts
   were full (from 08:26 ET on Dec 2, when `tpa` joined), `bzl` was in the "cut" list of every post. The cloud's
   `python -m engine.blitz_grad decide` reads `bzl` from the feed (`card_from_feed`), so **a graduation could never become a
   Decide card**. The Ready board's BLITZ progress also went stale. Fix: `bzl` now rides right after `ck`. It is ~120 B
   (~400 B once graduated), and the lowest-priority blocks (the Brain stream, `glance` cuts) give up that room.
   Test: `tests/test_blitz_lane.py` f4/f5 (block sizes as the real Dec 2 posts). f4/f5 fail on the old order and pass on the new.
2. **Noted, not changed (privacy):** the public checklist line `ck.pl` and `p4` already name "BLITZ" ("practice on Sim101: 0
   trades today, 0 of 40 to graduate"). If BLITZ must stay off public posts, `engine/pc_checklist.pillars` needs a neutral
   label. That's the lead's call (its tests pin the word).

## Checks run
`tests.test_blitz_lane` 60/60; see the commit message for the rest (smoke, blitz suites, status-post suites).
