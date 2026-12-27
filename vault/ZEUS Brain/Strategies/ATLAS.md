---
tags:
  - zeus/strategy
  - bot/atlas
  - market/nq
type: "strategy"
key: "atlas"
---

# ATLAS

> [!abstract] The second-strategy team next to LIT (engine/second.py): each member is its own rule; ATLAS trades them on its own account.
> Second strategies next to LIT (engine/second.py computes signals only). "route": false (default) = paper; "route": true = the PC bot routes it to its own account next to LIT (engine/live.py: LIT first, one position at a time, max 2 trades a day, eval-safe size). Switch: python -m engine.second --route <key> on|off. Cloud-only strategies are never routed. Switch one off: "on": false. "candidate": true = a candidate ATLAS member (stop-hunt research, research/writeups/stophunt.md): paper only, never routed, not on account B.

## Members

- [[ATLAS member EMA (ema_lon_vix)|London EMA trend pullback]]: ON
- [[ATLAS member LIT+Asia (lit_asia)|LIT + Asia slot (paper shadow)]]: ON
- [[ATLAS member MACD (macd_sweep)|MACD divergence at a liquidity sweep]]: ON
- [[ATLAS member Asia hunt (sh_asia)|Asia resweep hunt]]: ON
- [[ATLAS member Trend hunt (sh_trend)|Trend inducement hunt]]: ON
- [[ATLAS member S-R (sr_nyreclaim)|NY sweep-and-reclaim of the day's levels (S/R)]]: ON

## Performance by period

| Period | Trades | Per week | Win | PF | Net | Per month | Max DD |
|---|---|---|---|---|---|---|---|
| Jan-Jun 2026 (picked on) | 112 | 4.38 | 54.5% | 3.02 | +$25,737 | +$4,223 | -$1,533 |
| Jul-Oct 2026 (check) | 51 | 3.27 | 56.9% | 2.73 | +$8,228 | +$2,215 | -$1,224 |
| 2026 all | 163 | 3.96 | 55.2% | 2.94 | +$33,966 | +$3,463 | -$1,533 |
| 2021-25 (reference) | 1125 | 5.25 | 37.2% | 1.09 | +$15,162 | +$297 | -$12,430 |

_From research/anatomy/explain.json (costs in)._

### Trades by month

| Month | Source | Trades | Net $ |
|---|---|---|---|
| [[Month 2026-01\|2026-01]] | backtest | 22 | -$619 |
| [[Month 2026-02\|2026-02]] | backtest | 23 | +$20,161 |
| [[Month 2026-03\|2026-03]] | backtest | 18 | +$7,956 |
| [[Month 2026-04\|2026-04]] | backtest | 23 | +$5,644 |
| [[Month 2026-05\|2026-05]] | backtest | 18 | +$9,577 |
| [[Month 2026-06\|2026-06]] | backtest | 14 | +$11,450 |
| [[Month 2026-07\|2026-07]] | backtest | 12 | +$6,332 |
| [[Month 2026-08\|2026-08]] | backtest | 18 | +$2,272 |
| [[Month 2026-09\|2026-09]] | backtest | 17 | -$219 |
| [[Month 2026-10\|2026-10]] | backtest | 10 | +$5,233 |
| [[Month 2026-11\|2026-11]] | live | 3 | +$1,510 |
| [[Month 2026-12\|2026-12]] | live | 12 | -$355 |

_backtest = the bot's rules replayed on futures data (costs in); paper / live = what the bot really did._

## Why it wins and loses

- Jan-Jun 2026: 51 losing trades cost -$12,724: never worked 60%, worked then turned 31%, shaken out then went our way 7%, news 2%.
- Jul-Oct 2026: 22 losing trades cost -$4,746: never worked 50%, worked then turned 50%, shaken out then went our way 0%, news 0%.
- 2021-25: 707 losing trades cost -$171,071: never worked 56%, worked then turned 36%, shaken out then went our way 7%, news 1%.
- Stops are mostly real, not wicks: a stop 50% wider would have reached the target first on 8.7% / 0.0% / 7.1% of stop-outs (Jan-Jun / Jul-Oct / 2021-25); the median stopped trade was only +0.29R our way at best and was out in 30 min (Jan-Jun).
- A careful-human skip list (against both trends / late / news within 30 min / prior-day level under 1R ahead) flags 37% of the losing $ but also 48% of the winning $ (Jan-Jun): skipping them = -$13,732 Jan-Jun, -$2,570 Jul-Oct, +$5,716 in 2021-25.
- Why winners win (Jan-Jun): the best 20% of winners made +$22,380 (87% of the net); the median winner went only 0.33R against us first and took 100 min; 67% of winners came on days that closed our way (losers 50%).
- Hindsight, not a rule: on days that closed our way the trades made +$21,380 / +$7,881 / +$79,693, on days that closed against us +$4,628 / +$347 / -$64,486 (Jan-Jun / Jul-Oct / 2021-25). The day's direction is only known after the close.
- Known at the entry, nothing separates losers from winners better than chance: 12 of 90 fact buckets were worse (or better) in all three periods, vs 15.7 on average with the results shuffled (p 0.781).

## Tested and rejected

> [!failure]- 2026-12-26 s-truth, is ATLAS's edge real: UNPROVEN
> 2026-12-26 s-truth, is ATLAS's edge real: UNPROVEN (no rule changed). $250 a trade, 8 in / 1 out, true price level: 2021-25 -$95 a month, 2026 Jul-Dec +$1,517; random-effects month +$147 (5-95% -$353 to +$647, 2026 Jan-Jun left out). No-pattern markets (200) p 0.005 in 2021-25 and Jul-Dec; random side p 0.033 / 0.001. 45 one-step setting changes: none makes 2021-25 profitable at 8/1; dropping any one member is not better in every period. Same rules on ES -2.3R over 486 trades. research/wave26/s-truth/REPORT.md

> [!failure]- 2026-12-26 WAVE s-decay pausing ATLAS on an alarm
> 2026-12-26 WAVE s-decay pausing ATLAS on an alarm (`research/wave26/s-decay/`, PREREG d07f4438, 8 alarms, 5 accounts with the real size functions, 2,400 runs): alarm then pause against ignoring it, half-year: dead +$515, dies after 40 days -$145, bad +$1,165, good Jan-Jun -$619, good Jul-Dec -$195, half as good -$764; pause until paper recovers and 1 contract fail too. REJECTED: stopping only the eval buying does better in all of them (+$682 / +$334 / +$1,180 / -$36 / -$7 / +$39), but needs a restart: for good it costs $1,395 a year in a half-as-good market. The buy light watching ATLAS instead of LIT: +$85 to +$226 dead or bad, -$605 a year half as good. NO.

> [!failure]- 2026-12-26 WAVE 1226 s-exit, ATLAS exits
> 2026-12-26 WAVE 1226 s-exit, ATLAS exits (`research/wave26/s-exit/`, PREREG 4e876c7a + addenda A-C, 56 tries, live-route entries, $250 a trade, costs in; book net vs today 2021-25 / Jan-Jun / Jul-Oct16): 1/3 off at +1R -8,055 / -3,307 / -728 $; 1/2 off at +1R -9,324 / -7,215 / -880 $; 30 / 60-min-low trail -25,473 / -10,331 / +648 $, -22,467 / -6,229 / -126 $; 3 x ATR1h trail (nearest miss) +1,524 / +470 / +92 $, 53 trades, family p 0.81, moved-day p 0.27; shrinking goal -13,382 / -1,929 / +2,008 $; opposite sweep -15,780 / -5,914 / -1,403 $; overnight flat 09:25 -7,198 / -4,238 / +1,546 $; flat 12:00 -352 / -1,451 / +567 $. Calmer exit until the first payout 0 of 4; EMA after midday 12 ...

> [!failure]- 2026-12-26 WAVE26 s-entry ATLAS entries
> 2026-12-26 WAVE26 s-entry ATLAS entries (`research/wave26/s-entry/`, PREREG 3430ffe0, 23 variants on the 1,439 fixed live-route signals, same stop price, $250 a trade, costs in): 1m confirmation x4, 5m confirmation x2, limit at the swept / CISD level or 0.25R / 0.5R better x5, second touch x3, signal-candle size x5, split entries x4. Net today 2021-25 / 2026 H1 / Jul-Oct $19,000 / $21,326 / $4,884; 0 of 23 better in all three periods, Holm 1.0. Best single periods: C4 body closes in best 25% $23,996 / $10,246 / $2,336; E4 half now, half at +0.5R $23,079 / $15,957 / $3,690; L2 limit at the level 60 min $2,242 / $8,972 / $7,632. Missed winners cost more than the better price saves. NO.

> [!failure]- 2026-12-26 WAVE 1226 s-days which days ATLAS should sit out, known before ...
> 2026-12-26 WAVE 1226 s-days which days ATLAS should sit out, known before 09:30 (`research/wave26/s-days/`, PREREG d4de1c35, 62 day cells with the clock each fact is known at, 958 tries with follow-ups; whole live ATLAS book, $250 a trade, $1.90 + 1 tick; net $ change 2021-25 / 2026 Jan-Jun / 2026 Jul-Dec 22): 0 of 62 better in all three. Nearest: skip the last 3 trading days of the month +$9,777 / -$1,846 / -$9 (list-wide luck p 0.34); overnight range low third +$1,268 / -$1,026 / +$770; big gap +$740 / -$1,798 / -$1,700; gamma negative +$552 / -$2,880 / -$1,375; Friday +$9,914 / -$5,654 / -$4,634. Monthly no-hindsight picker -$5,700 / -$10,929 / -$379 (p 0.60), one-year memory -$15,120 ...
> Write-ups: [[atlas-days-2026-12-26|ATLAS sit-out days]]

> [!failure]- 2026-12-26 s-bars, ATLAS + AMD / Turtle 1h / ACD A / ACD C / IB extension on ...
> 2026-12-26 s-bars, ATLAS + AMD / Turtle 1h / ACD A / ACD C / IB extension on Renko, range, volume, tick-proxy, Heikin-Ashi and 10 / 15 min bars (`research/wave26/s-bars/`, PREREG 5d5e9d48, 152 variants, $250 risk, costs in): 0 of 62 pass, White p 0.90; ATLAS together 2021-25 +$17,224 on the 5m clock, others -$20,170 to +$12,970. Same candles started :01-:04 in 2026: $9.5k-$17.3k against $30.9k. LIT the same way, 1 micro 2026: $6,159 against $764-$3,740. ATLAS 2021-25 breaks even at 6.5 extra ticks a trade. Hours alone 5-15 min late: 80-83% kept, so it is the candles. Split over 4 starts REJECTED (eval 34% against 47%). Agreement filter also REJECTED (book p 0.23, ES disagrees).

> [!failure]- 2026-12-26 WAVE s-es ATLAS and LIT rules unchanged on ES, again, plus why ...
> 2026-12-26 WAVE s-es ATLAS and LIT rules unchanged on ES, again, plus why (`research/wave26/s-es/`, PREREG 35115bad2, 51 variants, $250 a trade, $1.90 + 1 tick, 5m; 2025 Apr-Dec / 2026H1 / Jul1-Oct16 / Oct17-Dec23): ES ATLAS -$65 / -$2,817 / +$2,058 / -$920, ES LIT -$3,666 / -$3,200 / +$2,495 / -$831; before costs ES 0.11R vs NQ 0.55R. ES signals on MNQ -$6,292 (placebo 0.52 / 0.76), ES agreement as a filter 0.55R vs 0.55R, NQ $125 + ES $125 $560 vs $1,783 a month: all NO. Candle-start test on NQ 2026: ATLAS keeps 40% of its R when 5m candles start 1-4 min later (36% with clean opens), S/R 0%, EMA 57%. Average of 1,152 S/R rules net of costs: NQ -0.02R 2021-10..2025-04, +0.19R / +0.41R / ...

> [!failure]- 2026-12-26 s-book WALK-FORWARD BOOK of small edges
> 2026-12-26 s-book WALK-FORWARD BOOK of small edges (`research/wave26/s-book/`, PREREG c22ad414 + second registration fb6e518a, 28 books): 133 published rules, best 8 by record re-picked monthly 2023-01..2026-12 on past data only, one MFFU 25K account, $250 a trade: 2023-25 -$7,217 PF 0.96 / 2026 H1 +$4,669 / Jul 1-Oct 16 -$131 / Oct 17-Dec 23 +$870; luck p 0.14 (side), 0.60 (day); 4 / 12 rules +$15,276 / -$13,865. t>=2 entry bar +$906, every-year-positive bar -$7,605. Near-miss pool +$19,280 but p 0.16 / 0.36 once its hindsight is copied in the luck runs. With ATLAS 2026-like first payout 60% -> 53% (25K eval), 78% -> 71% (funded). NO.

> [!failure]- 2026-12-26 ATLAS re-learning its settings every quarter
> 2026-12-26 ATLAS re-learning its settings every quarter (12-month look-back, 17 quarters, 3 members): REJECTED. $ a month at 8 in / 1 out: 2022-10..2025-12 +$177, 2026 Jan-Jun -$148, Jul-Dec +$798 against live settings -$166 / +$3,260 / +$1,591; loses to picked-once and random settings in Jan-Jun 2026; 6 and 24 month look-backs flip the sign. research/wave26/s-relearn/REPORT.md

> [!failure]- 2026-12-26 s-rangegate, trade only when 3.20 points of real cost <= 1% of the ...
> 2026-12-26 s-rangegate, trade only when 3.20 points of real cost <= 1% of the 20-day average NQ range (>= 320 points): UNPROVEN, no gate. $ a month at 8 in / 1 out, 2021-25 everything -> kept: LIT -$89 -> +$187 (shift p 0.001), ATLAS -$116 -> +$92 (p 0.067, source of the idea), opening range with the gap +$230 -> +$151 (p 0.135). 2026 almost untouched (NQ 668 points a day). LIT on ES goes the other way. research/wave26/s-rangegate/REPORT.md

> [!failure]- 2026-12-26 WAVE26 s-fillcost ATLAS fills
> 2026-12-26 WAVE26 s-fillcost ATLAS fills (`research/wave26/s-fillcost/`, PREREG 913fc150): entry cost redone, 31 live fills / 11 signals, +7.7 ticks past the 1-tick backtest at a normal minute (90% 2.7 to 12.8; 4.0 without one late order) = $184 a month in 2026, $415 in 2021-25 at $250. 6 new entries / goals against market at 8 ticks ($/month 2021-25 / 2026 H1 / Jul-Dec 22: $0 / $3,384 / $1,669): goal 2 / 4 / 8 ticks nearer worse everywhere; stop entry +4 $162 / $3,339 / $1,560, +8 $167 / $3,494 / $1,272, +12 $330 / $3,389 / $838 (edge2 A3 paper lead: CLOSED). Holm >= 0.67. Do not re-test limits, caps, time-outs, waits, stop entries or nearer goals: only send speed is left, and that needs ...

> [!failure]- 2026-12-26 WAVE 1226 s-highin, ATLAS exits from the odds that the day's high / ...
> 2026-12-26 WAVE 1226 s-highin, ATLAS exits from the odds that the day's high / low is already in (`research/wave26/s-highin/`, PREREG 62b9a10f, 9 variants, quarterly refit on earlier days, $250 a trade, costs in; book net vs today 2021-25 / Jan-Jun / Jul-Oct16): out at 80 / 90 / 95% -1,486 / -1,592 / -204; -170 / -893 / -528; +726 / +836 / -376; only from +1R -748 / -992 / +14; -1,480 / -1,224 / +76; +1,067 / +214 / +58 (closest, 20 trades, family p 0.284); goal pulled in to the high -804 / -412 / +0; -415 / -412 / +0; -72 / +0 / +0. 0 pass. The odds are calibrated but equal to coin-flip prices (0 of 89 cells differ).

> [!failure]- 2026-12-26 WAVE s-phase candle-start test of ATLAS for 2021-25 ...
> 2026-12-26 WAVE s-phase candle-start test of ATLAS for 2021-25 (`research/wave26/s-phase/`, PREREG 2e69f22bf, 25 looks, $250 a trade, $1.90 + 1 tick; minutes inside old candles borrowed from 2026, gate on true 2026 passed 0.32R vs 0.35R): kept share 2021-25 ATLAS 48%, EMA 85%, MACD 23%, S/R 0%; average of all five starts $71 a month 2021-25, $1,388 in 2026 (as tested $333 / $2,623). ATLAS on 10 / 15 minute candles: -0.04R / -0.07R before costs 2021-25. NO.

> [!failure]- 2026-12-26 WAVE 1226 s-range NQ range forecast as ATLAS's goal, size or stop ...
> 2026-12-26 WAVE 1226 s-range NQ range forecast as ATLAS's goal, size or stop check (`research/wave26/s-range/`, PREREG 28e16e8f, 11 money variants, whole live ATLAS book, $250 a trade, $1.90 + 1 tick; net $ change 2021-25 / 2026 Jan-Jun / 2026 Jul-Dec 22): goal = forecast move +$4,835 / -$759 / -$587 (slid days p 0.25), x0.8 +$2,010 / -$1,914 / +$462, x1.25 +$4,194 / -$122 / +$841, nearer of forecast and VIX +$2,820 / +$214 / -$27, 20-day mean control +$401 / +$224 / +$492 (26 of 100 slid books help in all three too); size up on big days -$2,860 / +$416 / -$218; size down on big days +$1,370 / +$2,528 / +$2,308 but p 0.22, max drawdown $12,620 -> $14,785 and worse at heavy fills in ...
> Write-ups: [[range-forecast-2026-12-26|NQ range forecast]]

> [!failure]- 2026-12-26 Fleet brakes in the 20 worst ATLAS weeks ...
> 2026-12-26 Fleet brakes in the 20 worst ATLAS weeks (research/wave26/s-stress/, PREREG 9052362a, five accounts, real size functions): first loss ends the day, 2 in a row / 3 losses / -2R end the week, top 3 accounts after 2 losses, VIX above 30, 3 in a row then 2 days off. Six-month cash 2026 Jan-Jun: now $15,760, brakes $7,681 to $13,224 (VIX: no change). REJECTED: all 7.

> [!failure]- 2026-12-25 ATLAS S/R member without one level + side ...
> 2026-12-25 ATLAS S/R member without one level + side (`research/foundry/atlas-levels/`, PREREG 97ac76b3e, 24 cells = 12 levels x buy / short, 25 tries, whole live ATLAS re-run: LIT no-opposite rule, one position, max 2 a day; $250 a trade, $1.90 + 1 tick; net $ vs live in 2024-25 / 2026 Jan-Jun / 2026 Jul-Dec): the rule (loses 2021-23 with 20+ trades) picked first-half-hour (opening range) HIGH shorts +$1,455 / -$882 / -$317 and overnight-HIGH shorts -$1,266 / -$576 / -$765; both +$247 / -$1,229 / -$951. Same signs in 2026 at heavy fills. Opening-range-high shorts: 53 trades, 15 won, -$1,891 in 5 years but 5 of 12 and +$990 in 2026; best drop of 24 by luck in 8 of 100 name shuffles. Funded ...
> Write-ups: [[atlas-levels-2026-12-25|ATLAS levels]]

> [!failure]- 2026-12-25 FLOW BASE d-nqbook order book and tape signals at 1 second and ...
> 2026-12-25 FLOW BASE d-nqbook order book and tape signals at 1 second and slower (`research/flowbase/d-nqbook/`, ONE real NQ day, 2026-08-24, 48 registered tests): best-price and ten-level imbalance, pulled orders, 20+ lot orders, 1-60 s buying, 10+ lot prints, stop bursts, level absorption: none pays; imbalance entered 1 s late -$3.3 a micro, following 10+ lots -$5.2. One day can't close a question, but the best effect was worth $0.11 against about $3.20 of cost. Fading or chasing a 20-point minute was checked by z-skeptic on 256 days of 2026 1-minute bars (n 5,332): best of 9 looks +$0.49 a micro, 8 lose.

> [!failure]- 2026-12-25 FLOW BASE d-leadlag ES leads NQ
> 2026-12-25 FLOW BASE d-leadlag ES leads NQ (`research/flowbase/d-leadlag/`): MNQ after an ES jump, one real day, 24 delay and hold cells: all lose on average (-$2.30 to -$7.99 a micro); the 60-second holds have too few separate trades to be sure. ES-NQ gap catch-up and 5-minute bar lags: lose after costs; the night lag turned negative from July 2026. Only open idea: big ES 5m bar 09:30-10:30, n 107, +$21.92, but +$11.09 with p 0.20 without the weeks after 2026-10-16.

> [!failure]- 2026-12-23 s-jan add-ons next to ATLAS on the ATLAS funded 25K for a JANUARY ...
> 2026-12-23 s-jan add-ons next to ATLAS on the ATLAS funded 25K for a JANUARY first payout (`research/foundry/s-jan/`, PREREG 13759a93d, s-size engine, 2,000 paths, from today's balances, 18 sessions from Jan 5): ATLAS alone 30.1% / 7.8% (2026 / 2021-25 pool), + BOOK-B 32.5% / 10.7%, + A- 33.4% / 11.2% (one more blown path), + R2/R5, opening drive, Crabel ORB 30-32% / 7.8-9.2%: none reaches the pre-registered +5 points in both pools. Why: at 20% of the room ($109 risk today) the add-ons' stops ($240-500 a micro vs ATLAS ~$93) fit no micro, so 0.2-2.5 add-on trades in 18 sessions; every add-on also raises Rapid 25K blow-ups in 2021-25 (11% -> 14-17%). NO CARD. Also no early start: ATLAS Dec ...

> [!failure]- 2026-12-23 FOUNDRY W5 s-atlas-sr ATLAS S/R member ALONE on the ATLAS funded ...
> 2026-12-23 FOUNDRY W5 s-atlas-sr ATLAS S/R member ALONE on the ATLAS funded 25K vs full ATLAS (`research/foundry/s-atlas-sr/`, PREREG 1bf8ea83, picked after looking at s-atlas-native's 9 rows; same entries/sim, $250 a trade, costs in): net 2021-25 / 2026 H1 / Jul-Oct / fresh $4,522 / $5,438 / $1,208 / $695 vs full ATLAS $19,000 / $21,326 / $4,884 / $5,000 (live rule FAIL x3); funded 25K 2026 days first payout 90% vs 78%, blown 6 mo 12% vs 24%, but owner $264 vs $352 a month, 39 vs 22 days to the first payout; Jul-Dec days 70% vs 73%, $114 vs $262. CG-1 FAIL (es). NO. (Full ATLAS hits the Builder 50% best-day rule at the $1,350 line in 96% of accounts: one big VIX-target day.)

> [!failure]- 2026-12-23 FOUNDRY W5 s-atlas-native BOOK native A
> 2026-12-23 FOUNDRY W5 s-atlas-native BOOK native A (each ATLAS member with its practitioners' exits: EMA half at the pre-pullback high + 3 ATR chandelier, MACD half at EMA26 + Elder channel, S/R half at the range midpoint + other side) (`research/foundry/s-atlas-native/`, PREREG d3853299, same live-route entries, only exits differ, $250 a trade, costs in; net 2021-25 / 2026H1 / Jul1-Oct16 / fresh vs today's template $19,000 / $21,326 / $4,884 / $5,000): -$10,600 / +$8,946 / +$802 / +$1,246, PF 0.92 / 1.90 / 1.16; funded 25K 1st payout (2026 days) 58% vs 77%. CG-1 FAIL (periods, sharpe, es, neighbours). NO.

> [!failure]- 2026-12-23 FOUNDRY W5 s-atlas-native BOOK native B
> 2026-12-23 FOUNDRY W5 s-atlas-native BOOK native B (EMA Raschke EMA21-close trail, MACD histogram-zero exit, S/R all at the other side of the range) (`research/foundry/s-atlas-native/`, PREREG d3853299, same live-route entries, only exits differ, $250 a trade, costs in; net 2021-25 / 2026H1 / Jul1-Oct16 / fresh vs today's template $19,000 / $21,326 / $4,884 / $5,000): -$6,481 / +$14,699 / -$44 / -$1,136; same as best-mix (H1 picked B for all 3). CG-1 FAIL (periods, sharpe, es, neighbours, month). NO.

> [!failure]- 2026-12-23 FOUNDRY W5 s-atlas-native member arms ...
> 2026-12-23 FOUNDRY W5 s-atlas-native member arms (`research/foundry/s-atlas-native/`, PREREG d3853299, same live-route entries, only exits differ, $250 a trade, costs in; net 2021-25 / 2026H1 / Jul1-Oct16 / fresh vs today's template): EMA A -$12,790 / $4,492 / $1,496 (today $5,571 / $8,368 / $3,852), EMA B -$7,185 / $9,215 / $990 (beats today in H1 only); MACD A $1,359 / $868 / -$908, B -$2,702 / $1,686 / -$900 (today $8,616 / $9,879 / $394); S/R A $3,131 / $3,553 / $384, B $3,799 / $4,002 / -$94 (today $4,522 / $5,438 / $1,208). 0 of 6 beat the template in all 3 periods: native exits cut the 5-8R VIX-band days. NO.

> [!failure]- 2026-12-23 FOUNDRY wave 3 s-events E0 ATLAS only on event days
> 2026-12-23 FOUNDRY wave 3 s-events E0 ATLAS only on event days (derived from quant/events V1 12-20, no run): $/mo +104 / +251 / +588 / -512. FAIL (fresh window).

> [!failure]- 2026-12-23 NIGHT d-skip, 16 pro sit-out rules on LIT + ATLAS ...
> 2026-12-23 NIGHT d-skip, 16 pro sit-out rules on LIT + ATLAS (`research/discretion/d-skip/`, PREREG 9e895352; replays, $250 a trade, costs in): inside day, narrow overnight, chop ADX<20, 0-60 min after CPI/NFP/PPI/FOMC, into 10:00/14:00, holiday-thin week, VIX spike, stop after 2 losses, stop after +3R, NQ/ES disagree, Friday PM, lunch, range-day forecast, first 15 min, 3-red-day cool-off, big gap. 0 of 32 pass. LIT best: R15 cool-off +$765 Jan-Jun but -$919 Jul-Oct; R16 big gap +$136 / -$559. ATLAS near misses: R15 +$781 H1 / +$733 H2 / -$199 2021-25; R14 first 15 min -$239 H1 / +$763 H2 / +$3,069 2021-25. R8 can never fire (LIT max 1 trade a day, ATLAS max 2). Best rules skip 2 of LIT's ...

> [!failure]- 2026-12-22 FOUNDRY s-atlasx X2 live ATLAS MACD
> 2026-12-22 FOUNDRY s-atlasx X2 live ATLAS MACD (macd_sweep, exact rules) moved to Asia 18:00-02:00 (`research/foundry/s-atlasx/`, PREREG aa83511c, 9 variants, $250/trade, costs in; 2021-25 / 2026H1 / Jul-Oct / fresh): PF 0.82 / 0.23 / 0.36 / 1.49, net -$12,966 / -$5,960 / -$4,161 / +$633, win 5-11%, placebo p 0.98 / 1.00, neighbours 19-02 / 18-01 -$14.4k / -$10.1k. FAIL. (first time testable: MACD's 15:55 flat now read as 15:55 of the session)

> [!failure]- 2026-12-22 FOUNDRY s-atlasx X3 live ATLAS EMA
> 2026-12-22 FOUNDRY s-atlasx X3 live ATLAS EMA (ema_lon_vix) moved to NY AM 09:30-12:00 (same PREREG): PF 0.95 / 0.59 / 0.0 / 0.0, net -$1,011 / -$1,331 / -$379 / -$145, placebo 0.89 / 0.94, neighbours 09:30-11 / 09:30-13 -$302 / -$3,767. FAIL.

> [!failure]- 2026-12-22 FOUNDRY s-atlasx X1 live ATLAS EMA in Asia 18:00-02:00: NOT ...
> 2026-12-22 FOUNDRY s-atlasx X1 live ATLAS EMA in Asia 18:00-02:00: NOT PORTABLE, the live EMA code (tools/second_ema.candidates, used by engine/second.py) scans setups 01:50-15:35 only; the 01:50-02:00 sliver: 23 trades in 5 years, -$2,037 2021-25. FAIL. ATLAS on ES / NY PM / S/R Asia were already rejected (not re-run).

> [!failure]- 2026-12-22 FOUNDRY wave 2 s-ml ML5 meta-label ATLAS take/skip
> 2026-12-22 FOUNDRY wave 2 s-ml ML5 meta-label ATLAS take/skip (boosting regressor on trade R, not win/loss) (`research/foundry/s-ml/`, PREREG 0b7d6ca3, de Prado triple barrier + purged monthly walk-forward, 5-day embargo, threshold from inner purged CV on training folds only, features incl. GEX z / DIX / overnight move, 15 variants, $250 risk, costs in; OOS 2021-25 (from late 2022) / 2026H1 / Jul-Oct16 / fresh): filtered vs all ATLAS net -$2,162 vs +$1,683 / +$21,174 vs +$23,822 / +$7,867 vs +$7,597 / +$6,974 vs +$6,714 (fresh to Dec 2), IC 0.06, random-skip p 0.62. REJECTED: a $ label does not fix meta-labeling ATLAS either; 4th rejection, don't redo without order flow.

> [!failure]- 2026-12-21 NIGHT beyond-NQ A1-A3 ATLAS port on ES
> 2026-12-21 NIGHT beyond-NQ A1-A3 ATLAS port on ES (EMA / SR / MD, k_of(MES), no tuning) (`research/quant/beyond1221/`, PREREG a3c406d9; 1 micro, $1.90 + 1 tick; P1 2021-25 (ES: 2025 Apr-Dec) / Jan-Jun / Jul-Oct16 / fresh): EMA 0.77 / 0.68 / 2.53 / 0.01, SR 1.25 / 0.79 / 0.59 / 1.18, MD 1.49 / 0.98 / 0.66 / 1.54; -$1 / -$10 / +$30 a month per micro, placebo p >= 0.06, DSR <= 0.04. REJECTED (as 11-30).

> [!failure]- 2026-12-21 NIGHT quant study step 4, market-condition filters for LIT and ...
> 2026-12-21 NIGHT quant study step 4, market-condition filters for LIT and ATLAS (20 daily signals: GEX z / sign / change, DIX, VIX, VIX change, VXN-VIX, VIX9D/VIX, VIX/VIX3M, VVIX, SKEW, VIX1D/VIX, COT leveraged / asset-manager change, NQ-ES, 10y change, curve, prior return, prior range, overnight share; skip the worst third picked on 2026 Jan-Jun): 40 filters, 0 candidates. In Jan-Jun no third of any signal lost money for either bot (only LIT by prior return: skipping it cost -$1,472/month in Jul-Oct). Diagnostic IC vs trade R: no signal has the same sign in all spans with |IC| >= 0.10. The bots' edge does not depend on any gauge we have; don't gate them on these.

> [!failure]- 2026-12-20 day-1220-quant-levels: "LIT / ATLAS fail in 2021-25 because the ...
> 2026-12-20 day-1220-quant-levels: "LIT / ATLAS fail in 2021-25 because the VIX-band target was computed on back-adjusted (too high) prices" - REJECTED as the explanation. True-level band (adjusted 18:00 open - the NQ_rolls offset): LIT 2021-25 PF 1.00 -> 0.97, -$126 -> -$3,373 (net > 0 in 2 of 4 years); 2026 H1 +$32.1k -> +$33.5k, Jul-Oct +$9.9k -> +$9.8k. ATLAS 2021-25 PF 1.11 -> 1.12, +$21.4k -> +$22.9k, max DD $17.6k -> $12.5k; 2026 unchanged. 5 pre-registered variants, $1.90 + 1 tick. The back-adjustment distorts only the band (+25-31% in 2021-23); fixing it is a research correction, not an edge. research/quant/levels/RESULT.md

> [!failure]- 2026-12-20 day-1220-quant-money, ATLAS at FULL eval size on the 50K next to ...
> 2026-12-20 day-1220-quant-money, ATLAS at FULL eval size on the 50K next to LIT (plan C, same run): Jan-Mar $7,041 / $5,496 / $1,019 / -$125 vs today $6,704 / $5,213 / $865 / -$98; 50K passes faster (median 4 vs 7-9 sessions) but funded blow-up within 6 months 77.2% vs 70.2% in the fresh market (gate: <= +5 points) and 2021-25 worst 5% -$740 vs -$556. REJECTED (risk gate). Re-confirms 12-07 "C = not better money".

> [!failure]- 2026-12-20 day-1220-quant-money, LIT only on the evals
> 2026-12-20 day-1220-quant-money, LIT only on the evals (combo ATLAS x0.5 lane off, plan A-LIT, same run): Jan-Mar $4,364 / $4,021 / $609 / $14 vs today $6,704 / $5,213 / $865 / -$98; in the fresh market LIT-only evals never pass (0% in 6 months, LIT 1 win in 12 trades). REJECTED: keep the live combo lane.

> [!failure]- 2026-12-20 Event days with a COMPLETE bar-verified calendar, LIT + ATLAS ...
> 2026-12-20 Event days with a COMPLETE bar-verified calendar, LIT + ATLAS (`research/quant/events/RESULT.md`, PREREG 9decace4; CPI / NFP / PPI 2021-11..2023-09 rebuilt from BLS schedules, 68 of 69 dates confirmed on the 08:30 bar; 60 CPI / 61 NFP / 59 PPI / 42 FOMC days; $/mo at $250 a trade, 2021-25 / Jan-Jun / Jul 1-Oct 16 / fresh Oct 17-Dec 17): LIT avg R event vs normal days -0.10 / +0.47 / -0.09 / -0.68 vs +0.04 / +0.83 / +0.92 / -0.61 (p 0.12, not proven). LIT V1 skip event days $77 / $2,550 / $2,140 / -$572 vs live $36 / $2,845 / $2,096 / -$822; V2 no entries +-15 min = no-op (1 trade in 2026); V3 half size $57 / $2,697 / $2,118 / -$697; V4 only after the release bar = V1 in 2026. ...

> [!failure]- 2026-12-15 NIGHT esmarket: ES
> 2026-12-15 NIGHT esmarket: ES (MES) as a second market for the SAME LIT / ATLAS rules, data to 2026-12-11 (`research/night-1215/esmarket/RESULT.md`, pre-registered DESIGN.md 1bebe5b2 (it said Dec 3; files reach Dec 11); E3 own-account test not repeated, only refreshed): ES LIT H1 / Jul-Dec 11 / 2025 Apr-Dec -$2,930 / +$10,593 / -$15,823, ES ATLAS -$6,116 / +$1,823 (stress -$1,805) / -$2,717. Overlap 2026: same direction on 66% (LIT) / 70% (ATLAS) of shared days, daily corr 0.14 (noise 0.13). Same account: NQ+ES LIT 50K -$6,479 H1 / -$11,619 2025, DD 2-3x; ATLAS NQ+ES one book 25K -$23,104 / -$4,670 / -$1,541; one position per market -$6,116 / +$1,823 / -$2,717, DD 3x, worst day -$2,086, ...

> [!failure]- 2026-12-22 ATLAS eval size factor on the combo evals
> 2026-12-22 ATLAS eval size factor on the combo evals (`research/atlassize/`, PREREG 0e00da76, fresh evals, 2,000 paths, Holm 6, trades to 12-11): Builder 50K x0.75 / x1.0 vs today's x0.5 +$16 / +$27 a month Jan-Jun, +$16 / +$36 Jul-Oct, -$16 / -$34 2021-25, eval deaths in 60 days 0.7% -> 2.6% / 6.8% (Jul-Oct), 46% -> 66% / 71% (2021-25); Builder 25K #2 x0.75 / x1.0 +$10 / +$12, +$13 / +$23, -$10 / -$21, deaths 3% -> 6% / 15% (Jul-Oct). REJECTED (2021-25 worse, more deaths): keep x0.5. PASSED (owner card, not a change): Rapid EOD 25K ATLAS lane x0.75 ($187 vs $250) +$224 / +$79 / +$11 a month, pass in 60 days 83 -> 88% / 74 -> 81% / 4.5 -> 6.2%; walk Jan-Jun lower ($18,335 vs $19,502), gain ...

> [!failure]- 2026-12-15 night-1215 atlasmore, ATLAS on more accounts from today's real ...
> 2026-12-15 night-1215 atlasmore, ATLAS on more accounts from today's real accounts, whole fleet on the same paths (`research/night-1215/atlasmore/`, DESIGN 5a440938, 5 configs vs today, Holm 5, trades to 12-11): ATLAS ALONE on the 25K #2 eval (F2) +$55 / +$49 / -$25 a month (Jan-Jun / Jul-Dec / 2021-25) but 2+ accounts lost within 40 days 6.9% vs 0.1% (Jul-Dec), 81% vs 18% (2021-25), its eval fails 9% / 71% in 40 days; F2 + the 50K combo (F3) +$489 / +$395 / -$37, risk 8.6%; ATLAS alone everywhere, LIT off (F5) +$242 / +$172 / -$64, risk 7.7% / 88%. REJECTED (fleet risk). PASSED (owner card, not a change): ATLAS at half size on the 50K eval = the built-OFF combo switch (F1) +$434 / +$346 / ...

> [!failure]- 2026-12-11 WAVE 1211 reentry, one second chance after a stop from the bot's ...
> 2026-12-11 WAVE 1211 reentry, one second chance after a stop from the bot's own entry logic (`research/wave1211/reentry/`, DESIGN 9cb24b74, 9 variants: LIT strict/loose, EMA/MACD/NY strict/loose, ATLAS stack, Holm): 0 pass (Holm 1.0). Best EMA strict 12m +$31/mo, 2021-25 -$315/mo (PF 0.28); LIT strict 2021-25 15 of 15 lost; MACD/NY re-trigger after only 7-9% of stops. Blind re-entry was already rejected 10-31.

> [!failure]- 2026-12-11 WAVE 1211 atlas-shield
> 2026-12-11 WAVE 1211 atlas-shield (`research/wave1211/atlas-shield/`, DESIGN 9f4f33d1): ALWAYS-ON shield (ADX chop + V09 + EMA 03h) rejected: fleet -$490/mo in good markets for +$664/mo in stress (~$180 after hindsight discount; H2 placebo Holm 0.069). SWITCH SW1 (shield on while ATLAS's last 40 trades < -1.58R, off at >= 0R) passed its 6 pre-registered gates: 2026 cost $0, stress fleet $775 -> $1,114/mo (planning ~+$90/mo): PAPER SHADOW only (lane shield-shadow), live = owner yes after 2 weeks.

> [!failure]- 2026-12-11 WAVE 1211 atlas-ema / atlas-macd / atlas-ny member autopsies ...
> 2026-12-11 WAVE 1211 atlas-ema / atlas-macd / atlas-ny member autopsies (`research/wave1211/atlas-*/`, pre-registered): EMA 10 skips 0 eligible (every one removes 5-8R targets; K5 noise-stop = the rejected small-stop rule); MACD 36 skips (14 features x terciles + 8 causes) 0 pass, the divergence IS the edge (without it PF 0.75/1.21/0.78), nearest ADX<18 skip H1 -$6,598 / H2 +$2,001 / 2021-25 +$20,505; NY reclaim 12 skips 0 pass (nearest no entries from 11:00: 2021-25 -$11.5k -> +$445, Jul-Dec -$351). Watch: NY reclaim Jul-Dec PF < 1.2 by Dec 31 -> owner yes/no to drop it; EMA 03h-only (post-hoc) paper tag.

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

> [!failure]- 2026-12-10 AEGIS ATLAS small-stop rule, SKIP or HALF size when the stop is ...
> 2026-12-10 AEGIS ATLAS small-stop rule, SKIP or HALF size when the stop is under 15 / 20 / 25 / 30 pts, one X for all members (`research/aegis/regime/RESULTS4.md`, pre-registered PREREG4.md c2c3ac5d8, $500 a trade, honest measured costs: entry +4.9 ticks, exits +1; data to 2026-12-03): no variant beats today on Jan-Jun 2026 (best HALF < 15: -$3,239; SKIP < 30: -$16,642), because 2026's small-stop trades were winners (+$6,310 on 7 trades under 15 pts Jan-Jun) while 2021-25's lost (-$11,453 on 197; -$28,392 on 658 under 30 pts). Every variant helps 2021-25 (+$6.0k to +$28.4k) and costs 2026 (also the 50K 2-week pass, 57.8% -> 35-48% Jan-Jun); Holm 1.0. REJECT. Same regime split as the 12-08 ...

> [!failure]- 2026-12-10 AEGIS news-day rules, CPI / NFP / FOMC only, per ATLAS member + LIT ...
> 2026-12-10 AEGIS news-day rules, CPI / NFP / FOMC only, per ATLAS member + LIT (`research/aegis/regime/RESULTS2.md`, pre-registered PREREG2.md a1591b802, data to 2026-12-03, calendar events.csv: CPI/NFP only from Sep 2023): A no entries on the day: ATLAS Jan-Jun / Jul-Dec / 2021-25 -$4,714 / -$441 / +$19,925, 25K 2-wk pass 57 -> 50%; LIT -$6,788 / +$572 / +$1,835, 1.9 trades/wk Jul-Dec; B no entries release -30/+30 min: fires 0 ATLAS / 1 LIT trades in 2026. NO (= the 12-02 V1-V6 answer; 2026 news-day trades made money). Lead only: ATLAS EMA news days -$18,442 in 2021-25 (58 trades, 2 winners) but +$1,294 in 2026 (Holm 0.046, fails both 2026 halves).

> [!failure]- 2026-12-10 AEGIS ATLAS no entries 09:30-09:35 ET
> 2026-12-10 AEGIS ATLAS no entries 09:30-09:35 ET (idea from the 12-09 LEDGER after the Dec 9 MACD loss; same files): 2026 cuts one S/R winner (+$851), 0 MACD trades (backtest MACD never entered 09:30-09:35 in 2026); 2021-25 5 losers -$3,330. NO (cannot be measured in 2026); the Dec 9 09:30 MACD entry is an autopsy question, not a filter question.

> [!failure]- 2026-12-08 Money management V5 cross-bot heat cap on one 50K
> 2026-12-08 Money management V5 cross-bot heat cap on one 50K (second bot's entry at half risk while the other is in a trade) (`research/smartmm-2026-12-08/RESULT.md`, pre-registered DESIGN.md 410c04c, 16 cells Holm, 12-07 golden trades + kit mc.py paths, pass % Jan-Jun / Jul-Oct / 2021-25): 94.6 / 89.3 / 23.2 vs 93.6 / 90.0 / 24.4, base-size -$718 / -$538 a month, funded Jul-Oct -$46 a month. Holm 1.0. NO: the bots barely correlate, halving overlaps cuts winners.

> [!failure]- 2026-12-07 ORB grid + ATLAS member angles ...
> 2026-12-07 ORB grid + ATLAS member angles (research/handoff/2026-12-07/orbres/, pre-registered DESIGN.md 1fce2ebe0, 62 variants, Jan-Jun pick): ORB 47 (OR 5/15/30 x stop-order / 5m close / retest x window 10:30/11:30; stops other side / mid / breakout bar x 1-3R, 1-2x OR, hold, 5m-swing trail; confirmations ES agrees, RVOL 1.5x, gap agrees, prior-day trend, VIX 15-30). Pick OR15 5m-close-outside by 10:30, stop other side, 1.5R, + gap agrees: PF 1.82 / 0.60 / 1.16, $1,100 / -$497 / $283 a month ($500 risk; Jan-Jun / Jul-Nov / 2021-25), 2025 loses, placebo p 0.06, DSR 0.32. Base without confirmation +$859 / -$999 / +$557 (every 2021-25 year +, every target loses Jul-Nov 2026). Stop-order ...

> [!failure]- 2026-12-07 Order flow as a LIT/ATLAS filter ...
> 2026-12-07 Order flow as a LIT/ATLAS filter (research/handoff/2026-12-07/of2/REPORT.md, 44 sessions): REJECTED again; LIT wins when flow is AGAINST it (+2.19R vs -0.29R), filters cost $3.7-8.8k live. 7 textbook OF strategies: 4 dead, 3 pre-registered for the PC 319-day test (DF, LF, HC vs HP).

> [!failure]- 2026-12-02 Context edge
> 2026-12-02 Context edge (`research/edge-context-2026-12-02/`, pre-registered DESIGN.md b90f6db2, 12 rules, Holm 1.0 all; $/mo Jan-Jun / Jul-Nov / 2021-25; ATLAS all 3 at $500 live $7,705 / $3,234 / -$1,514, 25K 2-wk 57.1 / 41.0%): A-Q1 skip P(win) bottom 25% $5,151 / $3,165 / -$1,175 (25K fail+stuck 2021-25 27.8 -> 16.6%, but 2-wk pass 42.9 / 34.0%). NO.

> [!failure]- 2026-12-02 Context edge
> 2026-12-02 Context edge (`research/edge-context-2026-12-02/`, pre-registered DESIGN.md b90f6db2, 12 rules, Holm 1.0 all; $/mo Jan-Jun / Jul-Nov / 2021-25; ATLAS all 3 at $500 live $7,705 / $3,234 / -$1,514, 25K 2-wk 57.1 / 41.0%): A-Q2 x0.5 / x1.25 by P(win) quarter $6,695 / $3,329 / -$1,506, 2-wk 43.7 / 35.0%. NO (loses H1).

> [!failure]- 2026-12-02 Context edge
> 2026-12-02 Context edge (`research/edge-context-2026-12-02/`, pre-registered DESIGN.md b90f6db2, 12 rules, Holm 1.0 all; $/mo Jan-Jun / Jul-Nov / 2021-25; ATLAS all 3 at $500 live $7,705 / $3,234 / -$1,514, 25K 2-wk 57.1 / 41.0%): A-B1 skip bias -2 $7,072 / $2,585 / -$1,431. NO.

> [!failure]- 2026-12-02 Context edge
> 2026-12-02 Context edge (`research/edge-context-2026-12-02/`, pre-registered DESIGN.md b90f6db2, 12 rules, Holm 1.0 all; $/mo Jan-Jun / Jul-Nov / 2021-25; ATLAS all 3 at $500 live $7,705 / $3,234 / -$1,514, 25K 2-wk 57.1 / 41.0%): A-B2 x0.5 against / x1.25 with $6,437 / $3,113 / -$1,413. NO.

> [!failure]- 2026-12-02 Context edge
> 2026-12-02 Context edge (`research/edge-context-2026-12-02/`, pre-registered DESIGN.md b90f6db2, 12 rules, Holm 1.0 all; $/mo Jan-Jun / Jul-Nov / 2021-25; ATLAS all 3 at $500 live $7,705 / $3,234 / -$1,514, 25K 2-wk 57.1 / 41.0%): A-R1 skip room < target $7,238 / $2,549 / -$1,499. NO.

> [!failure]- 2026-12-02 Context edge
> 2026-12-02 Context edge (`research/edge-context-2026-12-02/`, pre-registered DESIGN.md b90f6db2, 12 rules, Holm 1.0 all; $/mo Jan-Jun / Jul-Nov / 2021-25; ATLAS all 3 at $500 live $7,705 / $3,234 / -$1,514, 25K 2-wk 57.1 / 41.0%): A-R2 x0.5 room < target $7,349 / $2,766 / -$1,507. NO. (Model ranks win CHANCE out of sample: ATLAS top third 29-47% vs bottom 13-26%, AUC 0.62; win SIZE does not follow, so no $.)

> [!failure]- 2026-12-02 V1 ATLAS no entries in the Tier-1 release hour
> 2026-12-02 V1 ATLAS no entries in the Tier-1 release hour (CPI/NFP/PPI 08:25-09:30, FOMC 13:55-15:00) (`research/newsday-2026-12-02/RESULT.md`, pre-registered DESIGN.md 2c4340c0, 0-mismatch replays, 6 variants, Holm): $/mo Jan-Jun / Jul-Nov / 2021-25 $7,705 / $3,249 / -$1,501 vs live $7,705 / $3,234 / -$1,514; cuts 0 / 1 / 3 trades; Holm p 0.64. NO: not better Jan-Jun (no-op, ATLAS rarely enters in that hour).

> [!failure]- 2026-12-02 V2 ATLAS no RTH
> 2026-12-02 V2 ATLAS no RTH (09:30-16:00) entries on a Tier-1 date (same study): $7,113 / $3,399 / -$1,460 vs $7,705 / $3,234 / -$1,514; 25K 2-wk pass Jan-Jun 57 -> 50%; Holm p 0.75. NO: loses $592/mo Jan-Jun (cut trades +$3,610).

> [!failure]- 2026-12-02 V3 ATLAS skip the whole Tier-1 day, re-run on 0-mismatch replays ...
> 2026-12-02 V3 ATLAS skip the whole Tier-1 day, re-run on 0-mismatch replays (same study; 11-26 N8 repeat): $6,988 / $2,631 / -$1,078, DD 2021-25 -$94.7k -> -$73.1k; 25K 2-wk pass 57 / 41 -> 52 / 34; funded first payout -$55 / -$136 per path; Holm p 0.45. NO: worse in both 2026 halves (2026 news-day trades +$7.5k); its news-hub PF 0.99 is all 2021-25.

> [!failure]- 2026-12-02 Rapid EOD 25K plan
> 2026-12-02 Rapid EOD 25K plan (helper research, local only): keep the Rapid preset LIT+ATLAS lanes, $12,449 / $3,549 / -$19 per $97.20 eval; passes by 10/20/30 days 4/27/55% (Jan-Jun), 2/16/37% (Jul-Oct); LIT alone almost never passes (30% best-day rule).

> [!failure]- 2026-12-02 Order-flow features on LIT + ATLAS ...
> 2026-12-02 Order-flow features on LIT + ATLAS (research/ofsignals-2026-12-02/RESULT.md, pre-registered DESIGN.md + addendum, 53 real OF days Sep 27 - Nov 26, 17 LIT + 31 ATLAS trades): 3 entry filters (1h CVD slope against, last-bar flow against, unfinished auction at the stop) + 4 in-trade exits (delta against while losing, stacked imbalance against, +2R profit lock on hostile bar, new best price on negative delta) + 4 scaled twins = 22 tests: 0 pass (Holm 1.0, best raw p 0.17). OF exits cut the 5-8R runners: X2 LIT -$6.6k / ATLAS -$3.9k, X4 LIT -$4.9k / ATLAS -$4.4k. Frozen 10-25% flow cut-offs never fire (bar delta median 6% of volume). Re-test on the OF year only: ATLAS X1b ...

> [!failure]- 2026-12-01 LEARNED exit for LIT + ATLAS
> 2026-12-01 LEARNED exit for LIT + ATLAS (owner: "the bot needs to learn how to trade better"; `research/learned-exit-2026-12-01/`, pre-registered DESIGN.md aa79968c8 + v2 addendum bddb51c0a): walk-forward monthly model (numpy GBT depth 3 / logistic; 12 facts at each 5m close: open R, MFE, bars, target distance in ATR, EMA20 slope/side, 3-bar momentum, VWAP side, time, ATR regime, session, BE) decides hold vs leave at the next open. v1 P(hold worse) > 0.5-0.8: exits almost every trade (holding is worse ~75% of moments), LIT $5,456 -> <= $1,861/mo Jan-Jun, ATLAS $7,705 -> <= $390; no pick. v2 expected-R model / P 0.85-0.95: picks LIT GBT 0.95 $5,885 / $1,486 / -$22 vs $5,456 / $1,714 / -$85, ...

> [!failure]- 2026-12-01 Owner targets: fixed full exit at 2 / 2.5 / 3 / 4R, lock +1.5R once ...
> 2026-12-01 Owner targets: fixed full exit at 2 / 2.5 / 3 / 4R, lock +1.5R once +3R, exit on the first 5m close back through the 5m EMA20 after +2.5R, for EMA / MACD / S/R / LIT and all ATLAS at once (`research/targets-owner-2026-12-01/`, pre-registered DESIGN.md 72c0cef8e, 29 variants, Holm; owner: "you need to get your targets right" after 11-30 / 12-01). $/mo Jan-Jun / Jul-Nov / 2021-25: ATLAS all live $7,705 / $3,459 / -$1,514; 3R $3,812 / $2,422 / -$2,505; lock $6,352 / $2,968 / -$1,832; EMA20 exit $5,435 / $2,620 / -$2,265. LIT live $5,456 / $1,714 / -$85; 3R $2,562 / $1,186 / +$298; lock $4,928 / $1,790 / +$66 (50K eval H1 -$6.9k). Only Jan-Jun winner: EMA EMA20 exit +$286/mo, then ...

> [!failure]- 2026-11-30 night edge hunt
> Order flow as a LIT/ATLAS filter (12 filters, real ticks Sep 27-Nov 26 only: LIT skips cut the +5R winners; ATLAS F4 'leg delta against' refuted by the skeptic); POSEIDON 6 new variants (edge rests on 43 days of absorption data; V3 4R+absorption exit gain = the 4R target, not OF); LIT exits 5 (afternoon 3R cap refuted: a re-pick of the 10-30 family, $0 on fresh data); ATLAS EMA/SR exits 12 (half at 2R, 60-min stop, PDH/PDL, session pool, 0.3 ATR, giveback): none beats live; BLITZ 5 (bias / time / ATR target / swing stop / 2-loss stop); A+/B grading (features flip H1->H2, A+ = worst group Jul-Nov; 6th rejection); 12 pro-trader rules via the factory (Williams vol breakout, Raschke Pinball / ...

> [!failure]- 2026-11-30 ATLAS members on ES
> 2026-11-30 ATLAS members on ES (MES) as an extra stream (`research/multimarket-2026-11-30/`, pre-registered DESIGN.md 6b15253ba, ES 5m exists 2025-04-14 -> 2026-11-26 only): EMA / MD / SR, k = 0.28 / 0.40 / 0.60 stop-range scale, $250 risk, $1.90 RT + 1 tick (stress +1 tick). Picked on Jan-Jun 2026: EMA k0.28 PF 0.86 -$1,235, MD k0.28 PF 0.86 -$932, SR k0.40 PF 1.01 +$97; all 9 variants fail Jan-Jun (best PF 1.02). Jul-Nov: EMA +$1,333, MD +$1,395, SR -$3,019; 2025-04..12: EMA -$4,490, MD +$6,149, SR +$1,030. Combined 3 members 5.7 trades/wk: Jan-Jun -$2,071 PF 0.91, Jul-Nov -$291 PF 0.98, 2025 +$2,688 PF 1.09, stress loses all three; adds drawdown to LIT+ATLAS. REJECTED, no ES stream (LIT ...

> [!failure]- 2026-11-30 ATLAS MACD member breakeven / profit lock ...
> 2026-11-30 ATLAS MACD member breakeven / profit lock (`research/atlas/macd-be-2026-11-30/`, pre-registered DESIGN.md 1d752f559; owner's Nov 30 MACD short ran +6.2R then hit the full stop): macd_sweep alone, its own sim_one + one stop-move rule, $500 risk, ATLAS costs. $/mo Jan-Jun / Jul-Nov / 2021-25: live $3,343 / $591 / -$183; BE+1.25 at +1R $1,967 / -$28 / -$29; at +1.5R $1,738 / $93 / $20; at +2R $1,659 / $675 / $58; at +3R $2,222 / $591 / $25; lock +1R once +3R $1,819 / $512 / -$33; BE on a 5m close back through EMA20 after +2R $1,659 / $652 / $44. Same trades (1.13 / 0.97 / 1.58 a week). Every variant loses Jan-Jun $1.1-1.7k a month (BE kicks out the 8R winners that dip back to ...

> [!failure]- News second move / fade-failed-first-move / FOMC drift
> E1 CPI/NFP pullback continuation PF 0.32 / 0.12 / 0.00 (2021-25 / H1 / Jul-Nov, n 69 / 14 / 8), E2 fade failed first move 0.37 / 1.69 / none (n 13 / 3 / 0), E3 FOMC drift after 14:30 0.91 / 0.99 / 3.23 (n 21 / 3 / 2), E4 FOMC second move 1.05 / 0.00 / 0.00. +4 tick news slippage; ~0.1-0.3 trades a week. 0 pass.

> [!failure]- Exit realism / touch-not-fill
> of 298 stored target exits (LIT 75, ATLAS 223) **0 were touch-only** (all but 6 traded 3+ ticks through), so a "1 tick through" target rule changes $0; stop gaps: LIT 1, ATLAS 0. The only cost that moves money is +1 tick on stop / market exits (2026 -0.6..-0.7%; 2021-25 LIT +$861 -> -$12, ATLAS -17.6%). Adopted as costs in `engine/costs.py` (research / money only; COMM_RT 1.90, stop / market exits LIT 2 / ATLAS 10 ticks (ATLAS pessimistic until measured), ENTRY_SLIP_TICKS LIT 1 / ATLAS 12, TARGET_THR_TICKS 1): LIT live config H1 PF 4.84 +$33,494, Jul-Oct 2.85, **2021-25 PF 0.98 = break-even**. Don't re-test touch-not-fill without tick data.
> Write-ups: [[exitreal-2026-11-26|Exit + backtest realism]]

> [!failure]- Personal futures account vs MFFU
> LIT + ATLAS, fixed-fractional, $1.24 RT, whole micros. $25k at 0.5%: +$49 / +$103 / +$3,001 / +$1,078 a month (2021-25 / 2025 / Jan-Jun / Jul-Oct), DD -24%; at 1%: +$243 / +$357 / +$10,922 / +$3,652, DD -50% (-$24k, 40 months); 2% = -83%. MFFU 50K slot: -$98 / -$78 / +$1,202 / +$1,228. LIT needs ~$14.4k (1% risk) for 90% of its 1-micro stops. Research only, owner's call.
> Write-ups: [[ownacct-2026-11-24|A personal futures account vs the MFFU prop path]]

> [!failure]- ATLAS funded 25K at ~$150 a trade, live sizing path
> cap $150 / funded_room_pct 0.15 vs today's preset on engine/account_b.qty: owner $ 6 months 2021-25 $268 / $290 vs $283; 2025 $399 / $472 vs $382; Jan-Jun $2,815 / $2,916 vs $2,963; Jul-Oct $2,239 / $2,403 vs $2,746; first payout 7-15 sessions later. Fails (the badcase research-lane hint did not survive the real best-day guard). Keep today's preset.
> Write-ups: [[atlas-funded-150-2026-11-24|ATLAS funded 25K at ~$150 a trade, on the LIVE sizing code]]

> [!failure]- Time windows removed
> LIT entries 18:00-15:30 (whole day) vs 02:00-15:30: -$10,511 / +$27,310 / +$9,644 vs +$1,275 / +$32,773 / +$8,962 (2021-25 / Jan-Jun / Jul-Oct). ATLAS members at any time 00:00-15:55 (live code, month-by-month replay): EMA -$4.3k / +$16.8k / -$3.6k vs +$12.4k / +$19.9k / +$8.1k; MACD -$4.1k / +$8.2k / -$4.5k vs +$21.4k / +$22.1k / +$2.6k; S/R +$1.1k / +$7.4k / +$3.1k vs +$8.9k / +$12.2k / +$2.9k; book 50K Jul-Oct pass 90 -> 17%. The windows ADD money: keep them.
> Write-ups: [[notime-2026-11-24|Do the time windows add money?]]

> [!failure]- Dead hours per pillar
> worst 1-3 half-hour window per book picked on 2021-24 only (PF < 0.8, 20+ trades), tested on 2025 / Jan-Jun / Jul-Oct 2026 + placebo. LIT 02:00-03:00 (-$7.6k in 2021-24) loses $10.1k / $5.2k in 2026 if skipped; ATLAS EMA 05:30-07:00 Jul-Oct -$856; MACD 02:30-03:00 Jan-Jun -$201 (p 0.057); S/R 11:00-12:00 +$1,009 / +$268 / +$15 but p 0.25; BLITZ none. 0 pass: the coverage map's bad hours are in-sample.
> Write-ups: [[dead-hours-2026-11-24|Dead hours per pillar]]

> [!failure]- Walk-forward portfolio of every stored run + 24-hour coverage
> 1,983 runs, 508 pass the PICK rule (2021-24 + Jan-Jun 2026; corr with LIT / ATLAS < 0.3), greedy-Sharpe adds 6 at 25% of LIT's swing. Hold-outs vs LIT + ATLAS: 2025 +$5,453 vs +$4,480 but PF 1.09 vs 1.13, DD -$10.6k vs -$7.6k; Jul-Oct +$19,324 vs +$16,311 but PF 2.49 vs 3.36, 50K pass/fail 64/36 vs 100/0; +15 trades/week. Fails. Coverage: 02:00-15:30 ET covered every weekday, 18:00-02:00 (Asia) empty (Asia ideas already rejected).
> Write-ups: [[portfolio-2026-11-24|24-hour coverage + a walk-forward portfolio of everything built]]

> [!failure]- More trades: frequency vs edge
> 19 LIT versions (depth 0.4/0.3, no inducement, disp 0.7/0.6, limit 45/60 min, 1m CISD 30, no 1m CISD step, 2 a day, 2nd after a stop, 2nd opposite side, + Asia, 6 pairs) + 7 ATLAS loosenings + ES. Single gates add 1-3% trades; the frequency levers (Asia +54%, 2 a day +23%, no idm + 2 a day +59%) lose 2021-25 (+$25 -> -$85..-$316/mo, 50K 40-session fail 54 -> 61-78%). Nearest miss Asia: 2-week pass 48.7/55.1 vs 44.5/39.1 but 2021-25 -$12.2k, walk-forward 4/18. 2nd-after-stop: +10% trades, eval same, paper lead. ATLAS: every loosening loses a 2026 half (A4 MACD hist H1 25K pass 94 -> 76). ES LIT alone PF 0.50 in 2025. 0 pass; LIT/ATLAS unchanged.
> Write-ups: [[more-trades-2026-11-25|More trades]]

> [!failure]- 2026-11-22 Regime guard round 3
> (research/regime/guard3.py, regime-guard3-2026-11-22.md): shadow-setup hit rate R1, intraday variance ratio R2, trend-day share R3, thin volume R4, NQ-VIX co-movement R5, 2-of-5 vote R6; half / out; LIT and ATLAS. **0 of 22 pass, all fail the stage-0 kill-gate.** R1 sweeps pay worse in 2026 than in 2021-25 (flags 2026 87.5/80.8% vs OLD 70.4%). R5 flags LIT's best days. Best placebo 47.5% / 68.5% (95 needed). Closes the regime lever for market-weather and market-wide sweep signals, not every possible signal. ATLAS funded baseline moved 8.5/9.2/94.5 -> 8.2/8.3/94.2 because of a code change after 153552591; verdict unaffected.

> [!failure]- ATLAS edge at real fills
> 14 of 15 fail at 6 and 10 ticks on 60% and 40% sizing. Limit at the 5m open / 1-2 ticks better with a 1-2 min timeout (only ~52% fill, the runners are missed: funded $151-285 a month Jan-Jun-like vs $503), limit 2 min then market, the next 5m open, per leg +0 / +5 min (picked +0), drop EMA (-$301 a month Jul-Oct-like), EMA half size, the day stop after a loss (re-check at real fills), 3 losses -> 3 sessions off, a weekly cap at 35% of the room. Info only (1m bars, 2021-25 untestable): EMA +60 s, per-leg minute (MACD +1: Jul-Oct $436 vs $402). ES versions of the 3 legs (`tools/atlas_es.py`): PF 0.60-0.84 in 2026 at 3 ES ticks, all lose at 10. Passed: 2 losses in a row -> 1 micro (Decide ...
> Write-ups: [[atlas-edge-2026-11-20|ATLAS edge at real fills]]

> [!failure]- ATLAS real-fill fixes
> ATLAS's 3 real entries filled 10 / 12 / 16 ticks past the 5m open (market order 3-5 s after a 5m close, price still running our way). Judged at 6 AND 10 ticks a side vs today at the same cost (funded 25K, fixed view, 2026 halves + 2021-25): 0 of 6 pass. Limit at the open 5 min (misses 17-18% of 2026's trades = the runners, funded $550 -> $314 a month Jan-Jun at 6 ticks), limit 4 ticks worse (-$272), enter on the 1m close +60 s (Jul-Oct +$57, Jan-Jun -$75, 2021-25 untestable: no 1m bars), skip a signal bar > 2x its 20-bar median (skips 30%, good trades), member hours picked on Jan-Jun (Jul-Oct -$164: overfit), London pause before 08:00 ET (Jul-Oct $438 -> $74). Post-hoc, never eligible: ...
> Write-ups: [[atlas-fills-2026-11-20|ATLAS real fills]]

> [!failure]- Payday levers + cross-bot loss cuts
> judged on the FIRST PAYOUT date AND the chance of losing the account (today's balances, 1,000 same paths a market; Jul-Oct / Jan-Jun). 8 levers, 0 pass: ATLAS funded 40% of the room (first payout +5 / +5 days, paid by Jan 15 66 -> 58 / 84 -> 81%, lost 10.2 -> 5.8%: safer, later), ask at $1,000 (+2 / +4 days), ATLAS "need" funded size (-$91 / -$70 a month), 25K #2 40% + $300 cap (+5 / +2 days), Rapid ATLAS $150 (+6 / +3 days, -$198 / -$522) or $350 (lost in 6 m 28.9 -> 36.8%), Rapid LIT bank lane (eval lost first 8.4 -> 11.6% Jan-Jun), ATLAS on Zlarior's 50K NOW vs after the pass (nearest miss: sooner, eval deaths 26 -> 8% Jan-Jun, but 6-month lost 8.3 -> 9.7% and 2021-25-like 48 -> 63%). ...
> Write-ups: [[payday-plan-2026-11-20|Payday plan]]

> [!failure]- ATLAS more money
> 10 pre-registered ideas (14 variants) on the FUNDED 25K from today's $887 room (600 week-block paths, live stuck stop, costs in). Rejected: thin-room sit-outs (only MACD / EMA out while the room is under $300 / $500 / $700: Jul-Oct -$6 to -$63 a month, more lost or no-payout), no stuck stop + 40% of the room (first payout +3 / +7 sessions), ATLAS v2 hunts x0.5 on the funded account (+$51 / +$93 / +$18 a month but 4.5-4.7 trades a week, Jul-Oct lost 10.5 -> 12.2%, real-order Jan-Jun lost 0 -> 3.8%, Jan-Jun fixed $ down; fresh Oct 19 - Nov 19 hunts -1.1R / 0R), v2 as built (+ min_room $200: Jul-Oct lost 16.8%), Asia hunt only (Jul-Oct lost 18%), flat 3 min before CPI / jobs / FOMC (-$82 a ...
> Write-ups: [[atlas-more-money-2026-11-19|ATLAS more money]]

> [!failure]- Win / loss anatomy rules
> `tools/win_loss_anatomy.py`, ZEUS Lab kind `anatomy` + one atlas_tilt. 4 pre-declared single versions from the strongest findings of the per-trade anatomy, on the real backtests (costs in): Zlarior x1.25 on a pullback in the daily trend (prior close vs its 20-day SMA with the trade, 1h EMA 20/50 against; 15 + 6 trades) Jan-Jun +$349 / Jul-Oct -$6 a month at the LIT size (the Jul-Oct winners were 2-3 micro trades x1.25 cannot change), eval +$163 / +$130, flip p 0.08 / 1.0; Zlarior skip the careful-human checklist (against the daily AND 1h trend / the day already moved 1 daily ATR / big US release within 30 min / prior-day high-low under 1R ahead) -$412 / -$1,514 a month, 1.8 / 1.5 trades a ...
> Write-ups: [[win-loss-anatomy-2026-11-18|Why we win, why we lose]]

> [!failure]- Zlarior's two live evals together
> the 50K hole + the 25K #2 on ONE Monte Carlo (same paths, live sizing). ATLAS's zombie-eval rule on Zlarior (1-micro last bullet at 80% of the room + give up under $200): pair +$57 / +$51 a month only by killing evals (2-week fails 50K 4.9 -> 10.4 / 3.1 -> 6.9%, 25K 0 -> 8.1 / 0 -> 8.3%, both dead in 20 sessions 0.4 -> 16.3%); stagger (alternate full / half size per signal): -$80 / -$49 a month, 25K 2-week pass 48 -> 31%. Today both evals die together 0.3-0.4% within 20 sessions: the joint risk is waiting, not failing. Rejected.
> Write-ups: [[lit-ideas-2026-11-18b|Zlarior ideas night 2]]

> [!failure]- ATLAS funded 25K protective rules
> 17 pre-declared + 5 post-hoc on the funded 25K Monte Carlo WITH the live $100 stuck stop (600 paths, fresh start + today's -$113, real day order, fixed $250, random-timing controls): member pause on its own last 10 / 20 trades (PF < 1 -> paper / x0.5), size by the edge light (AMBER / RED x0.75 / x0.5 / paper, last-40 R-PF < 1.5 x0.5), day caps (stop after a loss, $275, $367, a third of the room), 30-40% of the room in a hole or always, skip the day after a losing day. 0 pass: caps / skips / light sizes cost $18-191 a month in Jul-Oct or slow the first payout; the member pause never acts in Jul-Oct (Jan-Jun +$9, 2021-25 stranded 94.5 -> 90.5%, random halving 93%); 40% of the room halves ...
> Write-ups: [[atlas-health-2026-11-18|ATLAS health]]

> [!failure]- ATLAS new members
> 29 pre-declared versions, 5m NQ RTH, stop 1 tick beyond structure, 2R or VIX-band target, $250 a trade, costs in: VWAP pullback with trend (8; all lose Jul-Oct), opening-drive continuation on a 1m trigger (8; 2021-25 = 5m proxy), prior-day value-area re-entry = 80% rule re-measure (1; stops too wide for $250), 15m Keltner squeeze (8; 0.1-0.4 a week), prior-day POC first touch (4). 0 hold H1/H2/2025/2021-24 (coin-flip 0). Picks as a 4th member on the funded 25K ($250 / 30% room): opening drive $541/$353 -> $578/$253 a month, no-pay 15 -> 34% Jul-Oct, 4.49/wk; POC $521/$279; with S/R out both ~-$90/mo. ZEUS Lab: atlas_member_* Rejected. Nothing changed.
> Write-ups: [[atlas-members-2026-11-18|ATLAS new members]]

> [!failure]- Regime guard
> VRP (RV20 > VIX), 1-year ATR20 / ER20 bottom-third, 2-of-3 vote, half / out for LIT + ATLAS: 0 of 8. None is more common in 2021-25 than 2026 (G1/G4 fire most in Jul-Oct); LIT's 2021-25 $ is made on the flagged days (+$2,065 -> -$1.8k..-$5.9k). Post-hoc lead: ATLAS worse on chop days in all 3 periods; out = ATLAS Jan-Jun -$4,746, funded 2021-25 lost 94.5 -> 85.7%. NQ/ES correlation not testable (ES daily from 2025-04).
> Write-ups: [[regime-guard-2026-11-20|Regime guard]]

> [!failure]- B-holds
> while ATLAS (account B) holds a trade, skip LIT's opposite entry instead of closing B (HEDGE). Both accounts 2026 +$52.3k -> +$53.6k, 2021-25 -$3.2k -> -$5.0k; ATLAS 25K 2-week pass H1 65.5 -> 60.5 (stuck 0.8 -> 3.4); 9 clashes in 2026, 35 in 2021-25. Rejected: LIT priority stays.
> Write-ups: [[b-holds-vs-lit-priority|B-holds vs LIT priority]]

> [!failure]- BLITZ on its own 25K, "like a person"
> as account C (never opposite LIT / ATLAS, closed first; costs $0 in 2026, $16/mo at $150 in 2021-25): structure stops (last 1m / 5m swing, the move's low, caps; 45), liquidity targets / partials / swing trails / change-of-character exits / no clock (1,920), opening drive, London band, retest limits, 15m / 1h BOS filters (32), funded-only structure rule: none beats today's rule in H1, H2 and 2021-25. 25K size: 40% of the room, 100% from eval session 5 (decided in 2 weeks 71-74% vs 29-41%, same money: slot $270 / $37 / -$40 a month; random directions make the same H2 slot $). The post-hoc 1.0 x ATR / 45 min / no trail variant is worse on LIT's 50K too (H2).
> Write-ups: [[blitz-25k|BLITZ on its own MFFU Builder 25K]]

> [!failure]- ATLAS funded 25K day limit
> eval unchanged, funded max 1 a day: slot $ H1 / H2 / 2021-25 $454 / $275 / -$3 a month vs today's $568 / $382 / -$2, below a random-1-a-day control ($541 / $361); the H1 pick max 3 (= max 4) is +$44 H1, $0 H2 on 4 seeds. Keep 2 a day. Funded-only VIX band per member: no member loses in any H1 VIX tercile, so nothing to skip (`atx_funded_vix.json`). Funded half off at 0.75 / 1 / 1.5R + BE runner: H1 slot $336 / $366 / $414 vs $568 (runs `atxd_partial_*`): rejected. Funded re-entry after a stop-out (same setup once more, same direction): slot H1 $404 / H2 $257 / 2021-25 -$15 vs $568 / $382 / -$2, inside a coin-flip-direction control (run `atxd_reentry_1r`): rejected.
> Write-ups: [[atlas-funded-one-a-day-2026-10-31|ATLAS funded 25K]]

> [!failure]- ATLAS + BLITZ edge night
> - BLITZ trend-day SIZE (range so far, first-hour range / volume, overnight range / open's place in it, gap, VIX change, 2-sigma excursion, VWAP side / distance, held at the previous check, time; 430 tilts): 39 survivors vs 36 on shuffled facts = chance. - BLITZ + a 10:30 check: H1 25K slot $270 -> $54. - BLITZ in-day streak size (2026-10-31, `blitz-streak-size-2026-10-31.md`, `tools/bzx_streak.py`, run `bzx_streak`): eval size x m after a same-day BLITZ loss / win (7 cells, 10 shuffled controls). H1 pick x0.5 after a loss: slot $286 / $53 / -$40 a month vs today $286 / $52 / -$39; 2021-25 no better than shuffled (after-loss trades are the BETTER ones there). - BLITZ cold-streak size on its ...
> Write-ups: [[atlas-blitz-edge-2026-10-30|ATLAS + BLITZ edge night]], [[blitz-streak-size-2026-10-31|BLITZ in-day streak size]]

> [!failure]- Rapid EOD levers
> on LIT + ATLAS $500 Rapid EOD 50K: eval give-up / re-buy (room < $500-1,000, session > 30/45, 30%-rule need > $3-4k: +$12-104/mo = noise, 2021-25 worse), eval day caps (none, stop at +$500/+$700, balance-aware guard: today's 30% size guard is best), Asia slot at LIT size (funded lost 9.4% / 2.0% / 27.3%), fixed $1,000 payout requests, different mixes per account for more $ (identical copies pay more in both halves; different mixes only cut the no-pay risk): rejected. Lead: keep a $1,000 funded cushion.
> Write-ups: [[rapid-levers-2026-11-16|Rapid EOD 50K levers]]

> [!failure]- ATLAS deep edge
> loser autopsy (member, side, hour, stop pts / ATR / vs the member's median, target R, daily trend, VIX, LIT's day, the members' paper day) finds no trade bucket that loses in all spans except the known 06:00 / 11:00 hours. Rejected (16 variants): skip / halve after LIT won the other side (slot +$19 / +$29, but 4 H2 trades worth -0.05R; random same-size skips pass the 2026 test 6.7% of draws = chance), same-side retry skip (retries are the best bucket) or x1.25 / x1.5, skip while LIT holds / after LIT won the same side, stop > 1.6x / 2x the member's median, first trades at x0.5 / x0.75 until green, eval weekly brake $400 / $600, daily-trend skip / halve, one signal per side a day. The one ...
> Write-ups: [[2026-11-15-atlas-deep|ATLAS deep edge]]

> [!failure]- E3 same edge, more markets
> live LIT and the 3 ATLAS members unchanged on ES1! as MES (points x 0.28, BE 0.75 ES pts; ES = 5m only, 2025-04+, no 1m, no 2021-24), each on its own MFFU eval. ES LIT H1 -$3.8k / H2 +$12.7k / 2025 -$15.9k (NQ 5m-exec +$6.6k / +$1.5k / -$0.5k), 50K 2-week 27.7/10.9 and 44.9/15.9, corr LIT 0.14. ES ATLAS -$6.3k / +$2.2k / -$2.8k (NQ ATLAS +$47.3k / +$12.1k / +$13.0k): positive before costs, but costs are 7-13% of R on ES vs 2.5-5% on NQ (same tick, ~0.19x the points). NQ LIT NY-only slot as its own account +$12.8k / -$1.2k / -$2.6k at 1/wk; ES London / NY slots lose a span. Asia not redone. Nothing adopted; the 2nd stream stays NQ ATLAS.
> Write-ups: [[es-and-sessions-2026-11-13|Same edge, more markets]]

> [!failure]- Learn loop first night
> Zlarior size x1.25 on low dealer gamma / after a tight Asia range / on a many-times-touched or an old swept level / on a fast fill after the CISD, x0.75 the day after a VIX jump; ATLAS x1.25 after Zlarior was stopped on the other side, x0.5 on a two-way day: all 8 rejected (best: old level +$138 / +$125 a month at the LIT size but eval path Jul-Oct -$34). The loop re-checks them on new bars.

> [!failure]- edge2
> 10 pre-registered. ATLAS deep limits 8 / 16 ticks better for 15 min: fill 38-45%, miss $22-39k of winners, funded $ halves. ATLAS stop entry +12 ticks / 5 min (A3): H1 funded $511 -> $631, lost 16 -> 3%, 2021-24 PF 0.80 -> 0.99, but H2 $401 -> $398 / 20.7 -> 23.5% and 2025 6t -$74/mo: fails (PAPER LEAD - skipped signals lose every year, -0.22..-0.66R); +20 ticks / 10 min worse in H2. New NQ setups at $250: IB failed-break fade, IB break-retest limit, prior-day level break-retest limit, opening gap fade to the prior close, first-hour trend at 10:30 (+$45 / +$197 / +$121 a month, PF 1.08 H1, 0.5/wk H2), overnight-inside breakout: none PF >= 1.2 in all 3 periods; all add -$500 days on a ...
> Write-ups: [[edge2-2026-11-21|edge2]]

> [!failure]- Holidays / roll / FOMC windows
> Thanksgiving week, CME roll-date week, Dec 15 - Jan 5, FOMC days x sit out / half, LIT and ATLAS (LIT roll = already rejected): 0 of 14. 2021-25 windows all weak (LIT PF 0.14-0.89, ATLAS 0.51-0.75 vs ~1.1) but 2026 windows profitable (FOMC LIT +$634/trade, ATLAS roll PF 8.9): sit-outs lose Jan-Jun $ (LIT FOMC -$2,535, ATLAS roll -$2,985). Thanksgiving / late Dec have no 2026 sample (untestable). Nearest: ATLAS FOMC out (funded lost down in all 3, but Jan-Jun fixed -$1,223).
> Write-ups: [[holidays-2026-11-21|Thanksgiving week, roll weeks, Dec 15]]

> [!failure]- Rapid 25K slot
> one engine at real fills (rank.py): ATLAS only $707 / $141 a month vs today's LIT + ATLAS $1,883 / $800 (rejected again); bank lane = card rapid25-lit-bank NO (eval fail 0.5 -> 3.1%); a Rapid EOD 50K in the slot $5,001 / $2,281 a month but 2021-25 -$560 vs -$300 and eval fail 2.5 / 4.6% vs 0.3 / 2.4%: fails the pre-set safety bar (already on cards buy-rapid50-now / plan-rapid50k-max2-rebuys). Today's lanes stay.
> Write-ups: [[rapid25-slot-2026-11-22|Rapid 25K slot]]

> [!failure]- One-account combined book
> 13 books x 4 MFFU accounts (+ today = 53) on rank.py at real fills: first-come, LIT-priority 50% day budget, ATLAS NY-only / London-only / strict windows, ATLAS x0.5 eval, LIT eval then both funded, LIT x0.75 / x0.5, + BLITZ $300, ATLAS lane x2. Pick (Jan-Jun, eval fail <= LIT + 2 pts): Rapid EOD 50K LIT + ATLAS, LIT x0.5 in the eval $4,918 / $2,204 / -$88 a month vs today's 2 accounts $981 / $857 / -$62; paired 2021-25 -$156 (SE $32), 2022 -$781, Jul-Oct without ATLAS's 5 best days +$114 (SE $136): fails the 2021-25 bar, no card. Every mixing trick makes less than plain first-come in Jul-Oct (-$60 to -$1,352/mo); the gain is the Rapid 50K account (open card plan-rapid50k-max2-rebuys). ...
> Write-ups: [[one-account-book-2026-11-22|One account, combined book]]

> [!failure]- 2026-11-28 bias as a filter
> 2026-11-28 bias as a filter (research/biasfilter, 24 pre-registered tests): skipping counter-bias trades or 1.5x / 0.5x sizing: LIT loses a 2026 half in all 8, ATLAS all 3 splits, BLITZ overnight-dir sizing better in 3 splits but Holm 0.26 + 2021-25 DD -$5.5..10k (paper watch only): 0 cards. Counter-bias sweeps fade the overnight move as well as with-bias ones. The nq/bias card stays labelled "not a trade signal".

> [!failure]- 2026-11-28 ATLAS NY pre-market / London
> 2026-11-28 ATLAS NY pre-market / London (research/atlas/pre-2026-11-28, 3 pre-registered): EMA x1.25 08:00-09:30, skip MACD+S/R in London, both: 0 of 3 (London skip -$6..10k across spans; funded first payout slower). ATLAS unchanged.

> [!failure]- 2026-12-10 AEGIS fleet per-signal caps
> 2026-12-10 AEGIS fleet per-signal caps (research/aegis/fleet, PREREG 5710a1f43, today's 5 accounts on the same 1,000 paths): CA300/CA500 (ATLAS $ cap per signal), CX300/CX500 (every signal), N1/N2/N3 (max accounts per ATLAS signal), STAG, H500/H800 vs today, net $/mo Jan-Jun / Jul-Oct / 2021-25: today $5,310 / $2,978 / -$109; CA500 $3,069 / $1,779 / -$94; N3 $3,735 / $2,597 / -$72; H800 $5,176 / $2,968 / -$74 (blow-ups -2.7 / -4.6 / -1.8 pts, under the 5-pt bar). 0 of 10 alternatives pass: NO, keep today's sizing (re-run on the PC's real floors the same night: $5,302 / $2,975 / -$108 today, still 0 of 10). Stress (ATLAS like 2021-25): ATLAS on 1 account $1,519 vs $782/mo, kept as a switch ...

> [!failure]- 2026-12-17 Near-floor slow-down
> 2026-12-17 Near-floor slow-down (research/risk/2026-12-17-nearfloor/, owner ask 05:30 ET; ATLAS research trades, 1 micro, MFFU EOD floor, 20,000 paths): while the floor is under $600 away take 1 entry a day, or stop after a losing trade. 25K #2 ($457 room, +$1,162 to pass): today 87.4% pass vs 82.8% / 82.8% (2026 Jan-Oct), 33.2% vs 33.1% / 33.7% (2021-25); ATLAS funded ($649 room, +$818 to the 1st payout): 95.0% vs 92.8% / 92.9%, 49.9% vs 49.8% / 50.0%. NO: keep today's trading.

> [!failure]- 2026-12-24 Five accounts on one ATLAS trade: turns
> 2026-12-24 Five accounts on one ATLAS trade: turns (1 account / 2 teams) or bench under $200 / $300 / $500 of room (research/quant/x-team/, PREREG 1d9188a2, real size functions, January odds of a payout or pass 26H1 / 26H2 / 2021-25): together 57.5 / 44.2 / 11.2; turns 19.4 / 13.2 / 2.0 and 34.6 / 28.5 / 5.6; bench $200 57.0 / 44.0 / 11.0 passed the pre-set rule, overruled post-hoc (payouts lower in all 3, more accounts out of play, net behind once parked accounts are priced). REJECTED.


## Write-ups

| Date | Write-up | Verdict |
|---|---|---|
| 2026-12-26 | [[range-forecast-2026-12-26\|NQ range forecast]] | rejected |
| 2026-12-26 | [[atlas-days-2026-12-26\|ATLAS sit-out days]] | rejected |
| 2026-12-25 | [[atlas-levels-2026-12-25\|ATLAS levels]] | rejected |
| 2026-12-22 | [[2026-12-22-s-atlasx\|ATLAS members in other sessions]] | research |
| 2026-12-02 | [[newsday-skip-2026-12-02\|Tier-1 news days]] | research |
| 2026-11-28 | [[setup-grades-2026-11-28\|Setup grades A+/A/B/C + conviction sizing for LIT, ATLAS, BLITZ]] | rejected |
| 2026-11-28 | [[allstrats-2026-11-28\|All strategies on our 4 accounts]] | promising |
| 2026-11-26 | [[execpol-2026-11-26\|Entry execution policy for LIT and ATLAS]] | research |
| 2026-11-26 | [[batch5-2026-11-26\|Batch 5]] | research |
| 2026-11-26 | [[atlasfill-2026-11-26\|ATLAS fill forensics + the cheapest entry]] | research |
| 2026-11-26 | [[atlas2-2026-11-26\|ATLAS v2]] | research |
| 2026-11-25 | [[more-trades-2026-11-25\|More trades]] | research |
| 2026-11-24 | [[atlas-funded-150-2026-11-24\|ATLAS funded 25K at ~$150 a trade, on the LIVE sizing code]] | research |
| 2026-11-23 (night, run 2026-11-24 early ET) | [[four-pillars-2026-11-23\|The four pillars]] | research |
| 2026-11-22 | [[rapid25-slot-2026-11-22\|Rapid 25K slot]] | rejected |
| 2026-11-22 | [[plan-ranking-2026-11-22\|Plan ranking]] | research |
| 2026-11-22 | [[one-account-book-2026-11-22\|One account, combined book]] | research |
| 2026-11-21 | [[live-vs-model-2026-11-21\|Live vs model, every real trade so far]] | info |
| 2026-11-21 | [[holidays-2026-11-21\|Thanksgiving week, roll weeks, Dec 15]] | rejected |
| 2026-11-21 | [[edge2-2026-11-21\|edge2]] | rejected |
| 2026-11-20 | [[skeptic-live-patches-2026-11-20\|Skeptic check of the two live sizing patches]] | research |
| 2026-11-20 | [[skeptic-atlas-streak-2026-11-20\|Skeptic check of Decide card atlas-funded-streak-1micro]] | research |
| 2026-11-20 | [[regime-guard-2026-11-20\|Regime guard]] | rejected |
| 2026-11-20 | [[atlas-risk-real-fills-2026-11-20\|ATLAS funded 25K at real fills]] | finding |
| 2026-11-20 | [[atlas-fills-2026-11-20\|ATLAS real fills]] | finding |
| 2026-11-20 | [[atlas-edge-2026-11-20\|ATLAS edge at real fills]] | rejected |
| 2026-11-20 | [[atlas-costs-split-2026-11-20\|ATLAS with split costs]] | info |
| 2026-11-19 | [[one-account-combo-redteam-2026-11-19\|Red team]] | research |
| 2026-11-19 | [[one-account-combo-final-2026-11-19\|One account, Zlarior + ATLAS on the Builder 50K]] | research |
| 2026-11-19 | [[one-account-combo-2026-11-19\|ONE account, several bots]] | research |
| 2026-11-19 | [[atlas-more-money-2026-11-19\|ATLAS more money]] | adopt-candidate |
| 2026-11-18 | [[win-loss-anatomy-2026-11-18\|Why we win, why we lose]] | finding |
| 2026-11-18 | [[setup-grade-2026-11-18\|Setup grade]] | rejected |
| 2026-11-18 | [[atlas-members-2026-11-18\|ATLAS new members]] | rejected |
| 2026-11-18 | [[atlas-health-2026-11-18\|ATLAS health]] | rejected |
| 2026-11-17 | [[rapid-25k-vs-50k-2026-11-17\|MFFU Rapid EOD 25K vs Rapid EOD 50K for LIT + ATLAS]] | research |
| 2026-11-17 | [[payout-policy-funded25-2026-11-17\|Funded Builder 25K payout policy]] | adopt-candidate |
| 2026-11-17 | [[funded25-lit-atlas-2026-11-17\|ATLAS's funded Builder 25K]] | research |
| 2026-11-17 | [[drift-switch-2026-11-17\|"Edge stopped working" switch]] | rejected |
| 2026-11-17 | [[builder25k-eval-sizing-2026-11-17\|Eval sizing for a FRESH MFFU Builder 25K]] | adopt-candidate |

... and 39 older (see the families).

## Links

- Account: [[Account ATLAS]]
- [[ZEUS Lessons]] · [[ZEUS Decisions]] · [[ZEUS Home]]
