# One command that says if the bots still behave as tested (s-nightly, 12-26)

`python tools/nightly_strategy.py` : 5 lines, 15 checks, about 9 seconds, changes no file. `--all` shows every check, `--json` is for pages.
A warning, not a switch: it cannot arm, size, stop or trade, and trading stays off. Results are replays of the rules on futures bars at $250 risk a trade, **not his account**.

## What it says tonight
| Line | Light | Why |
|---|---|---|
| Price data | GREEN | bars complete to Wed Dec 23 (one half day missing since) |
| Rules | **RED** | Zlarior (LIT) found 11 trades in the last 40 sessions; the tested months usually 23 |
| ATLAS | GREEN | last 20 replayed trades +$4,336, usual is +$4,151. Since the tests ended (Oct 16): 32 trades, +$6,243 |
| Zlarior (LIT) | GREEN | last 20 replayed trades +$77, usual is +$3,758; that bad 9 nights in 100. Since Oct 16: 14 trades, -$2,181 |
| Market + safety | NOT CHECKED | market is inside the tested range; the trading pause can only be read on the trading PC |

**Green on LIT is not "LIT is fine".** It means 14 new trades are too few to prove it broke. The trade count is what stands out.

## Why LIT trades half as often (looked at after the RED, so a lead and not a proof)
| | tested months | since Oct 16 |
|---|---|---|
| raw setups a session | 6.5 | 6.6 |
| trades per 40 sessions, live rules | 23.3 | 12.4 |
| same, without the 1-minute confirmation | 27.8 | 22.2 |
| same, stop cap 120 points instead of 80 | 23.9 | 15.1 |

The setups are still there. The 1-minute confirmation explains about half of the drop (without it 28 falls to 22, with it 23 falls to 12). Only 14 trades. No rule change is proposed (s-lit already tried 37).

## Is the alarm any good? (shuffled trades, 400 one-year runs, new random seeds)
| | ATLAS | LIT |
|---|---|---|
| RED nights when nothing is wrong (goal under 2) | 1.2 in 100 | 1.0 in 100 |
| at least one false RED within a year | 37 in 100 | 24 in 100 |
| all profit gone: RED within 1 / 3 / 6 months | 35 / 88 / 99 in 100 | 15 / 59 / 88 in 100 |
| real 2021-25 nights that would have been RED | 51 in 100 | 43 in 100 |

- **One RED night proves little:** about 1 good year in 3 has one. It is a reason to look, not a reason to act.
- **It is slow for LIT:** half of the dead cases need about 10 weeks (52 sessions). ATLAS about 6 weeks (29).
- For ATLAS alone, s-decay's `tools/strategy_pulse.py` is the sharper alarm. This tool adds LIT, the data, the settings and the pause.

## What went wrong on the way
- First run: a false RED, because weekends counted as missing days. Fixed, and a test holds it.
- First levels gave 2.6 and 2.5 RED nights in 100. RED was tightened once (0.5 instead of 1 in 100) and judged on new seeds.
- Counting real winners instead of the 60-trade average (s-decay's idea): better for ATLAS (88 against 86 in 100 caught in 3 months of a 2021-25 market), worse for LIT (17 against 19). Rule said both, so not taken.
- One of 30 old ATLAS trades differs between the stored list and the replay. It sits in the first two days of the replay window (warm-up) and is known, not new.

## Limits
- "Tested" is Jan 1 to Oct 16 2026, the months the rules were chosen on, so "usual" is flattering. A bot can fall well short of it and still be worth something.
- ATLAS here is its 3 members, one trade at a time, 2 a day; the rule that it never opposes LIT is left out.
- Not tested on the trading PC. The pause check was tested with made-up files only.
- After an approved settings change the Rules line turns RED until `python tools/nightly_strategy.py --rebase` is run.

Proof: `PREREG.md` (plan f7383674, exact rules 0de7f768, both before the first run; three amendments), `study.py`, `winners.py`, `tests/test_w26_s_nightly.py`.
