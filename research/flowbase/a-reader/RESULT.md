# Can Claude read order flow? Result, Fri 2026-12-25

**NO, not shown. On 600 blind cases Claude picked the right side 48% of the time, a coin flip.** Its boldest calls on NQ lost about $30 a trade on 1 micro after
costs (the range runs from -$86 to +$26, so "loses" is not proven either; "makes money" is what failed). Seeing the order flow did not beat seeing only price. A
one-page guide made Claude quieter, not better. In $: **no trade, no size and no filter may rest on Claude's reading of a footprint.** Nothing changes on the bots.

## The exam in short
300 real NQ moments (86 sessions, 2026-07-24..11-25) and 300 from BTC / ETH futures (300 random days, 2020-26; crypto only teaches the method). No date, market or real
price; half upside down. Shown: 24 five-minute bars with delta, big trades and volume, a footprint of the last 4, 7 levels. Question: up or down by one risk first?
80 fresh Claude readers, 30 cases each, four versions. Rules, guide and grader were committed first; the key was encrypted until all 2,400 answers were in.

## Numbers
Brier: lower is better, always saying 50 scores 0.2500. AUC: 0.50 = no skill at all. "Boldest 20%" = the 60 most confident NQ cases, 1 MNQ, $2.90 a round trip.

| who | Brier, all 600 | AUC (95% range) | right side, all / NQ / crypto | said, on average | NQ boldest 20%: right, $ a trade (95% range) |
|---|---|---|---|---|---|
| always 50 | 0.2500 | 0.50 | | 50% | |
| simple formula | 0.2504 | 0.51 (0.47-0.56) | 50 / 51 / 49% | 53% | 48%, -$12 (-62 to +37) |
| **Claude, flow** (main) | **0.2515** | **0.49 (0.44-0.54)** | **48 / 46 / 50%** | 53% | 49%, **-$30** (-86 to +26) |
| Claude, flow + guide | 0.2502 | 0.50 (0.46-0.56) | 50 / 47 / 53% | 52% | 48%, -$27 (-92 to +39) |
| Claude, price only | 0.2506 | 0.51 (0.46-0.56) | 49 / 48 / 50% | 53% | 52%, +$2 (-59 to +64) |
| Claude, argues both sides first | 0.2504 | 0.50 (0.45-0.55) | 49 / 46 / 52% | 52% | 52%, -$5 (-55 to +45) |

The real "up" rate was 47.7% (NQ 50.3%, crypto 45.0%).

## The seven tests (one-sided, clustered by date; none passes)
| test | effect | raw p |
|---|---|---|
| H1 flow reader better than always 50 | Brier worse by 0.0015 | 0.81 |
| H2 flow reader better than the formula | worse by 0.0011 | 0.70 |
| H3 the guide helps | better by 0.0012 | 0.14 |
| H4 seeing flow beats price only | worse by 0.0009 | 0.83 |
| H5 NQ $ on the boldest 20%, flow reader | -$30 a trade | 0.86 |
| H6 the same, guide reader | -$27 a trade | 0.79 |
| H7 arguing both sides first helps (added before grading) | better by 0.0011 | 0.065 |

The study's checker asked for the same p values clustered by pack (20 readers), the worse of the two to decide: H1 0.83, H2 0.70, H3 0.14, H4 0.83, H5 0.88, H6 0.84, H7 0.073
(`packs.txt`, `tests.csv`). The request was read after grading, so it is a later check, not a rule fixed beforehand. Nothing changes.

Verdict rule fixed beforehand: all 5 conditions needed, **0 of 5 met** (normal cases are worse than 50/50, upside-down ones a hair better, so condition 4 fails too).

## Where Claude is better, worse, overconfident
- **Better: at knowing it does not know.** Odds stayed between 42 and 58 and it passed 573 of 600. That restraint is why the Brier score is close to 50/50 and not terrible.
- **Worse: it describes the last half hour and calls it a forecast.** Its odds follow the last 6 bars' price move (correlation 0.68) and delta (0.40). What came next
  followed them at 0.03 and 0.01. It leans with the move it has just seen about 4 times in 5, and is right half the time.
- **Overconfident:** says 53% on average, is right 48%. In the 53-56% group it was right 48% (223 cases). Above 56% it was right 64%, but on 33 cases: far too few.
- **The words do not help.** By the reason given (flow, guide and slow readers together): "absorbed" 53% right, "trend" 53%, "breakout" 50%, "trapped / failed" 48%, "VWAP" 48%, "big trades" 42%.
  Every one of these ranges includes 50.
