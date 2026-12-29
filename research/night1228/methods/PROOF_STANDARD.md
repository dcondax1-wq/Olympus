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
| Coin flip: same bars, stops and exits, random side (the "mirror" below) | beats it 95 times in 100 on 2021-25 |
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

### The coin flip, exactly (added 23:05 ET after testing six versions of it on fake markets with no edge, `fair.py`)
Fake markets: real NQ days with every 5-minute bar flipped by a coin. An honest 5% test should call a rule "good" 5% of the time there.
| Random trades are | No-edge breakout called good | No-edge fade called good | Finds a real breakout edge, PF 1.23 (trades 92% of days) | Finds one that trades 29% of days |
|---|---|---|---|---|
| **The same trade, other side ("mirror"): USE THIS** | **5%, 6% when choosy** | **5%, 6%** | **95%** | **55%** |
| 1 to 20 days later, same time, same side (`placebo_later`) | 6%, 8% | 9%, 11% | 92% | 61% |
| Same days, random time, random side (`noise27`) | 9%, 3% | 11%, 7% | 96% | 42% |
| 1 to 20 days later, random time, random side | 10%, 8% | 11%, 11% | 96% | 59% |
| **Same days, random time, SAME side: NEVER** | **0%** | **100%** | **0%** | **0%** |

- **Never use same day + same side.** It knows which way the day went. It fails every breakout, real or not, and passes every fade.
- The later-days test is a good second look, but a little soft: want p of 0.03 there, not 0.05.
- Same days with a random side is too hard on rules that pick only big days. On real bars: for the prior-week break those random trades make $12.95 each
  before costs, against -$2.33 for the later-days test; for the lunch extreme $9.37 against $0.21.
- **Always print what the random trades make before costs.** More than about $15 away from $0 on 1 micro: find out why before trusting the answer (the broken test sits at $26 to $158 on nine of the ten).

## Data rules
- **Same bar size in every period.** 5-minute fills for 2021-25 AND 2026. Never 5-minute for one and 1-minute for the other.
- **Old prices have points added** (25% too high in 2021, 31% in 2022, 14% in 2024). Points and dollars are right. Any % of price, round number or VIX move needs the real price: subtract the `gap` of every later roll in
  `data/NQ_rolls.json`.
- Build 15-minute, 1-hour and daily bars from `NQ_5m.csv`. Read `NQ_1m.csv` directly, not through `load_ltf()` (audit lane).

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
- **Our paper log (`tools/forward_paper.py`) was too kind.** It said "promote" at 20 trades and looked every night: a dead rule got promoted **69%** of the time.
  Fixed on branch `night-1228-paperdesk`: one look at trade 250, a dead rule gets through 20%. The rules here are followed by `tools/paper_desk.py`, with their own stop lines (`research/paper_desk/`).
  Use the 250-trade look for anything headed to a real account. Not changed tonight: the lead's call.
- **The faster way is older data.** NQ 5-minute bars from before Oct 2021 would test a frozen rule on years nobody here has seen, in one evening.

## Who decides
Step 1 pass = paper log, automatic. Step 2 pass = yes / no card for the owner with every number above. Only his own words start real trades.
Numbers: `standard.json`, `paper_gate.json`, `results.json`. Rerun: `python -X utf8 research/night1228/methods/run_all.py`.
