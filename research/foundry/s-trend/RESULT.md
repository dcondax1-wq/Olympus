# Foundry wave 2, lane s-trend: CTA trend following: result (2026-12-22, branch night-1222-s-trend)

**Judged on the MFFU session form (addendum A): 0 STRONG, 1 WATCH (C8s), 7 FAIL.** PREREG 84f1a39f, addendum A e6b20c47
(lead note: MFFU allows holding from the 18:00 ET open to 16:10 ET next day, no weekend). Nothing changed after a run.
64 variants (8 rules x main + 2 neighbours on NQ + ES main, in the session form AND in the multi-day form, which is a reference
only). $ = at $250 risk a trade (size follows the stop), costs in ($1.90 + 1 tick every fill, every session piece).

## Session form = what MFFU allows (judged)
The system runs unchanged; the account holds its position only inside a CME session: flat at 16:00 ET every day (Friday too),
back in at the 18:00 open if the system is still long/short. Each session piece is its own round trip.

| id | rule | trades/wk | PF | net $ | $/month | max DD $ 21-25 | p side / time | DSR (n=64) | ES Apr-Dec25 / 2026 | neighbours 21-25 | month max | 50K / 25K pass (median days) | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1s | Turtle S1 daily 20/10 + skip | 0.15 | 0.45 / 0.00 / 0.17 / - | -2,524 / -867 / -399 / 0 | -50 / -147 / -113 / 0 | 2,587 | 1.00 / 0.96 | 0.00 | -502 / -401 | -2,175 / -388 | - | 0% / 0% | FAIL |
| C2s | Turtle S2 daily 55/20 | 0.10 | 0.65 / 0.87 / 0.00 / 3.17 | -1,099 / -97 / -440 / +420 | -22 / -16 / -125 / 210 | 1,852 | 0.66 / 0.71 | 0.00 | -612 / -595 | -1,183 / -662 | - | 0% / 3% | FAIL |
| C3s | Clenow 50/100 + 3 ATR trail | 0.05 | 1.31 / 0.81 / 0.00 / 0.00 | +344 / -98 / -203 / -66 | 7 / -17 / -58 / -33 | 914 | 0.41 / 0.60 | 0.01 | -385 / -912 | -79 / +6 | - | - / 100% (465) | FAIL |
| C4s | Supertrend(10,3) daily | 0.14 | 0.94 / inf / 1,740 / - | -184 / +641 / +664 / 0 | -4 / 108 / 189 / 0 | 1,117 | 0.18 / 0.29 | 0.03 | -966 / -245 | -804 / -994 | 60% | - / 16% (227) | FAIL |
| C5s | Supertrend(10,3) 4h | 0.95 | 0.96 / 0.58 / 1.04 / 1.48 | -804 / -1,494 / +59 / +294 | -16 / -253 / 17 / 147 | 3,783 | 0.60 / 0.54 | 0.00 | -1,735 / -2,252 | +1,276 / -3,576 | - | 0% / 13% (42) | FAIL |
| C6s | Supertrend(10,3) 1h | 3.03 | 1.11 / 0.76 / 0.85 / 1.08 | +8,219 / -2,363 / -866 / +239 | 163 / -400 / -246 / 120 | 5,185 | 0.21 / 0.21 | 0.04 | -2,071 / -4,364 | +760 / +9,581 | 53% | 29% (74) / 31% (24) | FAIL |
| C7s | Turtle S1 rules on 4h | 0.84 | 1.34 / 0.50 / 1.51 / 1.64 | +6,625 / -2,197 / +518 / +361 | 131 / -372 / 147 / 180 | 2,765 | 0.07 / 0.18 | 0.08 | -968 / -2,525 | +9,100 / +7,721 | 42% | 50% (239) / 33% (68) | FAIL |
| **C8s** | **Turtle S1 rules on 1h** | 3.73 | 1.15 / 1.29 / 1.31 / 1.39 | +14,064 / +2,727 / +1,815 / +1,542 | **279 / 461 / 516 / 769** | 7,866 | 0.015 / 0.055 | 0.29 | **-7,970** / -3,613 | +11,454 / +14,825 | 26% | 50% (56) / 44% (19) | (WATCH) ref |

