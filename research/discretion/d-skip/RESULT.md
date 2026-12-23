# d-skip result (night 12-23): 0 of 16 sit-out rules pass on LIT or ATLAS. Nothing to change live.

PREREG 9e895352 (committed before any run). Code `skip.py`, full table `tables.md`, numbers `results.json`.
$ = R x $250 a trade, costs in. Replayed trades filtered (engine not re-run). Rerun: `python -X utf8 research/discretion/d-skip/skip.py` (20 s).

**Plain words.** The "pros sit out bad days" rules mostly remove as many winning dollars as losing ones on our two bots.
None beat live in both of LIT's windows (Jan-Jun pick, Jul-Oct check) or in all three of ATLAS's (2026 H1, 2026 H2, 2021-25).
None would have saved LIT's 13-trade losing streak (Oct 26 - Dec 18, -$1,926 at $250): the best rules skip 2 of the 13.
The 2-loss daily stop (R8) can never fire: LIT takes at most 1 trade a day, ATLAS at most 2. The bots already sit out by design.

## LIT (net $; live Jan-Jun +16,920 / Jul-Oct +7,437 / 2021-25 +1,824 / fresh -1,926)
| rule | Jan-Jun $ vs live | Jul-Oct $ vs live | 2021-25 | streak skipped | why it fails |
|---|---|---|---|---|---|
| R15 3 red days -> sit out 1 day | **+765** (PF 3.79) | -919 | +2,274 | 1/13 | loses the check window |
| R16 big gap > 0.5 ADR | +136 | -559 | +1,756 | 0 | loses the check window |
| R1 inside day | -2,846 | +478 | -3,230 | 2 | loses the pick window |
| R10 NQ/ES disagree | -2,838 | -2,435 | +504 | 2 | loses both |
| R3 chop ADX<20 | -4,813 | -7,695 | -420 | 0 | skips almost every Jul-Oct winner |
| R6 holiday week | -4,036 | -767 | -64 | 0 | loses both |
| R7 VIX spike | -1,836 | 0 | -1,267 | 1 | loses |
| R5, R11, R12, R13 (time windows) | -354..0 | -377..0 | -605..+756 | 0 | never better in both |
| R2, R4, R8, R9, R14 | 0 | 0 | +-1,354 | 0 | no 2026 trade touched |

## ATLAS (net $; live 2026 H1 +13,664 / H2 Jul-Dec18 +10,307 / 2021-25 +5,177)
| rule | H1 vs live | H2 vs live | 2021-25 vs live | 50K pass Jul-Oct starts | why it fails |
|---|---|---|---|---|---|
| R15 3 red days -> sit out 1 day | **+781** | **+733** | -199 | 57.7 -> 90.0% | 2021-25 short by $199 |
| R14 no entries 09:30-09:44 | -239 | **+763** | **+3,069** | 57.7 -> 91.8% | H1 short by $239 |
| R2 narrow overnight | 0 | 0 | +2,385 | same | no 2026 effect |
| R6 holiday week | -2,109 | -497 | +6,056 | same | loses 2026 |
| R7 VIX spike | 0 | -3,383 | +5,407 | same | loses H2 |
| R3 chop ADX<20 | +1,737 | -3,853 | +115 | 35.1% | loses H2 (= 12-11 atlas-shield) |
| R10 NQ/ES disagree | -1,136 | -3,756 | n/a (no ES pre-2025-04) | 51.3% | loses |
| others | <= 0 | +-338 | <= +233 | ~same | never better in all three |

## Near-miss book (8 wave-1 leaderboard near-misses, side table, not a live bot)
Only R4 (no entries 0-60 min after a CPI/NFP/PPI/FOMC release) is better in all three (+$665 / +$331 / +$156) but the book still
loses Jul-Oct (-$248), the gains are tiny and R4 is in the already-rejected news family. Not a card.

## Leads (paper only, need fresh data; NOT cards)
- R15 cool-off on ATLAS: better in both 2026 halves and lifts Jul-Oct 50K pass 58% -> 90%, but -$199 in 2021-25 = fails the rule.
- R14 first-15-min on ATLAS: +$3,069 2021-25, +$763 H2, Jul-Oct pass 58% -> 92%, but -$239 in H1 = fails.
Both are "near misses by a few hundred $" in 1 of 3 windows out of 32 tests: what luck alone produces. Re-check after Jan-Feb 2027.

## Verdict
0 pass both splits -> no yes/no cards. Live LIT / ATLAS unchanged. Line added to docs/TESTED_AND_REJECTED.md.
