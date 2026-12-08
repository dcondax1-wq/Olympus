# Smart money management for LIT + ATLAS: result (2026-12-08, paper research only)

**Bottom line: no new money rule for the owner.** 6 pre-registered rules on 3 account setups (16 tests, Holm) were run on the
exact trade file and Monte Carlo of the 12-07 quant round. 15 of 16 lose. The one that passes the rule (V4, size down when one
winner would pass the eval, ATLAS 25K) is **already how the live bots size** (engine/sizing.py `two_week_qty` "one winner
passes" + stop at the target; engine/account_b.py "need" sizing). So there is nothing to switch on. What it does show: the
12-07 Monte Carlo left that live rule out, so its eval odds were too gloomy, most for the 25K: ATLAS 25K passes about
90 / 86% (Jan-Jun / Jul-Oct), not 86 / 78%, at $68 / $70 per pass instead of $70 / $75 ($63 first eval, $43 a reset). Nothing changed live.

Design: `DESIGN.md`, pre-registered and pushed BEFORE any variant ran (commit 410c04c). Code: `smartmm.py` (42 s CPU).
Numbers: `results.json`. Baseline reproduced first: all 60 baseline numbers of FINAL_REPORT section 3 match exactly
(`results.json` "baseline_check", 0 mismatches).

## What each rule does (sizes only; same trades, same fills, costs in)
- V1 equity-curve gate: a bot skips trades while its own last 20 trades (counting skipped ones) are net negative.
- V2 losing-streak cut: after 3 losses in a row, half risk until the next win (a breakeven is not a loss).
- V3 day profit lock: no new trade once the account is up $400 (50K) / $240 (25K) that day (40% of the daily limit).
- V4 target-reach size (eval only): if one winner would pass the eval, trade just enough micros to land on the pass line.
- V5 cross-bot heat cap (LIT + ATLAS on one 50K): if the other bot is already in a trade, the second entry takes half risk.
- V6 (funded only): once the balance is at the payout line, half risk until the payout is asked for.

## The table (Jan-Jun 2026 / Jul-Oct 16 2026 / 2021-25 in every cell)
Eval odds: 1,000 paths of 120 sessions, 5-day blocks, same paths for every row. Funded: 1,000 six-month paths.
"Base-size" = the real trades in real order at the bot's normal $800-risk size with the rule applied (no account floor);
V4 and V6 need an account balance, so their base-size numbers equal today's.
Win rule (fixed in DESIGN.md): pass % at least +2 points (or same pass % and 2+ days faster) on EVERY required split
(LIT: both 2026 halves; ATLAS and LIT+ATLAS: also 2021-25), drawdown not worse, Holm p < 0.05 over all 16.

| Account: rule | Eval pass % | Eval fail % | Days to pass | $ per pass | Funded $/mo paid | Blown in 6 mo % | Base-size $/month | Base-size max DD | Holm p | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| LIT 50K: **today (baseline)** | 95.7 / 88.2 / 23.0 | 2.5 / 10.2 / 71.0 | 13 / 20 / 22 | $96 / $104 / $399 | $823 / $545 / $103 | 11.5 / 25.7 / 95.4 | $5,759 / $2,585 / -$27 | $2,416 / $1,548 / $21,105 |  |  |
| LIT 50K: V1 equity-curve gate | 94.9 / 88.0 / 19.0 | 3.4 / 9.1 / 45.4 | 14 / 21 / 34 | $97 / $104 / $483 | $823 / $539 / $91 | 12.7 / 25.1 / 78.6 | $5,131 / $2,211 / -$67 | $2,416 / $1,398 / $12,509 | 1.0 | NO |
| LIT 50K: V2 3 losses -> half risk | 96.8 / 91.8 / 21.0 | 1.9 / 6.1 / 69.6 | 16 / 24 / 30 | $95 / $100 / $437 | $857 / $582 / $90 | 6.5 / 14.8 / 94.3 | $4,993 / $2,121 / -$168 | $1,846 / $1,419 / $19,450 | 0.582 | NO |
| LIT 50K: V3 day profit lock | 95.7 / 88.2 / 23.0 | 2.5 / 10.2 / 71.0 | 13 / 20 / 22 | $96 / $104 / $399 | $823 / $545 / $103 | 11.5 / 25.7 / 95.4 | $5,759 / $2,585 / -$27 | $2,416 / $1,548 / $21,105 | 1.0 | NO |
| LIT 50K: V4 target-reach size | 96.7 / 90.5 / 29.7 | 2.1 / 8.3 / 64.9 | 13 / 20 / 26 | $95 / $101 / $309 | $823 / $545 / $103 | 11.5 / 25.7 / 95.4 | $5,759 / $2,585 / -$27 | $2,416 / $1,548 / $21,105 | 0.2897 | NO |
| LIT 50K: V6 half risk at payout line | 95.7 / 88.2 / 23.0 | 2.5 / 10.2 / 71.0 | 13 / 20 / 22 | $96 / $104 / $399 | $809 / $538 / $106 | 12.0 / 25.9 / 95.4 | $5,759 / $2,585 / -$27 | $2,416 / $1,548 / $21,105 | 1.0 | NO |
| ATLAS 25K: **today (baseline)** | 85.5 / 77.6 / 20.9 | 14.5 / 21.7 / 79.1 | 9 / 16 / 5 | $70 / $75 / $226 | $385 / $254 / $57 | 19.6 / 39.6 / 98.6 | $6,126 / $1,663 / $287 | $3,319 / $2,730 / $28,256 |  |  |
| ATLAS 25K: V1 equity-curve gate | 86.2 / 77.0 / 24.8 | 13.7 / 22.3 / 75.0 | 9 / 16 / 11 | $70 / $76 / $193 | $388 / $254 / $59 | 20.0 / 39.1 / 95.9 | $6,409 / $1,593 / $447 | $1,733 / $2,032 / $19,623 | 1.0 | NO |
| ATLAS 25K: V2 3 losses -> half risk | 86.8 / 79.5 / 20.6 | 13.2 / 19.7 / 79.4 | 9 / 16 / 8 | $70 / $74 / $229 | $396 / $259 / $56 | 17.2 / 37.5 / 98.0 | $6,074 / $1,672 / $70 | $2,972 / $2,613 / $29,218 | 1.0 | NO |
| ATLAS 25K: V3 day profit lock | 85.7 / 77.7 / 21.3 | 14.3 / 21.3 / 78.7 | 9 / 16 / 5 | $70 / $75 / $222 | $390 / $250 / $59 | 19.0 / 38.3 / 98.2 | $6,207 / $1,656 / $371 | $3,319 / $2,475 / $25,205 | 1.0 | NO |
| ATLAS 25K: V4 target-reach size | 90.5 / 86.4 / 30.2 | 9.5 / 13.1 / 69.8 | 8 / 14 / 7 | $68 / $70 / $162 | $385 / $254 / $57 | 19.6 / 39.6 / 98.6 | $6,126 / $1,663 / $287 | $3,319 / $2,730 / $28,256 | 0.0 | passes the rule, but ALREADY LIVE |
| ATLAS 25K: V6 half risk at payout line | 85.5 / 77.6 / 20.9 | 14.5 / 21.7 / 79.1 | 9 / 16 / 5 | $70 / $75 / $226 | $385 / $254 / $63 | 19.3 / 39.1 / 98.3 | $6,126 / $1,663 / $287 | $3,319 / $2,730 / $28,256 | 1.0 | NO |
| LIT+ATLAS 50K: **today (baseline)** | 93.6 / 90.0 / 24.4 | 6.4 / 10.0 / 75.6 | 6 / 13 / 6 | $98 / $102 / $376 | $817 / $545 / $136 | 16.5 / 26.7 / 97.9 | $11,885 / $4,248 / $260 | $4,265 / $2,841 / $44,534 |  |  |
| LIT+ATLAS 50K: V1 equity-curve gate | 93.8 / 90.4 / 26.8 | 6.2 / 9.6 / 73.1 | 7 / 15 / 12 | $98 / $102 / $343 | $829 / $538 / $129 | 15.4 / 26.2 / 97.0 | $11,540 / $3,804 / $380 | $2,337 / $2,143 / $24,614 | 1.0 | NO |
| LIT+ATLAS 50K: V2 3 losses -> half risk | 93.8 / 92.5 / 23.1 | 6.1 / 7.3 / 76.9 | 7 / 15 / 8 | $98 / $99 / $397 | $847 / $565 / $132 | 12.1 / 20.0 / 98.0 | $11,067 / $3,793 / -$98 | $3,748 / $2,663 / $44,099 | 1.0 | NO |
| LIT+ATLAS 50K: V3 day profit lock | 91.7 / 89.5 / 22.1 | 8.3 / 10.5 / 77.9 | 7 / 13 / 6 | $100 / $103 / $415 | $777 / $506 / $111 | 19.1 / 26.7 / 98.8 | $10,301 / $3,953 / -$300 | $3,954 / $2,841 / $48,951 | 1.0 | NO |
| LIT+ATLAS 50K: V4 target-reach size | 94.8 / 91.5 / 32.3 | 5.2 / 8.4 / 67.7 | 6 / 12 / 6 | $97 / $100 / $284 | $817 / $545 / $136 | 16.5 / 26.7 / 97.9 | $11,885 / $4,248 / $260 | $4,265 / $2,841 / $44,534 | 0.1699 | NO |
| LIT+ATLAS 50K: V5 cross-bot heat cap | 94.6 / 89.3 / 23.2 | 5.3 / 10.7 / 76.8 | 6 / 14 / 6 | $97 / $103 / $396 | $817 / $499 / $124 | 14.5 / 28.3 / 98.1 | $11,167 / $3,710 / $151 | $3,980 / $2,841 / $45,678 | 1.0 | NO |
| LIT+ATLAS 50K: V6 half risk at payout line | 93.6 / 90.0 / 24.4 | 6.4 / 10.0 / 75.6 | 6 / 13 / 6 | $98 / $102 / $376 | $796 / $520 / $144 | 18.0 / 26.8 / 98.3 | $11,885 / $4,248 / $260 | $4,265 / $2,841 / $44,534 | 1.0 | NO |

$ per pass: 50K $91.80 / pass rate; 25K $63 for the first eval + $43 for each reset. Trades per week and PF per row are in
`results.json` ("stream"); the rules that skip trades (V1, V3) cut trades/week, e.g. LIT 2021-25 2.36 -> 1.14 with V1,
ATLAS Jan-Jun 4.38 -> 3.55.

## In plain words
1. **V4 (size down near the pass line)** helps every account: ATLAS 25K +5 / +9 / +9 pass points, fails 14.5 -> 9.5% and
   21.7 -> 13.1%, 1-2 days faster; LIT 50K +1 / +2 / +7 points (Jan-Jun misses the +2 bar only because 95.7% is near the top);
   both on one 50K +1 / +2 / +8. It changes nothing on funded accounts. A post-hoc check (not counted) shows the size-down is
   the whole effect; "stop trading once the target is in" alone adds nothing in this model. **Live LIT and ATLAS already do
   this** (they size so one winner covers what is left to the target and stop at the target), so this is a correction of the
   12-07 Monte Carlo, not a new rule. Use roughly these eval odds from now on: LIT 50K ~97 / 90%, ATLAS 25K ~90 / 86%.
2. **V2 (3 losses -> half risk)** is the nearest miss and a lead for later, not a card: on LIT's 50K it cuts funded accounts
   blown within 6 months from 11.5 -> 6.5% and 25.7 -> 14.8% and pays +$34 / +$37 a month more, eval fails 2.5 -> 1.9% /
   10.2 -> 6.1%. But Jan-Jun eval pass is only +1.1 points (below the +2 bar), passes take 3-4 days longer, the base-size
   stream earns $766 / $464 a month less in 2026, and 2021-25 is worse (pass 23.0 -> 21.0%, -$141 a month at base size).
   Holm p 0.58. The 2026-11-20 "2 losses in a row -> 1 micro" ATLAS card is the same family.
3. **V1 (equity-curve gate)** protects in bad years (ATLAS 2021-25 drawdown $28.3k -> $19.6k, LIT 2021-25 eval fails
   71 -> 45%) but it sits out the 2026 trades that pay: LIT -$628 / -$374 a month at base size, Jul-Oct eval no better.
4. **V3 (day profit lock)** does nothing for LIT (it trades about once a day) and costs ATLAS + LIT on one 50K
   -$1,584 / -$295 a month and 1.9 pass points in Jan-Jun: the second trade of a green day is usually worth taking.
5. **V5 (cross-bot heat cap)** -$718 / -$538 a month at base size, Jul-Oct pass 90.0 -> 89.3%, funded -$46 a month in
   Jul-Oct: the two bots barely move together (correlation 0.04-0.16), so halving the overlap just cuts winners.
6. **V6 (half risk at the payout line)** almost never acts (in the model the payout is usually asked for the same evening the line is reached) and costs
   -$14 / -$7 a month on LIT, -$21 / -$25 on LIT+ATLAS.

## Verdict
| Item | Verdict |
|---|---|
| V1, V2, V3, V5, V6 on every account (13 cells) + V4 on LIT 50K and LIT+ATLAS 50K | REJECTED |
| V4 on ATLAS 25K | Passes the rule, ALREADY LIVE: no owner card, no change. Use it to correct the Monte Carlo |
| Owner yes/no card | none this round |

## Honest limits
- Paired-path p-values measure Monte Carlo noise around ONE history, not how lucky 2026 was; that is why the +2-point bar and
  every-split rule exist. V4 B's p is < 0.0001 on every split.
- 5-day blocks cut long losing runs, which understates what V1 / V2 save in a long slump AND how long they sit out; the
  base-size columns use the real order and show the same picture (V1/V2 cost $ in 2026).
- mc.py shortcuts stay: stop = worst case, open losses not checked against the floor, the 50% best-day rule not modelled.
  The live "need" sizing also sizes UP when far from the target (capped at 50-60% of the room for 10 sessions); V4 only sizes
  down, so it is not a full copy of live sizing.
- Trade times / target distance came from the replay cache (`research/runs/_cache/second_mix_units.pkl`, local, not in git):
  LIT 631 / 631 exact, ATLAS 1,240 exact + 48 on day and stop only. Bot P&L ends 2026-10-16.

Rerun: `SMARTMM_UNITS=<path to second_mix_units.pkl> python -X utf8 research/smartmm-2026-12-08/smartmm.py` (42 s).
