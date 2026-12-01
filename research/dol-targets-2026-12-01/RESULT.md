# Draw-on-liquidity (DOL) targets for LIT + ATLAS: RESULT

**Verdict: NO. 0 of 50 pass. No bot has a DOL rule that beats today's target in Jan-Jun 2026 (the pick half), so there is nothing to pick.
Keep every target as it is. No yes/no card.**
Pre-registered in `DESIGN.md` (commit 5346db3ca, pushed before any number). Code: `dol.py` (liquidity map + rules), `lit_run.py`,
`atlas_run.py`, `verdict.py`. Numbers: `lit_results.json`, `atlas_results.json`, `verdict.json`. Paper only, nothing live changed.

## Plain answer to "you're using RR instead of draw on liquidity"
- Built a full liquidity map at each entry, using only closed 5m bars: equal highs and lows, prior-day H/L, prior-week H/L,
  Asia / London / NY session H/L, today's 09:30-10:00 opening range, the latest untapped 1h FVG and 00/50 round numbers.
  Only pools not yet swept count. The target = the first pool at least 1.0R or 1.5R away, in 5 versions (A-E).
- **DOL targets get hit 1.5-2.5x more often. They still lose money.** LIT's target is hit 19% / 21% of the time now
  (Jan-Jun / Jul-Nov). With "first pool, any kind" it is hit 40-48% / 34-36%. The average target falls from 6.1R to about
  1.5-2R, though. LIT's and ATLAS's money comes from a few 5-8R days. The nearest pool is almost always a round number or a
  small level 1.5-2R away, so it cuts those days off.
- **Strongest pools only (A)** is the closest. LIT A: Jan-Jun $3,727-4,167 a month vs $5,456 now, Jul-Nov $2,024-2,142 vs $1,714,
  2021-25 about even. It wins the second half and loses the first by $1,300-1,700 a month. The protocol says that is a NO.
  ATLAS EMA A is the same story: Jul-Nov +$87-179 a month, Jan-Jun -$1,085-1,443 a month.
- Best raw p = LIT A1.5 0.12. After Holm over 50, every p = 1.0.

## How it was tested
- The live simulators (EMA `second_ema.simulate`, MACD `second_md.sim_x` + greedy, S/R `second_sr._walk`, LIT `lit_edge.manage`
  on the live `lit_final` run) were copied, and only the target was changed. **Identity: 0 mismatches.** EMA 0 of 651, MACD 0 of 2,631
  candidates, S/R 0 of 379, LIT 0 of 638 trades, and the wrapped live lists 0. Entries, stops, size, BE and the 15-minute checks stay as they are.
- Look-ahead free: at the fill time the map sees only 5m bars that have already closed. "Swept" means a later seen bar traded through
  the level. Round numbers use the real contract price (roll offsets from `data/NQ_rolls.json`).
- Costs: ATLAS $1.90 a micro, entry 12 ticks, stop / market exits 10 ticks, targets as limits (rule E costs each half). LIT +1 tick
  on entry and on non-target exits. Data: NQ1! 1m / 5m, **ending 2026-11-27 13:15 ET**. Pick on Jan-Jun 2026, check on Jul-Nov 2026 and 2021-25.
- Money per bot at a fixed size (ATLAS $500 a trade, LIT live size). Accounts: ATLAS combined on the Builder 25K (2-week eval pass,
  funded first payout). LIT on the Zlarior Builder 50K at the owner's sizing (two_week room_f 0.4 to session 80).
- Trades per week never change (same entries): LIT 3.1 / 2.2, ATLAS all 4.6 / 3.6 a week (H1 / H2).

