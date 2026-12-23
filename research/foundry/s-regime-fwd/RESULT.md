# s-regime-fwd: red team of RG-MAIN (2026-12-23). Verdict: numbers CONFIRMED, edge BROKEN (fragile). Forward paper log: YES.

Research only: no rule changed, nothing in engine/ or live files touched, no orders. Script: `redteam.py` -> `redteam.json`.

**Plain words.** The s-regime numbers are real: re-run gives the exact same trades and the same 4 period nets, no look-ahead,
no double counting, costs right. But the profit is a handful of trades. Take out the 3 best trades of any 2026 window and that
window loses money. Two of the five in-sample years lose. On MFFU it would blow most accounts before paying: about **5% odds of
a first payout** from a 50K or 25K eval. Keep it as a forward paper test only; never live.

## 1. Re-run: confirmed exactly
| period | trades | net $ | PF | max DD $ (committed) | max DD $ (fixed order) |
|---|---|---|---|---|---|
| 2021-10..2025-12 | 769 | +21,927 | 1.20 | 11,969 | **12,811** |
| 2026 H1 | 92 | +6,564 | 1.49 | 5,473 | 4,454 |
| Jul 1-Oct 16 | 43 | +4,973 | 1.87 | 1,562 | 1,604 |
| FRESH Oct 17-Dec 17 | 17 | +826 | 1.35 | 1,464 | 853 |
`member_trades.csv` and `days.csv` re-created byte-identical; placebo time 0.0835 / side 0.1739, DSR 0.643, ES 2025 +$4,102: all match.
**Bug found (does not change any net):** regime.py's `from_file` turns `entry_et` into epoch seconds with `//10**9` on a
microsecond datetime, so C6s / C7s / C8s carry entry/exit times 1000x too small. Sums are fine; trade ORDER is wrong, so the
published max drawdowns and "up to 6 open at once" were off (fixed order: 2021-25 DD $12,811; up to **9** open at once).

## 2. Look-ahead, seam, double counting, costs
- Stamps: every GEX and VXN value used is dated before day D (GEX median 1 day old, max 4). The first day has no VXN row -> stand aside (correct).
- Publication timing: 105 MAIN trades enter before 09:30 ET (mostly S4-5m; 8 in the prior evening). Giving ONLY those trades a
  one-session-older class: +31,570 / +6,240 / +5,968 / +498 (still positive everywhere) -> no evening-GEX leak.
- Lag every input one more session: +20,377 / +8,215 / **-1,408** / +103. The edge depends on yesterday's exact values (not a leak, but thin).
- GEX revisions: 179 days have |GEX| < 1e9 (SqueezeMetrics revises recent values). Flipping the gamma vote on all of them:
  +37,323 / +4,303 / +4,973 / +570: survives.
- Oct-16 seam (NinjaTrader MNQ bars after): fresh period +$826 from 17 trades; NR mean 0.94 -> 1.11 after the seam (wider MNQ
  wicks + a busier tape). s-volume-W5 z-scores volume and MNQ volume is 5.5x NQ, but W5 took no fresh trade. No seam artefact found.
- Double counting: 0 duplicate trades. 38 same-bar entries by two members (WVB+ZBA5 7, C6s+C8s 6...), pair correlations up to 0.62
  (WVB~s-volume-W5). TREND days stack: 42 traded TREND days average **7.2 trades, max 13** ($3,250 at risk on one market view).
- Costs: WVB file checks at $1.90 a micro round trip; whole-micro sizing (min 1, cap 20 / 40) gives slightly MORE
  (+24,771 / +7,088 / +5,495 / +1,657; 163 trades need a stop wider than $250 at 1 micro). Max |R| 21.8.

## 3. Concentration (the break)
| test | 2021-25 | 2026 H1 | Jul-Oct | fresh |
|---|---|---|---|---|
| as published | +21,927 | +6,564 | +4,973 | +826 |
| drop the 3 best trades of the period | +10,741 | **-2,162** | **-1,594** | **-917** |
| drop the 5 best days of the period | **-2,889** | **-4,638** | **-3,013** | **-1,033** |
| drop auction-IBW | +11,949 | +2,331 | +981 | +320 |
| drop auction-ONI | +27,741 | +3,906 | +6,825 | +1,612 |
auction-IBW's whole-history +$18,711 = **5 trades at 10R+ (+$20,019)**; its other 191 trades lose -$1,308. Those 5 have tight stops
(4.5-12 pts) that equal-risk sizing blows up to 10-27 micros. TREND days net +$7,935 total, of which one day (2024-09-03) is +$9,127.
Dropping any other single member keeps every period positive (table in redteam.json `drop_member`).

