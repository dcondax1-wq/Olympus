# WAVE 1211 lane of-edge: ORDER-FLOW EDGE - PRE-REGISTERED before any result (2026-12-10, ET evening)

Paper research only. Nothing here trades, sizes, arms, routes or touches live config / control.

What I looked at before writing this file: the LIT + ATLAS backtest ledger's trade COUNTS by hour and member (no order flow
joined, no feature computed), the bar columns of the 53 cloud days (t o h l c vol buy sell b20 ...: 5m, full Globex day,
calendar-day files in ET), and the PC's 2026-12-09 full-year line in the brief (HC 96 tr PF 1.22 +$1,973 ++; DF 69 PF 1.44
+-). No feature below was computed on any trade before this file was committed.

## Part 1: order flow at every LIT and ATLAS backtest entry (do winners and losers differ?)

Ledger (frozen, committed, backtest-derived only: no prices): `research/wave1211/of-edge/entries.json`, every trade of the
stored research backtests the fleet sim uses (`tools/money/stack_one_account`: LIT = `tools/account4_sim.load` live-parity
book, ATLAS = `tools/atlas.account_units(BASE)` with one position / max 2 a day) with entry day >= 2025-11-01 (the store ends
2026-10-16: LIT 140, ATLAS 184 = EMA 87 / MD 48 / SR 49). Per trade: id, strat, member, entry_t (epoch s), dir (+1/-1),
risk_pts, pts (backtest points result), R = pts / risk_pts. sha256 frozen in the runner.

Bars: the PC's own summaries `<day>/of/NQ_bars5m.csv.gz` (5m, delta = buy - sell, b20 = signed volume of >= 20-lot
prints). Only bars CLOSED at entry: bar open t with t + 300 <= entry_t. A trade with no closed bar in the 10 minutes before
its entry, or fewer than 27 bars in the 24 h before it, is "no data" (counted, not tested).

Six features, each splitting the trades into YES / NO (d = the trade's direction; a 0 sum counts as NO):

| code | feature | YES when |
|---|---|---|
| D1 | last closed bar's delta with the trade | delta[-1] * d > 0 |
| D6 | last 30 min of delta with the trade | sum(delta[-6:]) * d > 0 |
| GS | Globex-session CVD with the trade | sum of delta since the latest 18:00 ET (inclusive) up to entry, * d > 0 |
| AB | absorption: aggressors against the trade, price did not follow them | sum(delta[-3:]) * d < 0 AND (c[-1] - o[-3]) * d >= 0 |
| LL | large lots with the trade | sum(b20[-6:]) * d > 0 (a trade with sum 0 = NO) |
| EF | effort: heavy volume into the entry (unsigned) | sum(vol[-3:]) >= 1.5 x 3 x median(vol[-27:-3]) |

Statistic per feature: diff = mean R (YES) - mean R (NO); two-sided permutation p (2,000 label shuffles, seed 1211).
Groups: ALL (primary), LIT, ATLAS (secondary, descriptive). Halves: entry day < 2026-07-01 vs >= 2026-07-01.
Also per group: the $ of each side per micro (pts x $2 - $2.90 a trade, the of_candidates cost).

PC verdict (sessions OUTSIDE the 53-day cloud sample 2026-09-27..11-26, so the cloud smoke below never touches it):
a feature is a **LEAD** when, on ALL: n YES >= 20 and n NO >= 20, Holm-adjusted p (over the 6 features) < 0.05, diff has the
same sign in both halves AND in LIT and ATLAS separately. Else **NONE**. A LEAD becomes a pre-registered skip / size rule for a
forward test only - never a live change from this run (no order flow before the PC's tick year, so no 2021-25 check exists).

## Part 2: six new HC / DF continuation variants (same nightly run)

Mechanics = `engine/of_candidates` (frozen): RTH sessions 09:30-15:55, entry at the next bar's open, 1 micro MNQ ($2/pt),
$2.90 a trade, stop 1 tick beyond the named extreme, risk 3..CAP points, one trade a day, a bar touching both = stop, out at
the 15:55 close. HC event (base): price c[11] - o[0] and CVD delta[0..11] same non-zero sign d (09:30-10:25), enter 10:30.

| code | variant | rule | stop | target | CAP | base |
|---|---|---|---|---|---|---|
| HS | HC + breadth | HC and >= 8 of the 12 first-hour bars have delta * d > 0 | beyond bars 0..11 | 2R | 200 | HC |
| HT | HC tight stop | HC event | beyond bars 6..11 (10:00-10:25) | 2R | 120 | HC |
| HO | HC + overnight flow | HC and the overnight CVD (bars in the 15.5 h before 09:30) * d > 0 | beyond bars 0..11 | 2R | 200 | HC |
| H2 | second-hour continuation | HC (direction d) and c[23] - o[12] and sum delta[12..23] both with d (needs hm[23] = 11:25); enter 11:30 | beyond bars 12..23 | 2R | 200 | HC |
| DH | DF with the first-hour flow | the first DF event (of_candidates DF: sweep of PDH/ONH/PDL/ONL, close back inside within 3 bars, flip bar delta with the fade) whose flip bar is at 10:30-14:55 and whose direction = the HC direction d | DF's | 2R | 80 | DF |
| HE | HC let it run | HC event | beyond bars 0..11 | none: 15:55 close | 200 | HC |

Verdict (frozen; same bar as engine/of_cont): sessions outside the 53-day sample; < 30 trades = W; PASS when PF >= 1.3,
net > 0, each 2026 half (Jan-Jun, Jul-Dec) with >= 5 trades has net >= 0, AND mean R > its base's mean R on the same
sessions; else FAIL. 6 variants at once: a PASS is a lead for the quant bar (PF >= 1.15 every period, placebo p < 0.05,
DSR >= 0.95, Holm over 6), not a live rule.

## Part 3: cloud in-sample smoke (53 days 2026-09-27..11-26)

Same code on the cloud days: entries inside the window (LIT/ATLAS ledger ends 10-16, so ~3 weeks of entries) and the 6
variants. IN-SAMPLE SMOKE ONLY: it proves the code runs and the numbers are sane; no verdict.

## The PC run and the post

`engine/of_edge.py` (pure, sha256 frozen) + `engine/of_edge_night.py` (runner, same safety as engine/of_cont_night: tick
autopilot only, outside 09:25-16:10 ET, bounded, cached, own files `logs/orderflow/ofedge_*.json`, `LE_OFEDGE=0` off, never
raises, imports nothing that trades). Tiny <= 90 B in an ext block `ofe` (tools/pc_report): 
`{"n": matched trades, "e": "<D1>,<D6>,<GS>,<AB>,<LL>,<EF>" = diff in hundredths of R, "*" = LEAD, "v": "<HS>,...,<HE>" =
verdict letter + oos trades + "/" + PF x 100}`; fitted: drops n, then the PFs.
