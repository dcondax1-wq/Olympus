# Lane factory-3 result (batch night-f3, 2026-12-01): 0 of 4 pass. Verdict NO.

Pre-registered in `DESIGN.md` before the run. Factory harness unchanged; `run_lane.py` only redirects the cards to `cards/`.
NQ 5m futures 2021-11 -> 2026-11, $250 risk a trade, costs in ($1.90/micro RT, 1 tick entry, 2 tick stop/time exits).
Picked on 2026 Jan-Jun by net $; Holm across the 4 specs.

| idea (picked variant) | Jan-Jun $/mo (PF) | Jul-Nov $/mo (PF) | 2021-25 $/mo (PF) | trades/wk (Jul-Nov) | max DD Jul-Nov / 2021-25 | 50K pass % Jul-Nov | Holm p | verdict |
|---|---|---|---|---|---|---|---|---|
| 9 School Run (exit 15:55) | +$407 (1.23) | -$114 (0.93) | +$534 (1.21) | 3.15 | -$3,021 / -$10,837 | 0.9 | 0.088 | NO |
| 10 Valentini trend (no vol gate) | +$42 (1.02) | -$110 (0.95) | -$1,236 (0.47) | 3.06 | -$4,254 / -$63,954 | 10.2 | 1.0 | NO |
| 11 Raschke 80-20 (2R) | -$66 (0.56) | -$56 (0.00) | -$23 (0.87) | 0.09 | -$287 / -$2,265 | 0 | 1.0 | NO |
| 12 Raschke Anti (60 min) | +$28 (1.06) | +$854 (2.77) | -$38 (0.96) | 1.90 | -$830 / -$6,859 | 20.4 | 0.97 | NO |

Other variants (Jan-Jun / Jul-Nov / 2021-25 net): School Run 2R $2,109 / -$1,268 / $5,339; School Run CPR-gated 2R $721 / -$2,207 / $418
(1.1/wk); Valentini with the volume gate -$1,051 / -$1,346 / -$53,279; 80-20 midpoint target -$1,091 / -$287 / -$2,899; Anti 1.5R
$31 / $2,671 / -$3,727. None of them would pass either.

Adversarial checks
- Look-ahead cut check: 0 on all 4. Costs +1 tick each side (stress.json): School Run Jan-Jun $2,363 / Jul-Nov -$425 / 2021-25 $22,677;
  Anti $83 / $4,208 / -$4,429; Valentini -$463 / -$841 / -$65,932. No verdict changes.
- School Run is the only one with a real hold-out edge on history (raw placebo p 0.022, 2021-25 green every year, 2022 = $12.8k of the
  $27.6k), but it LOSES Jul-Nov 2026, its 50K eval pass rate is 0.9% Jul-Nov / 8.6% Jan-Jun, Holm p 0.088, it correlates 0.53 with
  BLITZ on Jul-Nov and it makes the LIT+ATLAS book worse in both 2026 halves. Not a card.
- Valentini continuation: the pullback-bar stop (median 13-25 pts) sits inside 5m noise; 75-80% of trades stop out in BOTH directions
  (flip placebo also loses), so continuation out of value has no edge on bars at this stop. The tick add-on (pullback delta) cannot
  rescue a -$64k 2021-25 base; not worth forward paper.
- Anti: the +$854/mo Jul-Nov is one good stretch: flat Jan-Jun, red in 2021, 2023, 2025. Classic noise.
- 80-20: 80-20 days come ~1.2/wk but the failed-extension trigger only ~0.3/wk, and it loses in all three splits.

Spec bugs fixed before results were read (rules unchanged): 8020 and Valentini first broke out of their loop on the 18:00 session-open
bar (ET minute 1080 > 11:30) and produced 0 signals; replaced with a window check. Anti's time exit first used the next bar's
timestamp; changed to signal time + 5 min (causal).

Ready lines for docs/TESTED_AND_REJECTED.md: `cards/_batch/night-f3.md` (bottom). Cards: `cards/<spec>/CARD.md`.