Per year (MAIN, $250 risk):
| year | trades | net $ | PF | max DD $ | win % |
|---|---|---|---|---|---|
| 2021 (Oct-Dec) | 25 | +3,020 | 2.39 | 635 | 64.0 |
| 2022 | 135 | **-401** | 0.98 | 6,459 | 40.7 |
| 2023 | 194 | **-2,789** | 0.91 | 9,813 | 34.5 |
| 2024 | 226 | +17,481 | 1.53 | 6,945 | 39.4 |
| 2025 | 189 | +4,617 | 1.18 | 3,802 | 39.2 |
| 2026 (to 12-17) | 152 | +12,363 | 1.57 | 4,454 | 40.8 |
24 of 61 months lose; worst 2023-11 -$5,068.

## 4. Why ES 2026 H1 loses (-$8,157, 162 trades, PF 0.68)
Both families lose: reversion -$5,260, trend -$2,897. Worst members: auction-ONI -2,053, S10-5m -1,576, auction-IBW -1,441, ZBA5
-1,325, N5 -1,082. ES got 50 RANGE + 9 TREND days in H1 (NQ: 51 + 4). The NQ winner auction-IBW loses on ES: its whole NQ H1 profit (+$4,234) is
ONE trade (02-05, +$5,451), not a repeatable effect. Worst days: 05-26 (-1,750, a TREND day where 6 trend members all stopped), 01-02, 01-22.
By month: Jan -3,267, Mar -3,716, May -1,614; only June positive.

## 5. Block bootstrap of daily P&L: odds the next 3 months (63 sessions) are net < 0
| pool | block 5 | block 10 | block 20 | median 3-mo $ | 5% worst |
|---|---|---|---|---|---|
| 2021-10..2026-12 | **37.0%** | 35.5% | 35.3% | +1,073 | -3,817 |
| 2026 only | 23.2% | 22.0% | 21.6% | +2,555 | -2,463 |
| whole history without auction-IBW | 45.8% | 44.6% | 44.7% | +294 | -4,182 |

## 6. MFFU payout sim (s-prop's mffu_sim.py, its sizing: $250 on 25K, $500 on 50K; MAE = min(r, -0.5); 4,000 paths)
| account | pool | pass eval | first payout | days to it | blown first | owner $/month | EV per eval |
|---|---|---|---|---|---|---|---|
| Builder 50K eval ($91.80) | whole | 32% | **4.8%** | 60 | 92% | $15 | -$3 |
| Builder 25K eval ($63) | whole | 34% | **5.3%** | 60 | 91% | $8 | -$13 |
| Funded 25K (start $0) | whole | - | 17.4% | 39 | 76% | $26 | - |
| Builder 50K eval | 2026 only | 40% | 8.7% | 70 | 86% | $29 | +$84 |
| Builder 25K eval | 2026 only | 42% | 9.2% | 70 | 86% | $16 | +$31 |
| Funded 25K | 2026 only | - | 26.4% | 52 | 64% | $42 | - |
Rapid 25K: 0.4% (its 30% consistency rule kills a lumpy book). MAE sensitivity min(r, -1.0) is worse (50K 3.1%, 25K 3.1%).
Label in s-prop terms: **NO** (no account reaches 50% payout odds in either pool). Same-day stacking (up to 13 trades) is why it blows.

## 7. Forward paper tracking: YES (set up, running)
`forward/run.py` (forward2 pattern): imports regime.py and every member's own lane code, thresholds frozen at full precision,
10 rule hashes in `forward/frozen.json`, START 2026-12-23. **Parity check passes** (`--parity` reproduces +21,927 / +6,564 /
+4,973 / +826 exactly). Decision pre-registered: at 40 forward trades net > 0, PF >= 1.15, forward random-day placebo p < 0.10;
early reject at -$2,000 after 20 trades; deadline 2027-12-31. ~3 trades a week -> ~13 weeks (late March 2027).
Note: the 3 unseen days 12-18..12-22 (before START) gave 1 trade, +$130; not counted.

Re-run: `python -X utf8 research/foundry/s-regime-fwd/redteam.py` (~35 s) and `python -X utf8 research/foundry/s-regime-fwd/forward/run.py`.
