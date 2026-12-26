# s-stress: pre-registration (written before the first run, Sat 2026-12-26)

**Question.** Replay the 20 worst weeks since Oct 2021 on today's five accounts, with today's room and the bot's own sizes. Which die, when, and what one rule
would have saved the most $ without costing more in normal weeks? Research only: nothing live changes, trading stays off.

## Set up
- Trades: the stored ATLAS list (`x-team/run.py` table), with the live rules (one ATLAS trade at a time, 2 a day). LIT is off, so ATLAS only.
- Accounts, sizes, eval / payout rules: `research/quant/x-team/run.py` (the bot's own size functions). Imported, not copied. $1.90 a micro, 1 tick a fill, plus $2 a micro.
- Week = ISO week. Its score = sum of ATLAS's R that week after costs. **Worst 20 = the 20 lowest scores.** Every other week with a session = "normal".
- Each week starts fresh with today's five accounts and walks 5 sessions, then on to 20 sessions with what really came next. Dead = floor hit or stuck, as in x-team.

## Rules (8 = now + 7, no others)
| id | rule, same for all five accounts |
|---|---|
| A | now |
| D1 | the first losing trade ends the day |
| S2 | two losing trades in a row end the week |
| W3 | three losing trades in a week end the week |
| R2 | the week ends once it stands at -2R |
| T3 | after two losing trades in a week only the three accounts with the most room go on that week |
| V30 | no trade on a day after VIX closed above 30 |
| P2 | after three losing trades in a row, no trade for the next 2 sessions |

"Losing" = below $0 after costs. A rule only uses trades that are already closed.

## Measures
Per rule: accounts dead after 5 and after 20 sessions; fleet $ = change in the five balances plus cash paid out, minus the price of each dead account
($63 / $91.80 / $97.20 / $97.20 / $63). Reported for the worst 20 and for the normal weeks. Then 126 sessions with x-team's block draw (2,000 runs, seed 24).
**The worst weeks were picked by their losses, so every brake looks good there.** That is why normal weeks, both halves and the random check decide.

## Rule fixed now
YES card only if a rule does ALL of this against A: (1) fewer dead accounts in the worst 20; (2) summed fleet $ over ALL weeks (5 sessions) higher, in 2021-23 and in
2024-26 separately; (3) 126-session net at least 95% of A's (A's minus $25 where A is under $500) in 2026 Jan-Jun, 2026 Jul-Dec and 2021-25; (4) beats 500 random draws
that skip the same number of trades in random weeks, p < 0.05 after Holm over the 7 rules. If several pass, the one with the highest all-weeks $. Otherwise the card is NO.
Tests counted: 7 rules x these checks. Known limit: about 270 weeks; the 20 worst come from the same history ATLAS's settings were partly checked on.
