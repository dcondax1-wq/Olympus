# Meme coins: is there honest money here?

Dec 26, 2026, captain's report. Everything is recorded prices and simulated $100 buys. No wallet, no order, nothing bought.

## The answer
**No honest money found: plan on $0. The typical buyer loses, and on brand-new coins the typical buyer loses everything.**
What to put in: $0. The only thing worth running is the paper desk, which costs nothing.

| $100 into | what the middle one became | average | how many | source |
|---|---|---|---|---|
| a new Base coin 5 minutes old, one day later | **$0** (91 in 100 dead) | $12 to $18 | 224 coins | `odds.md` |
| a new Ethereum coin 5 minutes old, one day later | **$0** (83 in 100 dead) | $82 to $95, but $6 to $20 without the best 5% | 148 | `odds.md` |
| the same, second sample | **$0** (90 in 100 dead) | $21 to $32 | 223 | `odds.md` |
| a Solana coin that made it past its launch, one hour later | **$7** | $65 | 241 | `odds.md` |
| each of 89 meme coins on big exchanges, held about 22 months to Dec 25, 2026 | **$7** (bitcoin, same days: $52) | $55 (bitcoin $69); one coin makes $24 of the $55 | 4 of 89 ended up | `tests.md` |
| each of 18 famous ones on Coinbase, held about 24 months | **$5.54** (bitcoin $50) | $8.15 (bitcoin $61) | 0 of 18 ended up | `captain/listed_hold.json` |

The Base row leaves out one robot maker whose pools show money that is not real; that split was made after seeing the numbers. Most of the 89 were bought near the 2025 top: on Dec 8, 2024 the same sum had
15 of 22 up. The day you look matters. Both exchange lists hold coins that got famous, so the truth is worse.

## What was tried
- **12 trading rules, written down first: none can be told from luck.** 8 show a plus, 4 lose; the luckiest of 12 useless rules looks at least this good 72% of the time. Without the best 5% of buys all 12 lose.
  The test could only have seen edges of about $8 to $26 per $100, so a small one could hide. Real spreads on small coins are wider than charged: the results are too kind.
- **6 popular rules** (buy the dip, chase the jump, weekend and so on): all fail the red team too.
- **Attention:** 0 of 15 buying tests passed. The coin had often already jumped before the Wikipedia rush.
- **The danger score: weak, not proven.** After an hour 57 of 117 flagged coins had died (49%) and 41 of 123 unflagged (33%). That meets the mark written first, but as a ranking it is a coin toss (51% right pairs),
  and coins with the most points died less often. A low score never means safe.

## The one plus, and why it is not money
New Ethereum coins bought at 1 minute and sold after an hour averaged $143 per $100 in a first sample. A second sample, written down first, gave $106 (range $80 to $138) over all pools: not proven.
In the older pool types alone (v2, v3) it did hold: $161, range $117 to $221, with the middle coin at $0. I redid that sum with my own code and got the same.

Then the lanes looked at who was buying. In 150 of 208 such coins at least half the buyers were wallets that also bought other coins of the sample. In six that were opened, about 40 wallets repeated the same buys for
about 96 minutes and then the pool was emptied. **It looks like bait:** a script pushes the price of its own coin so that strangers follow. This was found after the result, so it is strong doubt, not proof.
- We cannot know what the script does when a stranger's $100 arrives, and no old price can show it.
- 10% tax each way, an assumption, puts the low end of the range under $100; at 20% about $106 is left with a range of $76 to $147, which is nothing you can tell from zero.
- The paper desk now follows it forward, with script-run coins counted apart. It needs at least 670 closed trades over 30 days, and even then it cannot prove the money could be taken out.

## How most people lose
1. **The coin dies.** Of 2,054 new Solana coins, 84% had under $100 in the pool 4 to 5 minutes after birth.
2. **Costs.** With a price that never moves, 20 round trips turn $100 into about $38 in a $10,000 pool, about $67 on Coinbase, about $26 on a new pump.fun coin in a wallet app.
3. **The money on the screen is not there.** Pump.fun pools can show about $1,000 that nobody can take out. One Base maker shows millions.
4. **The average fools you.** A few giants make it; the middle buyer gets little or nothing.
5. **Scams around the coin.** The FBI counted $11.37 billion of crypto losses reported for 2025. SEC staff say meme coin buyers are not protected by the federal securities laws. Sources: `memelab/guard/rules.json`.

## The captain's checks
- **My own sample of tonight's new coins** (`captain/pool_check.json`, method written before the one-hour looks): one hour later the middle $100 was about $68 on Solana (859 coins, best case: most are still on the launch curve
  and show no pool money), $86 on Base (65), $0 on BNB chain (130 of 131 dead). No average above $100. The Solana and Base middles are milder than the lanes': one evening, one hour, other coins and a kinder count.
- **The Ethereum plus** redone with my own sums on both samples (`captain/eth_check*.json`).
- **Fixed on the way:** exchange fee raised from 0.6% to 0.9% a side; a coin that only left one exchange was counted as dead (it was the biggest winner); an exchange token was taken out of the list; middle is now compared with
  middle; the checker no longer sounds clean when nobody tested a sale.
- Two outside checkers rebuilt the exchange numbers; their corrections are in.

## Not known
BNB chain past one hour; 1-day and 7-day odds for coins met tonight; sell taxes and being traded ahead of; coins that exchanges wiped from their history. Solana launch odds after a day rest on 34 coins that could be bought.

## Files
Page `tools/web_public/memelab/`. House rules `docs/memelab/RULES.md`. Lanes: `odds`, `tests`, `safe`, `attention`, `paper`, `guard` (`.md` and `.json`) in this folder.
Price bars are not in the public repo; `python -m memelab.data` makes them again.
