# Wire: k-edge (Kalshi research)

- **No page.** Files for k-dash's page: `tools/web_public/kalshilab/data/strategies.json` and `calib.json` (written by `python research/kalshilab/gen.py`; the engine's run rewrites them from `research/kalshilab/strategies.json` + `calib.json`, same content).
- **On a merge conflict in those two data files:** keep this branch's, or run any engine command.
- **Scheduled task that matters most:** the gold / silver clock only exists for 45 seconds. `python -m kalshilab run --minutes 5` at **05:12 ET and 16:42 ET**, weekdays. The scan waits for the open itself. A run at any other time cannot see it.
  Skipped days are built in (next: Mon Dec 28 morning, Fri Jan 1).
- **Test:** `python -m pytest -q tests/test_k_edge.py` (under 1 s, no network).
- **Built on** night-1225-k-engine (merged in at 13741fe2).
- Old Kalshi pages, tools and the K8 bot were read, not changed. The old fee note ("1-3 contracts pay 2c each") is out of date for a direct member: now rounded to $0.0001.
- **One test in k-engine's file needs a one-word fix at the landing:** `tests/test_kalshilab.py`, `test_exported_files_have_the_agreed_shape` expects `calib.json` bins to be empty, which was true only
  before `research/kalshilab/calib.json` existed. Now the export shows our historical bins (as k-engine's own code intends). Change `g("calib.json")["bins"] == []` to `g("calib.json")["source"] in ("history", "none")`.