## The sweep ($ a month; each cell = MIN_R 1.0 / 1.5; today's target in bold)
| bot / rule (MIN_R 1.0 / 1.5) | Jan-Jun 2026 $/mo (pick) | Jul-Nov 2026 $/mo | 2021-25 $/mo | PF Jan-Jun / Jul-Nov | target hit % H1 / H2 | eval 2-wk pass H1 / H2 |
|---|---:|---:|---:|---|---|---|
| **ATLAS all 3 today** | **$7,705** | **$3,459** | -$1,514 | 2.58 / 1.9 | - | 57.1 / 40.4% |
| ATLAS all 3 A strongest tier | $5,751 / $6,125 | $3,071 / $3,163 | -$2,144 / -$1,784 | 2.09-2.16 / 1.74-1.76 | - | 47.9-49.6 / 21.2-31.3% |
| ATLAS all 3 B any tier | $1,374 / $3,012 | $806 / $1,625 | -$2,627 / -$2,192 | 1.31-1.64 / 1.22-1.44 | - | 17.6-30.3 / 14.1-16.2% |
| ATLAS all 3 C draw through near pool | $3,196 / $3,053 | $1,034 / $1,697 | -$2,254 / -$2,029 | 1.67-1.61 / 1.26-1.43 | - | 32.8-31.9 / 11.1-14.1% |
| ATLAS all 3 D nearer of pool / today | $1,342 / $3,076 | $806 / $1,512 | -$2,594 / -$2,219 | 1.3-1.67 / 1.22-1.41 | - | 17.6-29.4 / 14.1-16.2% |
| ATLAS all 3 E half at pool 1, rest pool 2 | $2,409 / $3,704 | $1,377 / $2,306 | -$2,452 / -$2,259 | 1.54-1.79 / 1.38-1.62 | - | 19.3-26.9 / 13.1-20.2% |
| **ATLAS EMA today** | **$2,506** | **$2,338** | -$1,106 | 1.98 / 2.48 | 18.3 / 25.0 |  |
| ATLAS EMA A strongest tier | $1,063 / $1,421 | $2,425 / $2,517 | -$1,114 / -$1,075 | 1.42-1.56 / 2.53-2.58 | 23.3-23.3 / 22.2-19.4 |  |
| ATLAS EMA B any tier | $236 / $870 | $1,068 / $1,240 | -$1,531 / -$1,345 | 1.1-1.36 / 1.72-1.82 | 36.7-33.3 / 52.8-44.4 |  |
| ATLAS EMA C draw through near pool | $1,001 / $1,316 | $1,155 / $1,425 | -$1,390 / -$1,399 | 1.41-1.54 / 1.75-1.93 | 33.3-33.3 / 38.9-36.1 |  |
| ATLAS EMA D nearer of pool / today | $236 / $870 | $1,068 / $1,240 | -$1,498 / -$1,317 | 1.1-1.36 / 1.72-1.82 | 36.7-33.3 / 52.8-44.4 |  |
| ATLAS EMA E half at pool 1, rest pool 2 | $736 / $1,486 | $1,500 / $1,860 | -$1,403 / -$1,318 | 1.3-1.61 / 2.01-2.24 | 36.7-33.3 / 52.8-44.4 |  |
| **ATLAS MACD today** | **$3,343** | **$591** | -$183 | 3.21 / 1.46 | 27.6 / 9.5 |  |
| ATLAS MACD A strongest tier | $3,004 / $3,020 | $288 / $288 | -$597 / -$473 | 2.98-2.99 / 1.22-1.22 | 37.9-34.5 / 14.3-14.3 |  |
| ATLAS MACD B any tier | $52 / $597 | -$405 / -$134 | -$574 / -$560 | 1.04-1.44 / 0.66-0.89 | 48.3-41.4 / 33.3-28.6 |  |
| ATLAS MACD C draw through near pool | $745 / $620 | -$136 / $83 | -$511 / -$472 | 1.55-1.43 / 0.89-1.07 | 44.8-37.9 / 33.3-28.6 |  |
| ATLAS MACD D nearer of pool / today | $52 / $597 | -$405 / -$134 | -$575 / -$560 | 1.04-1.44 / 0.66-0.89 | 48.3-41.4 / 33.3-28.6 |  |
| ATLAS MACD E half at pool 1, rest pool 2 | $351 / $790 | -$285 / $42 | -$559 / -$607 | 1.28-1.59 / 0.76-1.04 | 48.3-41.4 / 33.3-28.6 |  |
| **ATLAS S/R today** | **$1,856** | **$529** | -$226 | 3.32 / 1.54 | 65.5 / 42.9 |  |
| ATLAS S/R A strongest tier | $1,684 / $1,684 | $357 / $357 | -$432 / -$237 | 2.37-2.37 / 1.28-1.28 | 41.4-41.4 / 4.8-4.8 |  |
| ATLAS S/R B any tier | $1,086 / $1,545 | $144 / $519 | -$522 / -$287 | 2.36-2.74 / 1.15-1.53 | 65.5-62.1 / 47.6-42.9 |  |
| ATLAS S/R C draw through near pool | $1,450 / $1,117 | $15 / $190 | -$352 / -$158 | 2.48-1.97 / 1.01-1.16 | 58.6-51.7 / 33.3-33.3 |  |
| ATLAS S/R D nearer of pool / today | $1,053 / $1,609 | $144 / $406 | -$522 / -$343 | 2.31-3.01 / 1.15-1.41 | 65.5-65.5 / 47.6-42.9 |  |
| ATLAS S/R E half at pool 1, rest pool 2 | $1,322 / $1,428 | $161 / $404 | -$490 / -$335 | 2.65-2.61 / 1.16-1.41 | 65.5-62.1 / 47.6-42.9 |  |
| **LIT (Zlarior) today** | **$5,456** | **$1,714** | -$85 | 4.74 / 2.41 | 18.8 / 21.3 | 42.9 / 33.3% |
| LIT (Zlarior) A strongest tier | $3,727 / $4,167 | $2,142 / $2,024 | -$29 / $120 | 3.55-3.85 / 2.77-2.67 | 22.5-20.0 / 23.4-19.1 | 37.8-37.8 / 38.4-37.4% |
| LIT (Zlarior) B any tier | $1,890 / $2,699 | $286 / $653 | $29 / -$126 | 2.31-2.86 / 1.24-1.54 | 47.5-40.0 / 36.2-34.0 | 31.1-37.0 / 8.1-16.2% |
| LIT (Zlarior) C draw through near pool | $2,473 / $2,488 | $751 / $941 | -$58 / $45 | 2.7-2.71 / 1.62-1.78 | 35.0-31.2 / 34.0-31.9 | 33.6-34.5 / 19.2-23.2% |
| LIT (Zlarior) D nearer of pool / today | $1,890 / $2,699 | $286 / $653 | $29 / -$127 | 2.31-2.86 / 1.24-1.54 | 47.5-40.0 / 36.2-34.0 | 31.1-37.0 / 8.1-16.2% |
| LIT (Zlarior) E half at pool 1, rest pool 2 | $2,154 / $2,880 | $601 / $975 | -$27 / $1 | 2.49-2.99 / 1.5-1.81 | 47.5-40.0 / 36.2-34.0 | 31.9-33.6 / 16.2-22.2% |

