# LIT the way it is taught: what it is, and what it made on NQ (12-29 ~4:07 PM ET, one reading, research only)

**Data correction, 12-29 evening:** the outside file changes contract two sessions early up to 2021 and flips for hours. The same six frozen versions on repaired prices (`research/oldyears29/contracts.py`): no verdict changes, V1 -96, V2 +12, V3 -28, V4 -565, V5 -168, V6 -209 $ a month over all years. The numbers below are the first reading.

**Answer: five of six versions lose money, the sixth makes $14 a month at $250 risk, no better than entering at random. LIT as taught has no edge on NQ that we can find.**

## What LIT is
Credited to the YouTube channel ReimFx ("Founder of Liquidity Inducement Theorem, est. 2020" is his own claim). Eight steps, the same words in the public checklists and in the owner's study-group notes:
1. **Build-up:** stops pile up above highs and below lows (30-minute swings, Asia high/low, prior day). 2. **Inducement:** price takes one of them fast and traps people. 3. **Real break (R-BoS):** a candle closes through the opposite swing; a wick only = fake break (F-BoS). 4. **Mitigation:** price returns to the last opposite candle, which must have left a gap. 5. **SMT = smart money trap:** a zone with untouched stops right behind it is bait, skip it. 6. **Timing:** the hour of the London open and of the New York open; the day runs Asia builds, London traps, New York delivers. 7. **Entry helper:** a smaller chart confirms. 8. **Entry:** stop beyond the trap, target the stops on the other side.
Open to taste, no source gives a number: how big a build-up, how fast an inducement, how far a trap, how old a level. Two LIT traders can mark the same chart differently.

## The money (1-minute chart, 3-minute break, $250 risk a trade, costs in, moves in today's size)
| Version | $ a month 2016-21 | 2021-25 | 2026 | Trades a week | Verdict |
|---|---|---|---|---|---|
| V1 as taught, both open hours | -64 | -129 | -132 | 1.2 | FAIL |
| V2 enter at the break, no waiting | -28 | +51 | +101 | 1.7 | NOT PROVEN (luck 43%, against random twins 42%) |
| V3 with the trap check | -15 | -25 | -94 | 0.8 | FAIL |
| V4 any time of day | -313 | -815 | -1,208 | 4.3 | FAIL |
| V5 only with the 4-hour direction | -257 | -90 | +29 | 0.6 | FAIL |
| V6 any time + trap check + direction | -106 | -308 | -335 | 1.5 | FAIL |
- 5,109 trades over about 10 years of 1-minute prices (June 2016 - Oct 20 2026). Before costs V1 averages -0.03R a trade, random twins +0.03R.
- The open hours do matter: V4 (any time) is far worse than V1. The trap check helps a little (-$96 to -$25 a month). The 4-hour direction does not help.
- An outside test points the same way: ripbacktest.com ran a sweep-and-return rule on NQ 2010-2019: 3,179 trades, profit factor 1.02 after costs, "buried".

## Does LIT say to risk $250 every time? No (12-29 ~4:40 PM ET, `PREREG_RISK.md`, one reading, 24 lines)
$250 was our own yardstick. No LIT source we read names a dollar amount; the one public LIT tool with numbers uses 1% of the account (0.5% in its own live paper run) and closes in parts, 50 / 30 / 20. Same trades, $ a month over all ten years:

| Risk rule | V1 as taught | V2 enter at the break | V3 with the trap check |
|---|---|---|---|
| $250 every trade | -96 | +14 | -25 |
| always 1 micro | -28 | -10 | -7 |
| 1% of the balance | -91 | +10 | -29 |
| 0.5% of the balance | -38 | +4 | -13 |
| more on better setups ($125 / $250 / $500) | -176 | +29 | -94 |
| stop to entry at 1R | +18 | +14 | +29 |
| closed in parts 50 / 30 / 20 | -2 | +1 | -17 |
| everything closed at 2R | -57 | -6 | -26 |

- 0 of 24 PASS. Best: V3 with the stop moved to entry at 1R, positive in all three spans (+45 / +11 / +17 a month) but luck 33%: NOT PROVEN.
- Setups with more LIT confirmations did not do better in V1 (0 / 1 / 2 confirmations: +0.13R / -0.05R / -0.11R).
- The size only scales the result. What has to change is which trades are taken, so the next step is the teachers' own words.
- `watch.py`: Google's Gemini takes public YouTube links itself (free, 8 hours of video a day). Built, tried on a stand-in, waits for the owner's free key (his own page `tools/web_public/videos/` does the same from his phone or Mac, no cloud setting needed). It asks every video the same 12 things, risk per trade and every worked trade included. The next test is written from those answers, once.

## Limits (honest)
- **The videos were not watched.** YouTube asks this machine to prove it is not a robot, and that is not worked around. 34 LIT videos listed (`VIDEOS.md`); the words of one were readable on another site (JeaFx masterclass: a zone with equal highs or an unfilled gap behind it is bait; no sizes, times or results given). The rest comes from the authors' public tools, checklists, outlines, articles and the study-group notes.
- A rule is not a person: a trader's eye could add something no rule here has. The way to find out is that trader's own dated trades, not another version of the rules.
- The price file is the free outside one (matches our own 2026 minutes on 94% of trades). Totals only are kept.
- The check that the trades do not peek ahead passed on three cut dates, all six versions.

Files: `PREREG.md` (committed before the reading), `taught.py`, `results.json`, `VIDEOS.md`.
