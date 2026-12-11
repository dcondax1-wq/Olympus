# WAVE 1211 lane atlas-shield: pricing the ATLAS "bad-market shield" as an insurance policy (PRE-REGISTERED)

Written and committed BEFORE any shield number was computed in this lane. Paper research only: no live config, no bot code.

## Question (money)
ATLAS in a 2021-25-like market loses about $77k (backtest cost) and drags the 5-account fleet from ~$2,975 to ~$775 a month
(AEGIS item 2). Three lanes tonight each found a DEFENSIVE rule that helps 2021-25 and Jul-Dec 2026 but costs money in Jan-Jun 2026
(the pick half), so each was rejected as an always-on rule. This lane prices them honestly as INSURANCE: the premium paid in good
markets vs the loss avoided in bad ones, and tests whether a pre-registered SWITCH can cut the premium.

## What is new vs docs/TESTED_AND_REJECTED.md
The single rules were rejected tonight as always-on edges (filters-trend F09, filters-levels V09, atlas-ema 03h post-hoc tag).
Not re-judged as edges here. New: (1) the combined shield, (2) a placebo that separates "a smarter skip" from "just trading less"
(ATLAS loses in 2021-25, so ANY skip saves money there), (3) switches that turn it on only in a bad regime, (4) the fleet effect.
Older related rejections: regime gates (12-08 Atomic Edge, 11-20/11-22 regime guards, 11-17 drift switch for LIT). Those were
market-weather gates on all trades; the switch here uses ATLAS's own result line (AEGIS N40 line, never tested as a shield switch).

## Data and trades
- ATLAS book = the 3 live members (EMA London pullback, MD MACD-at-a-sweep, SR NY reclaim), identity-checked live copies, via the
  exact pipeline of `research/wave1211/filters-trend/run_filters.py` (`run_round2.atlas_trades`, `run_round4.base_rows/priced`),
  2021-11-01 .. 2026-12-03, NQ1! TradingView futures bars (`data/`). $500 risk a trade in micros (live usd500 sizing).
- Costs, both always reported: **backtest** = engine ATLAS cost (`AR.ENTRY_X` / `AR.EXIT_X`); **measured** = +4.9 ticks entry,
  +1 tick market exit (AEGIS item 4). $1.90 a micro round trip in both.
- Per-trade flags are JOINED from the committed ledgers (no recomputation): `adx14_5m` from filters-trend `ledger_features.csv`
  (strat ATLAS, member + entry_t), `lvl_V09` from filters-levels `atlas_features.csv.gz` (id = ATLAS-<member>-<epoch>; 0 = skip),
  ET entry hour from entry_t. A trade missing a flag is kept (counted and reported).

