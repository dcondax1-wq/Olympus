# Kalshi Lab: how we will know (validation plan)

## The rule for the lead idea, gold and silver clock
Frozen on Dec 25 2026: gold down 05:15 ET (10:15 London), gold up and silver up 16:45 ET, bought 15 to 60 seconds after the open, never over 70c, held to the end, one contract for every $100 (paper). Any change starts the count again.

| Question | Test | Pass | Stop |
|---|---|---|---|
| Is it real? | Every window is written to the ledger before the result is known, also the skipped ones (over 70c, no quote), with the result later | At bet 155, read once: the low end of the 95% range (whole days redrawn) is above zero after fees. If not, the test goes on | **The one stop line, below** |
| Is it getting copied? | Average price of the last 30 bets | 55c or less | No stop: a dearer price makes the stop line stricter by itself |
| Can we get in? | Size at the ask 3 seconds later, half of it assumed gone | 90% of the bets fill | Under 70% |
| Is the engine honest? | The same windows replayed from Kalshi's public trades | Price within 1c on average | Over 2c worse |

**The one stop line (set 12-26, before the first bet).** Stop when the record is 10 times more like luck (the price is right) than like a rule that wins 60%. In wins: 5 or fewer of 30, 22 of 60, 45 of 100, 76 of 155,
101 of 200. The two afternoon bets mostly end the same way, so together they count as 1.27 bets. The earlier lines (under 58% won after 60 bets; low end under zero at bet 155) are withdrawn. The account's own brake, 20% under its best point, stays for every strategy.

| Simulated year, one contract a bet | Old: under 58% after 60 | Old: low end under zero at 155 | **The line** |
|---|---|---|---|
| Kills a rule that really wins 59.3% | 81% | 86% | **13%** (3.5% by bet 155) |
| Kills a rule that really wins 65% | 32% | 43% | **0.2%** |
| Catches a rule with no edge | 100% | 99% | **88%**, after about 233 bets |
| What a rule with no edge costs until then | $1.39 | $2.83 | **$5.55** |

It is slower on purpose: on paper a wrong stop costs more than a slow one. `research/kalshi26/k-cap/stopline.py`.

**What it is worth.** If the test repeats, about $1.30 a week on $100 and about $13 on $1,000. No real money before mid-March at the earliest (about 155 bets).

**Two records, never added together.** This desk is the test. The older cloud record (`tools/kalshi_cloud.py`, 27 bets, +$12.44) covers the same windows.

**How many bets?** Break-even is about 55% at 53.5c with the fee. There are about 14 bets a week.
- If it really wins 65%: about 155 bets, 11 weeks, gives an 80% chance to prove it.
- If it really wins 60%: about 660 bets, 11 months.
- The 71 bets since discovery are worth keeping, but they are not a substitute for our own recorded ones.

## Before any real money (all of them)
1. At least 155 recorded paper bets and the "is it real" test passed.
2. Fill test passed. 3. No stop rule hit. 4. Risk engine and stop button tested. 5. The owner says yes himself. Nothing in this system can do that for him.
Then the smallest size first (one contract), 60 bets, and the paper record must run beside it. Bigger only after the same tests pass on real fills.

## The other two
- **Sets that must add up:** log every set the scanner sees and look again 3 seconds later. Pass = 30 sets where every leg was still there and the gain was over 1c a set. Otherwise it stays a curiosity.
- **Half-public answers:** write the finished-sum rule for one series first (the weekly TSA average), then 100 recorded bets. One loss takes back 20 to 30 wins, so win rate alone proves nothing.

## House rules for every new idea
- Write the rule down before looking. Choose on the older part, look at the newer part once. Count every variant and raise the bar for the count (Bonferroni).
- Prices are the ask, never the middle. Fees in. Days, not bets, are the unit for luck.
- Two failed checks = rejected and written down, not adjusted.
- Every quarter: read the fee schedule, the settlement source and the contract terms again. The temperature source changed this year and the help page still names the old one.