C8s in plain words: Turtle System 1 on 1-hour bars (buy a break of the 20-bar high / sell a break of the 20-bar low, stop 2 x
the 20-bar ATR, exit on a 10-bar opposite break, skip the next signal after a winner), flat 16:00 ET every day and back in at
18:00 if still on. NQ makes money in all four periods (+$279 to +$769 a month at $250 risk), placebo side p 0.015, both
neighbours make money. Not STRONG: deflated Sharpe 0.29 (needs 0.95), time placebo 0.055, **ES loses -$7,970 Apr-Dec 2025**,
max drawdown $7,866, 2025 lost money and ~10 trades carry most of the profit. 1 micro risk ~$231 (fits $250 risk at 1 MNQ).
Corr LIT 0.04 / ATLAS 0.12. prop_note: fits MFFU (holds overnight inside one CME session, flat 16:00, no weekend).
-> forward paper tracking only, never live money.

## Multi-day form (reference only, does NOT fit MFFU)
### Plain words (multi-day reference, first run f5bc81b5)
- The famous CTA systems as CTAs run them (Turtle 20/55 daily, Clenow 50/100 + ATR trail, Supertrend daily/4h/1h) do NOT make
  reliable money on NQ 2021-26. Daily versions trade ~0.1 a week and lose or scratch; the 2026 trend did not rescue them.
- **WATCH: C8 = Turtle System 1 rules on 1h bars, held multi-day** (20-bar breakout, 2N stop, 10-bar exit, skip after a winner).
  NQ makes money in every period: PF 1.18 / 1.36 / 1.28 / 1.43, $/month +339 / +581 / +482 / +820, ~3.7 trades a week,
  placebos p 0.015 (side) / 0.045 (time), both neighbours make money (+$15.8k / +$17.4k 2021-25).
  BUT: deflated Sharpe 0.49 (< 0.95), **ES loses -$8,146 Apr-Dec 2025** (and -$2,002 in 2026), max drawdown $8,125, 2025 was
  -11R and 10 trades are 85% of all profit. Not STRONG -> forward paper tracking only, never live money.
- **No MFFU account can run any of these**: they hold overnight and over weekends; every MFFU plan (eval and sim funded) is
  intraday only, flat 16:10 ET. Eval odds below are hypothetical (C8: 50K 54% pass, median 60 days; 25K 50%, 18 days).
  The day-flat forms were already rejected (2026-12-07 V1/V2/V3/V7, wave 1).

### Numbers, multi-day reference (NQ; periods 2021-10..2025-12 / 2026H1 / 2026 Jul1-Oct16 / FRESH Oct17-Dec17)
| id | rule (source) | tf | trades/wk | PF | net $ | $/month | max DD $ 21-25 | p side / time | DSR (n=32 first run; n=64 in results.md) | ES Apr-Dec25 | neighbours 21-25 | month max | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1 | Turtle S1 20/10 + skip (Faith 2007) | 1d | 0.15 | 0.43 / 0.01 / 0.25 / - | -2,649 / -838 / -339 / 0 | -53 / -142 / -96 / 0 | 2,738 | 1.00 / 0.99 | 0.00 | -371 | -2,254 / -459 | - | FAIL |
| C2 | Turtle S2 55/20 (Faith 2007) | 1d | 0.10 | 1.04 / 0.69 / 0.00 / 1.61 | +111 / -233 / -501 / +152 | 2 / -39 / -142 / 76 | 1,738 | 0.59 / 0.57 | 0.01 | -132 | -123 / +589 | - | FAIL |
| C3 | Clenow EMA50/100 + 50d close breakout + 3 ATR(100) trail (2013) | 1d | 0.05 | 3.02 / 0.57 / 0.00 / 0.00 | +1,406 / -247 / -221 / -124 | 28 / -42 / -63 / -62 | 798 | 0.25 / 0.08 | 0.06 | -187 | +992 / +935 | 70% | FAIL |
| C4 | Supertrend(10,3) daily, SAR | 1d | 0.14 | 1.17 / 7.43 / inf / - | +563 / +422 / +557 / 0 | 11 / 71 / 159 / 0 | 1,127 | 0.20 / 0.08 | 0.09 | -984 | -167 / -260 | 56% | FAIL |
| C5 | Supertrend(10,3) 4h, SAR | 4h | 0.95 | 0.86 / 0.60 / 0.98 / 0.69 | -3,201 / -1,226 / -24 / -248 | -63 / -207 / -7 / -124 | 5,091 | 0.87 / 0.76 | 0.00 | -1,876 | -491 / -5,561 | - | FAIL |
| C6 | Supertrend(10,3) 1h, SAR | 1h | 3.03 | 1.12 / 0.77 / 0.76 / 1.08 | +8,575 / -2,300 / -1,488 / +199 | 170 / -389 / -423 / 99 | 4,971 | 0.27 / 0.28 | 0.06 | -1,992 | +2,781 / +8,501 | 53% | FAIL |
| C7 | Turtle S1 rules on 4h, multi-day | 4h | 0.84 | 1.34 / 0.43 / 1.82 / 1.01 | +6,687 / -2,485 / +785 / +7 | 133 / -420 / 223 / 3 | 2,961 | 0.12 / 0.22 | 0.11 | -342 | +8,895 / +7,037 | 42% | FAIL |
| C8 | Turtle S1 rules on 1h, multi-day | 1h | 3.73 | 1.18 / 1.36 / 1.28 / 1.43 | +17,107 / +3,438 / +1,695 / +1,643 | 339 / 581 / 482 / 820 | 8,125 | 0.015 / 0.045 | 0.49 | -8,146 | +15,785 / +17,434 | 21% | (WATCH) ref |

