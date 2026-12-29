---
tags:
  - zeus/strategy
  - bot/zlarior
  - market/nq
type: "strategy"
key: "lit"
---

# Zlarior (LIT)

> [!abstract] Liquidity Inducement on NQ (MNQ micros): sweep, inducement, 5m shift, 1m entry; one target.
> Market: NQ futures, traded as MNQ micros ($2 per point). Setups on 5-minute candles, entry and trade management on 1-minute candles. All times are New York (ET); the trading day runs 18:00 to 17:00. Settings: `live_model.json` (copy in `live_model_lit.json`) → `"model": "lit"`, parameters under `"lit"`; code `engine/lit.py` (rules) + `engine/lit_live.py` (the live loop: PC paper bot and cloud monitor). Paper only.

## Rules in plain words

1. **Liquidity levels**: Every one of these counts as liquidity: - **Session highs and lows:** Asia (from 18:00, 19:00 or 20:00 to midnight), London (02:00–05:00, 03:00–04:00, 02:00–03:00), New York (08:00–09:00, 08:30–09:30, 09:30–10:00, 09:30–10:30) and the premarket (04:00–09:30). A box is a level only after its last candle has closed. - **Previous day, week and month:** high and low of each (PDH/PDL, PWH/PWL, PMH/PML). - **Opening ...
2. **The sweep**: - A new 2-hour low (the **extreme**) takes out a level nobody had traded through yet, within the 2 hours before the extreme. - It has to run at least **half an ATR** (14 bars, 5m) past the nearest level it took. - A swept low sets up a **long**, a swept high a **short** (shorts are the mirror image of everything here).
3. **The inducement**: - Before the sweep, at least **one small 5m swing low sat above the swept level**, no more than **1 ATR** above it and at most **36 candles (3 hours)** old. - Nothing touched it until the final push into the extreme ran through it: the early buyers got trapped.
4. **Displacement and the shift (5m CISD)**: - **CISD level** = the open of the first candle in the last run of down-close 5m candles into the extreme. - **Trigger:** the first 5m close above the CISD level. - Somewhere between the extreme and the trigger, one candle body must reach **0.8 ATR or more**. - The candle after the trigger has to open **between 02:00 and 15:30 ET**.
5. **Entry (1-minute confirmation)**: - A **limit order at the CISD level** works for **30 minutes**. - Once price taps it, the bot gives it up to **22 one-minute candles** to print a 1m CISD (a 1m close back above the open of the last run of 1m down-closes into the low since the tap), then buys **at the next 1m open** (+1 tick slippage). - The setup is dropped if the sweep extreme breaks, the target trades before the tap, 30 minutes pass without a ...
6. **Stop**: - **1 tick (0.25 pt) beyond the sweep extreme.** Never a fixed distance. - Planned stop (limit to stop) under 8 or over 80 points: **no trade**. The size uses the real stop at the fill.
7. **Target: the VIX band**: - One **VIX move** = yesterday's VIX close ÷ 100 ÷ √252 × the 18:00 open. - Longs aim at the 18:00 open **plus** one move, shorts at the 18:00 open **minus** one move. - It has to be **1.5R or more** from the fill, else no trade. Further than **8R**: profit is banked at 8R.
8. **Managing the trade**: - Stop to **breakeven at +1R**: since 2026-10-20 the stop goes to **entry + 1.25 points** (5 ticks: the commission and the exit tick), so a breakeven exit no longer loses the costs (rule 11). - **15-minute check** (1m days, since 2026-10-20, rule 11): 15 minutes after the fill, a trade that never reached +0.5R and closes more than 0.3R under water is closed at the next 1m open. - **Scale-in after breakeven: OFF** ...
9. **Size (size follows the stop)**: - **$800 risk up to a 20-point stop**, then 800 × 20 ÷ stop (a 40-pt stop risks $400, an 80-pt stop $200). - Micros = risk ÷ (stop × $2), rounded down, at most 40; under 1 micro means no trade. - 2026 median stop 47 points → 3 micros, about $290 at risk. - **Weekly stop** (rule 10): after 2 stop-outs in the week, the micros are halved (rounded down once, at least 1 micro). - **No cold-streak filter, no late-entry ...
10. **Loss rules (adopted 2026-10-18, `research/writeups/lit-losses.md`)**: Both were picked on Jan–Jun 2026 and helped Jul–Oct too (`engine/lit.py` options `monday` and `wk_stop`, on in `live_model.json`). - **Monday rule:** on Monday, once the session (from Sunday 18:00) has taken **Friday's high**, take **only shorts**; once it has taken **Friday's low**, take **only longs**. Both taken, or neither: no side rule. A skipped setup leaves the day free for a later one. - **Weekly stop:** ...
11. **Upgrades of 2026-10-20 (`research/writeups/lit-big-ideas.md`): two ON, scale-in OFF until the Sim check**: Each was picked on Jan–Jun 2026 and helped Jul–Oct too; they were scored on the engine itself (`tools/lit_adopt_combo.py`, runs `lit_adopt_t15_be_off` / `lit_adopt_t15_be_off_eval` for the live pair, `lit_adopt_all3` / `lit_adopt_all3_eval` with scale-in). Settings in `live_model.json` `"lit"`; the 15-minute check and the scale-in act only on days with 1-minute bars (all of 2026, none of 2021–25). - **15-minute ...

## Performance by period

| Period | Trades | Per week | Win | PF | Net | Per month | Max DD |
|---|---|---|---|---|---|---|---|
| Jan-Jun 2026 (picked on) | 80 | 3.12 | 58.8% | 4.98 | +$33,901 | +$5,562 | -$2,196 |
| Jul-Oct 2026 (check) | 40 | 2.56 | 50.0% | 2.91 | +$9,919 | +$2,670 | -$1,396 |
| 2026 all | 120 | 2.91 | 55.8% | 4.19 | +$43,820 | +$4,467 | -$2,196 |
| 2021-25 (reference) | 511 | 2.38 | 53.8% | 1.01 | +$1,265 | +$25 | -$19,426 |

_From research/anatomy/explain.json (costs in)._

| | 2026 (Jan 2 – Oct 16) | 2026 H1 (picked on) | 2026 H2 (check) | 2021–25 (reference only) |
|---|---:|---:|---:|---:|
| Trades · per week · weeks with 2+ | 120 · 2.91 · 86% | 80 · 3.12 · 85% | 40 · 2.56 · 81% | 510 · 2.38 · 76% |
| Win rate (a breakeven exit now counts as a small win) | 55.0% | 58.8% | 47.5% | 53.7% |
| Profit factor | **4.07** | 4.98 | 2.69 | 1.01 |
| Net · per month | **+$43,820 · $4,467** | +$33,901 · $5,561 | +$9,919 · $2,671 | +$1,265 · $25 |
| Max drawdown | −$2,196 | −$2,196 | −$1,396 | −$19,436 |
| MFFU 50K eval within 2 weeks (pass / fail) | 31.6% / 1.0% | 36.7% / 1.6% | 23.1% / 0.0% | 6.0% / 13.3% |
| Within 1 month (pass / fail) | 57.3% / 4.9% | 64.1% / 7.8% | 46.2% / 0.0% | 13.2% / 33.0% |
| Pass rate (passed ÷ decided) · median sessions to pass | **90.8%** · 14 | 83.7% · 10 | 100% · 20.5 | 30.0% · 20 |

### Trades by month

| Month | Source | Trades | Net $ |
|---|---|---|---|
| [[Month 2026-01\|2026-01]] | backtest | 17 | +$10,042 |
| [[Month 2026-02\|2026-02]] | backtest | 13 | +$2,322 |
| [[Month 2026-03\|2026-03]] | backtest | 10 | +$7,432 |
| [[Month 2026-04\|2026-04]] | backtest | 14 | +$6,705 |
| [[Month 2026-05\|2026-05]] | backtest | 17 | +$5,092 |
| [[Month 2026-06\|2026-06]] | backtest | 9 | +$2,309 |
| [[Month 2026-07\|2026-07]] | backtest | 9 | +$898 |
| [[Month 2026-08\|2026-08]] | backtest | 9 | +$459 |
| [[Month 2026-09\|2026-09]] | backtest | 14 | +$1,903 |
| [[Month 2026-10\|2026-10]] | backtest | 8 | +$6,660 |
| [[Month 2026-10\|2026-10]] | live | 1 | -$437 |
| [[Month 2026-10\|2026-10]] | paper | 2 | -$839 |
| [[Month 2026-11\|2026-11]] | live | 1 | -$129 |
| [[Month 2026-12\|2026-12]] | live | 3 | -$425 |

_backtest = the bot's rules replayed on futures data (costs in); paper / live = what the bot really did._

## Why it wins and loses

- Jan-Jun 2026: 33 losing trades cost -$8,524: never worked 61%, worked then turned 34%, shaken out then went our way 0%, news 6%.
- Jul-Oct 2026: 20 losing trades cost -$5,202: never worked 65%, worked then turned 31%, shaken out then went our way 4%, news 0%.
- 2021-25: 236 losing trades cost -$98,882: never worked 67%, worked then turned 27%, shaken out then went our way 4%, news 1%.
- Stops are mostly real, not wicks: a stop 50% wider would have reached the target first on 0.0% / 5.0% / 4.3% of stop-outs (Jan-Jun / Jul-Oct / 2021-25); the median stopped trade was only +0.21R our way at best and was out in 33 min (Jan-Jun).
- A careful-human skip list (against both trends / late / news within 30 min / prior-day level under 1R ahead) flags 45% of the losing $ but also 19% of the winning $ (Jan-Jun): skipping them = -$4,320 Jan-Jun, -$5,518 Jul-Oct, +$3,264 in 2021-25.
- Why winners win (Jan-Jun): the best 20% of winners made +$33,838 (100% of the net); the median winner went only 0.19R against us first and took 106 min; 62% of winners came on days that closed our way (losers 31%).
- Hindsight, not a rule: on days that closed our way the trades made +$27,744 / +$9,375 / +$52,621, on days that closed against us +$6,517 / +$544 / -$50,950 (Jan-Jun / Jul-Oct / 2021-25). The day's direction is only known after the close.
- Known at the entry, nothing separates losers from winners better than chance: 18 of 86 fact buckets were worse (or better) in all three periods, vs 15.4 on average with the results shuffled (p 0.274).

## Tested and rejected

