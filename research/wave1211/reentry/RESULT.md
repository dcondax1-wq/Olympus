# WAVE 1211 reentry: one second chance after a stop-out. RESULT
**Verdict: REJECT, 0 of 9 pass (Holm p 1.0 for all). Keep LIT and every ATLAS member at one trade a setup.**
**LIT:** re-entering after a stop adds 0.1-0.2 trades a week. It lost money in Jan-Jun (strict: 2 trades -$343; loose: 8 trades PF 0.26, -$467) and in 2021-25 (strict: 15 of 15 lost, -$3,433). The +$3,922 in Jul-Oct is 2 trades, one of them a single 8R target: luck, not an edge. Same answer as Edge D on Nov 22.
**ATLAS EMA:** the strict re-entry adds 0.2 trades a week. H1 lost (PF 0.74, -$462); H2 made +$964 on just 2 trades; 2021-25 lost -$16,149 (PF 0.28, still -$14,486 at the measured +4.9 ticks). Re-entries hit target on 6% of trades; the member's own trades hit on 11%.
**ATLAS MACD / NY reclaim:** the bot's own logic almost never gives a second same-side signal after a stop: 21 of 236 MACD stops and 16 of 202 NY stops. The strict versions found 6-7 trades in 5 years and 0 in 2026, and all of them lost money.
**Why the lead doesn't pay:** "25-31% of stops reach +1R within 2 h" is true, but we can't catch it. A new trigger almost never comes, and a blind re-entry was already rejected on 2026-10-31. No live change. Nothing for the owner to decide.

Pre-registered: `DESIGN.md` (commit 9cb24b74, before any number). Code: `lit_reentry.py` (8 s), `atlas_reentry.py` (20 s), `verdict.py`.
Raw: `lit_results.json`, `atlas_results.json`, `verdict.json`. Data: NQ1! TradingView futures 1m (2026) / 5m (2021-25), to 2026-12-03.
LIT = live_model_lit.json through tools/aegis_litbase.run (1m entries; $800 risk to a 20-pt stop; $1.90/micro + 1 tick). The engine's
own 2nd-trade hook (max 2 a day, after a STOP, same side) was used, and every first trade of the day is identical to live (0 mismatches of 641).
ATLAS = the identity-checked live member copies (research/dol-targets-2026-12-01/atlas_run.py; MACD base asserted equal to 395 trades).
$500 a trade in micros, live costs (12 ticks entry incl. sim, 11 stop, $1.90 RT), plus the measured +4.9 ticks line.

## What was new vs earlier tests
- LIT: Edge D (2026-11-22) already rejected re-entry after a stop: any side, same side, opposite side, cool-off, and same level.
  New here: a 120-min window plus same swept level, today's config, and the Oct 17-Dec 3 forward window. It is a re-check, and it failed again.
- ATLAS: the 2026-10-31 test was a BLIND re-entry (the next bar's open, the first trade's target, funded slot). New here:
  each member separately; a NEW trigger from the member's own entry code; the original level must still hold; the stop 1 tick
  beyond the new extreme; the member's own target and management; eval tables; and both cost lines.

## The 9 variants: re-entry trades on their own
| id | what | 2026 trades/wk | H1 / pick: n, PF, net $ | H2 / check: n, PF, net $ | 2021-25: n, PF, net $ | +4.9-tick net 2021-25 | p (OOS) | Holm |
|---|---|---|---|---|---|---|---|---|
| L1 | LIT strict (same level, <= 120 min) | 0.10 | 2, 0.00, -343 | 2, 11.0, +3,922 (fwd 1, $0) | 15, 0.00, -3,433 | - | 0.24 | 1.0 |
| L2 | LIT loose (next same-side setup) | 0.23 | 8, 0.26, -467 | 3, 8.44, +3,803 (fwd 1, $0) | 36, 0.48, -3,763 | - | 0.23 | 1.0 |
| E1 | EMA strict (level held, <= 120 min) | 0.17 | 6, 0.74, -462 | 2, 2.90, +964 | 61, 0.28, -16,149 | -14,486 | 0.996 | 1.0 |
| E2 | EMA loose | 0.40 | 13, 0.35, -2,468 | 6, 0.63, -876 | 123, 0.39, -28,285 | -24,286 | 0.999 | 1.0 |
| M1 | MACD strict | 0 | 0 | 0 | 6, 0.59, -934 | -818 | 0.69 | 1.0 |
| M2 | MACD loose | 0.02 | 0 | 1, 0.00, -650 | 16, 0.57, -2,650 | -2,367 | 0.85 | 1.0 |
| S1 | NY reclaim strict | 0 | 0 | 0 | 7, 0.31, -1,991 | -1,845 | 0.89 | 1.0 |
| S2 | NY reclaim loose | 0.02 | 0 | 1, 0.00, -464 | 14, 0.49, -2,720 | -2,363 | 0.91 | 1.0 |
| A1 | ATLAS stack strict (E1+M1+S1, no-hedge on) | 0.17 | 6, 0.74, -462 | 2, 2.90, +964 | 72, 0.31, -18,455 | -16,570 | 0.998 | 1.0 |

Gates (DESIGN): G1 (net > 0 and PF >= 1.2 in every split, both cost lines) fails for all 9. G2 (Holm < 0.05) fails for all 9.
G5 (>= 10 re-entries in 2026) passes only for L2 and E2, and both of those lose money.

