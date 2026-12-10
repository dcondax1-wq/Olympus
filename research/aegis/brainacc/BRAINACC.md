# Market Brain accuracy (2026-12-10)

Market Brain since it went live: 10 of 26 calls right in 2 session(s) (chance ~15), too few to judge; replayed over 42 sessions it got 66% vs 55% by chance (better than chance).

Verdict: **LIVE: TOO EARLY (n 26); REPLAY: BETTER THAN CHANCE**

How: `tools/brain_accuracy.py` runs the hubs' own graders (`tools/hubs/grade_all.py`: day plan, liquidity, other markets, news) on each finished session. Each grader re-makes the call as of that morning / the evening before and scores it on what NQ futures did. Only the calls the phone counts are counted; each is set against its own chance line (yes/no and middle-half: 50%; 80% bands: 80%). Interval = Wilson 95%; z = (hits - expected by chance) / sd.

- **Live since 12/02 (2 sessions)**: 10 of 26 right (38%). 95% range 22%-57%; chance would get 14.8 (57%). Too few calls to judge (n 26 < 30).
- **Replay 10-01..12-01 (42 sessions)**: 336 of 507 right (66%). 95% range 62%-70%; chance 55% (278 calls); better than chance (z +5.4). Calls re-made as of each morning by the same code.
- **Yes/no calls, replay**: 70% vs coin flip 50%. n 343, 95% range 65%-74%; day plan 210 right vs 166 for always-the-usual-answer (n 301)
- **80% bands held, replay**: 75% vs stated 80%. n 80 (news + other-markets range), 95% range 65%-83%: honest
- **Day plan yes/no, walk-forward 2026 Jul-Nov**: 72% vs 56% usual answer. n 770, 95% range 68%-75%; coin flip 50%. 2022-25 69%; 2026 Jan-Jun 68%
- **Up or down day**: not predicted. The brain makes no direction call. The other-markets lean it shows (never counted): replay 16 of 23 (70%); 2026 Jan-Jun 54% vs 57% always-up; 2026 Jul-Nov 55% vs 48% always-up: a coin flip.
- **Published so far (scores.json)**: 4 of 13. 1 day(s) on the phone's record: 2026-12-02. This lane re-grades every session.

## Counted calls by hub (live = since the brain went live; replay = re-made as of each morning)

| Record | Hub | Right / calls | Hit rate | 95% range | Chance | Hits above chance | Verdict |
|---|---|---|---|---|---|---|---|
| Live | Day plan | 6 / 18 | 33% | 16%-56% | 50% | -3.0 | too few calls to judge (n 18 < 30) |
| Live | Liquidity | 0 / 2 | 0% | 0%-66% | 50% | -1.0 | too few calls to judge (n 2 < 30) |
| Live | Other markets | 1 / 2 | 50% | 9%-91% | 80% | -0.6 | too few calls to judge (n 2 < 30) |
| Live | News | 3 / 4 | 75% | 30%-95% | 80% | -0.2 | too few calls to judge (n 4 < 30) |
| Live | ALL counted calls | 10 / 26 | 38% | 22%-57% | 57% | -4.8 | too few calls to judge (n 26 < 30) |
| Replay | Day plan | 247 / 385 | 64% | 59%-69% | 50% | +54.5 | better than chance |
| Replay | Liquidity | 29 / 42 | 69% | 54%-81% | 50% | +8.0 | better than chance |
| Replay | Other markets | 33 / 42 | 79% | 64%-88% | 80% | -0.6 | not distinguishable from chance |
| Replay | News | 27 / 38 | 71% | 55%-83% | 80% | -3.4 | not distinguishable from chance |
| Replay | ALL counted calls | 336 / 507 | 66% | 62%-70% | 55% | +58.5 | better than chance |

## By kind of call (each against its own chance line)

| Record | Kind (chance line) | Right / calls | Hit rate | 95% range | z | Verdict |
|---|---|---|---|---|---|---|
| Live | coin flip 50% | 4 / 16 | 25% | 10%-49% | -2.0 | too few calls to judge (n 16 < 30) |
| Live | middle half 50% | 2 / 4 | 50% | 15%-85% | +0.0 | too few calls to judge (n 4 < 30) |
| Live | stated 80% | 4 / 6 | 67% | 30%-90% | -0.8 | too few calls to judge (n 6 < 30) |
| Live | day-plan pieces shown without edge (not counted) | 6 / 8 | 75% | 41%-93% | +1.4 | too few calls to judge (n 8 < 30) |
| Replay | coin flip 50% | 239 / 343 | 70% | 65%-74% | +7.3 | better than chance |
| Replay | middle half 50% | 37 / 84 | 44% | 34%-55% | -1.1 | not distinguishable from chance |
| Replay | stated 80% | 60 / 80 | 75% | 65%-83% | -1.1 | not distinguishable from chance |
| Replay | day-plan pieces shown without edge (not counted) | 92 / 168 | 55% | 47%-62% | +1.2 | not distinguishable from chance |

