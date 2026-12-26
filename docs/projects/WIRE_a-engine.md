# WIRE a-engine (Deep Field engine)

| What | Where |
|---|---|
| Background work | `python -m deepfield run --minutes 6`, then commit `deepfield/memory/*.jsonl` and `tools/web_public/deepfield/data/*.json`. Exit code 2 = another run holds the memory (lock older than 5 minutes is ignored). Default 240 experiments a run, about 0.3 MB of memory |
| Page files it writes | `status experiments strategies queue journal skeptic graph` in `tools/web_public/deepfield/data/` |
| Not written by it | `sessions features similar regimes briefing datacenter unknown` (a-market), `golden_exp inbox` (a-analyst) |
| Tests | `python tests/test_a_engine.py` (5 s, needs pandas) |
| Land after | a-market: the engine uses extra columns of `sessions.json`. Without it, rules that use them count as untestable, nothing breaks |
| Rename | Folder names come from one constant, `PKG` in `engine/__init__.py` (= the package name), the shown name from `NAME`. Renaming the package folder, the page folder and the docs folder alike is enough for the engine; its tests import by name and the env names `DEEPFIELD_*` can stay |
| Docs | `docs/deepfield/ENGINE.md` |

Notes for the pages: `experiments.json` holds questions only (`rule` = the engine's own columns, so no `spec`). `strategies.json`: `stats.search / confirm / holdout` = the three stretches, 1 MNQ, costs in.
`dsr` = deflated Sharpe, 0 to 1, HIGH is good, 0.95 needed; it replaces the old field `luck`, which pages/library.js reads the wrong way round ("luck would do this x times in 1,000"). With the field renamed that sentence no longer shows.
`skeptic.json`: `luckWorlds` (the real search against coin-flip searches, the most honest number we have), `sealed.looks` (the whole ledger; `void: true` with `voidWhy` = an extra look that does not count; `sealed.valid` and `sealed.void` are the counts), `sealed.lines`, `funnel`.
