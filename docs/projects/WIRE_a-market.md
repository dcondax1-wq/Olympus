# Wire: a-market (`deepfield/market/`)

- Pages: none. Data for the Deep Field page: `sessions features regimes similar unknown briefing datacenter` `.json` in `tools/web_public/deepfield/data/` (shapes: `docs/deepfield/MARKET.md`).
- Precache: `briefing.json`, `features.json`, `regimes.json`, `unknown.json`, `datacenter.json`. `sessions.json` (about 730 KB) and `similar.json` (290 KB) are better fetched when a page asks.
- Refresh: after new bars land in `data/`, run `python -m deepfield.market` (about 13 s, rewrites all seven files). `python -m deepfield run` can call `deepfield.market.__main__.run()`.
- Test: `python -X utf8 tests/test_a_market.py` (about 10 s, no network).
- `deepfield/__init__.py` was left to a-engine; the package also works without it.
- Rename: the folder name comes from the package itself (`cal.PKG`), the page data folder follows it; after renaming only the import line in the test and the commands in these docs change.
- Open: NQ / ES bars end 2026-12-23 15:11 ET. The next data pull completes Dec 23 and 24; rerun before Mon Dec 28 so the briefing gets yesterday's range and trend facts.
