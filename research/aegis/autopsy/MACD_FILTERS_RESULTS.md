# AEGIS autopsy round 2: three MACD filters from the Dec 9 loss. RESULTS

Paper research only. Nothing live changed.

- Pre-registered in `MACD_FILTERS_PREREG.md`, commit 0ffea2239, before any number was computed.
- Runner: `python -X utf8 research/aegis/autopsy/run_macd_filters.py` (about 20 s). Raw numbers: `macd_filters.json`.

## Verdict: 0 of 3. No owner card.

| Filter | Verdict | Why, in one line |
|---|---|---|
| F1: no entry on the 09:30 cash-open bar | **ALREADY REJECTED (does not fire)** | The backtest MACD member never entered on the 09:30 bar in 2026 (0 of 52 trades), so 2026 is unchanged. Same finding as the regime lane's line. |
| F2: no sweep deeper than 2.5 ATR | **REJECT** | Cuts 2026 winners: H1 −$5,658, H2 −$832. Its 2021-25 net is also $90 worse. |
| F3: require LIT's inducement | **REJECT** | H1 −$3,129 (it cuts one +$3,621 winner). 2021-25 −$3,639. Only H2 is better (+$1,302). |

## How the test ran

- **Base:** the live `macd_sweep` member exactly as `second_model.json` has it.
  - It is the identity-checked copy in `research/dol-targets-2026-12-01/atlas_run.py`: 0 mismatches vs `second_md.sim_x` on 2,638 candidates.
  - The runner's own selection gives the same 395 trades as `atlas_run.md_trades`.
- **Money:**
  - $500 a trade, 0-40 micros.
  - Live ATLAS costs: entry slip 2.75 pts, stop slip 2.25 pts, $1.90 a round trip.
  - Stress: +2 ticks a trade.
- **Data:** NQ1! 5m + 1m (TradingView futures exports) up to 2026-12-03, 1,312 sessions.
- **How each rule works:** it skips a candidate inside the member's own selection (`second_md.greedy`). The day stays open, so the next MACD candidate that day can still trade, as the live member would.
- **F3 check:** F3 uses a verbatim copy of LIT's `idm_a` block.
  - The copy gives LIT's own answer on all 8,923 LIT candidates (0 mismatches).
  - It is then applied to the MACD candidate's own swept level, sweep bar and extreme bar.

## Numbers (MACD member alone, $500 a trade, costs in)

| Split | Rule | Trades | /week | Win % | PF | Net $ | $/month | Max DD $ | Stress net $ | 50K pass / fail in 10 sessions | Days to pass (median) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H1 2026 (pick) | base | 29 | 1.13 | 37.9 | 3.21 | +20,375 | +3,343 | −3,107 | +20,177 | 40.6 / 3.1 % | 10 |
| | F1 | 29 | 1.13 | 37.9 | 3.21 | +20,375 | +3,343 | −3,107 | +20,177 | 40.6 / 3.1 % | 10 |
| | F2 | 20 | 0.78 | 35.0 | 3.22 | +14,717 | +2,414 | −2,674 | +14,568 | 27.3 / 0.8 % | 5 |
| | F3 | 27 | 1.05 | 37.0 | 2.97 | +17,246 | +2,829 | −3,107 | +17,059 | 39.8 / 3.1 % | 11 |
| H2 2026 (check) | base | 23 | 1.03 | 30.4 | 1.85 | +6,148 | +1,153 | −2,247 | +6,017 | 12.5 / 0.0 % | 7.5 |
| | F1 | 23 | 1.03 | 30.4 | 1.85 | +6,148 | +1,153 | −2,247 | +6,017 | 12.5 / 0.0 % | 7.5 |
| | F2 | 19 | 0.85 | 26.3 | 1.78 | +5,316 | +997 | −3,017 | +5,194 | 12.5 / 0.0 % | 7.5 |
| | F3 | 20 | 0.89 | 35.0 | 2.26 | +7,450 | +1,397 | −1,746 | +7,334 | 12.5 / 0.0 % | 7.5 |
| 2021-25 (check) | base | 338 | 1.58 | 18.0 | 0.94 | −9,320 | −183 | −41,786 | −12,418 | 12.7 / 16.4 % | 12 |
| | F1 | 335 | 1.56 | 18.5 | 0.97 | −4,507 | −88 | −37,528 | −7,557 | 12.8 / 15.5 % | 12 |
| | F2 | 233 | 1.09 | 18.5 | 0.91 | −9,410 | −184 | −34,206 | −11,504 | 10.1 / 6.4 % | 15 |
| | F3 | 262 | 1.22 | 17.2 | 0.89 | −12,959 | −254 | −37,332 | −15,308 | 11.5 / 10.1 % | 14 |

