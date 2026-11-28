# LEAD_WIRES (team-pnlcal)
Branch team-pnlcal, based on pc. Files: tools/web_public/nq/pnlcal.js, pnlcal.css, tests/test_pnlcal.py; accounts.html got 3 small lines
(css link, `<section id="pnlcal">`, `<script type="module" src="pnlcal.js?v=1">`).
Lead wires: add `nq/pnlcal.js?v=1` and `nq/pnlcal.css?v=1` to the sw.js precache list and bump the cache version; no build_web_dashboard / APPS change needed.
Data: feed ext "at" (real closed trades per account, newest N only) + mf names; backtest/paper ids (blitz, acct_c, cloud, paper) skipped.
Limits: history is only what the PC post carries (newest trades per account), so older months stay empty until a longer feed exists.
Keep-alive day = 1 contract held <= 10 min (heuristic: the feed has no keep-alive flag); shown as gold "KA".
Run: python -X utf8 -m tests.test_pnlcal
