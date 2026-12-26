# Olympus: NQ trading bots, the phone app around them, and the tools that check both

One person's project. A Windows PC runs the bots through NinjaTrader; a phone site (Olympus) shows what they do; everything else in this
repo is research, tests and small business tools.

**Status (2026-12-26):** the strategies are paused by the owner until 2027-01-05; only a small keep-alive trade per account is allowed.
The live truth is `STATE.md`; the rules are `CLAUDE.md`.

## New here? Read in this order

1. [CLAUDE.md](CLAUDE.md): the hard rules (paper only for Claude, nothing private in the repo, futures data only).
2. [STATE.md](STATE.md): what is live, what waits, what is next.
3. [docs/INDEX.md](docs/INDEX.md): every document in one line each, marked live, reference, tool-made or old.

Other AI agents: [AGENTS.md](AGENTS.md).

## What is what

| Part | What it is | Where |
|---|---|---|
| LIT ("Zlarior") | strategy 1: a sweep of an old high or low, then the reversal | [STRATEGY.md](STRATEGY.md), `engine/lit.py`, `engine/lit_live.py`, `live_model.json` |
| ATLAS | strategy 2: three small strategies | `engine/second.py`, `engine/account_b.py`, `second_model.json` |
| The PC bot | server, orders, guards | `server.py`, `engine/live.py`, `engine/ninjatrader.py`, `ninjatrader/` |
| Olympus, the phone site | home, trading, data, JARVIS, planner, money, agency, personal | `tools/web_public/`, [docs/WHERE_EVERYTHING_IS.md](docs/WHERE_EVERYTHING_IS.md) |
| PC dashboard | the start page and tools on the PC | `web_next/`, `web/` |
| Research | tested ideas, order flow, strategy lab | `research/`, `deepfield/`, [docs/TESTED_AND_REJECTED.md](docs/TESTED_AND_REJECTED.md) |
| Kalshi Lab | prediction markets, paper only | `kalshilab/`, [docs/kalshilab/](docs/kalshilab/EXECUTIVE_SUMMARY.md) |
| Website agency | leads, demo sites, drafts the owner sends himself | `agency/`, [docs/AGENCY.md](docs/AGENCY.md) |
| Price data | TradingView NQ1! / ES1! exports and NinjaTrader bars | `data/` |

## For the owner (Windows PC)

One menu does it all: **TRADE_HOME.bat** in the bot folder, or the **OLYMPUS PC** desktop icon with five big buttons.
The long daily list: [docs/DAILY_CHECKLIST.md](docs/DAILY_CHECKLIST.md). Something red: [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md). Something wrong with a trade: [docs/PANIC.md](docs/PANIC.md). A new PC, once: [docs/ONE_TIME_SETUP.md](docs/ONE_TIME_SETUP.md) (written for the old Surface; read its first line).
Every .bat file and its menu number: [docs/BAT_FILES.md](docs/BAT_FILES.md).

## For a developer

```bash
pip install -r requirements.txt
python tests/smoke.py                       # the fast check, about 2 minutes
python tests/run_area.py --list             # which tests cover which area
python tests/run_area.py <area> --changed origin/pc
python server.py                            # PC dashboard on http://127.0.0.1:8765 (the PC's own start script uses 8766)
```

Work on your own branch from `pc`. Only the lead merges to `pc`: the trading PC updates itself from it ([docs/AUTO_UPDATE.md](docs/AUTO_UPDATE.md)).

## Honest notes

- Backtests are hypothetical. Most ideas tested here failed; they are kept in [docs/TESTED_AND_REJECTED.md](docs/TESTED_AND_REJECTED.md) so nobody repeats them.
- Nothing in this repo is financial advice. Futures trading can lose more than you expect.
- Until 2026-12-26 this page described the first strategy and an older way to trade; that text is kept in
  [docs/OLD_README_2026-10.md](docs/OLD_README_2026-10.md).
