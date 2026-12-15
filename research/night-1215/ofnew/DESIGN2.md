# Order flow ROUND 2 (night-1215-ofnew, 2026-12-15 ~23:20 ET) - PRE-REGISTERED before any of these was run

Lead's relay of the owner (12-14 22:45 ET): "study everything around order flow for the whole night, don't give me it doesn't work,
work around it and through it". Round 1 (DESIGN.md, 4 skip filters) is finished: in-sample FAIL (RESULT.md). This file freezes round 2
BEFORE any of its numbers exist. Code: `engine/of_new2.py` (frozen by sha256 once committed; the PC runs it nightly with round 1).
Paper only. Ledger: `entries2.json` / `entries2_2021_25.json` = the frozen round-1 ledgers + each trade's stored exit time (no other change).

## A. Why round 1 failed (descriptive only, no test)
For each round-1 filter: the skipped trades by bot member, by session (before 09:30 / after), by size of win (>= +3R share), and the
filter's share of the bot's big winners. Reported, never graded.

## B. The next step from round 1, frozen for the PC only (the cloud has seen these days)
Round 1 found LIT's skipped trades (toxic flow VP, accepted extreme EX) were its best. The reverse was not pre-registered, and every
cloud day and the 2021-25 proxy already show it, so it can be graded ONLY on the PC's unseen days (entries before 2026-07-23):
- B1 LIT size x1.5 when VP says toxic (rank >= 0.80), else x1.0.   B2 LIT size x1.5 when EX says accepted (share > 0.20), else x1.0.
PASS (PC): the x1.5 trades' mean R > the others' with permutation p < 0.10, sum R of the x1.5 group > 0 in each 2026 half with >= 5.

## C. Order flow for TRADE MANAGEMENT (LIT and ATLAS)
Per trade: typ6 = median |sum of 6 consecutive bars' delta| over the 24 closed 5m bars before the entry (19 sums). After the entry,
at each 5m close (bars that open at / after the entry and close before the stored exit): cvd = delta summed since the entry.
- M1 flip while losing: cvd x dir <= -2 x typ6 AND the close is against the entry -> exit at that close.
- M2 flip while winning: cvd x dir <= -2 x typ6 AND open R at the close >= +0.5R -> exit at that close.
Exit R = ((close - entry) x dir - 1 tick - 0.95 pt commission) / risk pts. 4 tests (M1, M2 x LIT, ATLAS). Already tested and not
repeated: the fixed-share versions of 12-02 (X1 / X3 at 0.15 / 0.25 of volume, X1b / X3b at 0.035 / 0.106, stacked-imbalance and
divergence exits); M1 / M2 differ by a flip measured against the trade's own pre-entry flow (typ6), not a fixed share.

## D. Order flow for EXECUTION (ATLAS: market at the 5m open today)
Limit L = the entry bar's open - dir x min(2 pts, 0.10 x stop pts) (the atlaslate rule), good for that 5m bar only; filled when the
bar trades 1 tick through L; a miss = no trade (0R). Filled: R = stored R + (ledger entry - L) x dir / risk pts (same contracts).
- E0 always the limit (reference only, graded on pc in research/night-1215/atlaslate).
- E1 the limit only when the last closed bar's delta x dir < 0 (flow leaning against = a pullback likely fills it), else market.
1 graded test (E1 vs market). Fill rate and the R given up on missed winners are reported.

## E. Order flow as a DAY-TYPE gate
IB flow imbalance I = |sum delta| / sum(buy + sell) over 09:30-10:25 (12 bars); trend day = I >= the median I of the 20 sessions
before. Only entries 10:30-15:59 are affected.
- D1 ATLAS: skip entries on rotation days (I below the median).   D2 LIT: skip entries on trend days (LIT fades sweeps).
2 tests.

## F. Never-tested literature: Kyle's lambda (Kyle 1985; Hasbrouck 1991), the thin-market flag LITERATURE.md ranks next to VPIN
lambda = sum(dp x delta) / sum(delta^2) over the last 24 closed 5m bars (dp = close - open); rank against the same clock time on the
20 days before (as VP). L1: skip when rank >= 0.80. 2 tests (LIT, ATLAS).

## G. Clean re-test of the three rules earlier lanes said to re-test "on new order-flow days only" (frozen as they were)
The 12-15 data pull brought 2026-07-23..09-26 (and 12-11..12-15) - days no earlier lane saw (their sample: 2026-09-27..11-26).
- R1 ATLAS F4 (of-filter 2026-11-30): skip when the delta summed over the closed bars after the sweep-extreme bar up to the entry x dir
  < 0 (sweep bar = the last closed bar within 6 h whose low / high is within 2 ticks of the sweep extreme, else the 36-bar extreme;
  no bar in between = keep).
- R2 ATLAS X1b (ofsignals 2026-12-02): >= 3 closed bars since entry, cum delta since entry x dir <= -0.035 x cum volume, close against
  the entry -> exit at the close, + 1 tick slippage.
- R3 ATLAS G1b (ofsignals 2026-12-02): skip when the 12 closed bars' delta sum x dir < 0 and |sum| >= 0.035 x their volume.
Graded ONLY on entries outside 2026-09-27..11-26: PASS when it adds $ AND placebo p < 0.10 (random skip / random exit of the same
count, 2,000 draws). These are real out-of-sample verdicts (few trades: ~35 ATLAS).

## Grading (cloud)
- C, D, E, F on real flow: IN-SAMPLE SMOKE (every cloud day is in-sample after round 1). Their main evidence is the PROXY (marked
  proxy): TradingView NQ1! 5m bars, BVC delta (round 1's proxy; its correlation with the real 5m delta on the 112 days is reported
  FIRST, with the 6-bar and 12-bar sums), on 2021-10..2025-10 and both 2026 halves. Proxy LEAD = adds $ in 2021-25 AND in both 2026
  halves AND 2021-25 placebo p < 0.10. A proxy lead still needs the PC's real flow (frozen here, graded there like round 1).
- Holm over the 11 cloud-graded tests (M x4, E1, D x2, L x2, R x3 = 12; B is PC-only).
- $: LIT $500, ATLAS $250 a trade at 1R; report trades/week, PF, net $, $/month, max DD $, eval pass % (round 1's sim).

## Data-size honesty
The cloud's real flow is 112 days (39 LIT / 64 ATLAS trades); one trade is 1-3% of a test. Every real-flow number here is noise-sized
except G's clean re-test, which is also small. The proxy is the only multi-year evidence and is a proxy (round 1: it agrees with the
real flow 63-90% depending on the read).