Max drawdown ($500 a trade, H1 / H2): ATLAS all today -$3,064 / -$5,367; DOL rules -$3,064..-$4,223 / -$3,309..-$4,828.
LIT today -$2,247 / -$1,466; DOL rules -$1,912..-$2,617 / -$1,083..-$1,255. The Jul-Nov drawdown is $500-2,000 smaller, but
it costs $300-2,650 a month of Jul-Nov profit.

## Payout speed (ATLAS funded 25K, paid within 3 months: share of starts / $ paid / median sessions to the 1st payout)
| ATLAS book | Jan-Jun 2026 | Jul-Nov 2026 |
|---|---|---|
| **today** | **97% / $1,754 / 21** | **39% / $473 / 20.5** |
| all A1.5 (strongest pools) | 91% / $1,149 / 21 | 33% / $261 / 21 |
| all B1.5 (any pool) | 89% / $543 / 35 | 15% / $38 / 58 |
| all E1.5 (half pool 1, rest pool 2) | 95% / $715 / 32 | 89% / $301 / 37 |
Rule E pays out more often in Jul-Nov, because the days are more even for the 50% consistency rule. But it pays less money, and
pays later. No DOL rule speeds up real payouts.

## What the pools were (first qualifying pool, all trades)
- Any tier (B/C/D/E): a 00/50 round number is the first pool in 59-75% of trades (LIT 378-401 of 638, EMA ~426 of 651, S/R ~270 of 377). Then come
  1h FVG, equal lows / highs, Asia / London lows, PDH / ORH. There is never a fallback: something is always within reach.
- Strongest tier only (A): mostly equal H/L and PDH/PDL. Pools more than 8R away are capped at 8R. Fallback to today's target
  happens for 8-28% of trades.

## Owner's 11-30 / 12-01 ATLAS trades
**NOT COMPUTABLE.** The repo's bars end 2026-11-27 13:15 ET at 26,753. Both trades are 370-420 points above that, after three sessions
the data does not have. Any pool in between was made or swept in bars that are not here. A map built from 11-27 shows only round
numbers at those prices, so it says nothing. For illustration only: under rule B1.5 the 12-01 long (27,176.25, stop 27,112.50) would have
targeted the 27,300 round number (~1.9R) if nothing nearer existed. It would have been filled before the reversal, which the owner
also caught manually at ~+2.6R. The 11-30 MACD short (27,127, stop 27,166.75) would have targeted 27,050 (~1.9R) or nearer.
The backtest says this helps on such days and costs more on the 5-8R days.

## Pick and PASS (pre-registered)
Picks: EMA none, MACD none, S/R none, ATLAS-all none, LIT none (no variant beats today's target in Jan-Jun 2026). Every row is NO:
`verdict.json` has the reason per row. Stress (+1 tick each side) does not change the ranking.
