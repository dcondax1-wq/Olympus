# How people who live from tape, footprint and DOM really trade (lane k-pros, 2026-12-25)

**In plain words.** Nobody who teaches order flow publishes an audited list of trades. The closest is one NQ trader with four podium quarters in an
official real-money contest. The people who seem to earn from it describe much the same job: a few hours a day, a written plan, a hard loss limit set
by someone or something else, and passing most of the time. They use the tape to time or to cancel a trade they already planned, not to find one. We
tested five of their rules on five years of NQ. Two held, and both only say *how much room* the market has: about a third less when volume is
below normal, and about a third less from 11:30 to 15:00 than from 10:00 to 11:30. None said which way it goes. The most useful $ fact: a 20-point stop set at 10:00 is
now touched by plain noise more than 8 times in 10 within half an hour. **None of this is a proven way to make money.** The page at the end is a routine for
practice on paper; it is not a strategy and changes nothing in LIT or ATLAS.

## Who has proof, who sells

| who | what can be checked | sells? | our mark |
|---|---|---|---|
| Fabio Valentini (NQ) | [Official contest standings](https://www.worldcupchampionships.com/world-cup-trading-championship-historical-standings): 2nd Q4 2023 +68.6%, 3rd Q1 2024 +89.5%, 2nd Q4 2024 +218.3%, 3rd Q1 2025 +169.7% | courses, software | **Best proof found.** Good quarters only; no drawdown and no quarters off the podium. Not an audited career |
| Scott Pulcini (ES/NQ) | Portrayed in a trading psychologist's book; says he made $10M in 2003 and was knocked out in 2013 | trade room, courses, add-on | Outside witness, no audit |
| Trader Yush (NQ/ES) | Payouts he published himself; the interviewer says they are not verified | community | Unverified |
| SMB Capital (stocks) | A real prop desk; its trader results are its own numbers | training | Unverified |
| Axia Futures (London desk) | Screens and stories of its own traders | courses | Unverified |
| FT71, John Grady, Jigsaw, Bookmap, Trader Dale, Gary Norden | No audited results on the pages we opened | rooms, courses, software (Norden: not checked) | No proof |

Measured, not told:
- **The price of being slow.** In the E-mini S&P in August 2010, small traders lost about $3.49 per contract to the aggressive fast firms, which took
  in over $23M that month ([study](https://conference.nber.org/conf_papers/f64712/f64712.pdf)). Old, and the S&P, but it is why nobody should scalp ticks by eye.
- **Prop odds.** Topstep 2025: 16.8% of evaluations passed; 33.3% of funded people got a payout; 0.71% of people with an express funded account were called up to live
  ([disclosure](https://www.topstep.com/risk-disclosure)). Another firm than ours.
- **Most taught setups are not rules.** One blogger went through 174 podcast episodes: about 45 setups, 21 needed zones drawn by eye, 8 needed book
  data, 17 could be coded ([post](https://whatworksintrading.substack.com/p/i-turned-174-episodes-of-a-trading); how the 17 did is behind a paywall, not read).

## What is new next to PLAYBOOK.md and d-pros

| habit | who says it | for us |
|---|---|---|
| Flow is a veto and a timing tool, never the reason | FT71, Jigsaw, Way of the Trader (the book talked them out of trades, never into one) | Fits our data: 5-minute delta explains the same bar, not the next |
| Reading the book by eye is finished; exchange order-by-order data finds icebergs and stop runs | Pulcini 2026 | Do not spend on heatmaps for eyes. Data for code is another question |
| An iceberg or stop run marks a *zone*; act only once price has left it by about one 5-minute range | Pulcini | New, testable when the recorder has data |
| Work the first two or three hours, sit out midday | FT71, Yush, Grady, Pulcini (each a little different) | Our T2b: a third less room than in the morning, and the last hour is as quiet |
| Hands off for the first minutes | Bookmap, Axia, Valentini; Grady after news | In the routine |
| Order: risk amount, **stop**, entry, target. Entry comes third | SMB "ASET" 2026 | In the routine |
| Risk by grade: 80 / 30 / 15 / 5% of the day's limit | SMB 2026 | **Not copied**: one such loss nearly ends the day, and grade sizing already failed here |
| Three to four steady months before any size increase | SMB 2026 | Kept as a gate |
| Micros until there is a buffer over the trailing drawdown, then +1 per $1,000 | Yush 2026 | Idea for lane risk; no change made |
| Loss limit enforced by the firm, not by will | Pulcini lost $800k in about 4 minutes, twice, after overriding his | Keep our limits in code |
| Write beforehand which events count as an exit and which do not | Axia | In the routine |
| A fast jump leaves a thin gap; if it refills, get out | Axia | Testable, grade C |
| One small try at fading exhaustion, then leave | Axia | In the routine |

**Where they disagree** (so none is a law): break-even stops (Valentini quickly, Axia never automatically); scaling (Grady all in, all out; Axia adds);
trapped traders (Yush's best setup; Valentini says momentum wins more often); pressing on good days (Grady yes; our test shows nothing).

## Our five tests

NQ 5-minute bars, 1,290 days, 2021-10 to 2026-12. A rule holds only if it is right in both 2021-25 (A) and 2026 (B), p below 0.05 in each. Written down
before running (`PREREG.md`).

| rule | A | B | verdict |
|---|---|---|---|
| T1a volume below normal: choppier next 30 min | 0.451 vs 0.465, p 0.007 | 0.447 vs 0.461, p 0.15 | not shown (right sign, tiny) |
| T1b volume below normal: smaller next 30 min | 0.208 vs 0.300 of a day's range | 0.205 vs 0.302 | **holds**, p 0.0005 both |
| T2a 11:30-15:00 choppier | p 0.49 | 0.444 vs 0.470, p 0.0005 | not shown |
| T2b 11:30-15:00 smaller | 0.222 vs 0.309 | 0.215 vs 0.332 | **holds**, p 0.0005 both |
| T3 press after two paid breakouts | +0.02 vs +0.02, p 0.93 | +0.04 vs +0.11, p 0.60 | not shown; after two paid: -$2.11 / -$3.32 a trade on 1 MNQ, net |

In dollars, with a day's range near 650 points: 30 minutes on normal volume cover about 195 points ($390 a micro), on low volume about 135 ($270).
Both rules that hold are close to common knowledge (quiet follows quiet). They set targets and stops; they give no direction, so no profit by themselves.

**Corrected after the skeptic's check** (I recounted these): most of the low-volume gap is the size of the last half hour; at the same size, low
volume by itself means only a little less room: 4 to 7% in my recount (ten size groups), 10 to 15% in the skeptic's. Use the last half hour's size first. The midday gap comes from the morning alone: midday has 0.71 (A) and 0.63 (B) of the 10:00-11:30 room, but 0.92
and 0.97 of the 15:00-16:00 room, so the room does not come back in the last hour. The day is the real sample (1,270), not the half hour.

**How often plain noise touches a stop** (a table, not a test; any moment, no setup; "range" = average 5-minute bar of the last 30 min; 2026):

| stop distance | within 15 min | within 30 min | within 60 min |
|---|---|---|---|
| 1 x range | 33% | 47% | 60% |
| 2 x | 7% | 16% | 31% |
| 3 x | 2% | 5% | 13% |
| 4 x | 0.4% | 2% | 6% |

At 10:00 the yardstick is the wild opening half hour, so touches are rarer there (skeptic's count, 2026): 40% / 11% / 3% within 30 min at 1x / 2x / 3x.

Average 5-minute bar of the *half hour before* each time, last 60 days: 10:00 **96** points, 10:30 72, 11:00 62, 11:30 51, 12:00 45, 14:00 35. So a 2x stop costs $384 a micro at 10:00,
$250 at 11:00, $142 at 14:00. With $250 of risk, one micro does not fit a 2x stop until about 11:00. A wider stop is hit less but loses more: it creates no edge.
LIT's stop sits behind a sweep, not at a random spot, so this table says nothing about LIT.

## Decisions and limits
- 5 tests, 10 p-values, all in `check.json`; `tests.csv` carries the worse p of each pair. Rerun: `python -X utf8 research/flowbase/k-pros/check.py` (3 s; `--smoke` 1.3 s).
- The routine fixes size and ignores "press when hot" and "A+ size": T3 found nothing, and grade sizing was dropped here before.
- "Relative volume" uses 20 days (Pulcini uses 30). The breakout in T3 is a mechanical stand-in, not Grady's own reading on Treasuries.
- Interviews are self-reported and winners get interviewed. Pages that refused robots were left alone. Only an old (about 2018) FT71 interview was open; Jigsaw's decks are from 2014; Axia's blog stops in early 2023; Norden: show notes only.
- Percentages below as "2021-25 / 2026" come from `research/discretion/ATLAS.md`.

---

# THE ONE PAGE: a US morning in NQ, for an AI reader (New York time, paper only)

**Law:** PASS is the default. Use only bars already closed. Data you do not have = write `not seen`, never guess. Location first, flow second; if they disagree, PASS.
R5 = average 5-minute range of the last 6 bars. RV = volume of the last 30 minutes / its 20-day average at the same clock time. Micro = $2 a point.

| time | do | write down |
|---|---|---|
| 08:00 | Set today's most you may lose, in $, and per trade (at most half of it). Code enforces it. Fed decision day = no trades. List releases | `day_max, trade_risk, news` |
| 08:10 | Mark yesterday's high, low, close, value area; overnight high, low; London high, low. Gap in points and as part of the average day | `levels, gap` |
| 08:20 | Who is trapped? Overnight up and near its high = longs hold the risk; the reverse for shorts | `overnight: long / short / flat` |
| 08:30 | Release: no read for 2 minutes, then note which side held | `news_reaction` |
| 09:00 | Write 2 scenarios at most: *if* price does X at level L, *then* long/short, wrong at W, target T, chance p%. For each: 2 things you want to see, 2 that cancel it, and what does NOT count as a reason to leave. No list = no trade | `scenarios[]` |
| 09:20 | Only with book data: large resting size at your levels? Pulled before the bell = ignore it | `book or not seen` |
| 09:30-10:00 | **Hands off**, watch only. Each 5 minutes record range, volume, delta, and which levels were touched and held | `bars[]` |
| 10:00 | Compute R5 and RV (again every 30 min). RV under 1 = expect a third less room, shorten targets. Name the open. **Drive** (17 / 18% of days): levels in its way tend to break, never fade it. **Auction** (41 / 41%): levels reject a little more often, edges only, still no reason to fade by itself. Else: wait for the test to finish | `R5, RV, open_type` |
| 10:00 | First 30 min hold the day's high or low on 61 / 65% of days. Gap up: yesterday's high is touched 59 / 63%; gap down: its low 61 / 57%. Strike the scenarios that no longer fit | `scenarios kept, p%` |
| 10:00-11:30, each 5-min close | **1** Is price at a written level? No = PASS. **2** Which scenario? None = PASS. **3** Flow at the level: big one-sided delta with no progress = the pushing side is absorbed; delta *and* progress = it is breaking. No odds for a touch: the count depends on the finish line, and fading every first touch of yesterday's high or low lost $8,275 a micro (591 trades, lane k-ai). A level is no reason to fade. **4** Has price closed one R5 away from the level, your way? No = wait. **5** Does the other index (ES) agree? No = PASS | `level, flow, left_zone, es, verdict` |
| before any entry | Order: risk, **stop**, entry, target. Stop beyond W *and* at least 2 x R5 away. Micros = trade_risk / (stop points x $2 + $3), rounded down. **Zero = PASS**, never a tighter stop. Target at least as far as the stop and inside the room left in the day | `stop, size, target, p%` |
| 15 min in | Did what you wanted to see happen? No = close now, before the stop. Fast jump whose gap refills = close | `follow_through: y/n` |
| later | Leave only at stop, target, or a listed reason. Never add to a loser, never widen a stop, no automatic break-even. Leave size alone after a win | `exit_reason` |
| stop rules | 2 losers, or day_max, or 3 levels in a row with no follow-through = done. One try at fading a run, then never again that day | `done_reason` |
| 10:30 | First hour complete: it holds the day's high or low 78 / 82%; only one side of it breaks 75 / 77%. Re-price each scenario | `p% updated` |
| 11:30 | **Stop.** From here there is a third less room than in the morning, and it does not come back after 15:00. No new trades. Close or keep the written stop and target | `flat / holding` |
| 11:35 | Score every p% you wrote, passes too (Brier score), against the base rate. One line: what I would do again, what I skipped rightly | `score, note` |

**Before real money is even discussed:** 100+ scored calls, better than the base rate *and* positive after $1.90 + 1 tick a side per micro, over at
least three months. Until then this page is an exam, not a strategy.

**How sure is each part?** Measured on NQ here: the percentages, "a third less room", the 2 x R5 noise table. Professional habit, untested: hands off, one
R5 away, ES agreement, 15-minute check, jump gap, two losers. Known weak spot: delta on 5-minute bars has not predicted the next bar (link about -0.02), and Claude's blind
chart reading has shown no edge so far. Expect most mornings to end with zero trades.