- Eval odds (hypothetical, daily mark-to-market, start every day): C8 50K 53.9% (median 60 days), 25K 49.7% (18 days);
  C7 45.8% (227) / 31.2% (60); C6 32.7% (86) / 29.0% (25); the rest ~0-24%. Prices: 50K $91.80, 25K $63 / $43, Rapid 25K $97.20.
- Correlation with live LIT / ATLAS days: all within -0.04..+0.12 (C8 0.04 / 0.12).
- 1 micro risk (median stop): C8 $231, C6 $458, C7 $515; daily systems $1,000+ a micro -> at $250 risk the daily ones cannot
  even take 1 micro.
- prop_note (all 8): needs overnight + weekend holds: no MFFU account allows it.

## 3 closest FAILs (multi-day reference; session form: C7s, C6s, C4s the same way, numbers above)
1. **C7 Turtle on 4h**: +$6,687 2021-25 (PF 1.34) but lost 2026 H1 (-$2,485, PF 0.43), placebos 0.12 / 0.22, ES -$342.
2. **C6 Supertrend 1h**: +$8,575 2021-25 but lost 2026 H1 (-$2,300) and Jul-Oct (-$1,488), placebos 0.27 / 0.28, ES -$1,992.
3. **C4 Supertrend daily**: positive 2021-25 / H1 / Jul-Oct but 0 trades in the fresh window (one long hold), a neighbour loses,
   56% of profit in one month, ES -$984.

## Honest limits
- ES 1h exists only from 2025-04-13: "ES 2021-25" = Apr-Dec 2025; daily ES rules barely warm up (C2/C3 have a few trades).
- 1h bar simulation: stop levels fill at the level or the 1h open on a gap; if an exit and an entry both touch in one 1h bar
  the exit is taken and the entry waits (slightly conservative). Weekend gaps through stops are real (C8 worst trade -2.4R).
- Session form: half days (13:00 / 13:15 close) are not modelled (flat 16:00 on the 1h bars); a few days a year.
- Placebos are simplified (side: same entry/exit times, random side; time: same side + holding length at a random 1h bar, no stop).
- C8's profit is lumpy: 10 of 993 trades = 85% of the profit; 2023 flat, 2025 -11R. That is how trend following looks, but it
  also means a short forward test proves little.

## Re-run
`python -X utf8 research/foundry/s-trend/run_strend.py` (or `--data <folder>`); needs only data/NQ_1h.csv + ES_1h.csv.
When the PC's 2021-25 ES history lands in data/ES_1h.csv, the same command gives the full ES 2021-25 check.