## Bot + re-entries vs bot alone (money and eval)
Eval: a fresh eval started on every session of the period, run up to 30 sessions. Pass % / fail % within 10 days, then within 30 days, then median days to pass.
| version | period | trades/wk | PF | net $ | $/mo | max DD | 25K 10d | 25K 30d | 25K med | 50K 10d | 50K 30d | 50K med |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LIT alone | Jan-Jun | 3.12 | 4.92 | +33,666 | +5,523 | -2,266 | 30.5 / 1.6 | 66.4 / 13.3 | 11 | same (25K = half size) | | |
| LIT + L1 | Jan-Jun | 3.20 | 4.73 | +33,323 | +5,467 | -2,266 | 30.5 / 1.6 | 66.4 / 13.3 | 11 | | | |
| LIT alone | Jul-Oct 16 | 2.56 | 2.88 | +9,836 | +2,648 | -1,577 | 23.1 / 0 | 57.7 / 0 | 14 | | | |
| LIT + L1 | Jul-Oct 16 | 2.69 | 3.44 | +13,757 | +3,704 | -1,836 | 35.9 / 0 | 96.2 / 0 | 14 | (2 trades: one 8R target) | | |
| LIT alone / + L1 | Oct 17-Dec 3 | 1.47 / 1.62 | 0.02 | -1,382 | -854 | -1,385 | 0 / 0 | 0 / 0 | - | | | |
| LIT alone / + L1 | 2021-25 | 2.38 / 2.45 | 0.99 / 0.96 | -664 / -4,097 | -13 / -80 | -20,662 / -23,097 | 6.2/13.9 -> 5.9/15.8 | 18.5/49.0 -> 17.7/49.0 | 15 | | | |
| ATLAS alone | H1 | 4.61 | 2.58 | +46,963 | +7,705 | -3,064 | 46.1 / 53.1 | 46.1 / 53.9 | 2 | 53.1 / 17.2 | 72.7 / 27.3 | 6 |
| ATLAS + A1 | H1 | 4.84 | 2.48 | +46,501 | +7,629 | -3,031 | 46.1 / 53.1 | 46.1 / 53.9 | 2 | 53.1 / 24.2 | 71.9 / 28.1 | 6 |
| ATLAS alone | H2 | 3.66 | 1.98 | +20,414 | +3,828 | -5,367 | 40.2 / 58.0 | 40.2 / 58.9 | 3 | 49.1 / 19.6 | 56.2 / 42.0 | 6 |
| ATLAS + A1 | H2 | 3.75 | 2.00 | +21,378 | +4,008 | -5,367 | 46.4 / 50.0 | 47.3 / 51.8 | 3 | 49.1 / 25.9 | 56.2 / 42.0 | 6 |
| ATLAS alone | 2021-25 | 5.64 | 0.83 | -77,290 | -1,507 | -94,660 | 17.2 / 82.3 | 17.2 / 82.8 | 2 | 17.5 / 70.8 | 19.1 / 80.7 | 3 |
| ATLAS + A1 | 2021-25 | 5.97 | 0.80 | -95,745 | -1,867 | -110,087 | 16.1 / 83.8 | 16.1 / 83.9 | 2 | 17.1 / 72.1 | 18.5 / 81.3 | 3 |
(ATLAS = all three members at $500 a trade on one eval, as in the member lanes. Per-member tables are in atlas_results.json.)
The H2 25K gain (+6 points of pass) comes from 2 re-entry trades. H1 is flat, the 50K 10-day fail rate rises 7 points in both halves,
and 2021-25 is worse on every line.

## No-hedge rule (MFFU: no opposite positions on one account)
- Inside ATLAS (members share the 25K), re-entries that would be open against another member's opposite trade are dropped:
  11 of E1's 80 (worth +$770), 25 of E2, 1 of M1, 4 of M2, 1 of S2, 14 of the A1 stack. All the numbers above are AFTER the drop.
- Against LIT (info only; LIT is on the 50K): 8 E1 / 20 E2 re-entries would overlap an opposite LIT trade. 4 L1 / 8 L2 LIT
  re-entries would overlap an opposite ATLAS trade. Re-entries would add hedge conflicts if the two bots ever shared an account.

## Proposed TESTED_AND_REJECTED line (the lead adds it)
- 2026-12-11 WAVE 1211 reentry: one second chance after a STOP, per bot / member (`research/wave1211/reentry/`, DESIGN 9cb24b74, 9 variants, Holm).
  - Rules: same side; a new trigger from the bot's own entry code; strict = the original level still held + <= 120 min; stop 1 tick beyond the new extreme; own target; costs in; no-hedge on.
  - LIT (re-check of Edge D): Jan-Jun 2 / 8 trades -$343 / -$467; 2021-25 PF 0.00 / 0.48. Jul-Oct +$3.9k came from 2 trades.
  - ATLAS EMA strict: H1 PF 0.74, H2 +$964 (2 trades), 2021-25 PF 0.28 -$16.1k (-$14.5k at +4.9 ticks).
  - MACD / NY: 0 strict re-entries in 2026. Their own logic re-triggers after only 7-9% of stops.
  - Verdict: 0 of 9; the "+1R after the stop" move can't be captured.
