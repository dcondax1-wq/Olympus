# WAVE 1211 lane reentry: one second chance after a stop-out (PRE-REGISTERED, committed before any result)

Lead (tonight's autopsies): 25-31% of ATLAS MACD stops reach +1R from the original entry within 2 h
(research/wave1211/atlas-macd/after_stop.json); many LIT / ATLAS stops come right before the move.

## What was tested before (docs/TESTED_AND_REJECTED.md) and what is NEW here
- LIT, Edge hunt lane D (2026-11-22, research/edge_hunt/d/reentry.py): the engine's own 2nd trade after a STOP (any / same side /
  opposite / 30-min cool-off / same level same session bucket), 1m entries, new stop beyond the new sweep extreme. All rejected
  (same side H1 9 trades -$452 PF 0.28; same level 8 trades PF ~0). more-trades 2026-11-25: "2nd after a stop" = paper lead.
  -> NEW for LIT is only: (a) a 120-min window after the stop + same swept level (the structure still holds),
  (b) the Oct 17-Dec 3 forward window, (c) today's live config (live_model_lit.json) and the shared eval table.
  LIT is a RE-CHECK of a rejected idea, kept to 2 variants; it is expected to fail and is reported either way.
- ATLAS funded re-entry (2026-10-31, tools/atx_funded_day.py reentry, run atxd_reentry_1r): BLIND re-entry at the next bar's open
  after any ATLAS stop, same risk, the first trade's target, funded slot only. Rejected (inside a coin-flip control).
  -> NEW for ATLAS: per member (EMA, MACD, NY reclaim), NO blind entry: the re-entry needs a NEW trigger from the member's own
  entry code (its own candidate generator + filters + hours), the original level must still hold, the stop goes 1 tick beyond the
  NEW extreme (the stop-out run), member's own target / management recomputed, size by the stop, eval AND the $ ledger,
  backtest cost AND the measured +4.9 ticks.
- ATLAS deep (2026-11-15) "same-side retry skip": retries there = the member's normal trade after another member; not this.

## The rule (same for every bot, member-specific parts below)
After a trade of member m exits with a full STOP (not BE / cut / flat / target), allow AT MOST ONE re-entry for that setup:
1. Trigger: the member's NEXT own candidate that day (its own generator, filters, hours / killzone, one position at a time),
   SAME direction, entry after the stop exit. Only the first such candidate is looked at ("one shot"): if it fails a condition
   below, there is no re-entry that day.
2. Stop: 1 tick beyond the new sweep extreme = the most extreme price from the original entry bar to the new signal bar
   (long: lowest low - 1 tick), or the candidate's own stop if that is further. Size by that stop (ATLAS $500 / risk in micros,
   member min / max stop and micro caps as live; LIT: its own engine stop beyond the new sweep extreme and its size rule).
3. Target and management: the member's own rules recomputed from the new entry and risk (VIX band banked at 8R with min 1.5R
   for EMA / MACD, 2R + 15-minute check for NY reclaim, LIT's VIX band + BE at 1R + 15-minute check). No new indicators.
4. Costs in: LIT $1.90/micro + 1 tick (as lit-autopsy); ATLAS live costs (12 ticks entry incl. sim, 11 stop, $1.90 RT) AND the
   measured +4.9 ticks/entry line.

## The 9 variants (whole grid; Holm over 9)
| id | bot / member | condition on top of the rule |
|---|---|---|
| L1 | LIT | strict: the re-entry setup sweeps a level the stopped trade swept (same liquidity) AND enters <= 120 min after the stop |
| L2 | LIT | loose: next same-side LIT setup that day, any level, no time cap (= Edge D R3 re-run on today's config / new windows) |
| E1 | ATLAS EMA (London pullback) | strict: entry <= 120 min after the stop AND at the new signal close price is back beyond the original swept swing level (level = pullback low + sdepth x ATR) |
| E2 | ATLAS EMA | loose: no level / time condition |
| M1 | ATLAS MACD at a sweep | strict: <= 120 min AND the new signal close is back beyond the ORIGINAL swept LIT level |
| M2 | ATLAS MACD | loose |
| S1 | ATLAS NY reclaim | strict: <= 120 min AND the new signal close is back beyond the ORIGINAL reclaimed level |
| S2 | ATLAS NY reclaim | loose |
| A1 | ATLAS stack (E1 + M1 + S1 together on the 25K) | strict versions together, with the no-hedge rule below |

LIT implementation: engine `second` hook, max_per_day 2, second={"after": ["STOP"], "side": "same"} (the engine takes the next
same-side setup after a stop with its own stop / size / target), then L1 / L2 keep or drop that extra trade. The day's first trade
must be identical to the live run (checked; mismatches reported).
ATLAS implementation: the identity-checked research copies (research/dol-targets-2026-12-01/atlas_run.py, tools/second_*.py);
base = the live member list (identity asserted); re-entries are added after a member STOP.

## No-hedge rule (MFFU: no opposite positions on one account)
ATLAS members share the 25K: a re-entry whose holding time overlaps an OPPOSITE-direction trade of another ATLAS member is
dropped (counted and $ reported). Also reported (info only): overlaps with an opposite LIT trade (LIT runs on the 50K; would
matter only if both bots shared one account) and, for LIT re-entries, overlaps with opposite ATLAS trades.

## Splits, statistic, gates
- LIT: pick Jan 1-Jun 30 2026, check Jul 1-Oct 16, forward Oct 17-Dec 3; 2021-25 (5m) reported as reference.
- ATLAS: H1 2026 (Jan-Jun), H2 2026 (Jul 1-Dec 3), 2021-11-01..2025-12-31 (5m).
- Statistic per variant: one-sided t-test that the mean $ per re-entry trade > 0 on the out-of-sample trades
  (LIT: Jul 1-Dec 3; ATLAS: H2 2026 + 2021-25), backtest cost. Holm over the 9 p-values.
- PASS needs ALL of:
  G1 re-entry ledger net $ > 0 and PF >= 1.2 in each split (LIT: pick, check; forward not negative; ATLAS: H1, H2, 2021-25
     at backtest cost AND at +4.9 ticks);
  G2 Holm p < 0.05;
  G3 bot + re-entries vs bot alone: 10-day eval pass % not lower by more than 2 points and 10-day fail % not higher by more than
     2 points, on 25K and 50K, in both 2026 periods (LIT pick + check; ATLAS H1 + H2);
  G4 max DD not worse than the bot alone by more than 15% in any split;
  G5 >= 10 re-entry trades in 2026 (else too rare to matter).
  Anything else = REJECT (an in-sample-only win is a rejection). A PASS is still only a paper-shadow proposal for the owner.
- Report per variant: re-entry trades/week, win %, PF, net $, $/month, max DD; bot + re-entries: same + eval pass/fail % in
  10 and 30 trading days and median days to pass, Builder 25K (+$1,500, $1,000 EOD trailing) and 50K (+$3,000, $2,000).
  Eval: a fresh eval started on every session of the period, run forward up to 30 sessions (engine.analytics.simulate_eval).
  ATLAS at $500 a trade on both evals (as atlas-macd); LIT 50K at run size, 25K at half (as lit-autopsy).

No live config, bot code or STATE.md is touched. Paper research only.
