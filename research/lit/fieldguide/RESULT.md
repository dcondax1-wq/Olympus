# Textbook LIT vs our LIT: RESULT (2026-12-21, research only, no live change)

1. **Verdict: all 5 variants FAIL** (PREREG.md, commit cc657d3b; O2 added post-hoc in addendum 26cd2d75). None beats live LIT in both 2026 halves. All trade below 2 a week.
2. **Textbook LIT as the teachers write it** (HTF bias, inducement, sweep in the London/NY window, swing RBOS, FVG entry, target the opposing liquidity): 0.6 trades a week. It made +$180/month in Jan-Jun, then **-$698/month Jul-Oct (10 losses in a row)**. Placebo p 0.30 (random direction does as well).
3. Entering at the break instead of the FVG (T2), or dropping the bias (T3), **loses in both 2026 halves**. T3 is the only one that makes money in 2021-25 (+$222/month, PF 1.21), and it loses $580-$703 a month in 2026.
4. **Our LIT + 4H trend bias (O1)** skips 8 of the 13 fresh-window trades, including 6 of the 9 losers. Fresh: **-$767 instead of -$1,941**. 2021-25: +$46/month instead of +$31.
5. The cost of O1: it **halves the 2026 profit** (Jan-Jun $1,636/month vs $2,493; Jul-Oct $747 vs $2,002) and trades 1.1-1.5 a week. 50K 2-week pass falls from 41-42% to 24-34%. It fails the verdict rule.
6. Live LIT itself, at $250 risk: 2026 H1 +$2,493/month (PF 3.12), Jul-Oct +$2,002 (PF 2.62), fresh -$906 (13 trades, 1 small win), 2021-25 +$31 (PF 1.03).
7. **5m-only live LIT** (no 1-minute entry): 2026 H1 +$278/month, Jul-Oct +$458, 2021-25 +$55. The 1-minute entry is most of LIT's 2026 money.
8. Plain answer: the "real" textbook LIT does **not** test better on NQ futures than ours. It trades less and loses in 2026.
9. The one textbook rule that would have dodged most recent losses is the **HTF bias**: the losers shorted an up-trend or bought a down-trend. That rule also skips about half of 2026's winners.
10. Only hands-on, non-public parts remain untested (the friends' discretion, 1m/3m RBOS on 1-minute data, news days). **LIT stays paused** as the owner decided. Next test: the NQ 1-minute 2021-25 check.

## Numbers at $250 risk a trade (size follows the stop, costs in: $1.90 RT per micro + 1 tick each side)

| variant | trades/wk (H1) | PF 2026H1 / Jul-Oct / fresh / 2021-25 | $/month H1 / Jul-Oct / fresh / 2021-25 | max DD $ (H1 / Jul-Oct / 21-25) | longest losing run (21-25) | 50K 2-week pass H1 / H2 | placebo p |
|---|---|---|---|---|---|---|---|
| **L0 live LIT** (1m in 2026) | 3.12 | 3.12 / 2.62 / 0.03 / 1.03 | +2,493 / +2,002 / -906 / +31 | 1,939 / 1,282 / 10,776 | 10 | 41.4% / 42.3% | - |
| L0-5m live LIT, 5m entries | 2.11 | 1.26 / 1.48 / 0 / 1.05 | +278 / +458 / -353 / +55 | 2,792 / 1,121 / 10,364 | 10 | - | - |
| **O1 live LIT + 4H bias** | 1.52 | 4.16 / 2.25 / 0 / 1.08 | +1,636 / +747 / -358 / +46 | 1,163 / 1,538 / 3,908 | 13 | 33.6% / 24.4% | - |
| **T1 textbook LIT** | 0.62 | 1.42 / 0 / 1.21 / 1.09 | +180 / -698 / +77 / +43 | 1,285 / 2,593 / 4,918 | 15 | 3.9% / 0.0% | 0.30 |
| T2 textbook, entry at the RBOS | 1.05 | 0.73 / 0.19 / 2.37 / 1.16 | -226 / -844 / +812 / +128 | 2,093 / 3,133 / 6,506 | 17 | 0.0% / 0.0% | 0.21 |
| O2 live LIT, skip minor sweeps with a major pool <= 2 ATR beyond (post-hoc) | 2.66 | 2.94 / 2.57 / 0.03 / 0.96 | +2,053 / +1,669 / -668 / -43 | 1,682 / 1,465 / 9,566 | 11 | 39.8% / 38.5% | - |
| T3 textbook, no bias | 1.45 | 0.54 / 0.54 / 0.91 / 1.21 | -580 / -703 / -79 / +222 | 3,943 / 3,630 / 6,322 | 13 | 3.9% / 2.6% | 0.31 |

- Win % (no breakevens counted for L0-5m): L0 26% / 38% / 8% / 27%; O1 28 / 35 / 0 / 27; T1 38 / 0 / 25 / 30; T2 26 / 12 / 44 / 31;
  T3 19 / 19 / 22 / 31 (H1 / Jul-Oct / fresh / 2021-25). L0-5m 13 / 30 / 0 / 17.
- 50K eval: a fresh eval at every session, two-week style sizing (one target hit passes, capped at 40% of the room, the $1,000 daily
  loss and 40 micros), $3,000 target, $2,000 EOD trailing. 50K 2021-25 2-week pass: L0 10.8%, O1 8.1%, T1 7.4%, T2 8.2%, T3 17.5%.
  $ per eventual pass at $91.80: L0 $115 / $98 (H1 / H2), O1 $132 / $121, T1 $193 / none.
- Placebo = harness.placebo, random direction, 200 draws, net $ over all periods. O1 / L0 are engine trades with 1m management
  that the 5m re-sim cannot rebuild, so they have no placebo.
- Signal funnel (all days 2021-26): T1 265 signals -> 159 fills; first-setup skips: 399 against the bias, 382 no FVG in the break, 60 no 2R
  pool, 32 stop > 125 pts.

**O2 (autopsy idea, "the first small pool is the inducement"):** loses money in both 2026 halves and in 2021-25 compared with live LIT
(sensitivity N=1: +$2,569 / +$2,104 / -$75; N=3: +$1,907 / +$1,714 / -$13 a month; the verdict uses N=2 only). In the fresh window it
skips 11-10, 11-16, 12-02 and does NOT skip the autopsy's 10-28 (swept the Asia high = a major pool), 12-01 or 12-03 (no unswept
major pool within 2 ATR by the bot's own pool map at entry). The "wait for the major sweep" sub-variant needs an engine change and was not run.

## The 13 fresh-window live LIT trades (Oct 26 - Dec 18; includes live 11-16, 12-03, 12-15)

| day | live LIT | 4H bias | O1 (+bias) | T1 | T2 | T3 |
|---|---|---|---|---|---|---|
| 10-26 | SHORT BE 0R | down | kept | - | - | - |
| 10-27 | SHORT stop -1R | up | **skip** | - | LONG +2.59R | - |
| 10-28 | SHORT stop -1R | up | **skip** | - | - | SHORT -1R |
| 11-03 | LONG time +0.2R | down | skip | - | - | - |
| 11-10 | LONG stop -1R | up | kept | - | - | - |
| 11-11 | SHORT cut -0.3R | up | **skip** | - | - | - |
| 11-16 | LONG stop -1R | down | **skip** | - | - | - |
| 12-01 | LONG stop -1R | up | kept | - | - | - |
| 12-02 | LONG BE 0R (live: +8R) | up | kept | - | LONG +2.18R | - |
| 12-03 | LONG stop -1R | up | kept | - | - | - |
| 12-15 | LONG BE 0R | down | skip | SHORT -1R | SHORT -1R | SHORT -1R |
| 12-17 | SHORT cut -0.5R | up | **skip** | - | - | - |
| 12-18 | SHORT stop -1R | up | **skip** | - | - | - |

The 4H bias skips 8 of 13 (6 of the 9 losers). The textbook models mostly don't trade on these days (- = no setup).

## Limits (honest)
- Textbook variants run on 5m only (the harness is 5m). UrsusNQ's framework uses a 1m chart and a 3m RBOS. That would need
  1m bars, which exist only from 2025-12; it is not tested here.
- "Inducement", "HTF bias" and the RBOS deadline have no published numbers. The defaults are in PREREG.md and were fixed before the run.
- The friends' exact rules and discretion (SMT, "timing", left-side mitigation) are not public and were not tested.

Files: `textbook.py` (all variants, rules = PREREG.md), `live5m.py`, `results.json`, `LIT_FIELD_GUIDE.md`, `PREREG.md`.