> [!failure]- 2026-12-29 LIT as taught, the same 6 versions again on repaired 2016-21 prices ...
> 2026-12-29 LIT as taught, the same 6 versions again on repaired 2016-21 prices (the outside file's contract changes were off by two sessions): verdicts unchanged, -$565 to +$12 a month.

> [!failure]- 2026-12-29 LIT as taught with other risk rules ...
> 2026-12-29 LIT as taught with other risk rules (`research/lit/taught/PREREG_RISK.md`, 24 lines, same trades, 2016 - Oct 2026): 1 micro, 1% or 0.5% of the balance, more on better setups, stop to entry at 1R, closed in parts 50 / 30 / 20, all at 2R: -$176 to +$29 a month, 0 PASS. Best = trap check + stop to entry at 1R, +45 / +11 / +17 a month, luck 33%, NOT PROVEN.

> [!failure]- 2026-12-29 LIT the way it is taught, 1-minute chart and 3-minute break, June ...
> 2026-12-29 LIT the way it is taught, 1-minute chart and 3-minute break, June 2016 - Oct 20 2026 (`research/lit/taught/`, PREREG 075d92b53a first, 6 versions, one reading, free outside file approved for LIT, $250 risk, real fills; $ a month 2016-21 / 2021-25 / 2026): as taught -64 / -129 / -132; enter at the break -28 / +51 / +101 (luck 43%, NOT PROVEN); trap check -15 / -25 / -94; any time -313 / -815 / -1,208; 4-hour direction -257 / -90 / +29; all three -106 / -308 / -335. No better than random twins. REJECTED. Left untested: one trader's own dated trades.

> [!failure]- 2026-12-29 LIT as it runs, on real 1-minute prices Oct 2021 - Dec 2025 ...
> 2026-12-29 LIT as it runs, on real 1-minute prices Oct 2021 - Dec 2025 (`research/litwhy29/PREREG_OUTSIDE.md`, one reading, free outside file the owner approved, matches our own 2026 minutes 94% trade for trade): 726 trades, 3.4 a week, PF 0.95, **-$1,054 (-$21 a month)**, drop $3,565; 2022 +1,822, 2023 -2,320, 2024 +2,458, 2025 -2,241; luck 63% above zero, 43% against twins. FAIL: no proven edge. More LIT entry, stop or combination tuning on 2026 is closed.

> [!failure]- 2026-12-29 Why LIT wins and loses
> 2026-12-29 Why LIT wins and loses (`research/litwhy29/`, PREREG first, live LIT, 0 versions tried, 1 MNQ, real fills): step 1 (+1R before the stop) is a coin flip outside Jan-Jun 2026; step 2 (then the target) 35% against 18% for twins in 2026, 15% against 18% in 2021-25 on 100 versions of made-up minutes (-$5,180, all 100 lose). The made-up minutes missed their own 2026 check ($3,372 against $6,305), so a hint, not a verdict. Do not polish LIT's entry again.

> [!failure]- 2026-12-29 LIT unchanged in ONE account beside the break-out books ...
> 2026-12-29 LIT unchanged in ONE account beside the break-out books (`research/litcombo29/`, PREREG first, 8 lines, 1 MNQ each, 4 ticks in / 2 out, $1.90; $ a month 2021-25 / 26H1 / 26H2): noise + LIT +245 / +806 / +882; gap + first-hour break + LIT +384 / +973 / +1,411; all three + LIT +633 / +1,216 / +1,991. Better in 2026 on every line and better than sizing the book up; 50K passes less often on 2021-25 days (75 -> 70%). NOT PROVEN, not rejected: waits for LIT's 1-minute entry on 2021-25 (exam B).

> [!failure]- 2026-12-29 LIT-LITE, CORE-LIT and other LIT stop limits
> 2026-12-29 LIT-LITE, CORE-LIT and other LIT stop limits (audit lane, `research/night1228/audit/`, PREREG first, ~97 runs, 1 MNQ, 4 ticks in / 2 out, $1.90): LITE (plain sweep of day / week / Asia / London levels + turn, 2R) 11.5 trades/wk, -$19.9k / -$4.5k / +$1.0k (2021-25 / 26H1 / 26H2), PF 0.86 / 0.79 / 1.06, no better than random entries (p 0.585); all 20 versions lose in 2021-25; ES loses too. CORE-LIT (LIT without its tuned filters) 4.9/wk -$3.3k / +$1.3k / -$0.5k; two a day or no limit worse. Stop limit 60 / 100 / 125 / none instead of 80 points: none profitable in all three periods on both 1m and 5m fills. LIT itself -$191 / +$3,895 / +$1,739. REJECTED, live stays. Backtest code ...

> [!failure]- 12-28 LIT without filters, 48 versions, raw-price target, 5m fills: -$35 / ...
> 12-28 LIT without filters, 48 versions, raw-price target, 5m fills: -$35 / +$144 / -$3, 11 of 48 positive in 2021-25.

> [!failure]- 2026-12-26 WAVE s-es ATLAS and LIT rules unchanged on ES, again, plus why ...
> 2026-12-26 WAVE s-es ATLAS and LIT rules unchanged on ES, again, plus why (`research/wave26/s-es/`, PREREG 35115bad2, 51 variants, $250 a trade, $1.90 + 1 tick, 5m; 2025 Apr-Dec / 2026H1 / Jul1-Oct16 / Oct17-Dec23): ES ATLAS -$65 / -$2,817 / +$2,058 / -$920, ES LIT -$3,666 / -$3,200 / +$2,495 / -$831; before costs ES 0.11R vs NQ 0.55R. ES signals on MNQ -$6,292 (placebo 0.52 / 0.76), ES agreement as a filter 0.55R vs 0.55R, NQ $125 + ES $125 $560 vs $1,783 a month: all NO. Candle-start test on NQ 2026: ATLAS keeps 40% of its R when 5m candles start 1-4 min later (36% with clean opens), S/R 0%, EMA 57%. Average of 1,152 S/R rules net of costs: NQ -0.02R 2021-10..2025-04, +0.19R / +0.41R / ...

> [!failure]- 2026-12-26 WAVE 12-26 s-lit, ONE pre-known condition for LIT that keeps 80% of ...
> 2026-12-26 WAVE 12-26 s-lit, ONE pre-known condition for LIT that keeps 80% of the profit and drops the bad weeks (`research/wave26/s-lit/`, PREREG ed6a75c8, 37 conditions: VXN, range growth, 20-day range, prior day type, overnight range, weekday, session, stop size, target distance, first setup, level type, side, yesterday / 20-day direction, two follow-through meters; live replay, costs in, Jan-Jun / Jul-Oct 16 / Oct 17-Dec 23 / 2021-25, live +$31,640 / +$9,739 / -$1,910 / -$3,802): 0 of 37 pass, also 0 at half size. Closest: skip when the 5-day range is in the top third against the 20-day (+$29,407 / +$9,675 / -$1,658 / -$130; bad weeks cut 34% / 17%; p 0.02 alone, 0.74 after 37 looks). ...

> [!failure]- 2026-12-26 s-rangegate, trade only when 3.20 points of real cost <= 1% of the ...
> 2026-12-26 s-rangegate, trade only when 3.20 points of real cost <= 1% of the 20-day average NQ range (>= 320 points): UNPROVEN, no gate. $ a month at 8 in / 1 out, 2021-25 everything -> kept: LIT -$89 -> +$187 (shift p 0.001), ATLAS -$116 -> +$92 (p 0.067, source of the idea), opening range with the gap +$230 -> +$151 (p 0.135). 2026 almost untouched (NQ 668 points a day). LIT on ES goes the other way. research/wave26/s-rangegate/REPORT.md

> [!failure]- 2026-12-25 ATLAS S/R member without one level + side ...
> 2026-12-25 ATLAS S/R member without one level + side (`research/foundry/atlas-levels/`, PREREG 97ac76b3e, 24 cells = 12 levels x buy / short, 25 tries, whole live ATLAS re-run: LIT no-opposite rule, one position, max 2 a day; $250 a trade, $1.90 + 1 tick; net $ vs live in 2024-25 / 2026 Jan-Jun / 2026 Jul-Dec): the rule (loses 2021-23 with 20+ trades) picked first-half-hour (opening range) HIGH shorts +$1,455 / -$882 / -$317 and overnight-HIGH shorts -$1,266 / -$576 / -$765; both +$247 / -$1,229 / -$951. Same signs in 2026 at heavy fills. Opening-range-high shorts: 53 trades, 15 won, -$1,891 in 5 years but 5 of 12 and +$990 in 2026; best drop of 24 by luck in 8 of 100 name shuffles. Funded ...
> Write-ups: [[atlas-levels-2026-12-25|ATLAS levels]]

> [!failure]- 2026-12-25 FLOW BASE b-stops LIT best against worst trades by sweep traits ...
> 2026-12-25 FLOW BASE b-stops LIT best against worst trades by sweep traits (same folder; 12 traits known before entry, 511 trades 2021-25 + 130 in 2026): 0 hold in both periods. Weak idea, waiting: 5m volatility against the day's range (rank correlation +0.13, then +0.09 with p 0.32).

> [!failure]- 2026-12-23 FOUNDRY W4 s-litfresh volatility-shock pause for LIT ...
> 2026-12-23 FOUNDRY W4 s-litfresh volatility-shock pause for LIT (`research/foundry/s-litfresh/`, PREREG fdb0314d + addendum A 75a334e4, live LIT replay, live size, costs in; net H1 / H2 / fresh Oct17-Dec22 / 2021-25, live +$31,640 / +$9,739 / -$1,907 / -$3,802): VS1.3 no setup when the 20-day mean 02:00-08:00 range >= 1.3x its 120-day mean +$22,219 / +$9,739 / -$875 / -$44; VS1.5 +$29,788 / +$9,739 / -$1,907 / -$3,403. NO (H1 worse, H2 untouched). Diagnosis: FRESH loss is not data (live = replay to the tick, 20/20 rebuilt) and not 2026 bad luck (0.8% bootstrap odds); window ATR +45-50%, VIX 21 / VXN 30, only 21% of trades reached +1R (normal 50-59%), displacement filter flipped; FRESH ...

> [!failure]- 2026-12-23 NIGHT d-skip, 16 pro sit-out rules on LIT + ATLAS ...
> 2026-12-23 NIGHT d-skip, 16 pro sit-out rules on LIT + ATLAS (`research/discretion/d-skip/`, PREREG 9e895352; replays, $250 a trade, costs in): inside day, narrow overnight, chop ADX<20, 0-60 min after CPI/NFP/PPI/FOMC, into 10:00/14:00, holiday-thin week, VIX spike, stop after 2 losses, stop after +3R, NQ/ES disagree, Friday PM, lunch, range-day forecast, first 15 min, 3-red-day cool-off, big gap. 0 of 32 pass. LIT best: R15 cool-off +$765 Jan-Jun but -$919 Jul-Oct; R16 big gap +$136 / -$559. ATLAS near misses: R15 +$781 H1 / +$733 H2 / -$199 2021-25; R14 first 15 min -$239 H1 / +$763 H2 / +$3,069 2021-25. R8 can never fire (LIT max 1 trade a day, ATLAS max 2). Best rules skip 2 of LIT's ...

> [!failure]- 2026-12-23 FOUNDRY W4 s-litfilters m-study rules as extra LIT filters ...
> 2026-12-23 FOUNDRY W4 s-litfilters m-study rules as extra LIT filters (`research/foundry/s-litfilters/`, PREREG a3556d40, live LIT replay, live size, costs in; net H1 / H2 / fresh Oct17-Dec22 / 2021-25, live +$31,640 / +$9,739 / -$1,907 / -$3,802): R3 no fade into an open-drive NO-OP in 2026 (2021-25 -$3,978); R5 no 12:00-14:00 setups +$30,727 / +$9,242 / -$1,907 / -$4,499; R6 not after 1.1 ADR used NO-OP in 2026 (2021-25 -$5,262); R6g 1.1x full-session range +$30,881 / +$9,739 / -$1,907 / -$5,646; C1 only VIX-high + 0.05-0.10 ADR poke +$340 (6 trades) / $0 (0) / -$366 / +$7,244; ALL3 +$30,727 / +$9,242 / -$1,907 / -$6,101. NO: all RTH rules, 2026 LIT trades 02:00-08:00 (105 of 134); none ...

> [!failure]- 2026-12-21 Our LIT, skip a minor-only sweep
> 2026-12-21 Our LIT, skip a minor-only sweep (equal H/L, Frankfurt, Tokyo, London 03-04, NY boxes) when an unswept major pool (PDH/PDL, PWH/PWL, PMH/PML, Asia, London H/L) sits within 2 ATR beyond the extreme (12-21 autopsy idea, post-hoc; `research/lit/fieldguide/`, PREREG addendum 26cd2d75; $250 risk, $/month 2026H1 / Jul-Oct16 / fresh / 2021-25; live LIT +$2,493 / +$2,002 / -$906 / +$31): O2 +$2,053 / +$1,669 / -$668 / -$43, 2.2-2.7 trades/wk, 50K 2-wk pass 40 / 39% (live 41 / 42%); N=1 / 3 same picture; keeps 10-28 / 12-01 / 12-03. REJECTED (worse both 2026 halves and 2021-25).

> [!failure]- 2026-12-21 Textbook LIT
> 2026-12-21 Textbook LIT (public LIT/SMC/ICT rules, zero tuning: 4H bias, inducement, sweep in London 02-05 / NY 07-10, swing RBOS, FVG entry, opposing pool >= 2R target, 5m) (`research/lit/fieldguide/`, PREREG cc657d3b, 4 variants; $250 risk, costs in; $/month 2026H1 / Jul-Oct16 / fresh Oct17-Dec18 / 2021-25; live LIT +$2,493 / +$2,002 / -$906 / +$31, 3.1 trades/wk, 50K 2-wk pass 41 / 42%): T1 +$180 / -$698 / +$77 / +$43, 0.6 trades/wk, Jul-Oct 10 losses in a row, placebo p 0.30. REJECTED.

> [!failure]- 2026-12-21 Textbook LIT entering at the RBOS close
> 2026-12-21 Textbook LIT entering at the RBOS close (no FVG retrace) (`research/lit/fieldguide/`, PREREG cc657d3b, 4 variants; $250 risk, costs in; $/month 2026H1 / Jul-Oct16 / fresh Oct17-Dec18 / 2021-25; live LIT +$2,493 / +$2,002 / -$906 / +$31, 3.1 trades/wk, 50K 2-wk pass 41 / 42%): T2 -$226 / -$844 / +$812 / +$128, 1.1 trades/wk, placebo p 0.21. REJECTED (loses both 2026 halves).

> [!failure]- 2026-12-21 Textbook LIT without the HTF bias
> 2026-12-21 Textbook LIT without the HTF bias (`research/lit/fieldguide/`, PREREG cc657d3b, 4 variants; $250 risk, costs in; $/month 2026H1 / Jul-Oct16 / fresh Oct17-Dec18 / 2021-25; live LIT +$2,493 / +$2,002 / -$906 / +$31, 3.1 trades/wk, 50K 2-wk pass 41 / 42%): T3 -$580 / -$703 / -$79 / +$222 (PF 1.21 2021-25), 1.5 trades/wk, placebo p 0.31. REJECTED (loses both 2026 halves).

> [!failure]- 2026-12-21 Our LIT + 4H structure bias
> 2026-12-21 Our LIT + 4H structure bias (trade only with the last 4H BOS; re-test of 10-18 with 2021-25 + fresh) (`research/lit/fieldguide/`, PREREG cc657d3b, 4 variants; $250 risk, costs in; $/month 2026H1 / Jul-Oct16 / fresh Oct17-Dec18 / 2021-25; live LIT +$2,493 / +$2,002 / -$906 / +$31, 3.1 trades/wk, 50K 2-wk pass 41 / 42%): O1 +$1,636 / +$747 / -$358 / +$46, 1.1-1.5 trades/wk, 50K 2-wk pass 34 / 24%; skips 8 of 13 fresh trades (6 of 9 losers) but halves 2026. REJECTED (worse both 2026 halves, under 2/wk).

> [!failure]- 2026-12-21 NIGHT beyond-NQ L1 LIT port on ES, live settings scaled, no tuning ...
> 2026-12-21 NIGHT beyond-NQ L1 LIT port on ES, live settings scaled, no tuning (`research/quant/beyond1221/`, PREREG a3c406d9; 1 micro, $1.90 + 1 tick; P1 2021-25 (ES: 2025 Apr-Dec) / Jan-Jun / Jul-Oct16 / fresh): PF 0.68 / 0.75 / 1.21 / 0.48, -$52 a month per MES (-$648 at LIT size), placebo p 0.62 / 0.85; LIT-NQ + LIT-ES on one 50K: 2-week pass 46% -> 39%, funded $922 -> $443 a month. REJECTED (4th time).

> [!failure]- 2026-12-21 NIGHT quant study step 4, market-condition filters for LIT and ...
> 2026-12-21 NIGHT quant study step 4, market-condition filters for LIT and ATLAS (20 daily signals: GEX z / sign / change, DIX, VIX, VIX change, VXN-VIX, VIX9D/VIX, VIX/VIX3M, VVIX, SKEW, VIX1D/VIX, COT leveraged / asset-manager change, NQ-ES, 10y change, curve, prior return, prior range, overnight share; skip the worst third picked on 2026 Jan-Jun): 40 filters, 0 candidates. In Jan-Jun no third of any signal lost money for either bot (only LIT by prior return: skipping it cost -$1,472/month in Jul-Oct). Diagnostic IC vs trade R: no signal has the same sign in all spans with |IC| >= 0.10. The bots' edge does not depend on any gauge we have; don't gate them on these.

> [!failure]- 2026-12-20 day-1220-quant-levels: "LIT / ATLAS fail in 2021-25 because the ...
> 2026-12-20 day-1220-quant-levels: "LIT / ATLAS fail in 2021-25 because the VIX-band target was computed on back-adjusted (too high) prices" - REJECTED as the explanation. True-level band (adjusted 18:00 open - the NQ_rolls offset): LIT 2021-25 PF 1.00 -> 0.97, -$126 -> -$3,373 (net > 0 in 2 of 4 years); 2026 H1 +$32.1k -> +$33.5k, Jul-Oct +$9.9k -> +$9.8k. ATLAS 2021-25 PF 1.11 -> 1.12, +$21.4k -> +$22.9k, max DD $17.6k -> $12.5k; 2026 unchanged. 5 pre-registered variants, $1.90 + 1 tick. The back-adjustment distorts only the band (+25-31% in 2021-23); fixing it is a research correction, not an edge. research/quant/levels/RESULT.md

> [!failure]- 2026-12-20 DAY quant-edge: "2026 works because a fixed cost is a smaller share ...
> 2026-12-20 DAY quant-edge: "2026 works because a fixed cost is a smaller share at NQ 28k" (H1; monthly mean R vs costs in R, 2021-11..2026-12, Spearman + 2,000 permutations, Holm 10): costs fell only 0.036 -> 0.029R (LIT) and 0.052 -> 0.033R (ATLAS) a trade, against a 0.7-0.8R gap in mean R; gross R (before costs) is +0.04..+0.34 in 2021-25 years vs +0.67 / +0.84 in 2026. ATLAS rho -0.41 (Holm p 0.009) is the stop size in points showing through, not the commission. Not the reason.

> [!failure]- 2026-12-20 DAY quant-edge: H6 data artefact. LIT on 5m-only execution
> 2026-12-20 DAY quant-edge: H6 data artefact. LIT on 5m-only execution (today's bars, live params, tf 5m): 2021-25 +0.02R / +$2,304, 2026 Jan-Jun +0.13R / +$5,290 (vs +0.77R / +$32,285 with 1m), Jul-Oct +0.30R / +$1,532 (vs +$9,968), fresh -0.51R / -$443. About 85% of LIT's 2026 edge comes with the 1m entry/management and 2021-25 has no 1m bars: the "LIT loses in 2021-25" base rate is a 5m bot, not the live bot. ATLAS's three members give identical trades with and without 1m bars in 2026 (their live path is 5m), so ATLAS's 2026-vs-2021-25 gap is like for like. Not a rule, a fact for every future 2021-25 comparison of LIT.

> [!failure]- 2026-12-20 QUANT-MARKETS ES dry run: live LIT
> 2026-12-20 QUANT-MARKETS ES dry run: live LIT (engine/lit.py via engine/lit_markets.use, MES $5/pt, $1.90 + 1 tick, points x k 0.18 = ES/NQ 5m ATR, ES 5m only, 1 variant of 43 pre-registered in research/quant/markets/PREREG.md), per 1 MES: 2025 Apr-Dec 83 tr PF 0.68 -$749 | 2026 Jan-Jun 45 tr PF 0.75 -$299 | Jul 1-Oct 16 31 tr PF 1.21 +$171 | FRESH Oct 17-Dec 17 9 tr PF 0.48 -$178; at LIT's $800 rule -$13,053, max DD -$22,007; placebo p 0.62 (direction) / 0.85 (time), DSR 0.001; own Builder 50K 2-week pass 3.3% (H1); daily $ corr with LIT 0.13 (ES vs NQ price 0.94). REJECTED (third time, after E3 and lit-mes V3): LIT has no edge on ES; it was the pipeline test for the new markets, not a ...

> [!failure]- 2026-12-20 day-1220-quant-money, ATLAS at FULL eval size on the 50K next to ...
> 2026-12-20 day-1220-quant-money, ATLAS at FULL eval size on the 50K next to LIT (plan C, same run): Jan-Mar $7,041 / $5,496 / $1,019 / -$125 vs today $6,704 / $5,213 / $865 / -$98; 50K passes faster (median 4 vs 7-9 sessions) but funded blow-up within 6 months 77.2% vs 70.2% in the fresh market (gate: <= +5 points) and 2021-25 worst 5% -$740 vs -$556. REJECTED (risk gate). Re-confirms 12-07 "C = not better money".

> [!failure]- 2026-12-20 day-1220-quant-money, LIT only on the evals
> 2026-12-20 day-1220-quant-money, LIT only on the evals (combo ATLAS x0.5 lane off, plan A-LIT, same run): Jan-Mar $4,364 / $4,021 / $609 / $14 vs today $6,704 / $5,213 / $865 / -$98; in the fresh market LIT-only evals never pass (0% in 6 months, LIT 1 win in 12 trades). REJECTED: keep the live combo lane.

> [!failure]- 2026-12-20 Event days with a COMPLETE bar-verified calendar, LIT + ATLAS ...
> 2026-12-20 Event days with a COMPLETE bar-verified calendar, LIT + ATLAS (`research/quant/events/RESULT.md`, PREREG 9decace4; CPI / NFP / PPI 2021-11..2023-09 rebuilt from BLS schedules, 68 of 69 dates confirmed on the 08:30 bar; 60 CPI / 61 NFP / 59 PPI / 42 FOMC days; $/mo at $250 a trade, 2021-25 / Jan-Jun / Jul 1-Oct 16 / fresh Oct 17-Dec 17): LIT avg R event vs normal days -0.10 / +0.47 / -0.09 / -0.68 vs +0.04 / +0.83 / +0.92 / -0.61 (p 0.12, not proven). LIT V1 skip event days $77 / $2,550 / $2,140 / -$572 vs live $36 / $2,845 / $2,096 / -$822; V2 no entries +-15 min = no-op (1 trade in 2026); V3 half size $57 / $2,697 / $2,118 / -$697; V4 only after the release bar = V1 in 2026. ...

> [!failure]- 2026-12-15 night LIT slump pause / size-down rules ...
> 2026-12-15 night LIT slump pause / size-down rules (`research/night-1215/litslump/RESULT.md`, pre-registered PREREG.md b7abadd4, live LIT run to 2026-12-11, costs in, all periods must be better): P1 pause while the 40-session light is RED: Jan-Jun same (never fires), Jul-Dec $8,546 -> $7,280, 2021-25 $1,265 -> -$1,656 (1.20 trades/wk); P2 half size while RED: Jul-Dec $7,913, 2021-25 -$195; P3 pause after the last 10 trades <= -4.19R: Jan-Jun $33,901 -> $29,033, 2021-25 -$2,197. 0 of 3 pass; none would have skipped a slump trade (they fire after the damage). Slump itself (10 trades -6.21R, 10-26..12-03): not a bug (real LIT fills = twin to the R; the '-$1,760' mixes -$1,538 paper rows incl. ...

> [!failure]- 2026-12-15 NIGHT esmarket: ES
> 2026-12-15 NIGHT esmarket: ES (MES) as a second market for the SAME LIT / ATLAS rules, data to 2026-12-11 (`research/night-1215/esmarket/RESULT.md`, pre-registered DESIGN.md 1bebe5b2 (it said Dec 3; files reach Dec 11); E3 own-account test not repeated, only refreshed): ES LIT H1 / Jul-Dec 11 / 2025 Apr-Dec -$2,930 / +$10,593 / -$15,823, ES ATLAS -$6,116 / +$1,823 (stress -$1,805) / -$2,717. Overlap 2026: same direction on 66% (LIT) / 70% (ATLAS) of shared days, daily corr 0.14 (noise 0.13). Same account: NQ+ES LIT 50K -$6,479 H1 / -$11,619 2025, DD 2-3x; ATLAS NQ+ES one book 25K -$23,104 / -$4,670 / -$1,541; one position per market -$6,116 / +$1,823 / -$2,717, DD 3x, worst day -$2,086, ...

> [!failure]- 2026-12-15 NIGHT 1215 sessions, one extra NQ session slot on top of the live ...
> 2026-12-15 NIGHT 1215 sessions, one extra NQ session slot on top of the live set (`research/night-1215/sessions/`, DESIGN 81a354a5, 7 variants, Holm 7): 0 pass. LIT London slot (2nd trade after a 02-05 trade) added -$2,844 / -$1,565 / -$233 (2021-25 / H1 / Jul-Dec 11); LIT NY-PM 13:30-15:30 slot 20 trades -$1,104; LIT Asia 19-23 slot -$3,382 / -$3,139 / +$5,426, 50K fail +20 pts; LIT overnight-high/low sweep at the NY open +$1,420 on 16 trades in 5 years, 0 in Jul-Dec (too rare, Holm 0.71); ATLAS S/R London +$3,324 / -$79 / -$2,776, 25K H2 fail 14 -> 34%; ATLAS NY afternoon 13:30-15:45 -$19,018 / -$872 / -$530, book DD +29-33%; ATLAS Asia S/R -$6,851 / -$1,146 / +$1,629 (EMA / MACD ...

> [!failure]- 2026-12-11 WAVE 1211 reentry, one second chance after a stop from the bot's ...
> 2026-12-11 WAVE 1211 reentry, one second chance after a stop from the bot's own entry logic (`research/wave1211/reentry/`, DESIGN 9cb24b74, 9 variants: LIT strict/loose, EMA/MACD/NY strict/loose, ATLAS stack, Holm): 0 pass (Holm 1.0). Best EMA strict 12m +$31/mo, 2021-25 -$315/mo (PF 0.28); LIT strict 2021-25 15 of 15 lost; MACD/NY re-trigger after only 7-9% of stops. Blind re-entry was already rejected 10-31.

> [!failure]- 2026-12-11 WAVE 1211 lit-autopsy, every LIT trade Dec 2025-Dec 3 2026
> 2026-12-11 WAVE 1211 lit-autopsy, every LIT trade Dec 2025-Dec 3 2026 (142, +$40,815, PF 3.36) + 511 on 5m 2021-25, shared feature ledger (`research/wave1211/lit-autopsy/`, DESIGN 182ac8a5): losers look like winners at entry on every tag (Fisher p 0.14-1.0); 14 skip rules (1h/1d trend, EMA stack, MACD 15m, EMA50/200, levels/room, late entry, chop, news, stop/ATR) all cut more winner $ than loser $ (Jan-Jun -$163..-$4,551/mo; best in-sample S2c +$237/mo loses $2,523/mo out of sample). Leak is after entry (43 trades +1R then BE ~$0), but BE timing is already rejected (12-08). 0 pass.

> [!failure]- 2026-12-11 WAVE 1211 filters-trend
> 2026-12-11 WAVE 1211 filters-trend (`research/wave1211/filters-trend/`, DESIGN 949fc409, 12 EMA/MACD/ADX rules x LIT/ATLAS, Holm 24): 0 pass. LIT's 2026 money is counter-trend sweeps (every trend filter cuts Jan-Jun $9-31k). ATLAS F09 skip 5m ADX14<20: Jul-Dec $20.4k -> $24.6k, 2021-25 -$77.3k -> -$0.3k (backtest cost), but Jan-Jun $47.0k -> $27.6k = fails the pick.

> [!failure]- 2026-12-11 WAVE 1211 filters-levels
> 2026-12-11 WAVE 1211 filters-levels (`research/wave1211/filters-levels/`, DESIGN 192f3eff, 23 S/R rules, Holm 23): 0 pass. LIT V06 (prior-day value-area edge within 1R ahead) Jul-Oct gain = 1 replaced trade; ATLAS V09 (don't fade an accepted break-and-retest of PDH/PDL/PWH/PWL/ONH/ONL) 2021-25 +$21,281, Jul-Dec +$312, Jan-Jun -$1,269 (fails pick); next-liquidity targets cut the 5-8R days.

> [!failure]- 2026-12-11 WAVE 1211 exits
> 2026-12-11 WAVE 1211 exits (`research/wave1211/exits/`, DESIGN aec6d7e2, 8 target-relative profit locks TL50_25..TL90_50 on LIT + ATLAS, Holm 8): 0 pass (LIT best -$80/mo, ATLAS best -$142/mo on Jan-Jun). MFE/MAE ledger for 641 LIT + 1,427 ATLAS trades.

> [!failure]- 2026-12-11 WAVE 1211 ml-meta
> 2026-12-11 WAVE 1211 ml-meta (`research/wave1211/ml-meta/`, DESIGN 9c2415aa, logistic + boosting, purged monthly walk-forward, 6 variants): no model picks losers out of sample (LIT AUC 0.50-0.51; ATLAS 0.60 = only which member fired). Win % works against $ (ATLAS with the 1h trend wins 55% vs 49% but pays $195 vs $266 a trade).

> [!failure]- 2026-12-11 WAVE 1211 freq-c more trades from what we have ...
> 2026-12-11 WAVE 1211 freq-c more trades from what we have (`research/wave1211/freq-c/`, DESIGN a17e30f0): LIT all hours (+286 trades -$13.2k), LIT more levels (~0 added), ATLAS any time (+1,425 trades -$20.6k), +BLITZ (+$2.40/trade, p 0.18), everything all hours (-$22.5k Jan-Jun): 0 of 6. Today's LIT+ATLAS stack on one 25K already passes in median 5 / 10.5 / 5 trading days in 2026 (fails 70% in a 2021-25 market).

> [!failure]- 2026-12-10 AEGIS news-day rules, CPI / NFP / FOMC only, per ATLAS member + LIT ...
> 2026-12-10 AEGIS news-day rules, CPI / NFP / FOMC only, per ATLAS member + LIT (`research/aegis/regime/RESULTS2.md`, pre-registered PREREG2.md a1591b802, data to 2026-12-03, calendar events.csv: CPI/NFP only from Sep 2023): A no entries on the day: ATLAS Jan-Jun / Jul-Dec / 2021-25 -$4,714 / -$441 / +$19,925, 25K 2-wk pass 57 -> 50%; LIT -$6,788 / +$572 / +$1,835, 1.9 trades/wk Jul-Dec; B no entries release -30/+30 min: fires 0 ATLAS / 1 LIT trades in 2026. NO (= the 12-02 V1-V6 answer; 2026 news-day trades made money). Lead only: ATLAS EMA news days -$18,442 in 2021-25 (58 trades, 2 winners) but +$1,294 in 2026 (Holm 0.046, fails both 2026 halves).

> [!failure]- 2026-12-10 AEGIS LIT R01 target feasibility, skip a signal when target ...
> 2026-12-10 AEGIS LIT R01 target feasibility, skip a signal when target distance > 1.5 x P75 of the favorable move left to 15:55 (same 30-min bucket + direction, prior 60 sessions) (`research/aegis/regime/RESULTS.md`, pre-registered PREREG.md 9f132deed, live LIT H1 / Jul-Dec 3 / 2021-25 5m-only, next setup may trade): net $31,631 / $7,856 / +$1,067 vs live $33,258 / $8,290 / -$4,338, PF 4.58 / 2.24 / 1.01, 1.79 trades/wk Jul-Dec, 50K 2-wk pass 36.1 vs 42.9% Jan-Jun, Holm p 0.12. NO (loses both 2026 halves; removed trades lost every year 2021-25 but made +$3,048 in 2026; a 5m-entry vs regime question for litbase).

> [!failure]- 2026-12-10 AEGIS LIT R02 efficiency regime, skip a signal against the prior ...
> 2026-12-10 AEGIS LIT R02 efficiency regime, skip a signal against the prior 2-hour move when the 24-bar 5m efficiency ratio > 0.55 (`research/aegis/regime/RESULTS.md`, PREREG.md 9f132deed): fires 2 times in 641 trades (2-hour ER at a LIT signal: median 0.12, P90 0.30), both full-target winners (+$2,545 Oct 1 2026, +$2,642 Jan 3 2022); Jul-Dec $6,169 vs $8,290, 2021-25 -$6,980 vs -$4,338. NO.

> [!failure]- 2026-12-10 AEGIS LIT R03 sweep exhaustion from order flow
> 2026-12-10 AEGIS LIT R03 sweep exhaustion from order flow (heavy sweep-side aggression > P75, level reclaimed, fades >= 50% by the CISD; keep only those) (`research/aegis/regime/RESULTS.md`, PREREG.md 9f132deed, 53 order-flow days): 17 LIT trades, 9 checkable, pattern 0 of 9; removing them cost +$2,862 of profit. INSUFFICIENT DATA, leaning no (4th order-flow LIT filter that removes winners); re-test only on the PC's full order-flow year.

> [!failure]- 2026-12-10 AEGIS MACD member F3 require LIT's I-a inducement
> 2026-12-10 AEGIS MACD member F3 require LIT's I-a inducement (1.0 ATR, 36 bars, >= 1) on the MACD candidate's own swept level (`research/aegis/autopsy/MACD_FILTERS_RESULTS.md`, pre-registered MACD_FILTERS_PREREG.md 0ffea2239, live macd_sweep identity copy, $500 a trade, costs in, NQ1! to 2026-12-03, H1 2026 pick / H2 2026 + 2021-25 check, Holm over 3; base MACD H1 29 trades PF 3.21 +$20,375, H2 23 PF 1.85 +$6,148, 2021-25 338 PF 0.94 -$9,320 DD -$41,786): H1 27 PF 2.97 +$17,246 (-$3,129, cuts a +$3,621 winner), H2 20 PF 2.26 +$7,450 (+$1,302), 2021-25 -$12,959 (-$3,639), Holm 1.0. NO. It would not even have skipped Dec 9 (1 inducement above MACD's Frankfurt-high level; LIT's 0 came from ...

> [!failure]- 2026-12-08 Atomic Edge round 2
> 2026-12-08 Atomic Edge round 2 (`research/atomic/ROUND2.md`; `python -X utf8 research/atomic/nemesis.py` then `round2.py`; 553 configurations / 22 tests, BH within the round and across both rounds; NQ 5m + LIT 1m to 2026-12-03, Jan-Jun pick, Jul-Dec check): regime gates for LIT / ATLAS (volatility tercile, 20-day trend tercile, 2-state HMM fitted on Jan-Jun 2026 only) 0 of 6 VALIDATED (LIT's high- vs low-vol effect flips sign 2021-25 +$134 vs 2026 -$455..-$530 a trade; ATLAS +$50 / +$291 / +$217 on high-vol days but Jan-Jun has only 8 low-vol ATLAS trades); ORACLE logistic P(target before stop) for LIT setups (<=5 of 9 entry features, picked on Jan-Jun): worse than the base rate on Jul-Dec ...

> [!failure]- 2026-12-07 Atomic Edge round 1, LIT taken apart
> 2026-12-07 Atomic Edge round 1, LIT taken apart (`research/atomic/RESULTS.md`, `python -X utf8 research/atomic/experiments.py`, pre-registered PREREG in experiments.py, 204 configurations / 159 tests, BH; NQ 5m 2021-10..2026-12-03, Jan-Jun pick, Jul-Dec 3 check): 0 of 18 pieces VALIDATED. REJECTED: (B) wait for a 0.8 ATR displacement candle after a sweep-reclaim before entering: +0.00 / -0.01 R per sweep Jan-Jun / Jul-Dec (+0.04 2021-25): skipping the sweeps that die first (+0.30-0.36 R) is paid back by entering 37-40 pts later (-0.20-0.30 R), 35-45% fewer trades; (C) LIT skip conditions (VIX band, ATR percentile, weekday, Tier-1 news day, time of day) on LIT's own 80 Jan-Jun trades: none ...

> [!failure]- 2026-12-07 Order flow as a LIT/ATLAS filter ...
> 2026-12-07 Order flow as a LIT/ATLAS filter (research/handoff/2026-12-07/of2/REPORT.md, 44 sessions): REJECTED again; LIT wins when flow is AGAINST it (+2.19R vs -0.29R), filters cost $3.7-8.8k live. 7 textbook OF strategies: 4 dead, 3 pre-registered for the PC 319-day test (DF, LF, HC vs HP).

> [!failure]- 2026-12-02 Context edge
> 2026-12-02 Context edge (`research/edge-context-2026-12-02/`, pre-registered DESIGN.md b90f6db2, 12 rules, Holm 1.0 all; $/mo Jan-Jun / Jul-Nov / 2021-25; LIT live $5,456 / $1,698 / -$85, 50K 2-wk pass 42.9 / 33.0%): L-Q1 skip walk-forward P(win) bottom 25% (12 pre-trade facts, logistic) $5,297 / $1,614 / -$127, 1.65 trades/wk H2. NO.

> [!failure]- 2026-12-02 Context edge
> 2026-12-02 Context edge (`research/edge-context-2026-12-02/`, pre-registered DESIGN.md b90f6db2, 12 rules, Holm 1.0 all; $/mo Jan-Jun / Jul-Nov / 2021-25; LIT live $5,456 / $1,698 / -$85, 50K 2-wk pass 42.9 / 33.0%): L-Q2 x0.5 bottom / x1.25 top quarter of P(win) $5,269 / $1,768 / -$90, pass 40.3 / 39.0%. NO (loses H1).

> [!failure]- 2026-12-02 Context edge
> 2026-12-02 Context edge (`research/edge-context-2026-12-02/`, pre-registered DESIGN.md b90f6db2, 12 rules, Holm 1.0 all; $/mo Jan-Jun / Jul-Nov / 2021-25; LIT live $5,456 / $1,698 / -$85, 50K 2-wk pass 42.9 / 33.0%): L-B1 skip when prior close location AND overnight inventory both against $4,062 / $1,825 / -$32, pass 36.1%. NO (loses H1).

> [!failure]- 2026-12-02 Context edge
> 2026-12-02 Context edge (`research/edge-context-2026-12-02/`, pre-registered DESIGN.md b90f6db2, 12 rules, Holm 1.0 all; $/mo Jan-Jun / Jul-Nov / 2021-25; LIT live $5,456 / $1,698 / -$85, 50K 2-wk pass 42.9 / 33.0%): L-B2 x0.5 bias against / x1.25 both with $4,806 / $1,605 / -$83. NO.

> [!failure]- 2026-12-02 Context edge
> 2026-12-02 Context edge (`research/edge-context-2026-12-02/`, pre-registered DESIGN.md b90f6db2, 12 rules, Holm 1.0 all; $/mo Jan-Jun / Jul-Nov / 2021-25; LIT live $5,456 / $1,698 / -$85, 50K 2-wk pass 42.9 / 33.0%): L-R1 skip when expected-range room (session extreme +/- ATR14) < target distance $5,710 / $1,635 / -$113, pass 37.0%. NO.

> [!failure]- 2026-12-02 Context edge
> 2026-12-02 Context edge (`research/edge-context-2026-12-02/`, pre-registered DESIGN.md b90f6db2, 12 rules, Holm 1.0 all; $/mo Jan-Jun / Jul-Nov / 2021-25; LIT live $5,456 / $1,698 / -$85, 50K 2-wk pass 42.9 / 33.0%): L-R2 x0.5 when room < target $5,561 / $1,669 / -$102, pass 38.7%. NO.

> [!failure]- 2026-12-02 V4 LIT no entries in the Tier-1 release hour
> 2026-12-02 V4 LIT no entries in the Tier-1 release hour (same study): identical in 2026 (0 trades cut; LIT enters before 08:30), Holm p 0.99. NO: no-op.

> [!failure]- 2026-12-02 V5 LIT no RTH entries on a Tier-1 date
> 2026-12-02 V5 LIT no RTH entries on a Tier-1 date (same study): identical in 2026 (0 cut), 2021-25 -$85 -> -$90/mo; Holm p 0.99. NO: no-op / worse 2021-25.

> [!failure]- 2026-12-02 V6 LIT skip the whole Tier-1 day, re-run
> 2026-12-02 V6 LIT skip the whole Tier-1 day, re-run (same study; 11-26 N7 repeat): $4,510 / $1,827 / -$16 vs $5,456 / $1,698 / -$85; Jul-Nov 1.7 trades/wk; 50K 2-wk pass 43 / 33 -> 46 / 35; Holm p 0.68. NO: -$946/mo Jan-Jun (15 trades +$5,450 cut), under 2 trades/wk.

> [!failure]- 2026-12-02 Rapid EOD 25K plan
> 2026-12-02 Rapid EOD 25K plan (helper research, local only): keep the Rapid preset LIT+ATLAS lanes, $12,449 / $3,549 / -$19 per $97.20 eval; passes by 10/20/30 days 4/27/55% (Jan-Jun), 2/16/37% (Jul-Oct); LIT alone almost never passes (30% best-day rule).

> [!failure]- 2026-12-02 LIT Asia slot re-check by session ...
> 2026-12-02 LIT Asia slot re-check by session (research/litasia-2026-12-02/RESULT.md, research only): live LIT is 02:00-15:30 (Asia = cloud paper shadow lit_asia, never live). Asia 18-02 alone $/mo Jan-Jun / Jul-Nov 27 / 2021-25: +$421 (PF 1.40) / +$987 (PF 1.98) / -$410 (PF 0.66, -$20.6k); LIT+Asia vs LIT +$6,065 vs +$5,931 / +$2,788 vs +$2,013 / -$247 vs +$95, DD deeper; best Asia Holm 0.60. NO, keep OFF. No live slot loses on both 2026 halves (NY AM 08-12 -$137/mo Jul-Nov on 7 trades, +$793 Jan-Jun): unchanged. London 02-08 = 79% of LIT trades.

> [!failure]- 2026-12-02 Order-flow features on LIT + ATLAS ...
> 2026-12-02 Order-flow features on LIT + ATLAS (research/ofsignals-2026-12-02/RESULT.md, pre-registered DESIGN.md + addendum, 53 real OF days Sep 27 - Nov 26, 17 LIT + 31 ATLAS trades): 3 entry filters (1h CVD slope against, last-bar flow against, unfinished auction at the stop) + 4 in-trade exits (delta against while losing, stacked imbalance against, +2R profit lock on hostile bar, new best price on negative delta) + 4 scaled twins = 22 tests: 0 pass (Holm 1.0, best raw p 0.17). OF exits cut the 5-8R runners: X2 LIT -$6.6k / ATLAS -$3.9k, X4 LIT -$4.9k / ATLAS -$4.4k. Frozen 10-25% flow cut-offs never fire (bar delta median 6% of volume). Re-test on the OF year only: ATLAS X1b ...

> [!failure]- 2026-12-01 LEARNED exit for LIT + ATLAS
> 2026-12-01 LEARNED exit for LIT + ATLAS (owner: "the bot needs to learn how to trade better"; `research/learned-exit-2026-12-01/`, pre-registered DESIGN.md aa79968c8 + v2 addendum bddb51c0a): walk-forward monthly model (numpy GBT depth 3 / logistic; 12 facts at each 5m close: open R, MFE, bars, target distance in ATR, EMA20 slope/side, 3-bar momentum, VWAP side, time, ATR regime, session, BE) decides hold vs leave at the next open. v1 P(hold worse) > 0.5-0.8: exits almost every trade (holding is worse ~75% of moments), LIT $5,456 -> <= $1,861/mo Jan-Jun, ATLAS $7,705 -> <= $390; no pick. v2 expected-R model / P 0.85-0.95: picks LIT GBT 0.95 $5,885 / $1,486 / -$22 vs $5,456 / $1,714 / -$85, ...

> [!failure]- 2026-12-01 Owner targets: fixed full exit at 2 / 2.5 / 3 / 4R, lock +1.5R once ...
> 2026-12-01 Owner targets: fixed full exit at 2 / 2.5 / 3 / 4R, lock +1.5R once +3R, exit on the first 5m close back through the 5m EMA20 after +2.5R, for EMA / MACD / S/R / LIT and all ATLAS at once (`research/targets-owner-2026-12-01/`, pre-registered DESIGN.md 72c0cef8e, 29 variants, Holm; owner: "you need to get your targets right" after 11-30 / 12-01). $/mo Jan-Jun / Jul-Nov / 2021-25: ATLAS all live $7,705 / $3,459 / -$1,514; 3R $3,812 / $2,422 / -$2,505; lock $6,352 / $2,968 / -$1,832; EMA20 exit $5,435 / $2,620 / -$2,265. LIT live $5,456 / $1,714 / -$85; 3R $2,562 / $1,186 / +$298; lock $4,928 / $1,790 / +$66 (50K eval H1 -$6.9k). Only Jan-Jun winner: EMA EMA20 exit +$286/mo, then ...

> [!failure]- 2026-11-30 night edge hunt
> Order flow as a LIT/ATLAS filter (12 filters, real ticks Sep 27-Nov 26 only: LIT skips cut the +5R winners; ATLAS F4 'leg delta against' refuted by the skeptic); POSEIDON 6 new variants (edge rests on 43 days of absorption data; V3 4R+absorption exit gain = the 4R target, not OF); LIT exits 5 (afternoon 3R cap refuted: a re-pick of the 10-30 family, $0 on fresh data); ATLAS EMA/SR exits 12 (half at 2R, 60-min stop, PDH/PDL, session pool, 0.3 ATR, giveback): none beats live; BLITZ 5 (bias / time / ATR target / swing stop / 2-loss stop); A+/B grading (features flip H1->H2, A+ = worst group Jul-Nov; 6th rejection); 12 pro-trader rules via the factory (Williams vol breakout, Raschke Pinball / ...

> [!failure]- 2026-11-30 EMPIRE wild-swing breakout for LIT's starved high-ATR weeks ...
> 2026-11-30 EMPIRE wild-swing breakout for LIT's starved high-ATR weeks (`research/empire/breakout/`, branch empire-breakout, pre-registered DESIGN.md e726a2a0): 5 variants gated on 5m ATR >= 1.25x normal (ORB30 mid-stop, ORB15, trend 30m / 60m continuation, overnight-range break), $400 risk, costs in. Jan-Jun / Jul-Nov / 2021-25 net: ORB15 -$5,331 / +$3,928 / +$2,373 (drought +$1,990), ONX -$3,663 / +$587 / +$7,622, trend60 -$515 / +$1,208 / +$2,944 (0.2/wk), ORB30 -$515 / +$71 / -$2,525; pick (trend30, 5 trades H1) loses both checks; Holm 0.31-1.0. Uncorrelated with LIT / ATLAS (|r| < 0.2) and earns on LIT-idle days Jul-Nov, but loses them Jan-Jun (LIT+ORB15 50K pass 99 -> 61%). The gate ...

> [!failure]- Exit realism / touch-not-fill
> of 298 stored target exits (LIT 75, ATLAS 223) **0 were touch-only** (all but 6 traded 3+ ticks through), so a "1 tick through" target rule changes $0; stop gaps: LIT 1, ATLAS 0. The only cost that moves money is +1 tick on stop / market exits (2026 -0.6..-0.7%; 2021-25 LIT +$861 -> -$12, ATLAS -17.6%). Adopted as costs in `engine/costs.py` (research / money only; COMM_RT 1.90, stop / market exits LIT 2 / ATLAS 10 ticks (ATLAS pessimistic until measured), ENTRY_SLIP_TICKS LIT 1 / ATLAS 12, TARGET_THR_TICKS 1): LIT live config H1 PF 4.84 +$33,494, Jul-Oct 2.85, **2021-25 PF 0.98 = break-even**. Don't re-test touch-not-fill without tick data.
> Write-ups: [[exitreal-2026-11-26|Exit + backtest realism]]

> [!failure]- LIT fragility audit
> 16 knobs at +-10/20%: mostly a plateau; sensitive in Jul-Oct = displacement 0.8 (+10% -> -$894/mo) and the 8R bank (+-10% -> -$290..-$960/mo), tuned near their top; no knob makes 2021-25 real money (-$360..+$160/mo). Costs: 2021-25 negative at +1 tick/side (PF 0.97), 2026 barely moves. MC 50K at 40% room: pass/fail 95/4 (2026 pool), 86/13 (Jul-Nov), 36/62 (2021-25); P(7+ losers in 23 trades) 3-4%. Deflated Sharpe 2026 0.87-0.93 with N 1,483-4,449 trials, only 20-27% of the Sharpe above the best-of-N luck level; 2021-26 DSR 0. Sizing: a simplified sim said room_f 0.3 cuts fails; the real engine (big-evalsizer, rank.py) says no, 0.4 earns more at every mix: keep 0.4.
> Write-ups: [[lit-fragility-2026-11-26|How fragile is LIT]]

> [!failure]- LIT gate tweaks via the setup-learning loop
> 13 versions vs live through the automatic bar (beat live on Jan-Jun AND Jul-Nov 20 net + PF, 2021-25 net not worse, walk-forward >= 5/7 blocks, 2-4 trades/wk): 0 pass. New ones: sweep >= 0.75 ATR +$1,029 / -$4 / -$3,662 (walk 4/7); 2 inducements -$19,514 / -$4,880 / -$2,105; limit 12 bars -$4 / -$444 / -$8,787; 1m CISD within 15 bars -$10,565 / -$1,504 / -$2,815 (Jan-Jun / Jul-Nov 20 / 2021-25 vs live). The other 9 repeat earlier rejections (disp 0.6 / 1.0, depth 0.3, no inducement, 2nd trade, no Monday rule, Silver Bullet only, TDO side only, skip VIX 25+): still fail. The loop re-tests them every night and only raises an owner card on a full pass.
> Write-ups: [[lit-learns-live-2026-11-26|LIT learns from live]]

> [!failure]- LIT wide-stop setups on MES
> NQ setups with a stop of 80-150 pts (0 MNQ) taken on MES at the same $ risk: V1 no floor, V2 1-MES floor, V3 LIT detection on ES bars. Jan-Jun / Jul-Nov / 2021-25 net vs live $34,261 / $9,060 / $5,180: V1 $30,042 / $8,583 / $5,786, V2 $28,887 / $7,731 / $6,888, V3 $33,646 / $9,162 / (ES only from 2025-04). 50K pass 83.5 -> 59.8 / 56.9 / 83.5. The wide trades net -$447 / -$810 and displace later tighter setups; Holm 1.0. Rejected.
> Write-ups: [[lit-mes-2026-11-27|LIT wide-stop setups on MES]]

> [!failure]- LIT entry refinement on 1m
> 5 versions vs today (limit at the 5m CISD level, then the 1m CISD; H1 / H2 / 2021-25 $5,562 / $2,670 / $25 a month, 2-week 44.5 / 39.1). Tap 1 tick through $5,280 / $2,227 / -$171; tap at 50% of the zone 1.2 trades/wk, 2-week 37.8 / 29.0; expiry 20 min $5,266 / $2,506 / -$37; plain limit at 50% no 1m CISD $402 / $4,714 / $1,397, 2-week 16.8 / 29.0; plain limit filled only 1 tick through (touch = no fill) $3,036 / $2,087 / -$305. 0 pass: the 1m CISD confirmation carries the edge.
> Write-ups: [[entry-fine-2026-11-26|LIT entry refinement on 1m bars]]

> [!failure]- Personal futures account vs MFFU
> LIT + ATLAS, fixed-fractional, $1.24 RT, whole micros. $25k at 0.5%: +$49 / +$103 / +$3,001 / +$1,078 a month (2021-25 / 2025 / Jan-Jun / Jul-Oct), DD -24%; at 1%: +$243 / +$357 / +$10,922 / +$3,652, DD -50% (-$24k, 40 months); 2% = -83%. MFFU 50K slot: -$98 / -$78 / +$1,202 / +$1,228. LIT needs ~$14.4k (1% risk) for 90% of its 1-micro stops. Research only, owner's call.
> Write-ups: [[ownacct-2026-11-24|A personal futures account vs the MFFU prop path]]

> [!failure]- Bad-case plan
> in a 2025-like / 2021-25 market every MFFU plan loses ($-236 to -$591 per slot per 6 months, pass 6-21% vs break-even 30-119%). Early-warning rule (LIT 20-trade avg R < Jan-Jun 10th pct) fails: ON 89% of 2021-25 with a HIGHER pass rate there, fires 49% of Jul-Oct. BLITZ $150 on the Rapid: better in 3 of 4 markets, -$15 in 2021-25 = stays paper. ATLAS funded at $150 beats $250 in all 4 markets (lead, not adopted: needs the account_b replay + owner yes).
> Write-ups: [[badcase-2026-11-24|The BAD case]]

> [!failure]- Time windows removed
> LIT entries 18:00-15:30 (whole day) vs 02:00-15:30: -$10,511 / +$27,310 / +$9,644 vs +$1,275 / +$32,773 / +$8,962 (2021-25 / Jan-Jun / Jul-Oct). ATLAS members at any time 00:00-15:55 (live code, month-by-month replay): EMA -$4.3k / +$16.8k / -$3.6k vs +$12.4k / +$19.9k / +$8.1k; MACD -$4.1k / +$8.2k / -$4.5k vs +$21.4k / +$22.1k / +$2.6k; S/R +$1.1k / +$7.4k / +$3.1k vs +$8.9k / +$12.2k / +$2.9k; book 50K Jul-Oct pass 90 -> 17%. The windows ADD money: keep them.
> Write-ups: [[notime-2026-11-24|Do the time windows add money?]]

> [!failure]- Dead hours per pillar
> worst 1-3 half-hour window per book picked on 2021-24 only (PF < 0.8, 20+ trades), tested on 2025 / Jan-Jun / Jul-Oct 2026 + placebo. LIT 02:00-03:00 (-$7.6k in 2021-24) loses $10.1k / $5.2k in 2026 if skipped; ATLAS EMA 05:30-07:00 Jul-Oct -$856; MACD 02:30-03:00 Jan-Jun -$201 (p 0.057); S/R 11:00-12:00 +$1,009 / +$268 / +$15 but p 0.25; BLITZ none. 0 pass: the coverage map's bad hours are in-sample.
> Write-ups: [[dead-hours-2026-11-24|Dead hours per pillar]]

> [!failure]- LIT high-VIX downtrend
> after 0 real winners in 7 live-window twin trades (NQ 31k -> 25k). V1 longs off / V2 all off when prior VIX > 25 and the 20-day trend is down: both lose in 2021-25 (+$1,265 -> -$646 / -$5,698) and Jan-Jun (-$1.2k / -$3.1k; eval -$3.1k / -$7.5k), 0 trades in Jul-Oct, placebo p 0.65 / 0.83. VIX 25+ is LIT's best band (PF 2.5 / 22.7); the live losers came at VIX 17-21. 7+ trades without a +0.5R winner: 25 runs in 2021-25, 4 in Jan-Jun 2026 (longest 12) = variance. Watch only: VIX 20-25 + downtrend (2021-25 PF 0.01, n28; Jan-Jun PF 5.9, n5).
> Write-ups: [[lit-vix-downtrend-2026-11-24|LIT in high-VIX falling markets]]

> [!failure]- Walk-forward portfolio of every stored run + 24-hour coverage
> 1,983 runs, 508 pass the PICK rule (2021-24 + Jan-Jun 2026; corr with LIT / ATLAS < 0.3), greedy-Sharpe adds 6 at 25% of LIT's swing. Hold-outs vs LIT + ATLAS: 2025 +$5,453 vs +$4,480 but PF 1.09 vs 1.13, DD -$10.6k vs -$7.6k; Jul-Oct +$19,324 vs +$16,311 but PF 2.49 vs 3.36, 50K pass/fail 64/36 vs 100/0; +15 trades/week. Fails. Coverage: 02:00-15:30 ET covered every weekday, 18:00-02:00 (Asia) empty (Asia ideas already rejected).
> Write-ups: [[portfolio-2026-11-24|24-hour coverage + a walk-forward portfolio of everything built]]

> [!failure]- Stops x targets x TIME
> 19 pre-registered variants on the live LIT trades, risk-matched $ + 3 MFFU evals, Bonferroni p < 0.0026. Tighter stops (1m CISD candle 7 pts, 1m entry swing 14-17, 3m FVG 15-22) x live price / 2R / 3R: every one loses Jul-Oct ($8.3k-$14.0k under live); 40-58% stopped, 28-41% of those were live winners (wicked out); the 1m swing's Jan-Jun +$75k is the size rule risking more $ (same $: +$8.8k / -$8.3k / 2021-25 -$23.0k). Targets 15m / 1h liquidity, opposing session high, 1h FVG, fixed 1.5 / 2 / 3R: hit up to 2x as often, all lose Jan-Jun $8-25k (1h FVG H2 +$235, p 0.50; 3R 2021-25 +$19k but both 2026 halves lose). TIME: winners +0.5R median 10 min, target median 180 min; N = 26 min from ...
> Write-ups: [[stops-targets-time-2026-11-24|"Stops x targets x TIME]]

> [!failure]- More trades: frequency vs edge
> 19 LIT versions (depth 0.4/0.3, no inducement, disp 0.7/0.6, limit 45/60 min, 1m CISD 30, no 1m CISD step, 2 a day, 2nd after a stop, 2nd opposite side, + Asia, 6 pairs) + 7 ATLAS loosenings + ES. Single gates add 1-3% trades; the frequency levers (Asia +54%, 2 a day +23%, no idm + 2 a day +59%) lose 2021-25 (+$25 -> -$85..-$316/mo, 50K 40-session fail 54 -> 61-78%). Nearest miss Asia: 2-week pass 48.7/55.1 vs 44.5/39.1 but 2021-25 -$12.2k, walk-forward 4/18. 2nd-after-stop: +10% trades, eval same, paper lead. ATLAS: every loosening loses a 2026 half (A4 MACD hist H1 25K pass 94 -> 76). ES LIT alone PF 0.50 in 2025. 0 pass; LIT/ATLAS unchanged.
> Write-ups: [[more-trades-2026-11-25|More trades]]

> [!failure]- Edge hunt lane D: small meta-labeled SIZE + re-entry on LIT
> 31 pre-registered versions. 16 walk-forward size rules (logistic / depth-2 tree x 7 or 13 facts known at the fill x 0.5 / 1.5, 0.75 / 1.25, down-only 0.5, up-only 1.5; monthly refit, purged + embargoed, MFFU caps on the eval path): all 12 that cut size lose 2026 H1 (-$1.6k..-$15.7k) and pass fewer 2-week evals (6.7-37% vs 44.5%); the 4 up-only ones are leverage (a flat x1.25 with no model makes more in H1); the only one through the money gate (tree 13 facts, up-only 1.5: +$5.7k / +$3.2k / +$0.5k, eval +$3.1k / +$0.2k) is chance (shuffled multipliers beat it 29% / 45%, shuffled labels 23% / 15%, in-sample H1 +$12.4k vs +$5.7k), funded +$15-18 a month with more account loss (1.7 -> 1.9%, 3.0 ...
> Write-ups: [[edge-d-meta-2026-11-22|Edge hunt lane D]], [[meta-labeling|Meta-labeling]]

> [!failure]- Edge hunt C, calendar / money-flow timing
> 174 variants on NQ 5m, structural 1-tick stop, LIT size, costs in, permutation p per cell: turn of month (last 2 / first 3 / all 5), OpEx week / Friday / Monday after, quarter end / start, month-end pension fade (2 / 3 / 5%), day of week (long + short), last-hour long / momentum / fade, Globex overnight, intraday drift, each x 3 targets, plus x1.5 / x0.5 LIT dials on 13 windows. 0 pass: every long cell wins 2026 and loses 2021-25; the only cell positive in all 3 spans (Monday long, no target) is a lottery (top 3 trades > 100% of net, p .44 / .14 / .075, random long-only day sets pass 6.6%); dials are chance (best H1 p .10). Last-hour momentum beats random days (p .05 / .04) but loses ...
> Write-ups: [[edge-c-calendar-2026-11-22|Edge hunt lane C]]

> [!failure]- 2026-11-22 Regime guard round 3
> (research/regime/guard3.py, regime-guard3-2026-11-22.md): shadow-setup hit rate R1, intraday variance ratio R2, trend-day share R3, thin volume R4, NQ-VIX co-movement R5, 2-of-5 vote R6; half / out; LIT and ATLAS. **0 of 22 pass, all fail the stage-0 kill-gate.** R1 sweeps pay worse in 2026 than in 2021-25 (flags 2026 87.5/80.8% vs OLD 70.4%). R5 flags LIT's best days. Best placebo 47.5% / 68.5% (95 needed). Closes the regime lever for market-weather and market-wide sweep signals, not every possible signal. ATLAS funded baseline moved 8.5/9.2/94.5 -> 8.2/8.3/94.2 because of a code change after 153552591; verdict unaffected.

> [!failure]- Zlarior edge, 5 pre-registered ideas
> LIT $/month H1 / H2 / 2021-25 vs today $5,562 / $2,670 / $25: limit 2 ticks better than the model fill for 1 min, else market $5,184 / $2,585 / $26; skip a setup when the 1m entry is > 60 min after the sweep bar $849 / $824 / $119 (1.2 / 0.8 trades a week); Tier-1 day target capped at 4R $4,997 / $2,616 / $89; MES instead of MNQ when ES's planned target R >= 1.25 x NQ's $5,069 / $9,656 / $198 (fails Jan-Jun, eval -$10.6k / +$7.0k; paper lead, forward only); no +1R breakeven in the first 10 min $5,068 / $2,670 / $25. 0 pass. Fill map: limits 10-50% of the risk better fill 0-60% and miss $17-34k of Jan-Jun winners. +10 ticks a trade: $5,176 / $2,447 / -$353. Cold run (7 twin trades -4.2R) = ...
> Write-ups: [[lit-edge-2026-11-20|Zlarior]]

> [!failure]- Zlarior more money, 2 pre-registered batches
> 9 single versions, LIT $/month H1 / H2 / 2021-25 vs today $5,562 / $2,670 / $25: ES (MES) LIT filler on days NQ has not traded yet, NQ preempts (4.5 trades/wk) $4,478 / $3,026 / -$66, eval 2-week pass 44.5 -> 43.7, funded $929 -> $642 a month; breakeven at clip(0.25 x target R, 0.5-2R) $5,194 / $2,429 / $209; LIMIT entry at the 1m CISD close (1 tick through, else market) $5,554 / $2,583 / $26 (fills 112/119 at the same price on average; the 7 misses are runners, chase ~5 pts); NY setups only on London's discount side $5,482 / $2,770 / $51; Tier-1 news day: only setups after the release $4,277 / $2,736 / $54; out on a 5m close back through the CISD level before +0.5R $4,738 / $532 / -$75; ...
> Write-ups: [[lit-more-money-2026-11-19|Zlarior]]

> [!failure]- Win / loss anatomy rules
> `tools/win_loss_anatomy.py`, ZEUS Lab kind `anatomy` + one atlas_tilt. 4 pre-declared single versions from the strongest findings of the per-trade anatomy, on the real backtests (costs in): Zlarior x1.25 on a pullback in the daily trend (prior close vs its 20-day SMA with the trade, 1h EMA 20/50 against; 15 + 6 trades) Jan-Jun +$349 / Jul-Oct -$6 a month at the LIT size (the Jul-Oct winners were 2-3 micro trades x1.25 cannot change), eval +$163 / +$130, flip p 0.08 / 1.0; Zlarior skip the careful-human checklist (against the daily AND 1h trend / the day already moved 1 daily ATR / big US release within 30 min / prior-day high-low under 1R ahead) -$412 / -$1,514 a month, 1.8 / 1.5 trades a ...
> Write-ups: [[win-loss-anatomy-2026-11-18|Why we win, why we lose]]

> [!failure]- Zlarior's two live evals together
> the 50K hole + the 25K #2 on ONE Monte Carlo (same paths, live sizing). ATLAS's zombie-eval rule on Zlarior (1-micro last bullet at 80% of the room + give up under $200): pair +$57 / +$51 a month only by killing evals (2-week fails 50K 4.9 -> 10.4 / 3.1 -> 6.9%, 25K 0 -> 8.1 / 0 -> 8.3%, both dead in 20 sessions 0.4 -> 16.3%); stagger (alternate full / half size per signal): -$80 / -$49 a month, 25K 2-week pass 48 -> 31%. Today both evals die together 0.3-0.4% within 20 sessions: the joint risk is waiting, not failing. Rejected.
> Write-ups: [[lit-ideas-2026-11-18b|Zlarior ideas night 2]]

> [!failure]- ZEUS Lab LIT ideas
> 10 pre-declared single versions on the live LIT trades (LIT size + two_week eval path room 0.4, costs in), $/month vs today H1 / H2: time stop 60 min without +1R -$695 / -$945; out at 09:29 if not at BE -$317 / +$33 (5 + 2 trades); BE at 09:29 if +0.5R $0 / $0; out 2 min before CPI / jobs / PPI / FOMC if not at BE +$64 / $0 (1 trade); BE before news if +0.5R $0; after BE out when 60 min without a new best -$1,516 / -$457; BE only on a 1m close at +1R -$326 / $0; NR7 day after x1.25 -$24 / -$11 (eval +$66 / +$149); London build-up sweeps x1.25 +$295 / +$14 but eval H1 -$4, 2-week pass 44.5 -> 41.2, flip p 0.15 / 0.51 (nearest miss, re-tested nightly); 18:00 gap against x0.75 -$408 / -$188. ...
> Write-ups: [[zeus-lab-lit-ideas-2026-11-18|ZEUS Lab]]

> [!failure]- Order-flow program on bars
> 6 tests, $500 / costs in: LVN rejection (stand-alone, PF 1.26 / 1.10 / 4.56, placebo p 0.004, 0.5-0.7/wk: H1 PF and count fail; moved to ticks as OF3), IB failed extension -> IB mid (-$36k 2021-25, + only in 2026), LIT skip on poor prior-day highs/lows (4 trades), BVC delta divergence / confirmation on 5m and 1m (cost LIT -$15k to -$31k in 2026 H1: "refuted" trades are LIT's best), skip thin sweeps, 1m absorption print. 0 pass. Real-tick versions pre-registered (PREREG_ticks.md).
> Write-ups: [[orderflow-program-2026-11-23|Order-flow program]]

> [!failure]- Market-regime warning features
> VIX, RTH range %, overnight share, trend efficiency, sweep reclaim (40-session means) as a 2026-vs-2021-25 light: only overnight share separates (BA 0.94) and it is a yearly drift that calls 2022 (LIT's good year) bad and precedes a worse LIT in 2021-25. Kept: the light from LIT's own last 40 sessions (warning only).
> Write-ups: [[edge-health-2026-11-17|Edge health, 2026-11-17]]

> [!failure]- Regime guard
> VRP (RV20 > VIX), 1-year ATR20 / ER20 bottom-third, 2-of-3 vote, half / out for LIT + ATLAS: 0 of 8. None is more common in 2021-25 than 2026 (G1/G4 fire most in Jul-Oct); LIT's 2021-25 $ is made on the flagged days (+$2,065 -> -$1.8k..-$5.9k). Post-hoc lead: ATLAS worse on chop days in all 3 periods; out = ATLAS Jan-Jun -$4,746, funded 2021-25 lost 94.5 -> 85.7%. NQ/ES correlation not testable (ES daily from 2025-04).
> Write-ups: [[regime-guard-2026-11-20|Regime guard]]

> [!failure]- Drift switch
> cut LIT to paper/half after a rolling loss (51 versions): 0 pass; never fires in 2026; 2021-25 fewer failed evals but same less payout; no better than random cuts.
> Write-ups: [[drift-switch-2026-11-17|"Edge stopped working" switch]]

> [!failure]- B-holds
> while ATLAS (account B) holds a trade, skip LIT's opposite entry instead of closing B (HEDGE). Both accounts 2026 +$52.3k -> +$53.6k, 2021-25 -$3.2k -> -$5.0k; ATLAS 25K 2-week pass H1 65.5 -> 60.5 (stuck 0.8 -> 3.4); 9 clashes in 2026, 35 in 2021-25. Rejected: LIT priority stays.
> Write-ups: [[b-holds-vs-lit-priority|B-holds vs LIT priority]]

> [!failure]- The owner's LIT Complete Report
> The owner's LIT Complete Report (2026-10-18, `research/writeups/lit-report-tests.md`, `tools/lit_report.py`, runs `lit_rep_*`): reclaim, confirmation deadline, acceptance, displacement quality (top-quarter close, 1.5-3x median body, FVG), 2+ inducements, inducement room, 2+ levels swept, leg premium/discount, double-sided sweep, first obstacle (0.5R = lone spike), continuation / flip 2nd trade, costs inside the $800, Berlin-time London boxes (no 2026 change, 2021-25 +$5.8k): none adopted. The report's ch.21 model makes 0 trades in 2026. Beginner guide: `research/writeups/lit-playbook.md`.
> Write-ups: [[lit-playbook|LIT playbook]], [[lit-report-tests|LIT report tests]]

> [!failure]- LIT studies of 2026-10-18/19
> HTF confluences (75, chance level, `lit-htf-confluences.md`); order blocks incl. HTF OB entries and the owner's mitigation notes (84, `lit-order-blocks.md`); entry precision (43, today's entry is best, `lit-entry-precision.md`); all-hours / Asia / per-session / re-arm / F-BoS build-up (30, `lit-all-hours.md`); report-2 continuation, sessions, Smart Money Trap, inducement speed/hierarchy (176, `lit-adv-continuation.md`); BE/partials/targets (`lit-adv-management.md`: BE at entry + 1.25 pts is a small candidate); backtest honesty audit (-$500 of $41.7k, `lit-adv-audit-smt.md`); NQ/ES divergence; more setups: ES/MES, 15m/30m/1h, missed fills, looser filters (95, `lit-more-setups.md`); ...
> Write-ups: [[lit-adv-audit-smt|LIT advanced report ch.7 audit]], [[lit-adv-continuation|LIT advanced report ch2-4]], [[lit-adv-management|LIT advanced management]], [[lit-all-hours|LIT all hours]], [[lit-big-ideas|LIT big ideas]], [[lit-entry-precision|LIT entry precision]], [[lit-funded-firms|LIT on 3 funded accounts]], [[lit-htf-confluences|LIT higher-time-frame confluences]], [[lit-loss-learning|LIT loss learning]], [[lit-more-setups|LIT more setups a week]], [[lit-new-entries|LIT new entries and confluences]], [[lit-order-blocks|LIT order blocks]]

> [!failure]- BLITZ on its own 25K, "like a person"
> as account C (never opposite LIT / ATLAS, closed first; costs $0 in 2026, $16/mo at $150 in 2021-25): structure stops (last 1m / 5m swing, the move's low, caps; 45), liquidity targets / partials / swing trails / change-of-character exits / no clock (1,920), opening drive, London band, retest limits, 15m / 1h BOS filters (32), funded-only structure rule: none beats today's rule in H1, H2 and 2021-25. 25K size: 40% of the room, 100% from eval session 5 (decided in 2 weeks 71-74% vs 29-41%, same money: slot $270 / $37 / -$40 a month; random directions make the same H2 slot $). The post-hoc 1.0 x ATR / 45 min / no trail variant is worse on LIT's 50K too (H2).
> Write-ups: [[blitz-25k|BLITZ on its own MFFU Builder 25K]]

> [!failure]- Zlarior edge night
> target band from NQ's 5/10/20-day range or a VIX/range blend, re-anchored at the entry / midnight open / time left; BE at max or min(1R, k ATR or X pts); 15-minute check threshold in ATR; slow-trade nearer target; pre-registered A+ quality score and 13 single-fact / mined size tilts (200-draw placebo; also on the funded path: size-ups -$16..+$16/mo, cuts cost up to -$109/mo); weekly catch-up (looser setup Thu/Fri when < 2 trades: +0.13 tr/wk); re-entry after the 15-minute cut or a BE (30 trades, -3.35R); a 2nd trade a day re-run (H1 -$1.0k..-5.0k); funded $2,000 cap as a take-profit (-$37 / -$70/mo); eval room-cap size + take-profit at the need (H2 2-week pass 33%); eval-only 3-6R bank; ...
> Write-ups: [[lit-edge-2026-10-30|Zlarior edge night]]

> [!failure]- Rapid EOD levers
> on LIT + ATLAS $500 Rapid EOD 50K: eval give-up / re-buy (room < $500-1,000, session > 30/45, 30%-rule need > $3-4k: +$12-104/mo = noise, 2021-25 worse), eval day caps (none, stop at +$500/+$700, balance-aware guard: today's 30% size guard is best), Asia slot at LIT size (funded lost 9.4% / 2.0% / 27.3%), fixed $1,000 payout requests, different mixes per account for more $ (identical copies pay more in both halves; different mixes only cut the no-pay risk): rejected. Lead: keep a $1,000 funded cushion.
> Write-ups: [[rapid-levers-2026-11-16|Rapid EOD 50K levers]]

> [!failure]- ATLAS deep edge
> loser autopsy (member, side, hour, stop pts / ATR / vs the member's median, target R, daily trend, VIX, LIT's day, the members' paper day) finds no trade bucket that loses in all spans except the known 06:00 / 11:00 hours. Rejected (16 variants): skip / halve after LIT won the other side (slot +$19 / +$29, but 4 H2 trades worth -0.05R; random same-size skips pass the 2026 test 6.7% of draws = chance), same-side retry skip (retries are the best bucket) or x1.25 / x1.5, skip while LIT holds / after LIT won the same side, stop > 1.6x / 2x the member's median, first trades at x0.5 / x0.75 until green, eval weekly brake $400 / $600, daily-trend skip / halve, one signal per side a day. The one ...
> Write-ups: [[2026-11-15-atlas-deep|ATLAS deep edge]]

> [!failure]- E3 same edge, more markets
> live LIT and the 3 ATLAS members unchanged on ES1! as MES (points x 0.28, BE 0.75 ES pts; ES = 5m only, 2025-04+, no 1m, no 2021-24), each on its own MFFU eval. ES LIT H1 -$3.8k / H2 +$12.7k / 2025 -$15.9k (NQ 5m-exec +$6.6k / +$1.5k / -$0.5k), 50K 2-week 27.7/10.9 and 44.9/15.9, corr LIT 0.14. ES ATLAS -$6.3k / +$2.2k / -$2.8k (NQ ATLAS +$47.3k / +$12.1k / +$13.0k): positive before costs, but costs are 7-13% of R on ES vs 2.5-5% on NQ (same tick, ~0.19x the points). NQ LIT NY-only slot as its own account +$12.8k / -$1.2k / -$2.6k at 1/wk; ES London / NY slots lose a span. Asia not redone. Nothing adopted; the 2nd stream stays NQ ATLAS.
> Write-ups: [[es-and-sessions-2026-11-13|Same edge, more markets]]

> [!failure]- E-LIT deep edge
> structural SKIP rules (engine `skip_keys`, the day left free for a later setup), Jan-Jun tercile and q80 cuts, 16 versions: target > 333 / 431 pts, target > 1.05 / 1.22 VIX day-moves, day range so far > 0.80 / 0.92 VIX moves, stop > 0.152 / 0.175 VIX moves, stop > 2.51 / 2.81 x 5m ATR, an opposing level within 0.97R / 0.61R, planned target < 7.46R / 6.13R, deep sweep + big displacement ("breakout"): none passes (best: target > 1.22 VIX moves LIT +$1,602 / +$81 but eval H1 -$2,872); the skipped trades still make +0.3-0.9R and a later setup rarely replaces them; trades fall to 1.2-2.4 a week in H2. Missed-setup census (cap 3 a day, limit / 1m CISD window doubled, 00:00-15:55, min target ...
> Write-ups: [[2026-11-15-lit-deep|LIT deep edge]]

> [!failure]- Regime sizing
> LIT x1.25 / x0.75 by the prior close's regime: GEX sign / level ($bn), VIX level / 1-day change, VXN - VIX spread, VIX/VIX3M, prior NQ range percentile, 2-3 buckets each + every 2x2 pair, VIX / spread as a 1-year percentile. Jan-Jun splits flip in Jul-Oct (VIX falling +1.09R vs +0.61R H1, +0.14R vs +1.24R H2); H2 sits in one bucket (VIX low, spread high, gamma positive on 38-40 of 40). Only gate-passer VIX/VIX3M high x range: +$37 / +$119/mo, placebo 0.53, 5+2 H2 trades, VIX3M ends 2026-09-17, 2021-25 -$1,089, 2-week pass 44.5 -> 42.0%. None adopted; Rapid not run.
> Write-ups: [[lit-regime-sizing-2026-11-17|LIT regime sizing]]

> [!failure]- Learn loop first night
> Zlarior size x1.25 on low dealer gamma / after a tight Asia range / on a many-times-touched or an old swept level / on a fast fill after the CISD, x0.75 the day after a VIX jump; ATLAS x1.25 after Zlarior was stopped on the other side, x0.5 on a two-way day: all 8 rejected (best: old level +$138 / +$125 a month at the LIT size but eval path Jul-Oct -$34). The loop re-checks them on new bars.

> [!failure]- Holidays / roll / FOMC windows
> Thanksgiving week, CME roll-date week, Dec 15 - Jan 5, FOMC days x sit out / half, LIT and ATLAS (LIT roll = already rejected): 0 of 14. 2021-25 windows all weak (LIT PF 0.14-0.89, ATLAS 0.51-0.75 vs ~1.1) but 2026 windows profitable (FOMC LIT +$634/trade, ATLAS roll PF 8.9): sit-outs lose Jan-Jun $ (LIT FOMC -$2,535, ATLAS roll -$2,985). Thanksgiving / late Dec have no 2026 sample (untestable). Nearest: ATLAS FOMC out (funded lost down in all 3, but Jan-Jun fixed -$1,223).
> Write-ups: [[holidays-2026-11-21|Thanksgiving week, roll weeks, Dec 15]]

> [!failure]- Rapid 25K slot
> one engine at real fills (rank.py): ATLAS only $707 / $141 a month vs today's LIT + ATLAS $1,883 / $800 (rejected again); bank lane = card rapid25-lit-bank NO (eval fail 0.5 -> 3.1%); a Rapid EOD 50K in the slot $5,001 / $2,281 a month but 2021-25 -$560 vs -$300 and eval fail 2.5 / 4.6% vs 0.3 / 2.4%: fails the pre-set safety bar (already on cards buy-rapid50-now / plan-rapid50k-max2-rebuys). Today's lanes stay.
> Write-ups: [[rapid25-slot-2026-11-22|Rapid 25K slot]]

> [!failure]- One-account combined book
> 13 books x 4 MFFU accounts (+ today = 53) on rank.py at real fills: first-come, LIT-priority 50% day budget, ATLAS NY-only / London-only / strict windows, ATLAS x0.5 eval, LIT eval then both funded, LIT x0.75 / x0.5, + BLITZ $300, ATLAS lane x2. Pick (Jan-Jun, eval fail <= LIT + 2 pts): Rapid EOD 50K LIT + ATLAS, LIT x0.5 in the eval $4,918 / $2,204 / -$88 a month vs today's 2 accounts $981 / $857 / -$62; paired 2021-25 -$156 (SE $32), 2022 -$781, Jul-Oct without ATLAS's 5 best days +$114 (SE $136): fails the 2021-25 bar, no card. Every mixing trick makes less than plain first-come in Jul-Oct (-$60 to -$1,352/mo); the gain is the Rapid 50K account (open card plan-rapid50k-max2-rebuys). ...
> Write-ups: [[one-account-book-2026-11-22|One account, combined book]]

> [!failure]- 2026-11-22 Lucid accounts on a $300 a month fleet
> REJECTED as a way to speed up at $300: adding 1/2/3/5 LucidPro 50K (LIT only, assumed $126) to the Rapid EOD 50K + FundedNext 50K plan out of the SAME $300 budget leaves Jan-Jun-like unchanged (+$264 +- $324 with 2, -$53 +- $370 with 3) and only helps Jul-Oct-like (+$4.7k to +$5.6k over 6 months); buying Lucid FIRST (5 accounts) loses $16.3k Jan-Jun-like and halves the worst 10% ($27.2k -> $16.3k), because the Lucid copies displace the bigger accounts. It works only with a larger budget ($500: 3 Lucid = Decide card lucid-3-at-500-budget). 75 fleets tried.
> Write-ups: [[fleet-v2-2026-11-22|Fleet v2]]

> [!failure]- Popular ICT/SMC strategies as taught
> Silver Bullet, Judas Swing, Asia sweep, London breakout, PDH/PDL sweep, NY open FVG, PO3/AMD, ICT 2022, Turtle Soup, Unicorn; 5m, stop 1 tick beyond the swing, 2R, LIT sizing, costs in. 0 of 10 pass (PF > 1 in all three spans and Holm p < 0.05; best raw p 0.17, all Holm 1.0); 9 of 10 lose 2026 H1. Only ICT 2022 adds $ to LIT in both 2026 halves (+$369 / +$681 a month on a Rapid 50K, ~5 trades/wk) but DD $2.2k -> $4.8k, H1 eval fails 1.6% -> 34%, loses 2021-25. Corr LIT -0.06..+0.38. Nothing adopted.
> Write-ups: [[popular-ict-2026-11-23|Popular ICT / SMC strategies on CME NQ, run exactly as taught]]

> [!failure]- 2026-11-26 Eval sizing POLICY
> 2026-11-26 Eval sizing POLICY (big-evalsizer, research/evalsizer/, design pre-registered first): 18 state-dependent LIT eval sizers x Builder 50K / 25K / Rapid EOD 25K (room cap 25-60%, fixed 10-30% of room, quarter / half Kelly, bold near the target, protect near the floor, bold+protect, two DP-optimal policies on the 2026 H1 and the all-history LIT R pools), real engine, every MFFU rule, 1,000 paths, 4 markets. Pick on H1 = today (two_week room_f 0.4) on both Builders; Rapid pick R60 fails 2021-25. NO variant beats today in all 4 markets on any plan. One trade-off line: a bigger room cap = more $ in 2026 markets (R50 50K +$116/+$199, 25K +$130/+$180 a slot / 6 mo, fails +3-7 pts), less ...
> Write-ups: [[evalsizer-2026-11-26|Optimal eval sizing policy]]

> [!failure]- 2026-11-27 LIT wider stop cap for high-ATR weeks
> 2026-11-27 LIT wider stop cap for high-ATR weeks (drought Oct 15-Nov 26: 7 trades; choke = 80-pt max stop + 0 micros above ~89 pts, ATR ~2x). 4 pre-registered caps with a 1-micro floor (120 pts, max(80, 3 ATR), VIX >= 22 -> 120, 3.2 ATR in [40,150]): none better in H1 and Jul-Oct (best V3: H1 +$191 but PF 5.20 -> 4.99, Jul-Oct +$1), Holm p 1.0, all lose more in the drought (-$916..-$1,938 vs -$858). Live stays. research/lit/drought-2026-11-27/RESULT.md

> [!failure]- 2026-11-27 Builder 50K LIT room_f 0.5 / 0.6 / 0.7
> 2026-11-27 Builder 50K LIT room_f 0.5 / 0.6 / 0.7 (owner "upsize the 50Ks", day-50ksize, combo_account engine, 12 cells pre-registered): +$37..+$63/mo H1, +$41..+$99 Jul-Oct for fresh fails 3 -> 4-8% / 9 -> 15-22%; same answer as evalsizer. room_f stays 0.4. ATLAS eval share x1.0 (room 0.4) = +$183 / +$111 / +$44 a month (H1 / Jul-Oct / 2021-25) for fails 3 -> 9% / 9 -> 13%: owner 2026-11-27: "Wait until more room" = later, revisit when the 50K room > $2,000. research/lit/size50k-2026-11-27/RESULT.md

> [!failure]- 2026-11-28 Setup GRADES A+/A/B/C + conviction sizing, every bot
> 2026-11-28 Setup GRADES A+/A/B/C + conviction sizing, every bot (day-grades, pre-registered, research/grades-2026-11-28/): 16 entry facts (stop pts/ATR, RR, ATR regime, VIX, daily + 1h trend, range/ADR, news, session, weekday; LIT depth / displacement / inducements; ATLAS member), fitted grader on 2026 H1 + an unfitted trader's prior, maps 1.5/1.25/1/0.5, C skip, 2/1.5/1/0.5 vs an equal-risk flat control; LIT, ATLAS, BLITZ. 0 of 18 pass (Holm 1.0): LIT grade flips in Jul-Oct (A+ -0.73R, C +1.30R), ATLAS ranks weakly every period but 2021-25 A+ loses, BLITZ = leverage. Builder 50K combo: every map -$141..-$1,057/mo in Jul-Oct, more fails. POSEIDON not gradable (no H1 ticks). ...

> [!failure]- 2026-11-28 bias as a filter
> 2026-11-28 bias as a filter (research/biasfilter, 24 pre-registered tests): skipping counter-bias trades or 1.5x / 0.5x sizing: LIT loses a 2026 half in all 8, ATLAS all 3 splits, BLITZ overnight-dir sizing better in 3 splits but Holm 0.26 + 2021-25 DD -$5.5..10k (paper watch only): 0 cards. Counter-bias sweeps fade the overnight move as well as with-bias ones. The nq/bias card stays labelled "not a trade signal".


## Write-ups

| Date | Write-up | Verdict |
|---|---|---|
| 2026-12-02 | [[newsday-skip-2026-12-02\|Tier-1 news days]] | research |
| 2026-11-28 | [[setup-grades-2026-11-28\|Setup grades A+/A/B/C + conviction sizing for LIT, ATLAS, BLITZ]] | rejected |
| 2026-11-28 | [[allstrats-2026-11-28\|All strategies on our 4 accounts]] | promising |
| 2026-11-27 | [[lit-mes-2026-11-27\|LIT wide-stop setups on MES]] | rejected |
| 2026-11-27 | [[lit-drought-2026-11-27\|LIT drought Oct 15]] | rejected |
| 2026-11-26 | [[litasia-2026-11-26\|LIT's Asia slot at real Asia costs]] | research |
| 2026-11-26 | [[lit-learns-live-2026-11-26\|LIT learns from live]] | research |
| 2026-11-26 | [[lit-fragility-2026-11-26\|How fragile is LIT]] | research |
| 2026-11-26 | [[execpol-2026-11-26\|Entry execution policy for LIT and ATLAS]] | research |
| 2026-11-26 | [[entry-fine-2026-11-26\|LIT entry refinement on 1m bars]] | research |
| 2026-11-25 | [[more-trades-2026-11-25\|More trades]] | research |
| 2026-11-24 | [[proedge-2026-11-24\|Pro / institutional edges]] | rejected |
| 2026-11-24 | [[lit-vix-downtrend-2026-11-24\|LIT in high-VIX falling markets]] | research |
| 2026-11-23 (night, run 2026-11-24 early ET) | [[four-pillars-2026-11-23\|The four pillars]] | research |
| 2026-11-22 | [[rapid25-slot-2026-11-22\|Rapid 25K slot]] | rejected |
| 2026-11-22 | [[plan-ranking-2026-11-22\|Plan ranking]] | research |
| 2026-11-22 | [[one-account-book-2026-11-22\|One account, combined book]] | research |
| 2026-11-22 | [[edge-d-meta-2026-11-22\|Edge hunt lane D]] | rejected |
| 2026-11-21 | [[live-vs-model-2026-11-21\|Live vs model, every real trade so far]] | info |
| 2026-11-21 | [[holidays-2026-11-21\|Thanksgiving week, roll weeks, Dec 15]] | rejected |
| 2026-11-20 | [[skeptic-atlas-streak-2026-11-20\|Skeptic check of Decide card atlas-funded-streak-1micro]] | research |
| 2026-11-20 | [[regime-guard-2026-11-20\|Regime guard]] | rejected |
| 2026-11-20 | [[lit-eval-rescue-2026-11-20\|Zlarior eval rescue]] | rejected |
| 2026-11-20 | [[lit-edge-2026-11-20\|Zlarior]] | rejected |
| 2026-11-20 | [[atlas-costs-split-2026-11-20\|ATLAS with split costs]] | info |
| 2026-11-19 | [[one-account-combo-redteam-2026-11-19\|Red team]] | research |
| 2026-11-19 | [[one-account-combo-final-2026-11-19\|One account, Zlarior + ATLAS on the Builder 50K]] | research |
| 2026-11-19 | [[one-account-combo-2026-11-19\|ONE account, several bots]] | research |
| 2026-11-19 | [[lit-more-money-2026-11-19\|Zlarior]] | rejected |
| 2026-11-18 | [[zeus-lab-lit-ideas-2026-11-18\|ZEUS Lab]] | rejected |
| 2026-11-18 | [[win-loss-anatomy-2026-11-18\|Why we win, why we lose]] | finding |
| 2026-11-18 | [[setup-grade-2026-11-18\|Setup grade]] | rejected |
| 2026-11-18 | [[rapid25-lit-lane-2026-11-18\|Rapid EOD 25K]] | research |
| 2026-11-18 | [[lit-ideas-2026-11-18b\|Zlarior ideas night 2]] | rejected |
| 2026-11-18 | [[blitz-review-2026-11-18\|BLITZ review]] | rejected |
| 2026-11-17 | [[rapid-25k-vs-50k-2026-11-17\|MFFU Rapid EOD 25K vs Rapid EOD 50K for LIT + ATLAS]] | research |
| 2026-11-17 | [[public-strategies-2026-11-17\|Famous published strategies on CME NQ]] | rejected |
| 2026-11-17 | [[payout-policy-funded25-2026-11-17\|Funded Builder 25K payout policy]] | adopt-candidate |
| 2026-11-17 | [[lit-walkforward-2026-11-17\|LIT walk-forward re-tuning]] | rejected |
| 2026-11-17 | [[lit-smart-entries-2026-11-17\|LIT smart entries]] | rejected |

... and 88 older (see the families).

## Links

- Account: [[Account Zlarior]]
- [[ZEUS Lessons]] · [[ZEUS Decisions]] · [[ZEUS Home]]
