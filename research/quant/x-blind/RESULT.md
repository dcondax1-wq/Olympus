# x-blind: can Claude read an NQ chart better than chance? Result, 2026-12-25

**Verdict: NO EDGE SHOWN. It failed 2 of the 6 checks fixed beforehand.**
In plain words: Claude's chart reading looked a bit better than flipping a coin, but no better than a simple "buy or sell the first breakout"
rule, and the result is too shaky to put a dollar on. Nothing changes on the bots.

Rules first: `PREREG.md` (commit ee41d142), answers locked before grading (commit "all 240 answers locked"). Research only, trading off.

## The numbers (1 MNQ, costs in, 240 unseen days 2021-10 to 2026-10, half of them upside down)
| | trades | win % | R per trade | $ per trade | total $ | PF |
|---|---|---|---|---|---|---|
| **Claude reading the chart** | 207 | 40.6% | **+0.13** (95%: -0.06 to +0.33) | **+$12.32** (95%: -$13 to +$38) | +$2,551 | 1.16 |
| Random: same orders, side by coin flip | ~210 | 35.1% | -0.01 | -$0.58 | | |
| Same orders on the wrong charts | | | -0.03 | | | |
| Opening range, same days | 224 | 51.3% | +0.14 | +$31.10 | +$6,967 | 1.33 |
| Opening range, all 240 days | 238 | 50.4% | +0.13 | +$32.69 | +$7,781 | 1.35 |

Against the coin flip p = 0.042; against the wrong charts p = 0.037. 14 skips, 19 orders never filled, 0 invalid.
The market closed on Claude's side of 10:00 on 132 of 226 plans (58%).

## The six checks
| check | result |
|---|---|
| 1. at least 60 trades | pass (207) |
| 2. mean R and $ above 0 | pass, but both 95% ranges include zero |
| 3. p < 0.05 against the coin flip | pass, barely (0.042) |
| 4. better than the opening range on the same days | **FAIL** (+0.13 R against +0.14 R; $12 against $31) |
| 5. normal and upside-down charts both above 0 | pass (+0.11 R / +0.16 R) |
| 6. no sign the readers recognised the period | **FAIL** (see below) |

## Did they recognise the market?
- Year guesses: 19 of 80 right, what plain guessing gives (p 0.61). The 240 answers name no date, month or year.
- Upside down or not: 50 of 80 right (62.5%), p 0.017. By the rule fixed beforehand that is a warning sign. A likely harmless cause is that real falls
  look different from real rises, but this test cannot prove that. So the mirroring did not fully hide the real direction.
- One chart was truly recognised, 8 April 2025, when asked afterwards; the reader said it had not used it. That trade lost. Two other date guesses were wrong.

## Why not to trust the plus (description only, looked at after the verdict)
- 2021-24: +0.30 R (131 trades). 2025-26: **-0.15 R, -$20 a trade** (76 trades). The recent market is the one that would be traded.
- The best 10 trades make +25.3 of the +27.4 R in total; the middle trade is a full loss.
- By reader (15-20 trades each): from +0.66 R to -0.41 R. 7 above zero, 5 below.
- Confidence 4 made +0.44 R, but on 32 trades. It was not a rule fixed beforehand, so it does not count.
- With this many trades only an edge of about +0.22 R or more is found reliably, so a small one is neither shown nor ruled out.
- The opening-range line is a yardstick, not a find: opening-range rules were tested many times and rejected (`docs/TESTED_AND_REJECTED.md`).

## Things to know about the run
- 12 readers, one pack of 20 each, one attempt, at most 3 at a time. Each opened all 40 files. `audit.txt` lists every tool call: nobody opened anything outside
  their own folder. Readers 2 and 3 used one Bash command to print the instructions and list their own folder before they had read "Read tool only"; kept, since
  the rule throws out only a reader that touched something outside its pack. The audit's last line says NOT CLEAN because of those two commands.
- The bars and the key were on the same machine; the readers were not told, and the tool-call audit is the proof they did not look, not a lock.
- `audit.py` was finished while readers were working; grading code was fixed before. `recog.py` was written after grading, following the rule in `PREREG.md`.
- Filled on 5-min bars, worst case inside a bar.

## Re-run
`XBLIND_SEED=6ece5f5bfbedd5fb5dddc7c2b85737f5 python make.py <packs> <secret>` gives the same charts and the key hash in `PREREG.md`; then `python grade.py <secret>`.
Files: `answers.json`, `graded.csv`, `results.json`, `recog.json`, `audit.txt`.

## Line for docs/TESTED_AND_REJECTED.md (the lead adds it)
- 2026-12-25 x-blind, Claude reading anonymous NQ charts at 10:00 ET (`research/quant/x-blind/`, PREREG ee41d142, 240 random days 2021-10..2026-10, half mirrored, 12 blind readers, 1 MNQ, costs in): 207 trades, +0.13 R / +$12 a trade, PF 1.16, coin-flip p 0.042, but opening range on the same days +0.14 R / +$31, 2025-26 -0.15 R, and mirrored charts spotted 62.5% (p 0.017). REJECTED: 4 of 6 checks, no edge shown.
