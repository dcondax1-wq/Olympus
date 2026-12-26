# The red team (how a meme coin result gets attacked)

`memelab/guard/redteam.py`. Give it trades (coin, time in, time out, price in, price out) and bars; it tries to kill the result. One failed attack = killed.

| attack | killed when |
|---|---|
| prices really there | more than 1% of the prices lie outside their bar |
| doubtful prices taken out (a jump of 3 times that is undone in two bars, a coin's first bar, the tip of a needle, a level jump while the trade was on) | the average trade loses without them |
| normal costs, then doubled | the average trade loses |
| bought one bar later | the average trade loses (it was peeking, or too fast for a person) |
| without the best trade, without the best 5% | the average trade loses (luck, not skill) |
| without any one coin, any one week | the average trade loses in the worst case |
| both halves of the time | either half loses |
| random entries, same coins, same holding time | it cannot be told from luck: lucky draws reach it more often than 5% divided by ALL tests tried |
| weeks reshuffled | the 1-in-20 bad case loses |
| some coins die | full losses are added on top and the average turns negative |
| against bitcoin | holding bitcoin over the same hours was better |

Under 30 trades, 8 weeks or 3 coins, with bars missing, or on coins with one price a day and no volume, the best answer is "not proven". "Survived" only means these attacks did not break it.
Run: `python -m memelab.guard.redteam trades.json --tried 12`. Test the red team itself: `python -m memelab.guard.plants 100`.
The death rate (one coin death per ten coin-years held, at least one) is an assumption. Trades that pay only through rare giant winners fail "best 5%" on purpose:
nobody can count on catching those.

**New coins** (`python -m memelab.guard.newcoins`) get two more: copies of one coin program count as one story, and coins whose trades are one operator's script are taken out.

**Why "doubtful prices" exists:** on 29 coins of our own store that have one price a day, "buy the dip" shows **$5.3 million a trade** on $100. One coin was renumbered in June 2022
and the price file jumps ten million times; others flip between two sources. The first version of this red team let that pass every price check. It does not any more.