## Each hub's own walk-forward record (out of sample, monthly refit; from its published file)

| Hub | Call | Span | Right / n | Hit rate | 95% range | Chance line | Naive guess |
|---|---|---|---|---|---|---|---|
| Day plan | yes/no pieces with edge | 2022-25 | 3921 / 5704 | 69% | 68%-70% | 50% | 60% always the usual answer |
| Day plan | RTH range inside its middle half | 2022-25 | 706 / 1570 | 45% | 43%-47% | 50% | - |
| Day plan | yes/no pieces with edge | 2026 Jan-Jun | 622 / 912 | 68% | 65%-71% | 50% | 59% always the usual answer |
| Day plan | RTH range inside its middle half | 2026 Jan-Jun | 125 / 246 | 51% | 45%-57% | 50% | - |
| Day plan | yes/no pieces with edge | 2026 Jul-Nov | 551 / 770 | 72% | 68%-75% | 50% | 56% always the usual answer |
| Day plan | RTH range inside its middle half | 2026 Jul-Nov | 90 / 210 | 43% | 36%-50% | 50% | - |
| Liquidity | named draw level reached | 2021-25 | 534 / 816 | 65% | 62%-69% | 66% (model said) | 63% nearest-level pick |
| Liquidity | named draw level reached | 2026 Jan-Jun | 84 / 127 | 66% | 58%-74% | 66% (model said) | 64% nearest-level pick |
| Liquidity | named draw level reached | 2026 Jul-Nov | 72 / 111 | 65% | 56%-73% | 63% (model said) | 67% nearest-level pick |
| Other markets | day range inside its 80% band | 2021-25 | 599 / 815 | 73% | 70%-76% | 80% | - |
| Other markets | direction lean (shown, never counted) | 2021-25 | 431 / 815 | 53% | 49%-56% | 50% | 54% always up |
| Other markets | day range inside its 80% band | 2026 Jan-Jun | 99 / 127 | 78% | 70%-84% | 80% | - |
| Other markets | direction lean (shown, never counted) | 2026 Jan-Jun | 69 / 127 | 54% | 46%-63% | 50% | 57% always up |
| Other markets | day range inside its 80% band | 2026 Jul-Nov | 92 / 111 | 83% | 75%-89% | 80% | - |
| Other markets | direction lean (shown, never counted) | 2026 Jul-Nov | 61 / 111 | 55% | 46%-64% | 50% | 48% always up |
| News | 80% move band held at 15 min | 2021-11..2026-11 | 400 / 482 | 83% | 79%-86% | 80% | 41% a plain-day band at the same clock time |
| News | 80% move band held at 60 min | 2021-11..2026-11 | 384 / 482 | 80% | 76%-83% | 80% | 48% a plain-day band at the same clock time |

## Per session (counted calls)

| Session | Right / calls | Chance would get | Phone's own count | Live? |
|---|---|---|---|---|
| 2026-10-01 | 12 / 15 | 9.0 | 12 / 15 | replay |
| 2026-10-02 | 12 / 13 | 7.4 | 12 / 13 | replay |
| 2026-10-05 | 8 / 14 | 7.9 | 8 / 14 | replay |
| 2026-10-06 | 7 / 11 | 5.8 | 7 / 11 | replay |
| 2026-10-07 | 8 / 11 | 5.8 | 8 / 11 | replay |
| 2026-10-08 | 7 / 12 | 6.9 | 7 / 12 | replay |
| 2026-10-09 | 10 / 13 | 6.8 | 10 / 13 | replay |
| 2026-10-12 | 6 / 11 | 5.8 | 6 / 11 | replay |
| 2026-10-13 | 7 / 11 | 5.8 | 7 / 11 | replay |
| 2026-10-14 | 4 / 10 | 5.3 | 4 / 10 | replay |
| 2026-10-15 | 7 / 13 | 7.4 | 7 / 13 | replay |
| 2026-10-16 | 4 / 11 | 5.8 | 4 / 11 | replay |
| 2026-10-19 | 11 / 11 | 5.8 | 11 / 11 | replay |
| 2026-10-20 | 7 / 11 | 5.8 | 7 / 11 | replay |
| 2026-10-21 | 6 / 11 | 5.8 | 6 / 11 | replay |
| 2026-10-22 | 12 / 13 | 7.4 | 12 / 13 | replay |
| 2026-10-23 | 9 / 11 | 5.8 | 9 / 11 | replay |
| 2026-10-26 | 7 / 11 | 5.8 | 7 / 11 | replay |
| 2026-10-27 | 7 / 11 | 5.8 | 7 / 11 | replay |
| 2026-10-28 | 12 / 15 | 9.0 | 12 / 15 | replay |
| 2026-10-29 | 5 / 11 | 5.8 | 5 / 11 | replay |
| 2026-10-30 | 8 / 11 | 5.8 | 8 / 11 | replay |
| 2026-11-02 | 10 / 15 | 8.4 | 10 / 15 | replay |
| 2026-11-03 | 4 / 11 | 5.8 | 4 / 11 | replay |
| 2026-11-04 | 9 / 13 | 8.0 | 9 / 13 | replay |
| 2026-11-05 | 8 / 13 | 7.4 | 8 / 13 | replay |
| 2026-11-06 | 11 / 13 | 7.4 | 11 / 13 | replay |
| 2026-11-09 | 6 / 11 | 5.8 | 6 / 11 | replay |
| 2026-11-10 | 11 / 15 | 8.4 | 11 / 15 | replay |
| 2026-11-11 | 11 / 11 | 5.8 | 11 / 11 | replay |
| 2026-11-12 | 8 / 13 | 7.4 | 8 / 13 | replay |
| 2026-11-13 | 6 / 15 | 8.4 | 6 / 15 | replay |
| 2026-11-16 | 11 / 11 | 5.8 | 11 / 11 | replay |
| 2026-11-17 | 5 / 11 | 5.8 | 5 / 11 | replay |
| 2026-11-18 | 8 / 11 | 5.8 | 8 / 11 | replay |
| 2026-11-19 | 7 / 13 | 7.4 | 7 / 13 | replay |
| 2026-11-20 | 6 / 11 | 5.8 | 6 / 11 | replay |
| 2026-11-23 | 11 / 12 | 6.3 | 11 / 12 | replay |
| 2026-11-24 | 4 / 12 | 6.3 | 4 / 12 | replay |
| 2026-11-25 | 10 / 11 | 5.8 | 10 / 11 | replay |
| 2026-11-30 | 6 / 11 | 5.8 | 6 / 11 | replay |
| 2026-12-01 | 8 / 13 | 7.4 | 8 / 13 | replay |
| 2026-12-02 | 4 / 13 | 6.8 | 4 / 13 | live |
| 2026-12-03 | 6 / 13 | 8.0 | 6 / 13 | live |

