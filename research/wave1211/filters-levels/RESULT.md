# filters-levels (WAVE 1211): REJECT, 0 of 23 pass. Nothing to change live.
1. Trading INTO a level (PDH/PDL, week, equal highs, sessions, overnight, VWAP, 100s, prior-day value area) does NOT predict LIT or ATLAS losers in a way that holds up out of sample.
2. Only LIT V06 (skip when the prior-day value-area edge is within 1R ahead) was picked on Jan-Jun (+$1,745, PF 4.74 -> 5.82). Jul-Oct shows +$4,299 (+$1,025/mo), but that is ONE replacement trade (+$4,304): skipped trades alone come to -$5. Holm p 1.0, 1.9 trades/week. REJECT.
3. ATLAS V09 (skip when price is fading an accepted break-and-retest of PDH/PDL, PWH/PWL or the overnight high/low) is the only statistically real one: Holm p 0.014, +$21,281 in 2021-25 (backtest cost), +$312 Jul-Dec. But it loses $1,269 in Jan-Jun, so the pre-registered pick rule says no. REJECT. It is a lead for MACD/NY-reclaim only (not pre-registered).
4. Next-liquidity targets (V10/V11, cut 2 ticks in front of a level) lose Jan-Jun for both bots (-$5,227 to -$16,186): the 5-8R days get cut again, as in the Dec 1 DOL rounds.
5. 25K and 50K eval speed: no variant is both faster to pass and still better on money; see the tables. Owner yes/no needed: none.

Pre-registered: DESIGN.md (commit 192f3eff, before any number). Code: levels.py (level map, look-ahead free), run_lit.py,
atlas_levels.py, evalsim.py, verdict.py. Data: data/NQ_5m.csv + NQ_1m.csv (TradingView NQ1!, ends 2026-12-03).
Per-trade features for the lead's join: lit_features.csv.gz, atlas_features.csv.gz (dist_{pdh,pdl,onh,onl,wkh,wkl,vwap,round100}_R,
room_to_next_level_R, lvl_Vxx decisions; 1 = kept, 0 = skipped, 0.5 = half size).

## LIT (live LIT, identity-checked replay, 0 mismatches; LIT size rule; costs +1 tick in, +1 tick non-target out, $0.50/micro)
Mode A = engine reject (the day stays free for a later setup). Trades / PF / net $ (per month in brackets for H2).

| variant | Jan-Jun 2026 | Jul-Oct 2026 | Nov 1-Dec 3 | Jul-Dec 3 tr/wk, $/mo, DD | 2021-25 (5m) | Holm p |
|---|---|---|---|---|---|---|
| base (live) | 80 / 4.74 / $33,258 | 43 / 2.57 / $9,196 | 7 / 0.03 / -$907 | 2.23, $1,554, -$1,466 | 511 / 0.96 / -$4,338 | - |
| V01 tier-1 level within 1R | 72 / 4.87 / $33,213 | 40 / 2.98 / $9,989 | -$673 | 2.05, $1,747 | -$1,836 | 1.0 |
| V02 tier-1 within 2R | 64 / 4.48 / $29,090 | $9,526 | $1,099 | 1.82 | -$13,531 | 1.0 |
| V03 session/overnight H/L within 1R | 71 / 3.42 / $21,067 | $8,668 | -$907 | 2.0 | +$2,221 | 1.0 |
| V04 VWAP within 1R | 58 / 5.57 / $28,907 | $11,411 | -$692 | 1.77 | -$15,201 | 1.0 |
| V05 100-pt number within 0.5R | 67 / 4.41 / $27,300 | $7,832 | $1,444 | 1.73 | -$1,445 | 1.0 |
| **V06 prior-day VAH/VAL within 1R** | **69 / 5.82 / $35,003** | **37 / 4.13 / $13,495** | -$802 | 1.88, $2,380, -$1,422 | -$3,271 | 1.0 |
| V06 as pure skip (Mode B) | 65 / 6.03 / $35,246 | 35 / 3.13 / $9,191 | -$802 | 1.77 | +$780 | - |
| V07 any level within 1R | 25 / 5.10 / $16,915 | $9,656 | $1,770 | 0.8 | -$4,403 | 1.0 |
| V08 x0.5 when V07 | $24,857 | $7,173 | -$476 | 2.23 | -$3,909 | 1.0 |
| V09 fading an accepted break | 75 / 4.35 / $31,034 | $9,242 | -$907 | 2.19 | -$2,131 | 1.0 |
| V10 target cut at tier-1 >= 2R | 80 / 4.15 / $28,031 | $8,046 | -$907 | 2.23 | +$5,027 | 1.0 |
| V11 target cut at any level >= 3R | 80 / 3.10 / $18,677 | $9,698 | -$93 | 2.23 | +$10,384 | 0.82 |

