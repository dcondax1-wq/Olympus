---
tags:
  - zeus/lessons
type: "lessons"
---

# ZEUS Lessons

> [!tip] This note grows by itself
> Every night it is rebuilt from the loss anatomy, the rejected list and the newest write-ups. Don't redo a rejected idea without a new angle.

## Reason codes (recounted on every build)

Every losing trade gets ONE main cause and the checklist flags; each lesson note keeps its own counts and examples.

| Lesson | Losers in all backtests | Losers 2026 | $ 2026 |
|---|---|---|---|
| [[Lesson never worked\|never]] | 1319 | 195 | -$39,889 |
| [[Lesson worked then turned\|turned]] | 624 | 83 | -$19,434 |
| [[Lesson shaken out\|wick]] | 186 | 20 | -$4,902 |
| [[Lesson news hit\|news]] | 16 | 3 | -$1,143 |
| [[Lesson not yet classified\|unclassified]] | 0 | 0 | $0 |
| [[Lesson against both trends\|against_htf]] | 561 | 76 | -$15,118 |
| [[Lesson late entry\|late]] | 600 | 81 | -$9,029 |
| [[Lesson news soon\|news_soon]] | 12 | 2 | -$655 |
| [[Lesson no room\|no_room]] | 192 | 16 | -$3,028 |

## Why we lose (loss clusters)

_Built 2026-11-19 01:42, research/anatomy/explain.json._

### [[ATLAS]]

- Jan-Jun 2026: 51 losing trades cost -$12,724: never worked 60%, worked then turned 31%, shaken out then went our way 7%, news 2%.
- Jul-Oct 2026: 22 losing trades cost -$4,746: never worked 50%, worked then turned 50%, shaken out then went our way 0%, news 0%.
- 2021-25: 707 losing trades cost -$171,071: never worked 56%, worked then turned 36%, shaken out then went our way 7%, news 1%.
- Stops are mostly real, not wicks: a stop 50% wider would have reached the target first on 8.7% / 0.0% / 7.1% of stop-outs (Jan-Jun / Jul-Oct / 2021-25); the median stopped trade was only +0.29R our way at best and was out in 30 min (Jan-Jun).
- A careful-human skip list (against both trends / late / news within 30 min / prior-day level under 1R ahead) flags 37% of the losing $ but also 48% of the winning $ (Jan-Jun): skipping them = -$13,732 Jan-Jun, -$2,570 Jul-Oct, +$5,716 in 2021-25.
- Why winners win (Jan-Jun): the best 20% of winners made +$22,380 (87% of the net); the median winner went only 0.33R against us first and took 100 min; 67% of winners came on days that closed our way (losers 50%).
- Hindsight, not a rule: on days that closed our way the trades made +$21,380 / +$7,881 / +$79,693, on days that closed against us +$4,628 / +$347 / -$64,486 (Jan-Jun / Jul-Oct / 2021-25). The day's direction is only known after the close.
- Known at the entry, nothing separates losers from winners better than chance: 12 of 90 fact buckets were worse (or better) in all three periods, vs 15.7 on average with the results shuffled (p 0.781).

### [[BLITZ (paper)]]

- Jan-Jun 2026: 98 losing trades cost -$8,815: never worked 71%, worked then turned 19%, shaken out then went our way 11%, news 0%.
- Jul-Oct 2026: 49 losing trades cost -$4,351: never worked 75%, worked then turned 17%, shaken out then went our way 4%, news 4%.
- 2021-25: 929 losing trades cost -$81,497: never worked 67%, worked then turned 16%, shaken out then went our way 16%, news 1%.
- Some stops are shake-outs (wider stops were tested before and lost: the other stop-outs get bigger): a stop 50% wider would have reached +1R first on 31.0% / 29.4% / 29.9% of stop-outs (Jan-Jun / Jul-Oct / 2021-25); the median stopped trade was only +0.19R our way at best and was out in 12 min (Jan-Jun).
- A careful-human skip list (against both trends / late / news within 30 min / prior-day level under 1R ahead) flags 64% of the losing $ but also 63% of the winning $ (Jan-Jun): skipping them = -$3,419 Jan-Jun, -$2,242 Jul-Oct, -$2,676 in 2021-25.
- Why winners win (Jan-Jun): the best 20% of winners made +$7,332 (133% of the net); the median winner went only 0.27R against us first and took 31 min; 98% of winners came on days that closed our way (losers 87%).
- Hindsight, not a rule: on days that closed our way the trades made +$6,623 / +$3,009 / +$12,398, on days that closed against us -$1,110 / -$865 / -$7,828 (Jan-Jun / Jul-Oct / 2021-25). The day's direction is only known after the close.
- Known at the entry, nothing separates losers from winners better than chance: 7 of 66 fact buckets were worse (or better) in all three periods, vs 14.2 on average with the results shuffled (p 0.97).

### [[Zlarior (LIT)]]

- Jan-Jun 2026: 33 losing trades cost -$8,524: never worked 61%, worked then turned 34%, shaken out then went our way 0%, news 6%.
- Jul-Oct 2026: 20 losing trades cost -$5,202: never worked 65%, worked then turned 31%, shaken out then went our way 4%, news 0%.
- 2021-25: 236 losing trades cost -$98,882: never worked 67%, worked then turned 27%, shaken out then went our way 4%, news 1%.
- Stops are mostly real, not wicks: a stop 50% wider would have reached the target first on 0.0% / 5.0% / 4.3% of stop-outs (Jan-Jun / Jul-Oct / 2021-25); the median stopped trade was only +0.21R our way at best and was out in 33 min (Jan-Jun).
- A careful-human skip list (against both trends / late / news within 30 min / prior-day level under 1R ahead) flags 45% of the losing $ but also 19% of the winning $ (Jan-Jun): skipping them = -$4,320 Jan-Jun, -$5,518 Jul-Oct, +$3,264 in 2021-25.
- Why winners win (Jan-Jun): the best 20% of winners made +$33,838 (100% of the net); the median winner went only 0.19R against us first and took 106 min; 62% of winners came on days that closed our way (losers 31%).
- Hindsight, not a rule: on days that closed our way the trades made +$27,744 / +$9,375 / +$52,621, on days that closed against us +$6,517 / +$544 / -$50,950 (Jan-Jun / Jul-Oct / 2021-25). The day's direction is only known after the close.
- Known at the entry, nothing separates losers from winners better than chance: 18 of 86 fact buckets were worse (or better) in all three periods, vs 15.4 on average with the results shuffled (p 0.274).

### [[Kalshi K8]]

