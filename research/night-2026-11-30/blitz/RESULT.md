# BLITZ night lane (2026-12-01): RESULT = NO (0 of 5 pass, Holm over 5). Paper research only; nothing live touched.

Pre-registered in DESIGN.md (written before any run). Engine = today's BLITZ rule (parity with tools/blitz25k_lib = engine/blitz.py:
1m 397/397 trades, 5m 2,304/2,304, same $ to the cent). Data: 2026 on NQ 1m (2025-12-29 .. 2026-11-27); 2021-25 on NQ 5m (no 1m
before 2026). $150 a trade, $1.90 a micro + 1 tick per fill; +1 tick sensitivity. Run: `python -X utf8 blitz_night.py` (16 s).

## Where BLITZ stands
- Forward paper gate: 40 trades at PF >= 1.30. The PC's real paper ledger (data/blitz_paper/trades.jsonl, lane started 2026-11-27)
  is NOT in the cloud, so the count cannot be read here; ask the PC (board / p4) for it.
- Replay on the PC's own fresh bars since the seam (2026-10-19 .. 11-26): 67 trades, 51% won, PF 1.36, +$1,381 (~$1,070 a month).
- Today's rule: 2026 Jan-Jun PF 1.63 $912/mo, Jul-Nov PF 1.41 $656/mo, 2021-25 PF 1.06 $89/mo (2024 -$144/mo), ~8.5 trades/week.

## The owner's list
| Idea | Status |
|---|---|
| Trade only with the higher-timeframe bias | daily trend / overnight / bias machine / 15m-1h BOS already rejected; weekly bias tested new (B1, B2): NO |
| Skip first / last 15 min | Already true: BLITZ's first check is 11:00, last entry 15:31, flat 15:55. S0 = identical trades |
| Dynamic target from the 1m ATR | B3: NO |
| Stop beyond the last swing | Already rejected 2026-10-29 (last 1m / 5m swing stops) - not re-run |
| Max 2 losses a day | Already rejected family (2-loss pause 11-27, one loser and done 11-24, -3R day stop live) - not re-run |
| (added) relative volume confirms the break | B4: NO |

## Numbers ($ a month; PF; trades/week; max DD) - Jan-Jun 2026 / Jul-Nov 2026 / 2021-25
| Variant | Jan-Jun | Jul-Nov | 2021-25 | PF | /wk | max DD | Holm p | why not |
|---|---|---|---|---|---|---|---|---|
| Today | $912 | $656 | $89 | 1.63 / 1.41 / 1.06 | 8.6 / 8.2 / 8.7 | -$1,314 / -$1,254 / -$4,783 | - | - |
| B1 weekly bias filter | $522 | $298 | $67 | 1.59 / 1.34 / 1.08 | 5.2 / 4.0 / 4.7 | -$931 / -$891 / -$2,941 | 1.0 | less $ everywhere, = random skips (44th / 43rd pctile) |
| B2 weekly bias size 1.5x / 0.5x | $1,028 | $782 | $113 | 1.61 / 1.46 / 1.06 | same | -$1,369 / -$1,254 / -$4,975 | 0.75 | PF lower in Jan-Jun; the extra $ is extra risk (shuffled sizes earn the same: 32nd / 65th / 54th pctile); 2021-25 2-wk fails 1.7 -> 4.0% |
| B3 target 5.9 x ATR14(1m) | $874 | $573 | $115 | 1.58 / 1.32 / 1.07 | 9.0 / 8.6 / 9.0 | -$1,029 / -$1,223 / -$4,976 | 1.0 | lower PF and $ in both 2026 halves |
| B4 relative volume >= 1 | $875 | $542 | $47 | 2.04 / 1.45 / 1.04 | 4.7 / 5.4 / 5.5 | -$931 / -$1,225 / -$2,588 | 1.0 | higher PF in 2026 (beats random skips 99th / 80th pctile) but cuts 35-45% of trades, less $, chance in 2021-25 (51st) |
| B5 combination | none survived = today | | | | | | 1.0 | - |

+1 tick each side: every variant stays PF > 1 (2021-25 1.01-1.04). Walk-forward vs today 9-10 of 19 windows (coin flip).
MFFU at $150 a trade, BLITZ alone, 40 sessions: 25K / 50K pass 26% Jan-Jun, 0% Jul-Nov for today; no variant better in both halves
with no more fails (B2 Jul-Nov 10% pass but 2021-25 fails up; B3 Jan-Jun 31.5% but Jul-Nov 0%).

## Adversarial notes
- Look-ahead: weekly bias uses the prior completed ISO week only; relative volume uses bars up to the signal close + 14 prior sessions;
  ATR at the signal bar's close; entries at the next bar's open + 1 tick (unchanged engine).
- B3's k (5.91 x ATR1m = median 1.5R) was set by a formula on Jan-Jun only; in 2021-25 (no 1m) it is ~a fixed 1.5R.
- B4 volume seam: PC bars after 2026-10-16 carry MNQ volume, measured 5.18x NQ; rescaled before comparing.
- Lead only, not a result: B4's 2026 PF jump (2.04 / 1.45) is the one thing beating random in 2026; it is chance in 2021-25 and takes
  trades away, so it can't pass the owner's "without fewer trades" rule. Worth watching on the forward paper ledger (tag rv>=1), no card.

## Line for docs/TESTED_AND_REJECTED.md (lead to add; helpers don't edit the repo)
- 2026-12-01 BLITZ night (research night-research/blitz, pre-registered DESIGN.md): weekly-bias filter / 1.5x-0.5x size, 1m-ATR target
  (5.9 x ATR14 = 1.5R median), relative-volume >= 1 gate; skip first/last 15 min = no-op (already). Jan-Jun / Jul-Nov / 2021-25 $/mo
  vs today $912 / $656 / $89: B1 $522 / $298 / $67, B2 $1,028 / $782 / $113 (PF 1.61 < 1.63, = shuffled sizes), B3 $874 / $573 / $115,
  B4 $875 / $542 / $47 (PF 2.04 / 1.45 / 1.04, 40% fewer trades). Holm 0.75-1.0. 0 pass; BLITZ unchanged, paper.