Eval speed LIT (uniform sim, every session a start; 25K = +$1,500 / $1,000 trailing at $250 a trade, 50K = +$3,000 / $2,000
at $500, same R so identical %): base Jan-Jun pass 37.5% / fail 13.3% in 10 days, median 7 days; Jul-Oct 31.8% / 9.1%.
V06: Jan-Jun 37.5 / 11.7, Jul-Oct 40.9 / 4.5 (median 10 days). Harness 50K two-week path (room_f 0.4): base 42.9 / 32.0%,
V06 46.2 / 42.7% (Jan-Jun / Jul-Dec 3); the Jul-Dec 3 gain is the same single replacement trade.

## ATLAS (3 live members at $500 a trade; backtest cost = +11 ticks in / +9 out; measured = +4.9 ticks in)
| variant | Jan-Jun tr/wk / PF / net | Jul-Dec 3 net bt / meas | 2021-25 bt / meas | 25K 2-wk pass Jan-Jun / Jul-Nov | Holm p |
|---|---|---|---|---|---|
| base (live) | 4.61 / 2.58 / $46,963 ($7,705/mo, DD -$3,064) | $20,414 / $21,911 | -$77,953 / -$38,757 | 57.1 / 41.0 | - |
| V01 | 3.83 / 2.33 / $35,797 | $18,263 / $19,672 | -$65,089 / -$32,378 | 45.4 / 36.0 | 1.0 |
| V02 | 3.16 / 2.28 / $30,056 | $19,695 / $21,001 | -$87,949 / -$61,020 | 40.3 / 38.0 | 1.0 |
| V03 | 3.44 / 2.76 / $41,027 | $15,304 / $16,673 | -$78,927 / -$48,918 | 50.4 / 27.0 | 1.0 |
| V04 | 3.24 / 3.03 / $42,053 | $16,759 / $18,003 | -$59,381 / -$30,775 | 61.3 / 33.0 | 1.0 |
| V05 | 3.71 / 2.46 / $36,182 | $18,892 / $20,035 | -$81,622 / -$46,839 | 60.5 / 35.0 | 1.0 |
| V06 | 3.79 / 2.89 / $43,250 | $17,171 / $18,381 | -$67,775 / -$35,241 | 51.3 / 39.0 | 1.0 |
| V07 | 0.98 / 2.61 / $11,918 | $8,870 / $9,440 | -$56,846 / -$43,710 | 34.5 / 13.0 | 1.0 |
| V08 | 4.61 / 2.58 / $27,366 | $12,779 / $13,755 | -$67,266 / -$41,881 | 39.5 / 24.0 | 1.0 |
| **V09** | 4.18 / 2.71 / **$45,694** | **$20,726 / $22,099** | **-$56,672 / -$20,120** | 55.5 / 41.0 | **0.014** |
| V10 | 4.61 / 2.42 / $41,974 | $21,454 / $22,951 | -$88,291 / -$49,096 | 52.1 / 39.0 | 1.0 |
| V11 | 4.61 / 2.06 / $30,777 | $21,666 / $23,164 | -$106,166 / -$66,971 | 51.3 / 31.0 | 1.0 |
| V12 no level behind | 4.06 / 2.54 / $39,525 | $16,715 / $17,816 | -$59,502 / -$25,431 | 58.0 / 27.0 | 1.0 |

V09 by member (bt): MACD Jan-Jun +$1,499, Jul-Dec -$105, 2021-25 +$13,737; NY reclaim -$2,768 / +$417 / +$7,366; EMA untouched.
ATLAS uniform eval: base Jul-Dec 25K/50K pass 49.1% / fail 14.3% in 10 days (median 7 days); V09 50.0 / 13.4.

## Honest notes
- 23 variants counted (LIT 11, ATLAS 12); Holm over all 23, permutation on per-day $ differences (Jul-Dec 3 + 2021-25).
- Level families computed from closed 5m bars only; 2021-25 LIT uses 5m entries (no 1m data).
- What is new vs the rejected list: real levels instead of the ATR room yardstick (edge-context 12-02), single level families
  instead of the setup_grade count, a cut-only target instead of DOL's target-at-pool; break-and-retest is new. Same answer.
- Why: LIT already trades FROM a swept level, and its big winners run through the next levels (a level 1R ahead does not stop
  a 5-8R day). ATLAS loses its winners in Jan-Jun when filtered by levels.
- Lead for a future pre-registered test (not a proposal): ATLAS V09 on the MACD member only.
