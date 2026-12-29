# How we prove a trading rule from now on (STANDARD-1, frozen 2026-12-29)

**In one line:** simple published rules, tried once, at real fills, with money in both periods and better than a coin flip on the same days; then a paper log
long enough to mean something. Built on 12,760 real NQ entry moments with made-up strategies of a known edge, before any real rule was scored.

## Before the run
1. **Write the rule down first**, with the book's or paper's own numbers. Commit it, then run it. A changed number is a new try.
2. **Keep it simple:** one trigger, one stop where the idea is wrong, out at 15:55 or the book's own exit. No filter added after seeing results.
3. **Aim for 3 to 5 trades a week.** Under 1 a week cannot be proven on our 5 years: even a good rule (PF 1.30) passes only 24% of the time. Call it "not provable", not "bad".
4. **Real fills:** 4 ticks worse in, 2 on a stop, 1 at the close, $1.90 a micro.

## Step 1: four checks, all must hold (1 MNQ)
| Check | Bar |
|---|---|
| 2021-25, strength of the daily $ (t) | 1.0 if tried once, 2.3 if best of up to 10 tries, 2.7 up to 50, 3.0 up to 200 |
| 2026, taken as ONE period | makes money |
| Coin flip: same days, bars, stops and exits, random side | beats it 95 times in 100 on 2021-25 |
| Without its 10 best trades | still makes money |

**Count tries honestly:** every setting run, by anyone, plus old results you had already read.
**A pass = a free paper log. It is never a green light for a real account.**

### What this lets in and throws away (3 to 5 trades a week)
| Strategy | House rule until now (money in 2021-25 and both 2026 halves) | STANDARD-1 | The nightly idea mill |
|---|---|---|---|
| No edge at all | 10 to 12% pass | **2% pass** | 0% |
| No edge, best of 10 tries | about 23% pass | 2% pass (bar 2.3) | 0% |
| Small real edge, PF 1.20 | 50 to 62% pass | 47 to 71% (tried once), 27% (best of 10) | **0%** |
| Good real edge, PF 1.30 | 64 to 75% pass | 73 to 92% (tried once), 59% (best of 10) | **0%** |
| Very good, PF 1.50 | 82 to 92% pass | 97 to 99% pass | **0%** |
| Real until 2024, dead since 2025 | 18 to 19% pass | 22 to 31% pass (its weak spot) | 0% |

The old rule is slightly better at one thing: catching an edge that has died. That is why both 2026 halves are still printed.

If 1 idea in 10 is real (a guess, nobody knows), a pass means "real" about 3 times in 4 with STANDARD-1 and about 1 in 3 with the old house rule.
**The price of tuning:** trying 200 versions cuts the chance of finding a PF 1.20 edge from 59% to 8%. That is why "tune less" is worth money.

## Shown, never used to pass a rule
- **Neighbouring settings.** Print the whole grid, never pick its best cell. A flat grid proves little: 96% of lucky "best of 50" picks had winning neighbours too.
  A grid that is mostly losing does count against a rule.
- Worst fills (8 / 4), one bar late, ES, each year, both 2026 halves, losing months, the eval pass rate beside the same trades with their average taken out.
- "Every year green" is too strict: it throws away 58% of real PF 1.20 edges.

## Step 2: the paper log
| After | A dead rule looks fine | A PF 1.20 rule looks fine | A PF 1.30 rule looks fine |
|---|---|---|---|
| 60 trades (net above $0) | 49% | 68% | 76% |
| 100 trades (net above $0) | 47% | 73% | 81% |
| **250 trades (PF 1.10 or better)** | **28%** | **67%** | **82%** |

- **60 trades** only proves the code and the fills. **250 trades, one look,** is the first number worth a yes / no card. At 5 a week that is a year.
- **Stop early** if the drop passes what a real rule almost never does: $2,500 by trade 60, $3,200 by 100, $4,600 by 250 (1 MNQ).
- **Our paper log (`tools/forward_paper.py`) is too kind.** It says "promote" at 20 trades and looks every night: a dead rule gets promoted **69%** of the time.
  Use the 250-trade look for anything headed to a real account. Not changed tonight: the lead's call.
- **The faster way is older data.** NQ 5-minute bars from before Oct 2021 would test a frozen rule on years nobody here has seen, in one evening.

## Who decides
Step 1 pass = paper log, automatic. Step 2 pass = yes / no card for the owner with every number above. Only his own words start real trades.
Numbers: `standard.json`, `paper_gate.json`, `results.json`. Rerun: `python -X utf8 research/night1228/methods/run_all.py`.