- **The guide:** average lean fell from 3.1 to 1.6 points and the Brier score came back to 50/50, but the ranking (AUC 0.50) is still blind. Less overconfident, not more
  skilled. It traded more (26 NQ trades against 9) at -$70 each (range -179 to +39), because "55 = trade" in the guide became a trigger.
- **Chosen NQ trades** (when it did not pass): flow 9, +$36 each; slow 10, +$86 each. Both ranges include zero. Ten trades are luck, not a lead.

## What we change in the daily read
1. **Direction starts at 50 and stays between 45 and 55.** No bigger number until Claude's own scored log earns it.
2. **Footprint, delta and big trades are written as "what happened", never as "so next".** They may explain a trade afterwards; they never pick, skip or size one.
3. **"Pass" is the normal answer.** No line like "55 or more = trade": it only created losing trades here.
4. **Write the best case for both sides before the number.** Free, probably a little better calibrated (H7, p 0.065: a habit, not an edge).
5. **Score every read:** odds, outcome, Brier, next to "always 50". A true 55% reader needs about 620 scored reads to show it, a 53% reader about 1,700. Until then
   a good week means nothing.
6. **Claude's time goes where it can pay:** rules tested on years of data, fills, stop size, prop rules, checking the bots. Not watching the tape.
These are proposals for the lead; this lane changed no page and no tool.

## What this does not say
- It tests 5-minute bars and moves of about 80 NQ points (typically 45 minutes ahead). It says nothing about the first seconds after a print or about the live order book.
- Skill smaller than about 55% right would not be seen here. An edge of 52-53% is not ruled out, but after costs it would be worth almost nothing on NQ.
- The fast readers took about 15 seconds for 30 cases, which is why the "argue both sides" version was added (about 60 seconds). A much longer think per case was not tried.
- Time of day and news were hidden. A real morning read has them; whether they help is untested here.
- 300 NQ cases come from 86 days in one season. Errors are clustered by day, but it is one market climate.
- The simple formula was learned on crypto and has no skill either: it is a fair yardstick, not a strong opponent.

## Things to know about the run
- `of_bars5m.parquet` and branch `of-days` hold 53 day files, not 91 sessions; the 110-day store on branch `night-1215-ofdata` was used. 88 sessions qualified; two were
  left out before the build: the recorder changed futures contract inside 2026-09-11 (prices jump about 299 points), which also spoils the levels of 09-14.
  **Other lanes that use 09-11 or 09-14 should drop them too.**
- Audit: 80 readers, every tool call listed in `audit.txt`, nobody opened anything outside their pack. The first audit run missed the 4th arm and flagged the harness's own
  hand-back call; the script was fixed after the answers were locked, no answer changed.
- NQ cases of one day are at least 60 minutes apart, but a case can show bars in which another case of that day was decided. They never share a reader; errors are by day.
- No year / upside-down side question was asked (x-blind failed on that): with no skill found there is nothing for recognition to explain. A future pass would need it.
- H7 and its arm were added after 3 of the first 60 readers had answered, before any grading (`PREREG.md`). `describe.txt` was looked at after the verdict.

## Re-run
`python smoke.py` (2 s: no look-ahead, exact mirror). Full: `AREAD_SEED=8523fbbf926baeaaeb7a22d17ddafa2a`; `python crypto.py <secret>` (about 8 min of downloads), restore the NQ store as in
`research/night-1215/ofdata/RESULT.md`, `python make.py <pcdays> <secret> <packs>` (gives the key hash in `PREREG.md`), then `python grade.py <secret> answers.json`, `python describe.py <secret>`.

## Line for docs/TESTED_AND_REJECTED.md (the captain adds it)
- 2026-12-25 a-reader, Claude reading anonymous order flow (`research/flowbase/a-reader/`, rules first, 300 NQ + 300 crypto cases, 4 versions x 20 blind readers, 7 tests): right side 48%, Brier 0.2515 against
  0.2500 for always 50, AUC 0.49, NQ boldest 20% -$30 a trade on 1 MNQ; flow no better than price only (p 0.83), written guide only less overconfident (p 0.14). REJECTED: no reading skill shown.
