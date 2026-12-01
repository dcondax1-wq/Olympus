# ATLAS exits for EMA (ema_lon_vix) and S/R (sr_nyreclaim): RESULT 2026-12-01

**Verdict: NO. 0 of 12 pass. Keep both members' exits as they are.** Pre-registered in `DESIGN.md` before the run.
Code `run.py` (+ `lit_units.py` for the LIT no-hedge units), numbers `results.json`. Paper research only. Nothing live changed.

## How it was tested
- The live member configs (`second_model.json`), their own simulators: `tools/second_ema.simulate` and `tools/second_sr._walk`
  (the code `engine/second.py` runs). The research copy with no rule matched the live simulators on every trade: EMA 0 of 651,
  S/R 0 of 379 mismatches. The trades are the same in every variant. Only the exit changes.
- NQ1! 5m, 2021-10 .. 2026-11-27. ATLAS costs from `engine/costs.py`: $1.90 per micro, entry 12 ticks, stop / BE / time / flat
  exits 10 ticks, targets and the +2R partial are limits. Stress test: +1 tick on each side.
- Combined book: EMA + MACD (live, unchanged) + S/R on the Builder 25K through `tools/atlas.score`. That covers account_b need
  sizing, max 2 a day, the soft daily loss, the funded safe rule, and LIT's no-hedge rule (LIT units only reach 2026-10-14;
  the armed-setup block is off). I added the session of the first funded payout.
- Holm across all 12. Daily $ vs live, with the Jul-Nov and 2021-25 sessions pooled.

## Member alone, $500 risk a trade ($/month; trades/week are the same in every row of a member)
| variant | Jan-Jun 26 | Jul-Nov 26 | 2021-25 | PF H1 / H2 / 21-25 | max DD H1 / H2 / 21-25 | Holm p |
|---|---:|---:|---:|---|---|---:|
| **EMA live** (2.34 / 1.67 / 2.57 a week) | **$2,506** | **$2,338** | -$1,106 | 1.98 / 2.48 / 0.73 | -$4.8k / -$2.8k / -$60.4k | - |
| E1 half off at +2R, runner | $1,538 | $1,785 | -$1,400 | 1.64 / 2.18 / 0.64 | -$3.8k / -$2.8k / -$72.9k | 1.0 |
| E2 time stop 60 min if never +1R | $769 | $1,483 | -$1,457 | 1.34 / 1.97 / 0.60 | -$5.4k / -$2.7k / -$80.2k | 1.0 |
| E3 target prior-day high/low | $2,209 | $1,969 | -$1,194 | 1.87 / 2.24 / 0.70 | -$4.0k / -$2.8k / -$61.9k | 1.0 |
| E4 target opposite session pool | $3,023 | $2,256 | -$1,105 | 2.23 / 2.44 / 0.72 | -$3.0k / -$2.8k / -$58.5k | 1.0 |
| E5 target 0.3 x daily ATR | $1,890 | $2,696 | -$1,545 | 1.75 / 2.76 / 0.61 | -$4.0k / -$2.8k / -$79.7k | 1.0 |
| E6 giveback guard +4R -> +1.5R | $1,894 | $2,001 | -$1,067 | 1.75 / 2.28 / 0.73 | -$4.1k / -$2.8k / -$57.5k | 1.0 |
| **S/R live** (1.13 / 0.97 / 1.53 a week) | **$1,856** | **$529** | -$226 | 3.32 / 1.54 / 0.90 | -$1.1k / -$3.1k / -$19.9k | - |
| S1 half off at +2R, runner to VIX band + BE | $2,072 | $338 | -$261 | 3.59 / 1.34 / 0.88 | -$1.3k / -$3.1k / -$25.3k | 1.0 |
| S2 time stop 60 min if never +1R | $1,783 | $529 | -$220 | 3.41 / 1.54 / 0.90 | -$1.1k / -$3.1k / -$19.6k | 1.0 |
| S3 target prior-day high/low | $1,922 | $103 | -$336 | 2.45 / 1.09 / 0.86 | -$4.1k / -$3.1k / -$30.9k | 1.0 |
| S4 target opposite session pool | $2,166 | $267 | -$274 | 2.75 / 1.21 / 0.89 | -$4.1k / -$4.2k / -$27.6k | 1.0 |
| S5 target 0.3 x daily ATR | $1,555 | $694 | -$145 | 2.46 / 1.64 / 0.94 | -$1.4k / -$3.1k / -$23.6k | 1.0 |
| S6 = S1 + giveback guard | $2,130 | $338 | -$341 | 3.66 / 1.34 / 0.84 | -$1.3k / -$3.1k / -$28.5k | 1.0 |