## Rules (skip the trade when the rule fires)
- **R1 chop**: 5m ADX14 < 20 for EMA and SR; < 18 for MD (atlas-macd's nearest miss).
- **R2 V09**: fading an accepted break-and-retest of PDH/PDL/PWH/PWL/ONH/ONL (`lvl_V09 == 0`; fires on MD and SR only).
- **R3 EMA 03h**: London EMA member only in the 03:00-03:59 ET hour (skip EMA entries at any other hour).
- **SH** = R1 or R2 or R3 (the combined shield).
- Reference only (not counted): F09 plain (ADX < 20 all members) to check identity against filters-trend's numbers.

## Periods
2021 (Nov-Dec), 2022, 2023, 2024, 2025, 2026 H1 (Jan-Jun, the "boom"/pick half), 2026 H2 (Jul 1 - Dec 3). 2021-25 = sum of years.

## (a) Always-on price
For each of R1, R2, R3, SH and each period, at both costs: trades, PF, net $, $/month, max DD, and DELTA vs base.
Premium = the 2026 H1 delta ($ and $/month). Cover = the 2021-25 delta and the 2026 H2 delta.
**Placebo** ("is it smarter than trading less?"): 2,000 draws that skip the SAME number of trades per member per period at random;
report the rule's delta minus the placebo mean (= "excess") and the share of draws the rule beats (one-sided p) for 2021-25 and H2.

## (b) Switches (rules fixed here, judged walk-forward year by year)
The shield (SH) is applied only on days the switch is ON; otherwise trade as today.
- **SW1 own line**: shadow stream = every base ATLAS trade in time order (taken or skipped), backtest cost, net R per micro =
  (pnl / q) / ((risk + 0.25) x 2 + 1.90) (= fleet_sim `net_r`). Before each session: sum of the last 40 trades CLOSED on earlier
  sessions. ON when the sum < -1.58R (AEGIS N40 line, calibrated by AEGIS on 2026 H1 paths before this lane); once ON it stays ON
  until the 40-trade sum is back >= 0R. OFF during the first 40 trades.
- **SW2 calm market**: ON for a session when the prior session's VIX close (`data/VIX_1d.csv`) < 15. Known before the trade.
  Honest label: AEGIS item 4 already saw "64% of the 2021-25 loss on VIX < 15 days" on this data, so SW2 is partly post-hoc.
- **SW3** = SW1 or SW2.
Pass gates for a switch (backtest cost, all required):
- G1 premium: 2026 H1 cost <= 25% of SH-always-on's H1 cost.
- G2 cover: 2021-25 saving >= 50% of SH-always-on's 2021-25 saving.
- G3 no harm late 2026: 2026 H2 net >= base - $500.
- G4 year by year: switch net >= base in at least 4 of the 5 years 2021-2025.
- G5 not just trading less: 2021-25 excess over the random-skip placebo > 0 with Holm-corrected p < 0.05 (Holm over the 7
  counted variants: R1, R2, R3, SH, SW1, SW2, SW3).
- G6 same sign at the measured cost: 2021-25 delta >= 0 and H1 cost no worse than SH-always-on's.

## (c) Fleet effect
`research/aegis/fleet/fleet_sim.py` unchanged, imported; `load()` wrapped to drop shielded ATLAS trades (join on src + entry_t;
the fleet stream ends 2026-10-16). Start state = the PC's real Dec 10 balances (`--start pc`), policy P0 (today's sizing),
1,000 paths x 126 sessions, the same seeds. Markets: H1 (Jan-Jun 2026), H2 (Jul-Oct 2026), REF (2021-25 for both bots) and
STRESS (LIT Jul-Oct + ATLAS 2021-25 = AEGIS's "ATLAS goes bad tomorrow"). Streams: base, SH always-on, SW1, SW2, SW3 (switch state =
the historical state of each trade's own day). Report net cash $/month, blow-ups per 6 months, blow-up in 60 days %.
Eval speed: the ATLAS book alone, filters-trend `span_stats` (every session a start, 60 days): 50K at $500 and 25K at half size,
pass / fail % within 10 and 30 trading days, median days, for H1 / H2 / 2021-25.

## Post-hoc discount (stated now)
All three rules were picked tonight by looking at ALL of these periods; about 105 variants were tried across the 5 source lanes
(filters-trend 24, filters-levels 23, atlas-ema 10, atlas-macd 36, atlas-ny 12). So 2021-25 and Jul-Dec 2026 are NOT out of
sample for the rules. Planning numbers: (1) use the excess over the random-skip placebo, not the raw saving; (2) then haircut that
excess by 50% for selection (a judgment, not a statistic). The only clean out-of-sample test is ATLAS's trades after 2026-12-03.

## Verdict rule
- A switch that passes G1-G6 -> PARTIAL: owner yes/no on running it (paper shadow first, owner's live phrase only).
- Else, always-on SH with positive placebo excess in 2021-25 AND H2 (Holm p < 0.05) -> PARTIAL: the priced owner question.
- Else REJECT (the shield is mostly "trade less"; the cheaper insurance is AEGIS's ATLAS-to-1-account switch on the warning line).
Owner question format: "pay $X a month in good markets to avoid -$Y a month in bad ones" (fleet $, Jan-Jun-like vs STRESS).
