# Wire: k-engine (the `kalshilab` package)

- **No page of its own.** It writes `tools/web_public/kalshilab/data/{state,scan,paper,strategies,calib,sims}.json` for k-dash's page. Never precache those.
- **Scheduled task:** `python -m kalshilab run --minutes 3`, then commit `kalshilab/ledger/*.jsonl` + `tools/web_public/kalshilab/data/*.json` together. Needs `numpy` and network to `api.elections.kalshi.com`.
  Run it in ONE place at a time: the ledger is a hash chain, so two copies that both add rows cannot be merged. If that happens keep one side's file whole.
- **Test:** `python -m pytest -q tests/test_kalshilab.py` (about 1 s, no network).
- **k-edge's plugins** load by themselves from `kalshilab/strategies/*.py`. Optional files it may write: `research/kalshilab/strategies.json` (the ranked list, merged into strategies.json) and `research/kalshilab/calib.json` (`{bins, byCategory}`).
- **For k-dash:** a set (`side: "SET"`) has `payout`: one set costs `breakeven x payout` dollars, so a count for his balance must divide by that, not by `breakeven`.
- `kalshilab/.env.example` is let through by `kalshilab/.gitignore` (the repo ignores `.env.*`). It holds no key.
- **Gold and silver clock (k-edge):** weekdays, start `python -m kalshilab run --minutes 5 --only metals_clock` at 05:12 and 16:42 ET. The order window is 45 seconds, so a late start records nothing.
- **Landing order:** both k-engine and k-edge commit `data/strategies.json` and `data/calib.json`. Keep k-engine's copy (made with k-edge's strategies and research files loaded). For the `kalshilab/*.py` files k-engine's is the newer.
- **Open:** no paper position has opened yet; the fee schedule PDF answered 429, so the 0.07 / 0.0175 rates were not re-read at the source.
