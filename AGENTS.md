# Rules for any AI coding agent (ChatGPT / Codex and others)

Which page is true today: `docs/INDEX.md`. Read `CLAUDE.md` first: it is the project brief and its **Hard rules** apply to every agent, not only Claude.

The short version:
- **TRADING IS OFF** (owner 12-22) except the 7-day keep-alive: read the first hard rule in `CLAUDE.md`. Never lift the pause.
- **Paper only.** Never arm live trading, never place orders, never set `NINJATRADER_LIVE` or use the live confirm phrase.
  The owner switches the real account on himself.
- **LIT is the strategy** (`engine/lit.py`, `live_model.json`, `STRATEGY.md`). Don't change live trading or sizing settings
  in `live_model.json` / `live_model_lit.json` unless the owner asks and the change passes the LIT rule: better in both
  Jan-Jun 2026 and Jul-Oct 2026 (net $ and the MFFU 2-week pass rate); any trade count (owner 12-21).
- **Futures data only** (TradingView NQ1!/ES1! exports in `data/`, NinjaTrader live bars). No Yahoo, no CFDs.
- **No secrets** in the repo or in chat.
- **TRADING IS OFF** until the owner says otherwise: read the first hard rule in `CLAUDE.md`. Which page is true today: `docs/INDEX.md`.
- **`dcondax1-wq/Olympus` branch `pc` is the one home.** Work on your own branch and tell the lead when it is ready. Never push to `pc` or `main`, and never to a `claude/...` branch
  (Claude works there; two agents on one branch overwrite each other).
- Before handing in run: `python -m engine.ninjatrader --selftest` (55/55), `python -X utf8 -m engine.sizing`,
  `python -X utf8 -m tests.test_lit_live --days --bot` (120/120), and the tests for what you touched (`tests/`).
- Never commit `cache/dash/*`, `data/VIX_1d.csv`, `data/VXN_1d.csv`.
- Good, safe jobs: dashboard pages (`tools/web_public/`, `web_next/`), docs, research tools that only read files
  (`tools/`, `research/`), new tests.

## OLYMPUS quality work without Claude (2026-11-04)
The owner works in ChatGPT / Codex for stretches when Claude is not available. Start with `handoff/CODEX_RUNBOOK.md` (how to test and finish a task)
and take the first unchecked task in `handoff/QUEUE.md`. One task = one branch `chatgpt/<task-id>` = one PR. The `chatgpt-guard` check blocks PRs that touch
the bots, workers, publish files, secrets, or more than one app folder (`tools/chatgpt_guard.py` lists the exact rules).