The stress test (+1 tick each side) gives the same ranking. No variant changes sign.

## Combined ATLAS on the Builder 25K (2-week pass / fail+stuck %, funded 25K payout)
| book | Jan-Jun 26 | Jul-Nov 26 | 2021-25 | funded: paid within 3 months / median sessions to 1st payout / $ paid in 3 months (H1 · H2) |
|---|---|---|---|---|
| **ATLAS live** (3.3 / 2.2 / 3.6 trades a week) | 57.1 / 3.4, path $1,652/mo | 40.4 / 0.0, $1,005/mo | 17.1 / 27.8, -$209/mo | 97% / 21 / $1,754 · 39% / 20.5 / $473 |
| E4 opposite session pool (nearest miss) | 60.5 / 3.4, $2,209/mo | 43.4 / 0.0, $1,330/mo | 16.6 / 26.5, -$323/mo | 100% / 20 / $1,768 · 98% / 46 / $942 |
| E5 0.3 x daily ATR | 58.8 / 3.4, $2,109/mo | 41.4 / 2.0, $1,210/mo | 15.1 / 28.4, -$466/mo | 97% / 22 / $1,531 · 94% / 44 / $699 |
| E1 / E2 / E3 / E6 | 43.7-55.5 / 3.4 | 33.3-40.4 / 0.0 | 11.4-16.9 | all lower $ |
| S1-S6 | 46.2-56.3 / 3.4-4.2 | 31.3-40.4 / 0.0 | 15.9-18.8 | all lower $ in both 2026 halves |

## Plain words
- **Nothing works.** Every partial, time stop, structure target and giveback guard loses money in at least one 2026 half.
  Most also lose on 2021-25. None is significant after Holm (all 1.0).
- **Partials and giveback guards cut the winners.** EMA makes its money on a few runs to the VIX target. Half off at +2R
  costs about $1,000 a month in Jan-Jun. A 60-minute time stop costs $1,700 a month in Jan-Jun, because EMA trades need
  hours to work. This matches the 2026-11-18 / 11-24 LIT results.
- **S/R's 2R target is already right.** Pushing it further (prior-day level, session pool, a runner) wins Jan-Jun and
  loses Jul-Nov by $200-430 a month.
- **Nearest miss: E4**, the EMA target at the far side of the Asia / overnight range. At $500 it makes +$517 a month in
  Jan-Jun but -$82 a month in Jul-Nov, and the same in 2021-25. On the 25K it looks better (2-week pass +3 points in both
  halves, funded $942 vs $473 in Jul-Nov), but that gain comes from need sizing on a closer target, not from better
  trades. The 2026-10-29 protected-swing stop was rejected for the same reason. 2021-25 is worse (-$323 vs -$209 a month).
  Holm p is 1.0. NO.
- **Side fact for the lead (not an exit idea):** at the ATLAS cost model (entry 12 ticks), EMA alone loses $1,106 a month in
  2021-25 at $500 (PF 0.73) while making about $2,400 a month in 2026. The ATLAS live 25K loses 93% of funded accounts in
  3 months in a 2021-25-like market. The money depends on the 2026-type market and on whether the 12-tick entry cost is real.