## Findings

- [evidence] Live record since the brain went live (2026-12-02): 10 of 26 counted calls right over 2026-12-02..2026-12-03 (2 sessions), vs 14.8 a chance guesser would get. With this few calls the 95% range (22%-57%) is too wide to say anything; telling 60% from 50% (+-7 points) takes ~200 calls, about 15 sessions. The cloud's bars end at the last PC push, so later days are not graded yet.
- [math] Replay 2026-10-01..2026-12-01 (42 sessions): every hub grader re-makes the call exactly as of that morning (bars cut at the call time, models fit on earlier days only) and scores it on what NQ did: 336 of 507 right (66%, 95% range 62%-70%) vs 55% by chance, z +5.4: better than chance. Caveat: WHICH day-plan pieces count was decided with data through November, so this replay flatters the day plan a little; only the live days are clean.
- [math] The phone's 'called X of Y right' mixes two kinds of calls: yes/no and middle-half calls (chance 50%) and 80% bands (an honest band holds 80%). A day with many news bands looks good without any skill, so this lane scores each call against its own chance line and adds them up (expected hits = sum of the chance lines).
- [evidence] Direction: no hub forecasts an up or down day. The other-markets hub shows a direction lean that it never counts; its walk-forward record is a coin flip (2021-25 53%, n 815; 2026 Jan-Jun 54%, n 127; 2026 Jul-Nov 55%, n 111).
- [evidence] Inputs: NQ outcomes from data/NQ_5m.csv (TradingView NQ1! + NinjaTrader futures bars). The other-markets hub also reads ES futures and the CBOE VIX / VXN closes as INPUTS (existing hub code); nothing here uses CFD or Yahoo data.
- [math] Are the live days just bad luck? Live sessions scored -2.8, -2.0 calls against chance. In the replay 2 of 42 sessions (5%) were that bad or worse, so 2 such session(s) in a row happen about 0.2% of the time with the replay's skill: unusual for the replay's skill (which the piece selection flatters a little): watch the next sessions; nothing to switch off on 2 days.
- [evidence] A coin flip is a low bar. Day plan yes/no calls vs always-the-usual-answer: replay 210 vs 166 right of 301; walk-forward 2026 Jul-Nov 72% vs 56%: real skill. The liquidity draw is NOT better than simply picking the nearest level (2021-25 65% vs 63%; 2026 Jan-Jun 66% vs 64%; 2026 Jul-Nov 65% vs 67%): its 'better than chance' is the market reaching nearby levels, not the model.
- [evidence] Cross-checks: this lane's count equals tools/hubs/grade_all.py (the phone's own scorer) on every one of the 44 sessions. The phone's published record vs today's re-grade: 2026-12-02: published 4 of 13, re-graded 4 of 13. A difference there means the hub code or its data changed since that night (the re-grade uses today's code and the bars as they are now).

## Next

- Re-run after every PC push (bars in data/ end at the last push): the live record grows ~13 calls a session; ~3 weeks gives a first verdict.
- Show the phone's day score against its chance line (e.g. '9 of 13, chance 8') so a news-heavy day does not look like skill.
- Freeze which day-plan pieces count (score.json edge flags) so the live record cannot be re-selected after the fact.