How the pass columns are measured:
- "50K pass / fail" uses `tools/runlib.eval_speed`: a fresh Builder 50K eval on every session, MACD-only days.
- Trades/week is the MACD member alone. Members have no 2-4 a week gate. The ATLAS account trades all three members.

## Pass bar (pre-registered)

| Gate | F1 | F2 | F3 |
|---|---|---|---|
| 1. Net and stress net higher in H1 AND H2 | no (no change) | no | no (H1 −$3,129) |
| 2. PF not lower in H1 and H2 | yes | no (H2 1.78 < 1.85) | no (H1 2.97 < 3.21) |
| 3. 2021-25 net ≥ base, DD not over 10% deeper | yes | no (−$90) | no (−$3,639) |
| 4. 50K pass not −2 pts, fail not +2 pts, both halves | yes | no (H1 pass 40.6 → 27.3 %) | yes |
| 5. Holm p < 0.05 (sign flip on daily $ over H2 + 2021-25) | no (raw 0.064, Holm 0.19) | no (Holm 1.0) | no (Holm 1.0) |

## What each filter touched

### F1 (09:30 bar)

- **2026:** 0 trades removed or added in either half.
- **2021-25:** 4 losers removed (2022 one, 2024 two, 2025 one: −$2,551). One replacement trade was added in 2024, a +$2,263 winner.
- **Total effect:** 2021-25 net improves by +$4,813 (raw p 0.064, Holm 0.19).

How F1 differs from the regime lane's rejected rule C ("ATLAS no entries 09:30-09:35 ET"):
- F1 is MACD-only, so it does not cut S/R's +$851 2026 winner.
- F1 skips inside the member. On one 2024 day that let the next MACD candidate trade, the +$2,263 winner.
- Rule C was a pure skip on all three members.

Neither version can be measured in the pick half, so the answer is the same: **not a filter question**. The 2021-25 gain is 5 trades in 5 years.

### F2 (depth > 2.5 ATR)

- Removes 131 base trades (14 in 2026), about 2 a month.
- **2026:**
  - The deep sweeps it removes are net **+$5,841** (6 winners). Two of them are the +$3,648 (Apr 16) and +$3,543 (Jun 17) shorts.
  - One replacement trade lost −$650.
- **2021-25:** the max DD is smaller (−$41.8k → −$34.2k), but net is not better.
- **Summary:** deep sweeps lose often but pay the biggest winners.

### F3 (LIT inducement)

- Removes 90 base trades (6 in 2026).
- **H1:** the cost is one +$3,621 winner (Feb 19).
- **H2:** it removes 4 small losers and adds one −$490 replacement trade.
- **2021-25:** it removes winners as well as losers (2024 +$4,134, 2025 +$5,107 removed), so net falls −$3,639.

## Dec 9 sanity check (PC's own bars, after the data end; one trade, not evidence)

These numbers come from rebuilding engine/second.py's MACD member on the PC day-pack bars. It gives the same 09:30 short at 26,588.75.

- **F1:** entry minute 570, so it **would skip**. As expected.
- **F2:** depth 4.25 ATR, so it **would skip**. As expected.
- **F3:** count 1, so it **would NOT skip**. This was **not as expected**. The pre-registration said "expected to skip".
  - MACD's swept level is the Frankfurt high 26,527.25. Above it, a swing high at 0.70 ATR, 14 bars old, was taken first, so the count is 1.
  - LIT's own candidate on the same bars swept 6 levels. It measures from the **nearest** one, the build-up high 26,504.5.
  - From that level LIT finds only one swing (1.28 ATR, 5 bars), which is too far. So LIT's count is 0 and LIT says "no inducement".
  - So the pre-registered F3 (the MACD candidate's own level) is not the rule that blocked LIT on Dec 9.
  - "Use LIT's nearest swept level for MACD" would be a **new idea**. It needs its own pre-registration and was **not** tested here, so there was no tuning after the result.

## What this means

None of the three Dec 9 ideas improves the MACD member on the data we have.

- The 09:30 bar cannot be judged from 2026, because the backtest never trades it.
- Deep sweeps and missing inducements are where some of the member's biggest 2026 winners came from.

The Dec 9 loss stays an autopsy finding (DEC9_AUTOPSY.md), not a filter change.
