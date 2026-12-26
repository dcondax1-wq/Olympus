# Deep Field: how the engine works

Paper research only. Nothing here can place an order. Run it: `python -m deepfield run --minutes 5` (needs pandas and numpy).

| Command | What it does |
|---|---|
| `python -m deepfield run --minutes N [--experiments M]` | takes ideas from the queue, tests them on every CPU, asks follow-ups, writes memory, exports the page's files |
| `python -m deepfield luck --worlds N` | replays the whole search N times in worlds where direction is a coin flip |
| `python -m deepfield export` / `status` | memory to page files / what is in memory |
| `python -m deepfield ask '{"where":[{"f":"gap","op":">","v":0.3}],"outcome":{"f":"o_day","stat":"mean"}}'` | one question, not recorded, never past 2026-06-30 |

## The path of an idea
1. **Search years, 2021-10 to 2024-12.** Questions compare days with a condition to all days. Strategies are backtested by `research/kit/sim.py`: next bar's open, 1 tick on every fill, $1.90 a trade, stop before target inside one bar, 1 MNQ, one trade a day.
2. **Check years, 2025-01 to 2026-06.** Only for ideas that did well in step 1 (60+ trades, t 2.0+, profit factor 1.1+). A strategy that fails here gets no more children.
3. **The Skeptic.** Double costs, one bar late, year by year, without the 5 best trades, neighbouring settings, random direction, random days, and two that inform but do not kill: does each part earn its place, calm against nervous markets.
4. **Sealed months, 2026-07 on.** One look a family line. `Memory.open_look` books it in `checks.jsonl` before the result is seen and refuses a second one. Runs 3 to 5 broke this for 2 of 28 lines (6 and 4 looks); the first look logged for each line counts, the other 8 stay in the ledger marked void. None of the 10 held. Fresh for this engine; other research in the repo has used them before.
5. **Forward.** A rule that held in the sealed months is frozen ("Forward Testing") and watched on sessions from 2026-12-26 on (`forward` in strategies.json). Paper only, and not a claim that it works.
6. **The luck count.** Deflated Sharpe with every strategy ever tried, Holm over all tries. Only this makes "Out-of-Sample Supported".

The luck worlds are the second, stronger check: the same adaptive search, same budgets, but each session's direction is flipped by a coin. If luck finds rules as good as the real ones, the real ones are not evidence. They keep the size and timing of moves and lose NQ's upward drift, so a long-only rule can beat them on drift alone.

Result of the first 20 worlds (Dec 25 2026, against 4,248 real strategies):

| Measure | Real | Typical luck | Best luck | Worlds as good or better |
|---|---|---|---|---|
| Best t value 2021-24 | 3.56 | 3.68 | 4.35 | 16 of 20 |
| Best rule over both stretches (sum of t) | 5.8 | 5.26 | 7.24 | 4 of 20 |
| Family lines good in both | 35 | 26 | 39 | 1 of 20 |
| Rules good in both | 345 | 124 | 299 | 0 of 20 |

No single rule beats luck. The number of good rules is above every world, a hint of a small broad tilt, but most of those rules are variants of the same few lines. The engine was changed between the real runs (budgets, lines), so the worlds copy the search closely, not exactly.

## No look-ahead
Every column has the time it is known. A condition later than the start of what it predicts is refused (`dna.check`, `ideas.relation`). Numbers that need the 09:30 print are first used at 09:35. `tests/test_a_engine.py` scrambles all bars after each signal and checks that the signal does not move.

## Files
| File | What |
|---|---|
| `engine/table.py` | one row a session, features and outcomes, plus lane a-market's columns that are not already there |
| `engine/relate.py` | the question test (matches the browser engine on `golden_exp.json`) |
| `engine/dna.py` | 15 setups, parts, mutation, crossover, simpler versions, neighbours |
| `engine/backtest.py` | DNA to signals to the kit's simulator, the numbers |
| `engine/ideas.py` | first grid, follow-up questions, breeding |
| `engine/skeptic.py` | the attacks, deflated Sharpe, the written assessment |
| `engine/runner.py` | queue, budgets, worker processes, sealed looks |
| `engine/luck.py` | the coin-flip worlds |
| `engine/memory.py`, `memory/*.jsonl` | append-only record; the state is rebuilt from it |
| `engine/export.py` | memory to `tools/web_public/deepfield/data/` |

Budgets a run (`runner.BUDGET`): 240 experiments, 40 a family, 60 tries a family line for its whole life, 3 trips to The Skeptic a line. A family with 70 tries and nothing worth keeping rests.

## Known limits
- ES bars start 2025-04, so questions about ES disagreeing with NQ cannot be searched yet. No tick, depth or footprint history.
- The check years are reused by every idea that gets that far. The deflated Sharpe and the luck worlds are what pays for that.
- t values treat trades as separate; there is at most one a day.
- Runs 1 to 6 let rules born from the same question count as separate lines: 8 of the first 33 sealed looks were repeats. Fixed in run 7, all looks stay in the record.
