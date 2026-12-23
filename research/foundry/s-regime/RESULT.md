# s-regime result (2026-12-23): 1 WATCH (the main regime switch), 0 STRONG, 6 FAIL. Forward paper only, never live money.

**Plain words.** A fixed pre-session day classifier (PREREG 17e7c779: dealer-gamma sign, prior range vs ATR20, 20-day slope, VXN
stretch; thresholds = 2021-25 percentiles of the inputs, frozen; VXN above its 2021-25 top 10% = stand aside) routed 17 foundry
members: 11 trend members only on TREND days, 6 reversion members only on RANGE days. The main switch made money in **every**
period, including all three out-of-sample ones: 2026 H1 **+$6,564** (PF 1.49), Jul 1-Oct 16 **+$4,973** (PF 1.87), fresh Oct 17-Dec 17
**+$826** (PF 1.35); 2026 as a whole +$12,363, PF 1.57, about **$1,100 a month** at $250 risk a trade, ~3 trades a week.
The same members with no gate made only +$4,293 in 2026 (PF 1.02) on 12x the trades. So the gate earns its keep on paper.

**Why it is only WATCH, not STRONG (read before getting excited):**
1. The gate beats random day picks only weakly: placebo time p 0.08, side p 0.17 (STRONG needs < 0.05); deflated Sharpe 0.64 (needs 0.95).
2. It is really a "range-day reversion" filter: gamma is positive on almost every day, so TREND days are rare (35 of 1,085 days in
   2021-25, 7 in all of 2026). Most 2026 profit is one member, the wide-IB fade (auction-IBW): +$4,234 H1, +$3,992 Jul-Oct.
3. Neighbours hold over 2021-25 (|S|>=1 +$47,404, |S|>=3 +$4,355) but each loses in a 2026 window (|S|>=1 H1 -$1,501 and fresh
   -$1,290; |S|>=3 fresh -$527): a knife-edge in 2026.
4. ES: +$4,102 over the 2025 ES window (PF 1.16) but -$8,157 in 2026 H1.
5. Prop fit is poor: max drawdown $11,969 in 2021-25 ($5,473 in 2026 H1); 50K eval pass 22.7% (2026 starts 30.2%, ~25 days),
   25K 28.5% (2026 starts 39.5%, ~15 days). Correlation with live LIT / ATLAS days ~0 (0.005 / 0.000).

## MAIN (4-vote score, |S| >= 2) at $250 risk a trade, costs in ($1.90 a micro round trip + 1 tick every fill)
| period | trades | /wk | PF | net $ | $/month | max DD $ | win % |
|---|---|---|---|---|---|---|---|
| 2021-10..2025-12 (thresholds set here) | 769 | 3.5 | 1.20 | +21,927 | +435 | 11,969 | 39.1 |
| 2026 H1 | 92 | 3.6 | 1.49 | +6,564 | +1,104 | 5,473 | 42.4 |
| 2026 Jul 1-Oct 16 | 43 | 2.8 | 1.87 | +4,973 | +1,402 | 1,562 | 37.2 |
| FRESH Oct 17-Dec 17 | 17 | 1.9 | 1.35 | +826 | +406 | 1,464 | 41.2 |
Day classes (TREND / RANGE / STAND ASIDE): 2021-25 35 / 289 / 761; 2026 H1 4 / 51 / 72; Jul-Oct 2 / 23 / 53; fresh 1 / 9 / 34.
By family (2021-25 / H1 / Jul-Oct / fresh): trend +8,870 / -3,183 / +1,955 / +292; reversion +13,057 / +9,747 / +3,017 / +534.
Top month 20% of profit. Up to 6 positions open at once. Without WVB (the only multi-day member) still positive every period
(+18,081 / +7,484 / +3,251 / +1,077).
prop_note: intraday members fit every MFFU account; WVB holds up to 5 days (needs overnight holds: no MFFU account allows it).

## Every variant (9 counted; verdict on MAIN only)
| variant | 2021-25 | 2026 H1 | Jul-Oct | fresh | PF 2026 | p time / side | DSR | ES 2025 | tier |
|---|---|---|---|---|---|---|---|---|---|
| MAIN |S|>=2 | +21,927 | +6,564 | +4,973 | +826 | 1.57 | 0.08 / 0.17 | 0.64 | +4,102 | WATCH |
| neighbour |S|>=1 | +47,404 | -1,501 | +8,766 | -1,290 | 1.11 | 0.26 / 0.21 | 0.63 | +3,322 | (sens.) |
| neighbour |S|>=3 | +4,355 | +8,625 | +1,010 | -527 | 2.21 | 0.15 / 0.03 | 0.38 | -5,413 | (sens.) |
| gamma only | +7,266 | +14,892 | -645 | +5,169 | 1.42 | 0.84 / 0.87 | 0.37 | +6,076 | FAIL |
| compression only | +79,724 | +496 | +2,154 | -8,234 | 0.94 | 0.19 / 0.12 | 0.73 | -11,268 | FAIL |
| slope only | +58,886 | +1,941 | -683 | +217 | 1.02 | 0.37 / 0.36 | 0.60 | -15,869 | FAIL |
| vol stretch only | +16,415 | +112 | +13,174 | +237 | 1.25 | 0.64 / 0.12 | 0.31 | -15,543 | FAIL |
| swapped (diagnostic) | +26,210 | -4,459 | +1,286 | -880 | 0.94 | - | 0.24 | +3,770 | FAIL |
| ungated (reference) | +163,186 | +2,342 | +2,099 | -148 | 1.02 | - | 0.90 | -28,488 | FAIL |
Swapped loses in 2026 while MAIN wins: the family-to-day matching points the right way, but p_side 0.17 says it is not yet proven.

## Members (rule F, 2021-25 only): 17 in, 9 out
TREND (11): ACDA, DUAL, ZBA5, auction-OD, auction-OTD, WVB, C6s, C7s, C8s, N5, s-volume-W5.
REVERSION (6): S4-5m, S10-5m, ACDC, auction-POC, auction-IBW, auction-ONI.
Out: auction-IBN, NR4S, NR7S, N4, S8-5m, auction-SPF, auction-ORR, s-volume-W1 (a neighbour lost in 2021-25); D4 IBS (no stop in
its trades, so it cannot be sized at $250 risk).
Native member nets re-run from lane code match the leaderboard (e.g. ACDA +18,957, S4-5m +11,179 equal risk).

## Notes
- Thresholds (2021-25, frozen): NR q33 0.788 / q67 1.102; |slope|/ATR20 q33 0.099 / q67 0.198; VXN q90 33.05; VIX q90 27.48.
- Regime nulls: 2000 draws each. Members' own lane placebos are in research/foundry/leaderboard.json.
- Re-run: `python -X utf8 research/foundry/s-regime/regime.py && python -X utf8 research/foundry/s-regime/make_results.py` (~70 s).
  When the 2021-25 1-minute history / order flow lands, the members' lanes re-run first, then this picks up their new trades.
