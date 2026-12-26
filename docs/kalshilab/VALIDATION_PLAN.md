# Kalshi Lab: how we will know (validation plan)

## The rule for the lead idea, gold and silver clock
Frozen on Dec 25 2026: gold down 05:15 ET (10:15 London), gold up and silver up 16:45 ET, bought 15 to 60 seconds after the open, never over the engine's highest price, held to the end. Any change starts the count again.

| Question | Test | Pass | Stop |
|---|---|---|---|
| Is it real? | Every window is written to the ledger before the result is known | The low end of the 95% range (whole days redrawn) is above zero after fees | The high end is under zero, or under 58% won after 60 bets |
| Is it getting copied? | Average price of the last 30 bets | 55c or less | Over 58c |
| Can we get in? | Size at the ask 3 seconds later, half of it assumed gone | 90% of the bets fill | Under 70% |
| Is the engine honest? | The same windows replayed from Kalshi's public trades | Price within 1c on average | Over 2c worse |

**How many bets?** Break-even is about 55% at 53.5c with the fee. There are about 14 bets a week.
- If it really wins 65%: about 155 bets, 11 weeks, gives an 80% chance to prove it.
- If it really wins 60%: about 660 bets, 11 months.
- The 69 bets since discovery are worth keeping, but they are not a substitute for our own recorded ones.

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
