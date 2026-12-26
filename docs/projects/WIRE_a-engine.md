# WIRE a-engine (ATLAS Research engine)

| What | Where |
|---|---|
| Background work | `python -m atlaslab run --minutes 6`, then commit `atlaslab/memory/*.jsonl` and `tools/web_public/atlaslab/data/*.json`. Exit code 2 = another run holds the memory (lock older than 5 minutes is ignored). Default 240 experiments a run, about 0.3 MB of memory |
| Page files it writes | `status experiments strategies queue journal skeptic graph` in `tools/web_public/atlaslab/data/` |
| Not written by it | `sessions features similar regimes briefing datacenter unknown` (a-market), `golden_exp inbox` (a-analyst) |
| Tests | `python tests/test_a_engine.py` (5 s, needs pandas) |
| Land after | a-market: the engine uses extra columns of `sessions.json`. Without it, rules that use them count as untestable, nothing breaks |
| Docs | `docs/atlaslab/ENGINE.md` |

Notes for the pages: `experiments.json` holds questions only (`rule` = the engine's own columns, so no `spec`); strategies are in `strategies.json`, numbers on 1 MNQ with costs in, `stats` never includes the sealed months, `stages` has each stretch. `skeptic.json` has `luckWorlds` (real search against coin-flip searches), `sealed.looks`, `funnel`.
