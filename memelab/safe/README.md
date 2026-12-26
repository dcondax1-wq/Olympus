# The danger checker: written down before the outcomes

Written 2026-12-26 17:20 New York. First coin met 17:15; no coin's later look was opened before this file was committed.

**Weights:** `rules.json` version 1. They come from what is commonly known about rug pulls, not from fitting to any data. Not changed after this commit for test 1.
**Flagged** = 50 points or more. Red flags add points; a fact we could not check adds doubt (20 points at most, so not knowing alone can never flag a coin).
**Facts** = what the public pages said at the coin's first look, saved then. Nothing read later goes into a score.

**Sample:** coins `collect.py` meets on Dec 26 from 17:15 New York (its header says where from). In the test: coins with $100 or more in the pool at the first look.
Coins already empty at the first look are counted beside it, never credited to the score. Met by lists of brand-new coins only, so this says nothing about old coins.

**Main question:** one hour later (a look 60 to 90 minutes after the first), did the flagged coins die more often?
- Died = `loader.outcome` says `dead` (gone, or under $100 in the pool) or `down90` (price down 90% or more).
- **Pass mark, all three:** flagged died at least 10 points more often than unflagged; the chance of that by luck is under 5% (Fisher's exact test, two sided); at least 30 coins on each side.
- Unknown (no look in the window) is shown, left out, then counted as dead. The pass must hold both ways.
- Always beside it: the plain base rate of all coins, and how many unflagged coins died.

**Side questions (reported, never used to claim a pass):** the same after 30 minutes; each chain alone; red flag points without doubt points; one coin per maker; ranking power (AUC)
against two plain rivals, "less money in the pool = worse" and RugCheck's own score; each single flag alone with its n. Many side questions, so some will look good by luck.

**If the pass mark is missed** the result says so in the first line. A low score is never "safe": the words are "no red flag found. That does not mean safe."

## Changes after the first commit (all before 18:15, when the first one-hour look can exist)
- 17:22: two reading mistakes in `facts.py`, found on the raw answers of the first looks only: the programs that hold coins for a pool are no longer taken for a big wallet, and an empty
  maker history now means "not checked" instead of "clean". Weights and pass mark untouched.
- 17:24: while trying the live check on one BNB chain coin (its first look: 48 buys, no sale, $82,464 in the pool, already flagged) its pool was seen at $0. One outcome seen after the weights
  were committed; nothing was changed because of it.
- 17:24: a famous name on a coin older than 90 days is now "not checked" (it may be the real one). No coin of this test is that old.

## Files
`rules.json` all numbers and words. `score.py` = `score.js` the same sums. `facts.py` = `facts.js` reads the public answers. `facts.js` also has `checkCoin(address, rules)`: a live check from the
phone (DexScreener, RugCheck, GoPlus, honeypot.is all allow it; no key, it only reads). `collect.py` meets coins, `evaluate.py` does the test, `cases.json` real answers for the tests.

## Side test 2, written 17:25 (before any 30-minute look was opened)
Question: does the first look hold any warning at all, whatever weights one picks? One small model (`learn.py`, 11 plain facts), learned on the coins met before 17:42 New York with what became of them
30 minutes later, checked ONCE on the coins met from 17:42 on. Reported: how well it ranks the newer coins (AUC; 0.5 = coin toss) next to the danger score and next to "less money in the pool" on
the same coins. It passes only if its AUC on the newer coins is 0.65 or more, with at least 30 dead and 30 alive there. Whatever comes out, the page keeps version 1: a new version needs its own new test.

## Side question on money, written 17:28 (before any one-hour look)
What $25, $100 and $500 put into every coin of a group became: bought at the look after the score, sold at the one-hour look, costs in, not seen in time = $0. Shown for no flag, flagged and all.
It is a side question: it cannot make the score pass, and an average that needs its best coin is luck.
- 18:08, after seeing the partial 30-minute looks (no one-hour look yet): in the money question only, a coin whose test sale failed at the first look is now worth $0, as `memelab/README.md` rule 1 says.
  A list of traps was added beside the test (unsellable coins with a rising price, one maker's row of copies). The main test, its pass mark and the weights did not change.

## Test 3, written just before 18:19:15 New York: one single fact
The red team attacked the score on 133 coins 30 minutes on (`research/memelab/guard.md`): 51% right pairs, a coin toss. One fact, much trading for its pool (`turnover` = traded in the hour / money in the
pool), reached 74% there, but it was picked after seeing the answer. So it is written down here and tested once on NEW coins only: first looked at from 18:19:15 on (epoch 1798327155), and not met in test 1.
- Main: 30 minutes on, does more trading for its pool rank the dying coins higher? **Pass, all:** 65% right pairs or more, the low end of its 95% range (2,000 redraws) above 50%, at least 30 dead and
  30 alive, and the same with every unknown counted as dead. Coins whose pool or volume could not be read are left out and counted.
- An early reading 15 minutes on is shown as early. It can never pass.
- Version 1 of the score is not re-weighted, whatever comes out.