- 465 bets 2026-08-03 to 2026-11-18: 70% won, +$2,234 at $15 a bet. A loss costs $15.27, a win pays $13.36: K8 wins by being right often, not big.
- Why it wins: the cheap fills. Bets bought under 50c made +$1,106 of the +$2,234 (64% won, $18.25 a win); at 60c+ they win 83% but pay $7.87, +$307 in total. A price creeping up is the real threat.
- Why it loses: gold and silver of the same window move together. Of 232 windows both won 139 and both lost 45 times: the 6 legs are closer to 3 bets a day, so a bad day costs 2 x $15.
- Held-out weeks (test): 68% won, +$945; 2 of 16 weeks lost money, the newest week -$74.

## Rejected idea families

275 entries from docs/TESTED_AND_REJECTED.md, newest first.

- **2026-12-21 FOUNDRY cross-market / relative value**
- **2026-12-21 FOUNDRY auction D80 80% rule**
- **2026-12-21 FOUNDRY auction VAA Value-area acceptance ...**
- **2026-12-21 FOUNDRY auction POC POC magnet inside value ...**
- **2026-12-21 FOUNDRY auction SPF Single-print fill**
- **2026-12-21 FOUNDRY auction PHL Poor high / low repair ...**
- **2026-12-21 FOUNDRY auction OD Open-Drive**
- **2026-12-21 FOUNDRY auction OTD Open-Test-Drive**
- **2026-12-21 FOUNDRY auction ORR Open-Rejection-Reverse ...**
- **2026-12-21 FOUNDRY auction IBN Narrow IB -> range extension ...**
- **2026-12-21 FOUNDRY auction IBW Wide IB -> contained day, fade the break ...**
- **2026-12-21 FOUNDRY auction ONI Overnight inventory correction ...**
- **2026-12-21 FOUNDRY mean reversion / VWAP, 10 published rules as written, no ...**
- **2026-12-21 FOUNDRY calendar C1 macro announcement-day premium**
- **2026-12-21 FOUNDRY calendar C2 VIX term-structure backwardation long ...**
- **2026-12-21 FOUNDRY calendar C3 variance risk premium long ...**
- **2026-12-21 FOUNDRY calendar C4 night after a down RTH day**
- **2026-12-21 FOUNDRY calendar C5 Halloween indicator**
- **2026-12-21 FOUNDRY trend N1 Holy Grail 15m**
- **2026-12-21 FOUNDRY trend N1d Holy Grail on daily bars traded day-flat ...**
- **2026-12-21 FOUNDRY trend N2 ADX Gapper**
- **2026-12-21 FOUNDRY trend N3 Momentum Pinball**
- **2026-12-21 FOUNDRY trend N4 Raschke trend day after the first hour**
- **2026-12-21 FOUNDRY trend N5 Elder Triple Screen intraday**
- **2026-12-21 FOUNDRY ICT lane**
- **2026-12-21 FOUNDRY ICT lane**
- **2026-12-21 FOUNDRY ICT lane**
- **2026-12-21 FOUNDRY ICT lane**
- **2026-12-21 FOUNDRY ICT lane**
- **2026-12-21 FOUNDRY ICT lane**
- **2026-12-21 FOUNDRY ICT lane**
- **2026-12-21 FOUNDRY ICT lane**
- **2026-12-21 FOUNDRY ICT lane**
- **2026-12-21 FOUNDRY ICT lane**
- **2026-12-21 FOUNDRY ORB**
- **2026-12-21 FOUNDRY ORB**
- **2026-12-21 FOUNDRY ORB**
- **2026-12-21 FOUNDRY ORB**
- **2026-12-21 FOUNDRY ORB**
- **2026-12-21 FOUNDRY ORB**
- **2026-12-21 FOUNDRY order flow, 11 textbook strategies**
- **2026-12-21 Our LIT, skip a minor-only sweep** · [[Zlarior (LIT)]]
- **2026-12-21 Textbook LIT** · [[Zlarior (LIT)]]
- **2026-12-21 Textbook LIT entering at the RBOS close** · [[Zlarior (LIT)]]
- **2026-12-21 Textbook LIT without the HTF bias** · [[Zlarior (LIT)]]
- **2026-12-21 Our LIT + 4H structure bias** · [[Zlarior (LIT)]]
- **2026-12-21 NIGHT beyond-NQ E1 F7 VIX1D/VIX overnight long on ES, unchanged ...**
- **2026-12-21 NIGHT beyond-NQ L1 LIT port on ES, live settings scaled, no tuning ...** · [[Zlarior (LIT)]]
- **2026-12-21 NIGHT beyond-NQ A1-A3 ATLAS port on ES** · [[ATLAS]]
- **2026-12-21 NIGHT beyond-NQ structural flows**
- **2026-12-21 NIGHT quant study F1 range-forecast ORB break ...**
- **2026-12-21 NIGHT quant study F2 range-forecast failed-break fade**
- **2026-12-21 NIGHT quant study F3 pre-FOMC drift**
- **2026-12-21 NIGHT quant study F4 NQ-ES overnight residual fade**
- **2026-12-21 NIGHT quant study F5 VIX1D/VIX direction in the DAY session ...**
- **2026-12-21 NIGHT quant study step 4, market-condition filters for LIT and ...** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-20 day-1220-quant-levels: "LIT / ATLAS fail in 2021-25 because the ...** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-20 DAY quant-edge: edge alarm v1, a 6-bin "trade shape" SPRT on each ...**
- **2026-12-20 DAY quant-edge: "2026 works because a fixed cost is a smaller share ...** · [[Zlarior (LIT)]]
- **2026-12-20 DAY quant-edge: volatility level in % / VIX / VXN, ...**
- **2026-12-20 DAY quant-edge: H6 data artefact. LIT on 5m-only execution** · [[Zlarior (LIT)]]
- **2026-12-20 QUANT-MARKETS ES dry run: live LIT** · [[Zlarior (LIT)]]
- **2026-12-20 day-1220-quant-money, more Builder evals for January ...**
- **2026-12-20 day-1220-quant-money, ATLAS at FULL eval size on the 50K next to ...** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-20 day-1220-quant-money, LIT only on the evals** · [[Zlarior (LIT)]], [[ATLAS]], [[50K combo]]
- **2026-12-20 Event days with a COMPLETE bar-verified calendar, LIT + ATLAS ...** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-20 Event-day strategies, 4 pre-registered, 1 MNQ, costs in, flat 15:55 ...**
- **2026-12-17 NIGHT own-signal regime switch on tonight's regime-flipping rules ...**
- **2026-12-17 NIGHT helper CANDIDATES v2.1 testable now ...**
- **2026-12-17 NIGHT the inventory's last NQ gaps ...**
- **2026-12-17 NIGHT edge tests: Market Profile on real TPO**
- **2026-12-17 NIGHT Dalton next-day setups never tested before ...**
- **2026-12-17 NIGHT helper candidate C08, drift before 10:00 ET releases**
- **2026-12-17 NIGHT helper candidate C06 NQ + ES noise-area momentum basket ...**
- **2026-12-17 NIGHT NQ minis instead of micros as a cost lever**
- **2026-12-15 night LIT slump pause / size-down rules ...** · [[Zlarior (LIT)]]
- **2026-12-15 NIGHT esmarket: ES** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-15 NIGHT 1215 sessions, one extra NQ session slot on top of the live ...** · [[Zlarior (LIT)]]
- **2026-12-15 Edge scan, 5 published intraday edges not tried before ...**
- **2026-12-15 night-1215 atlasmore, ATLAS on more accounts from today's real ...** · [[ATLAS]]
- **2026-12-15 AMT / Market Profile lane**
- **2026-12-15 NQ fades / absorption WITH walk-forward regime gates ...**
- **2026-12-11 WAVE 1211 reentry, one second chance after a stop from the bot's ...** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-11 WAVE 1211 atlas-shield** · [[ATLAS]]
- **2026-12-11 WAVE 1211 lit-autopsy, every LIT trade Dec 2025-Dec 3 2026** · [[Zlarior (LIT)]]
- **2026-12-11 WAVE 1211 atlas-ema / atlas-macd / atlas-ny member autopsies ...** · [[ATLAS]]
- **2026-12-11 WAVE 1211 filters-trend** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-11 WAVE 1211 filters-levels** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-11 WAVE 1211 exits** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-11 WAVE 1211 ml-meta** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-11 WAVE 1211 freq-a any-hour families**
- **2026-12-11 WAVE 1211 freq-b EMA / MACD / S-R at any hour ...**
- **2026-12-11 WAVE 1211 freq-c more trades from what we have ...** · [[Zlarior (LIT)]], [[ATLAS]], [[BLITZ (paper)]]
- **2026-12-11 WAVE 1211 eval-speed** · [[50K combo]]
- **2026-12-10 AEGIS ATLAS small-stop rule, SKIP or HALF size when the stop is ...** · [[ATLAS]]
- **2026-12-10 AEGIS news-day rules, CPI / NFP / FOMC only, per ATLAS member + LIT ...** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-10 AEGIS ATLAS no entries 09:30-09:35 ET** · [[ATLAS]]
- **2026-12-10 AEGIS LIT R01 target feasibility, skip a signal when target ...** · [[Zlarior (LIT)]]
- **2026-12-10 AEGIS LIT R02 efficiency regime, skip a signal against the prior ...** · [[Zlarior (LIT)]]
- **2026-12-10 AEGIS LIT R03 sweep exhaustion from order flow** · [[Zlarior (LIT)]]
- **2026-12-09 Order-flow HC first-hour CVD continuation, change C1 breakeven at ...**
- **2026-12-09 Order-flow HC change C2 skip quiet overnights, overnight range < ...**
- **2026-12-09 Order-flow HC change C3 strong first-hour close, last first-hour ...**
- **2026-12-09 Order-flow HC2 = HC + C1 + C2 + C3 ...**
- **2026-12-10 AEGIS MACD member F1 no entry on the 09:30 cash-open bar, skipped ...**
- **2026-12-10 AEGIS MACD member F2 skip sweeps deeper than 2.5 ATR ...**
- **2026-12-10 AEGIS MACD member F3 require LIT's I-a inducement** · [[Zlarior (LIT)]]
- **2026-12-08 Money management V1 equity-curve gate ...**
- **2026-12-08 Money management V2 3 losses in a row -> half risk until a win ...**
- **2026-12-08 Money management V3 day profit lock**
- **2026-12-08 Money management V4 target-reach size on the eval**
- **2026-12-08 Money management V5 cross-bot heat cap on one 50K** · [[ATLAS]]
- **2026-12-08 Money management V6 funded half risk from the payout line until the ...**
- **2026-12-08 Atomic Edge round 2** · [[Zlarior (LIT)]]
- **2026-12-07 Atomic Edge round 1, LIT taken apart** · [[Zlarior (LIT)]]
- **2026-12-07 ORB grid + ATLAS member angles ...** · [[ATLAS]]
- **2026-12-07 Quant hunt, 66 textbook ideas in 8 lanes, all REJECTED ...**
- **2026-12-07 Order flow as a LIT/ATLAS filter ...** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-07 Factory batch weird-2026-12-07**
- **2026-12-07 Factory batch weird-2026-12-07: wide_overnight_mid_revert ...**
- **2026-12-07 Drive-T honest re-pick ...**
- **2026-12-07 15-minute drive**
- **2026-12-02 intermarket / regime brain ...**
- **2026-12-02 Context edge** · [[Zlarior (LIT)]]
- **2026-12-02 Context edge** · [[Zlarior (LIT)]]
- **2026-12-02 Context edge** · [[Zlarior (LIT)]]
- **2026-12-02 Context edge** · [[Zlarior (LIT)]]
- **2026-12-02 Context edge** · [[Zlarior (LIT)]]
- **2026-12-02 Context edge** · [[Zlarior (LIT)]]
- **2026-12-02 Context edge** · [[ATLAS]]
- **2026-12-02 Context edge** · [[ATLAS]]
- **2026-12-02 Context edge** · [[ATLAS]]
- **2026-12-02 Context edge** · [[ATLAS]]
- **2026-12-02 Context edge** · [[ATLAS]]
- **2026-12-02 Context edge** · [[ATLAS]]
- **2026-12-02 V1 ATLAS no entries in the Tier-1 release hour** · [[ATLAS]]
- **2026-12-02 V2 ATLAS no RTH** · [[ATLAS]]
- **2026-12-02 V3 ATLAS skip the whole Tier-1 day, re-run on 0-mismatch replays ...** · [[ATLAS]]
- **2026-12-02 V4 LIT no entries in the Tier-1 release hour** · [[Zlarior (LIT)]]
- **2026-12-02 V5 LIT no RTH entries on a Tier-1 date** · [[Zlarior (LIT)]]
- **2026-12-02 V6 LIT skip the whole Tier-1 day, re-run** · [[Zlarior (LIT)]]
- **2026-12-02 Factory round 3**
- **2026-12-02 Factory round 3: pm_room_level_draw**
- **2026-12-02 Factory round 3: lc_room_level_draw**
- **2026-12-02 Factory round 3: lc_exhaustion_sweep**
- **2026-12-02 Factory round 3: pm_exhaustion_sweep**
- **2026-12-02 Factory round 3: sunday_gap_settle**
- **2026-12-02 One position vs stacking a 2nd entry**
- **2026-12-02 Rapid EOD 25K plan** · [[Zlarior (LIT)]], [[ATLAS]], [[Rapid lanes]]
- **2026-12-02 Fleet daily loss cap**
- **2026-12-02 LIT Asia slot re-check by session ...** · [[Zlarior (LIT)]]
- **2026-12-02 Order-flow features on LIT + ATLAS ...** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-01 DOL ENGINE: learned draw map + 12 hybrid exits**
- **2026-12-01 LEARNED exit for LIT + ATLAS** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-12-01 Draw-on-liquidity targets**
- **2026-12-01 Owner targets: fixed full exit at 2 / 2.5 / 3 / 4R, lock +1.5R once ...** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-11-30 night edge hunt** · [[Zlarior (LIT)]], [[ATLAS]]
- **2026-11-30 ATLAS members on ES** · [[ATLAS]]
- **Factory batch multimarket-2026-11-30: vwap_reclaim_am**
- **Factory batch multimarket-2026-11-30: value_area_reentry**
- **Factory batch multimarket-2026-11-30: overnight_inventory_fade**
- **Factory batch multimarket-2026-11-30: nq_es_open_divergence**
- **Factory batch multimarket-2026-11-30: sweep_thrust3**
- **Factory batch multimarket-2026-11-30: monday_weekend_gap**
- **Factory batch multimarket-2026-11-30: month_end_flow**
- **Factory batch multimarket-2026-11-30: midday_range_break**
- **2026-11-30 stop-hunt candidates re-check ...**
- **2026-11-30 ATLAS MACD member breakeven / profit lock ...** · [[ATLAS]]
- **2026-11-30 EMPIRE wild-swing breakout for LIT's starved high-ATR weeks ...** · [[Zlarior (LIT)]]
- **News second move / fade-failed-first-move / FOMC drift** · [[ATLAS]]
- **Exit realism / touch-not-fill** · [[Zlarior (LIT)]], [[ATLAS]] · [[exitreal-2026-11-26|Exit + backtest realism]]
- **LIT fragility audit** · [[Zlarior (LIT)]] · [[lit-fragility-2026-11-26|How fragile is LIT]]
- **News-day playbook** · [[news-playbook-2026-11-26|News-day playbook]]
- **LIT gate tweaks via the setup-learning loop** · [[Zlarior (LIT)]] · [[lit-learns-live-2026-11-26|LIT learns from live]]
- **BLITZ more tests** · [[BLITZ (paper)]] · [[blitz-more-2026-11-27|BLITZ more tests]]
- **LIT wide-stop setups on MES** · [[Zlarior (LIT)]] · [[lit-mes-2026-11-27|LIT wide-stop setups on MES]]
- **BLITZ v2 rebuild** · [[BLITZ (paper)]], [[50K combo]] · [[blitz-v2-2026-11-26|BLITZ v2]]
- **Day-type classifier + playbook routing** · [[BLITZ (paper)]] · [[day-type-2026-11-26|Day-type classifier + playbook routing]]
- **LIT entry refinement on 1m** · [[Zlarior (LIT)]] · [[entry-fine-2026-11-26|LIT entry refinement on 1m bars]]
- **Idea mill v3, family-first** · [[ideamill-v3-2026-11-25|IDEA MILL v3]]
- **Idea mill v2, 38,880 grammar ideas** · [[ideamill-2026-11-25|IDEA MILL]]
- **Personal futures account vs MFFU** · [[Zlarior (LIT)]], [[ATLAS]] · [[ownacct-2026-11-24|A personal futures account vs the MFFU prop path]]
- **ATLAS funded 25K at ~$150 a trade, live sizing path** · [[ATLAS]] · [[atlas-funded-150-2026-11-24|ATLAS funded 25K at ~$150 a trade, on the LIVE sizing code]]
- **Bad-case plan** · [[Zlarior (LIT)]] · [[badcase-2026-11-24|The BAD case]]
- **Time windows removed** · [[Zlarior (LIT)]], [[ATLAS]] · [[notime-2026-11-24|Do the time windows add money?]]
- **Dead hours per pillar** · [[Zlarior (LIT)]], [[ATLAS]] · [[dead-hours-2026-11-24|Dead hours per pillar]]
- **LIT high-VIX downtrend** · [[Zlarior (LIT)]] · [[lit-vix-downtrend-2026-11-24|LIT in high-VIX falling markets]]
- **Walk-forward portfolio of every stored run + 24-hour coverage** · [[Zlarior (LIT)]], [[ATLAS]] · [[portfolio-2026-11-24|24-hour coverage + a walk-forward portfolio of everything built]]
- **Market structure: expansion / retracement** · [[structure-2026-11-24|Market structure]]
- **Stops x targets x TIME** · [[Zlarior (LIT)]] · [[stops-targets-time-2026-11-24|"Stops x targets x TIME]]
- **Market Learn weekly trial #1** · [[BLITZ (paper)]]
- **Pro / institutional edges** · [[proedge-2026-11-24|Pro / institutional edges]]
- **More trades: frequency vs edge** · [[Zlarior (LIT)]], [[ATLAS]] · [[more-trades-2026-11-25|More trades]]
- **Edge hunt lane B, cross-asset triggers** · [[edge-b-cross-2026-11-22|Edge hunt lane B]]
- **Edge hunt lane D: small meta-labeled SIZE + re-entry on LIT** · [[Zlarior (LIT)]] · [[edge-d-meta-2026-11-22|Edge hunt lane D]], [[meta-labeling|Meta-labeling]]
- **Edge hunt C, calendar / money-flow timing** · [[Zlarior (LIT)]] · [[edge-c-calendar-2026-11-22|Edge hunt lane C]]
- **Edge hunt lane A, NQ RTH session structure** · [[edge-a-session-2026-11-22|Edge hunt lane A]]
- **2026-11-22 Regime guard round 3** · [[Zlarior (LIT)]], [[ATLAS]]
- **Zlarior edge, 5 pre-registered ideas** · [[Zlarior (LIT)]] · [[lit-edge-2026-11-20|Zlarior]]
- **ATLAS edge at real fills** · [[ATLAS]] · [[atlas-edge-2026-11-20|ATLAS edge at real fills]]
- **ATLAS real-fill fixes** · [[ATLAS]] · [[atlas-fills-2026-11-20|ATLAS real fills]]
- **Payday levers + cross-bot loss cuts** · [[ATLAS]] · [[payday-plan-2026-11-20|Payday plan]]
- **Popular classic strategies** · [[popular-classic-2026-11-23|Popular classic NQ / ES strategies, as the textbook states them]]
- **Zlarior more money, 2 pre-registered batches** · [[Zlarior (LIT)]] · [[lit-more-money-2026-11-19|Zlarior]]
- **ATLAS more money** · [[ATLAS]] · [[atlas-more-money-2026-11-19|ATLAS more money]]
- **BLITZ review** · [[BLITZ (paper)]] · [[blitz-review-2026-11-18|BLITZ review]]
- **Third strategy hunt** · [[third-strategy-2026-11-18|Third strategy hunt]]
- **Setup grade, "trade like a calm person"** · [[setup-grade-2026-11-18|Setup grade]]
- **Win / loss anatomy rules** · [[Zlarior (LIT)]], [[ATLAS]] · [[win-loss-anatomy-2026-11-18|Why we win, why we lose]]
- **Zlarior's two live evals together** · [[Zlarior (LIT)]], [[ATLAS]] · [[lit-ideas-2026-11-18b|Zlarior ideas night 2]]
- **ATLAS funded 25K protective rules** · [[ATLAS]] · [[atlas-health-2026-11-18|ATLAS health]]
- **ZEUS Lab LIT ideas** · [[Zlarior (LIT)]] · [[zeus-lab-lit-ideas-2026-11-18|ZEUS Lab]]
- **Order-flow round 2, LVN family + volume at price** · [[orderflow-program-2026-11-23|Order-flow program]]
- **Order-flow program on bars** · [[Zlarior (LIT)]] · [[orderflow-program-2026-11-23|Order-flow program]]
- **ATLAS new members** · [[ATLAS]] · [[atlas-members-2026-11-18|ATLAS new members]]
- **New-strategy hunt** · [[new-strategy-hunt-2026-11-17|New-strategy hunt]]
- **Market-regime warning features** · [[Zlarior (LIT)]] · [[edge-health-2026-11-17|Edge health, 2026-11-17]]
- **Regime guard** · [[Zlarior (LIT)]], [[ATLAS]] · [[regime-guard-2026-11-20|Regime guard]]
- **Famous published strategies** · [[public-strategies-2026-11-17|Famous published strategies on CME NQ]]
- **Drift switch** · [[Zlarior (LIT)]] · [[drift-switch-2026-11-17|"Edge stopped working" switch]]
- **Walk-forward re-tuning** · [[lit-walkforward-2026-11-17|LIT walk-forward re-tuning]]
- **Rule-native layer** · [[BLITZ (paper)]], [[Rapid lanes]] · [[rule-native-2026-11-17|Rule-native search]]
- **Published models as taught: ICT 2022, Silver Bullet, Mech/IFVG, continuation, ...**
- **ICT ATM range + ES/NQ SMT as the trigger, MES, Judas swing** · [[Rapid lanes]] · [[newstrat-ict-smt-2026-11-20|New strategy for the extra accounts]]
- **92 confluences; 6 daily-bias methods; grade/confidence sizing; partials and ...**
- **Fixed 10–15 pt stops: wicked out, lose money. Structural stops are rarely ≤15 ...**
- **Target variants: no cap / draw mode / "last real pool" all worse**
- **Re-sweep, inducement, FBOS, RBOS: recorded as engine features `x_resweep`, ...**
- **The skip-mode cold-streak filter: best PF, but it paused for 14 weeks, which ...**
- **All variants with numbers: `research/lab/variant_results.json`.**
- **B-holds** · [[Zlarior (LIT)]], [[ATLAS]] · [[b-holds-vs-lit-priority|B-holds vs LIT priority]]
- **The owner's LIT Complete Report** · [[Zlarior (LIT)]] · [[lit-playbook|LIT playbook]], [[lit-report-tests|LIT report tests]]
- **LIT studies of 2026-10-18/19** · [[Zlarior (LIT)]] · [[lit-adv-audit-smt|LIT advanced report ch.7 audit]], [[lit-adv-continuation|LIT advanced report ch2-4]], [[lit-adv-management|LIT advanced management]], [[lit-all-hours|LIT all hours]]
- **Reversal exits after the first live trade** · [[lit-reversal-exit|LIT reversal exits]]
- **Diversifier search** · [[diversifier-search|A strategy uncorrelated with LIT]]
- **Payout / eval mechanics** · [[eval-cost|Cheaper evals]], [[payout-policy|Funded-phase money from the payout rules]]
- **BLITZ on its own 25K, "like a person"** · [[Zlarior (LIT)]], [[ATLAS]], [[BLITZ (paper)]] · [[blitz-25k|BLITZ on its own MFFU Builder 25K]]
- **Structure management** · [[structure-management|Trade like a person]]
- **ATLAS funded 25K day limit** · [[ATLAS]] · [[atlas-funded-one-a-day-2026-10-31|ATLAS funded 25K]]
- **ATLAS + BLITZ edge night** · [[ATLAS]], [[BLITZ (paper)]] · [[atlas-blitz-edge-2026-10-30|ATLAS + BLITZ edge night]], [[blitz-streak-size-2026-10-31|BLITZ in-day streak size]]
- **Zlarior edge night** · [[Zlarior (LIT)]] · [[lit-edge-2026-10-30|Zlarior edge night]]
- **Rapid EOD levers** · [[Zlarior (LIT)]], [[ATLAS]], [[Rapid lanes]] · [[rapid-levers-2026-11-16|Rapid EOD 50K levers]]
- **ATLAS deep edge** · [[Zlarior (LIT)]], [[ATLAS]] · [[2026-11-15-atlas-deep|ATLAS deep edge]]
- **DAPHNE strategy-tree search** · [[2026-11-03-strategy-tree|DAPHNE strategy-tree search]]
- **E2 new NQ strategies** · [[nq-new-strategies-2026-11-13|New NQ strategies for more eval accounts]]
- **E3 same edge, more markets** · [[Zlarior (LIT)]], [[ATLAS]] · [[es-and-sessions-2026-11-13|Same edge, more markets]]
- **S2 edge** · [[2026-11-15-s2-edge|S2 edge]]
- **E-LIT deep edge** · [[Zlarior (LIT)]] · [[2026-11-15-lit-deep|LIT deep edge]]
- **Smart entries** · [[lit-smart-entries-2026-11-17|LIT smart entries]]
- **Regime sizing** · [[Zlarior (LIT)]] · [[lit-regime-sizing-2026-11-17|LIT regime sizing]]
- **Learn loop first night** · [[Zlarior (LIT)]], [[ATLAS]]
- **Kalshi K8 most profitable conditions** · [[Kalshi K8]] · [[kalshi-k8-conditions-2026-12-07|K8 on its most profitable conditions]]
- ****Kalshi K8 better edge** · [[Kalshi K8]] · [[kalshi-k8-monday-2026-11-20|Kalshi K8 for a $55 account, ready by Monday 6 PM]]
- **edge2** · [[ATLAS]] · [[edge2-2026-11-21|edge2]]
- **Holidays / roll / FOMC windows** · [[Zlarior (LIT)]], [[ATLAS]] · [[holidays-2026-11-21|Thanksgiving week, roll weeks, Dec 15]]
- **Rapid 25K slot** · [[Zlarior (LIT)]], [[ATLAS]], [[Rapid lanes]] · [[rapid25-slot-2026-11-22|Rapid 25K slot]]
- **One-account combined book** · [[Zlarior (LIT)]], [[ATLAS]], [[BLITZ (paper)]] · [[one-account-book-2026-11-22|One account, combined book]]
- **2026-11-22 Lucid accounts on a $300 a month fleet** · [[Zlarior (LIT)]], [[Rapid lanes]] · [[fleet-v2-2026-11-22|Fleet v2]]
- **Popular ICT/SMC strategies as taught** · [[Zlarior (LIT)]] · [[popular-ict-2026-11-23|Popular ICT / SMC strategies on CME NQ, run exactly as taught]]
- **2026-11-24 BLITZ on the Rapid EOD 25K eval ...** · [[BLITZ (paper)]], [[Rapid lanes]] · [[four-pillars-2026-11-23|The four pillars]]
- **ICT lab, every popular ICT / time-price concept tested the other ways** · [[ict-lab-2026-11-25|ICT lab 2026-11-25]], [[ict-lab-proof-2026-11-25|ICT lab proof 2026-11-25]]
- **ICT lab round 2** · [[ict-lab2-2026-11-25|ICT lab round 2]]
- **2026-11-26 Eval sizing POLICY** · [[Zlarior (LIT)]], [[Rapid lanes]] · [[evalsizer-2026-11-26|Optimal eval sizing policy]]
- **2026-11-27 LIT wider stop cap for high-ATR weeks** · [[Zlarior (LIT)]]
- **2026-11-27 Builder 50K LIT room_f 0.5 / 0.6 / 0.7** · [[Zlarior (LIT)]], [[50K combo]]
- **2026-11-28 Setup GRADES A+/A/B/C + conviction sizing, every bot** · [[Zlarior (LIT)]]
- **2026-11-27 All strategies per account, fastest FIRST payout from today's ...**
- **2026-11-28 BIAS MACHINE v1**
- **2026-11-28 bias as a filter** · [[Zlarior (LIT)]], [[ATLAS]], [[BLITZ (paper)]]
- **2026-11-28 ATLAS NY pre-market / London** · [[ATLAS]]
- **2026-11-30 Fleet sizing / timing levers**
- **2026-12-03 Small-room Builder 25K eval**
- **2026-12-10 AEGIS fleet per-signal caps** · [[ATLAS]]
- **2026-12-15 Regime-gated TREND family**
- **2026-12-17 Near-floor slow-down** · [[ATLAS]]

## Rejected in the write-ups

- 2026-12-21 [[foundry-calendar-2026-12-21|Foundry calendar / events / volatility regimes]] ([[Family other|other]])
- 2026-12-20 [[day-1220-quant-markets|New markets]] ([[Family quant|quant]])
- 2026-11-28 [[setup-grades-2026-11-28|Setup grades A+/A/B/C + conviction sizing for LIT, ATLAS, BLITZ]] ([[Family other|other]])
- 2026-11-27 [[orderflow-v5-2026-11-27|NQ order flow v5]] ([[Family lit|lit]])
- 2026-11-27 [[lit-mes-2026-11-27|LIT wide-stop setups on MES]] ([[Family lit|lit]])
- 2026-11-27 [[lit-drought-2026-11-27|LIT drought Oct 15]] ([[Family other|other]])
- 2026-11-27 [[blitz-more-2026-11-27|BLITZ more tests]] ([[Family other|other]])
- 2026-11-24 [[stops-targets-time-2026-11-24|"Stops x targets x TIME]] ([[Family stops|stops]])
- 2026-11-24 [[proedge-2026-11-24|Pro / institutional edges]] ([[Family edge-hunt|edge-hunt]])
- 2026-11-23 [[popular-ict-2026-11-23|Popular ICT / SMC strategies on CME NQ, run exactly as taught]] ([[Family other|other]])
- 2026-11-23 [[orderflow-program-2026-11-23|Order-flow program]] ([[Family research|research]])
- 2026-11-23 [[orderflow-2026-11-23|Order flow]] ([[Family research|research]])
- 2026-11-22 [[regime-guard-2026-11-22|Regime guard round 3]] ([[Family risk|risk]])
- 2026-11-22 [[rapid25-slot-2026-11-22|Rapid 25K slot]] ([[Family money|money]])
- 2026-11-22 [[fleet-v2-2026-11-22|Fleet v2]] ([[Family money|money]])
- 2026-11-22 [[edge-d-meta-2026-11-22|Edge hunt lane D]] ([[Family risk|risk]])
- 2026-11-21 [[holidays-2026-11-21|Thanksgiving week, roll weeks, Dec 15]] ([[Family other|other]])
- 2026-11-21 [[edge2-2026-11-21|edge2]] ([[Family other|other]])
- 2026-11-20 [[regime-guard-2026-11-20|Regime guard]] ([[Family filters|filters]])
- 2026-11-20 [[premarket-brief-2026-11-20|Premarket brief]] ([[Family bias|bias]])
- 2026-11-20 [[newstrat-ict-smt-2026-11-20|New strategy for the extra accounts]] ([[Family other|other]])
- 2026-11-20 [[lit-eval-rescue-2026-11-20|Zlarior eval rescue]] ([[Family risk|risk]])
- 2026-11-20 [[lit-edge-2026-11-20|Zlarior]] ([[Family other|other]])
- 2026-11-20 [[atlas-edge-2026-11-20|ATLAS edge at real fills]] ([[Family second|second]])
- 2026-11-19 [[third-strategy-2026-11-18|Third strategy hunt]] ([[Family other|other]])
- 2026-11-19 [[lit-more-money-2026-11-19|Zlarior]] ([[Family other|other]])
- 2026-11-19 [[kalshi-edge-K7-2026-11-18|Kalshi K7]] ([[Family kalshi|kalshi]])
- 2026-11-19 [[kalshi-edge-K6-2026-11-18|Kalshi edge, team K6]] ([[Family kalshi|kalshi]])
- 2026-11-18 [[zeus-lab-lit-ideas-2026-11-18|ZEUS Lab]] ([[Family other|other]])
- 2026-11-18 [[setup-grade-2026-11-18|Setup grade]] ([[Family risk|risk]])
- 2026-11-18 [[lit-ideas-2026-11-18b|Zlarior ideas night 2]] ([[Family risk|risk]])
- 2026-11-18 [[kalshi-best-shot-rewards-2026-11-18|Kalshi best shot]] ([[Family kalshi|kalshi]])
- 2026-11-18 [[blitz-review-2026-11-18|BLITZ review]] ([[Family other|other]])
- 2026-11-18 [[atlas-members-2026-11-18|ATLAS new members]] ([[Family second|second]])
- 2026-11-18 [[atlas-health-2026-11-18|ATLAS health]] ([[Family risk|risk]])
- 2026-11-17 [[public-strategies-2026-11-17|Famous published strategies on CME NQ]] ([[Family other|other]])
- 2026-11-17 [[new-strategy-hunt-2026-11-17|New-strategy hunt]] ([[Family other|other]])
- 2026-11-17 [[lit-walkforward-2026-11-17|LIT walk-forward re-tuning]] ([[Family other|other]])
- 2026-11-17 [[lit-smart-entries-2026-11-17|LIT smart entries]] ([[Family other|other]])
- 2026-11-17 [[lit-regime-sizing-2026-11-17|LIT regime sizing]] ([[Family risk|risk]])
- 2026-11-17 [[kalshi-edge-K4-2026-11-17|Kalshi edge, team K4]] ([[Family kalshi|kalshi]])
- 2026-11-17 [[drift-switch-2026-11-17|"Edge stopped working" switch]] ([[Family risk|risk]])
- 2026-11-15 [[2026-11-15-lit-deep|LIT deep edge]] ([[Family other|other]])
- 2026-11-13 [[kalshi-edge-K3-2026-11-13|Kalshi edge, team K3]] ([[Family kalshi|kalshi]])
- 2026-11-13 [[kalshi-edge-2026-11-13|Kalshi edges, team K1]] ([[Family kalshi|kalshi]])
- 2026-11-13 [[es-and-sessions-2026-11-13|Same edge, more markets]] ([[Family other|other]])
- 2026-11-11 [[kalshi_edge_C|Kalshi edge, team C]] ([[Family kalshi|kalshi]])
- 2026-11-10 [[kalshi_edge_B|Kalshi edge, team B]] ([[Family kalshi|kalshi]])
- 2026-11-10 [[kalshi_edge_A|Kalshi edge, team A]] ([[Family kalshi|kalshi]])
- 2026-11-04 [[2026-11-04_lit_ideas_night|LIT ideas night]] ([[Family other|other]])
- 2026-11-03 [[2026-11-03-strategy-tree|DAPHNE strategy-tree search]] ([[Family other|other]])
- 2026-11-03 [[2026-11-03-prometheus|PROMETHEUS]] ([[Family other|other]])
- 2026-10-31 [[blitz-streak-size-2026-10-31|BLITZ in-day streak size]] ([[Family risk|risk]])
- 2026-10-31 [[atlas-funded-one-a-day-2026-10-31|ATLAS funded 25K]] ([[Family risk|risk]])
- 2026-10-30 [[discretion-score-2026-10-30|Discretion score for ATLAS and BLITZ]] ([[Family risk|risk]])
- 2026-10-30 [[blitz-edge-2026-10-30b|BLITZ edge, rounds 2-4]] ([[Family risk|risk]])
- 2026-10-30 [[atlas-windows-entries-2026-10-30|ATLAS per-member trading windows and limit entries]] ([[Family timing|timing]])
- 2026-10-28 [[scalp-mean-reversion|Mean-reversion scalps for a third account]] ([[Family other|other]])
- 2026-10-28 [[lit-reversal-exit|LIT reversal exits]] ([[Family management|management]])
- 2026-10-27 [[b-holds-vs-lit-priority|B-holds vs LIT priority]] ([[Family other|other]])
- 2026-10-24 [[lit-chatgpt-filters|ChatGPT's 20 LIT filters and the VXN / VIX9D target band]] ([[Family other|other]])
- 2026-10-24 [[hq-habits|HQ habits]] ([[Family risk|risk]])
- 2026-10-24 [[atlas-chatgpt-breakouts|ChatGPT's 10 ATLAS breakout templates]] ([[Family other|other]])
- 2026-10-23 [[quant-anomalies|Quant anomalies on CME NQ]] ([[Family other|other]])
- 2026-10-23 [[meta-labeling|Meta-labeling]] ([[Family risk|risk]])
- 2026-10-23 [[lit-supplement|LIT Advanced Knowledge Supplement]] ([[Family other|other]])
- 2026-10-23 [[hq-reversion|High-probability mean reversion at exhaustion]] ([[Family winrate|winrate]])
- 2026-10-23 [[hq-continuation|HQ continuation]] ([[Family other|other]])
- 2026-10-23 [[hq-bias|HQ bias]] ([[Family bias|bias]])
- 2026-10-23 [[atlas-confluences|ATLAS]] ([[Family filters|filters]])
- 2026-10-23 [[allday|NQ around the clock]] ([[Family sessions|sessions]])
- 2026-10-22 [[lit-more-entries|LIT more entries]] ([[Family sessions|sessions]])
- 2026-10-21 [[lit-retail-entries|LIT retail entries]] ([[Family other|other]])
- 2026-10-21 [[lit-retail-confluence|LIT + retail tools as confluence and size]] ([[Family filters|filters]])
- 2026-10-20 [[lit-market-context|LIT market context]] ([[Family risk|risk]])
- 2026-10-20 [[lit-gap-audit|LIT gap audit]] ([[Family other|other]])
- 2026-10-20 [[lit-bias-discretion|LIT with bias and discretion]] ([[Family risk|risk]])
- 2026-10-20 [[lit-batch3a|LIT batch 3a]] ([[Family risk|risk]])
- 2026-10-19 [[lit-new-entries|LIT new entries and confluences]] ([[Family other|other]])
- 2026-10-19 [[lit-more-setups|LIT more setups a week]] ([[Family other|other]])
- 2026-10-18 [[lit-untested-stops|LIT untested stop ideas]] ([[Family other|other]])
- 2026-10-18 [[lit-untested-bias|LIT untested bias and regime ideas]] ([[Family other|other]])
- 2026-10-18 [[lit-report-tests|LIT report tests]] ([[Family other|other]])
- 2026-10-18 [[lit-order-blocks|LIT order blocks]] ([[Family other|other]])
- 2026-10-18 [[lit-entry-precision|LIT entry precision]] ([[Family other|other]])
- 2026-10-18 [[lit-all-hours|LIT all hours]] ([[Family sessions|sessions]])
- 2026-10-18 [[lit-adv-continuation|LIT advanced report ch2-4]] ([[Family other|other]])
- 2026-10-18 [[lit-adv-audit-smt|LIT advanced report ch.7 audit]] ([[Family other|other]])
- 2026-10-17 [[unexpected-factors|Unexpected factors]] ([[Family filters|filters]])
- 2026-10-17 [[targets|Targets]] ([[Family targets|targets]])
- 2026-10-17 [[stops|Stops]] ([[Family stops|stops]])
- 2026-10-17 [[eval-sizing|Eval sizing]] ([[Family risk|risk]])

## What worked or looks promising

- 2026-11-28 [[allstrats-2026-11-28|All strategies on our 4 accounts]] (promising)
- 2026-11-22 [[edge-b-cross-2026-11-22|Edge hunt lane B]] (adopt-candidate)
- 2026-11-19 [[atlas-more-money-2026-11-19|ATLAS more money]] (adopt-candidate)
- 2026-11-17 [[rule-native-2026-11-17|Rule-native search]] (adopt-candidate)
- 2026-11-17 [[payout-policy-funded25-2026-11-17|Funded Builder 25K payout policy]] (adopt-candidate)
- 2026-11-17 [[builder25k-eval-sizing-2026-11-17|Eval sizing for a FRESH MFFU Builder 25K]] (adopt-candidate)
- 2026-11-16 [[stack-one-account-2026-11-16|More strategies on ONE MFFU account]] (promising)
- 2026-11-16 [[builder-levers-2026-11-16|Three MFFU Builder levers for money sooner]] (adopt-candidate)
- 2026-11-15 [[2026-11-15-s2-edge|S2 edge]] (promising)
- 2026-11-15 [[2026-11-15-atlas-deep|ATLAS deep edge]] (adopt-candidate)
- 2026-11-14 [[account-4-2026-11-14|Account #4]] (adopt-candidate)
- 2026-11-13 [[nq-new-strategies-2026-11-13|New NQ strategies for more eval accounts]] (adopt-candidate)
- 2026-11-13 [[nq-edge-2026-11-13|NQ edge sprint]] (adopt-candidate)
- 2026-11-13 [[millionaire-plan-2026-11-13|The millionaire plan]] (adopt-candidate)
- 2026-11-03 [[2026-11-03-night-rnd|Night R&D 2026-11-03]] (adopt-candidate)
- 2026-11-03 [[2026-11-03-money-plan|The money plan on today's settings]] (adopt-candidate)
- 2026-11-03 [[2026-11-03-eval-dp|Zlarior eval size worked out state by state]] (promising)
- 2026-10-30 [[lit-edge-2026-10-30|Zlarior edge night]] (adopt-candidate)
- 2026-10-30 [[atlas-edge-2026-10-30b|ATLAS edge, day session]] (promising)
- 2026-10-30 [[atlas-blitz-edge-2026-10-30|ATLAS + BLITZ edge night]] (adopt-candidate)
- 2026-10-29 [[structure-management|Trade like a person]] (adopt-candidate)
- 2026-10-29 [[blitz-25k|BLITZ on its own MFFU Builder 25K]] (adopt-candidate)
- 2026-10-28 [[scalp-na-mffu|BLITZ]] (promising)
- 2026-10-28 [[scalp-momentum|Momentum scalps for a third account]] (promising)
- 2026-10-26 [[payout-policy|Funded-phase money from the payout rules]] (adopt-candidate)
- 2026-10-26 [[mnq-vs-nq-feed|MNQ feed vs NQ backtest]] (adopt-candidate)
- 2026-10-26 [[eval-cost|Cheaper evals]] (adopt-candidate)
- 2026-10-26 [[diversifier-search|A strategy uncorrelated with LIT]] (promising)
- 2026-10-26 [[atlas-funded|ATLAS's funded account]] (adopt-candidate)
- 2026-10-25 [[uprisk|Uprisk]] (adopt-candidate)
- 2026-10-25 [[funded-path|The funded path]] (adopt-candidate)
- 2026-10-25 [[atlas-v2|ATLAS v2]] (promising)
- 2026-10-24 [[sizing-caps|Sizing cap invariant]] (adopted)
- 2026-10-23 [[stophunt|STOP-HUNT family]] (promising)
- 2026-10-23 [[lit-ablation|LIT ablation]] (adopt-candidate)
- 2026-10-23 [[hq-lit|HQ LIT]] (adopt-candidate)
- 2026-10-22 [[second-sr|A second strategy next to LIT]] (promising)
- 2026-10-22 [[second-mix|LIT + the second strategies]] (promising)
- 2026-10-22 [[second-md|Second strategy next to LIT]] (promising)
- 2026-10-22 [[second-ema|Second strategy next to LIT]] (promising)
- 2026-10-22 [[second-account-b|Account B]] (adopt-candidate)
- 2026-10-22 [[scale-plan|The scaling plan]] (adopt-candidate)
- 2026-10-22 [[atlas|ATLAS]] (adopt-candidate)
- 2026-10-20 [[lit-risk-money|LIT risk and money]] (adopt-candidate)
- 2026-10-20 [[lit-funded-combo|LIT funded accounts on the new live LIT]] (adopt-candidate)
- 2026-10-20 [[lit-batch3b|LIT batch 3b]] (adopt-candidate)
- 2026-10-19 [[lit-money-batch2|LIT money batch 2]] (adopt-candidate)
- 2026-10-19 [[lit-funded-firms|LIT on 3 funded accounts]] (adopt-candidate)
- 2026-10-19 [[lit-builder-25k|MFFU Builder 25K next to the 50K]] (adopt-candidate)
- 2026-10-19 [[lit-big-ideas|LIT big ideas]] (adopt-candidate)
- 2026-10-18 [[win-rate-and-sessions|Win rate and more trades]] (adopt-candidate)
- 2026-10-18 [[lit-untested-targets|LIT untested target and exit ideas]] (adopt-candidate)
- 2026-10-18 [[lit-untested-entries|LIT untested entry ideas]] (adopt-candidate)
- 2026-10-18 [[lit-two-week-eval|LIT two-week eval]] (adopt-candidate)
- 2026-10-18 [[lit-trade-selection|LIT trade selection]] (promising)
- 2026-10-18 [[lit-tight-stops-size|LIT tight stops and bigger size]] (adopt-candidate)
- 2026-10-18 [[lit-losses|LIT losses]] (adopt-candidate)
- 2026-10-18 [[lit-loss-learning|LIT loss learning]] (adopt-candidate)
- 2026-10-18 [[lit-htf-confluences|LIT higher-time-frame confluences]] (promising)
- 2026-10-18 [[lit-funded-sizing|LIT funded sizing]] (adopt-candidate)
- 2026-10-18 [[lit-final|LIT final]] (promising)
- 2026-10-18 [[lit-experiments|LIT experiments]] (promising)
- 2026-10-18 [[lit-adv-management|LIT advanced management]] (adopt-candidate)
- 2026-10-18 [[lit-1m-management|LIT on the 1-minute chart]] (adopt-candidate)
- 2026-10-17 [[trade-construction-summary|Trade construction]] (adopt-candidate)
- 2026-10-17 [[risk-summary|Risk summary]] (adopt-candidate)
- 2026-10-17 [[cross-market-context|Cross-market and regime context]] (adopt-candidate)

Back to [[ZEUS Home]]
