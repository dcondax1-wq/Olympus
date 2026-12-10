# AEGIS autopsy round 2: three MACD-member filters from the Dec 9 loss. PRE-REGISTERED

This is **paper research only**. Nothing live changes.

This file is written and **committed before any number of this round is computed**.

- The three rules come from the Dec 9 autopsy (DEC9_AUTOPSY.md section 4). The coordinator asked for them one at a time.
- No threshold below is tuned after a run.
- 3 variants, one family. A Holm correction is applied over the 3.

## Priors (checked first)

- **`docs/TESTED_AND_REJECTED.md`, 2026-12-10 AEGIS "ATLAS no entries 09:30-09:35 ET"** (branch night-aegis-regime, rule C, pure skip, all three ATLAS members):
  - In 2026 it cut one S/R winner (+$851) and **0 MACD trades**. The backtest MACD never entered 09:30-09:35 in 2026.
  - In 2021-25 it cut 5 losers, −$3,330.
  - Verdict: NO, "cannot be measured in 2026".
  - **F1 below differs only in scope.**
    - It applies to the MACD member only (EMA and S/R untouched).
    - It filters *inside* the member: a skipped candidate leaves the day open for that day's next MACD candidate, as the live member would.
  - If the MACD member has no 09:30-bar entry in a 2026 half, F1 does not fire there. It is then reported as **ALREADY REJECTED (does not fire)**, not as a new finding.
- **2026-12-07 ORB grid + ATLAS member angles:** the MACD VIX >= 15 nearest miss is a different rule.
- **2026-12-01 DOL / targets studies:** these are exits, not entry filters.
- No line in TESTED_AND_REJECTED covers either of these:
  - a sweep-depth *maximum* for MACD;
  - a LIT-inducement requirement for MACD.

  The Atomic Edge round 1 "sweep depth vs a shallow touch" (INCONCLUSIVE) is about LIT, not the MACD member.

## Base (the live MACD member, unchanged)

- **Config:** `second_model.json` `macd_sweep`:
  - gen {tf 5, osc line, lv all};
  - sim {ent mkt, tgt vix, be None, tc True};
  - flt {depth 0.5, reg none, kz lon_ny, maxpd 1};
  - usd 500.
- **Trades:** the identity-checked live copy in `research/dol-targets-2026-12-01/atlas_run.py` (`md_trades`), which must show 0 identity mismatches against `tools/second_md.sim_x`.
  - The market is the live LIT market built by `research/dol-targets-2026-12-01/lit_run.py`.
  - 1m execution is `lit.bars_1m`.
- **Money:** $500 a trade, q = floor($500 / (stop pts × $2)), 0-40 micros.
  - Costs: the live ATLAS slippage ticks (`engine/costs.py`) + $1.90 a round trip.
  - Stress: +2 ticks a trade.
- **Data:** `data/NQ_5m.csv` + `data/NQ_1m.csv` (TradingView NQ1! exports; futures only), up to the data end (2026-12-03).
- **Splits:**
  - **H1** 2026-01-01..06-30. This is the PICK half: a variant must beat the base here to be considered.
  - **H2** 2026-07-01..data end (CHECK).
  - **2021-25** 2021-11-01..2025-12-31 (CHECK).

## The three variants (one at a time; each = base + one rule)

The rule is applied in the member's own selection (`second_md.greedy`). A filtered candidate is skipped, and the next candidate of the day may still trade.

- **F1, no entry on the 09:30 cash-open bar.** Skip a candidate whose entry bar (the bar after the CISD close) opens at 09:30 ET (minute 570).
- **F2, no sweep deeper than 2.5 ATR.** Skip a candidate whose sweep depth `f["depth"]` is > 2.5. This is the same measure, in the same ATR units, that the live 0.5 minimum uses.
- **F3, require LIT's inducement.**
  - Compute LIT's I-a inducement list (`engine/lit.py` `candidates`, the `idm_a` block, copied verbatim) on the MACD candidate's own data, in direction space:
    - its swept level `level`;
    - its sweep bar `sweep_i`;
    - its extreme bar `x`;
    - `leg_top` from `ref_back` 36 bars;
    - the same LIT market's 5m fractals and ATR.
  - Count the inducements with LIT's live `idm_a` [1.0 ATR, 36 bars, at least 1].
  - Skip the candidate when the count is below 1.

**Descriptive only (no verdict):** each rule as a pure skip of the base trades, with no replacement, as in the regime lane.

## Reported per variant and split (and for the base)

- **Trading results:** trades, trades/week, win %, PF, net $, $/month, max DD $, stress net $.
- **50K pass speed:** a fresh Builder 50K eval on every session, MACD-only daily $ at $500 a trade, using `tools/runlib.eval_speed`. Pass and fail % within 10 sessions, and median sessions to pass. This only runs if the runlib session list is available in this checkout; otherwise it is reported as not computed.
- **Trades removed / added by year** (2021 .. 2026): count, winners / losers, $.
- **p:** a one-sided sign-flip permutation (10,000, seed 7) of the daily $ difference vs base over H2 + 2021-25. Holm over the 3 variants.

## Pass bar (same as the regime lane's PREREG2.md, members have no frequency gate)

1. Net $ higher than base in **H1 AND H2**, and stress net $ higher in both.
2. PF not lower than base in H1 and H2.
3. 2021-25 not hurt: net $ >= base, and max DD not deeper by more than 10%.
4. 50K pass % not lower by more than 2 points, and fail % not higher by more than 2 points, in both 2026 halves (when computed).
5. Holm-adjusted p < 0.05.

**Outcomes:**
- **CANDIDATE** (owner yes/no card) = 1-5.
- **KEEP TESTING** = 1-4 only.
- **REJECT** = any of 1-4 fails.
- A variant that changes no trade in a 2026 half cannot pass 1, and is reported as "does not fire" → REJECT.

## Sanity check, not used for any decision

On the PC's own Dec 9 bars (`pc_pack_mnq_5m_2026-12-03_09.csv`, after the data end), report the 09:30 MACD candidate's F1 / F2 / F3 values:
- F1: entry 09:30 → would skip.
- F2: depth 4.25 → would skip.
- F3: LIT's log said "0 swings taken first" → expected to skip.

One trade is no evidence. It only checks that the rules are implemented as stated.

## Files

| File | What it is |
|---|---|
| `research/aegis/autopsy/run_macd_filters.py` | The runner |
| `macd_filters.json` | The raw results |
| `MACD_FILTERS_RESULTS.md` | The write-up |

The verdict lines go into `docs/TESTED_AND_REJECTED.md` if rejected, and into the site card `tools/web_public/aegis/data/autopsy.json`.
