# Multi-market DESIGN (pre-registered 2026-11-30/12-01, written before any run)
Question: can ATLAS's 3 members (EMA ema_lon_vix, MD macd_sweep, SR sr_nyreclaim; second_model.json) trade ES (as MES) as an EXTRA stream next to NQ?
LIT on ES is NOT retested (rejected 2026-11-26 "no edge before costs"; also lit-mes 2026-11-27). Old ES ATLAS result (tools/atlas_es.py, k=0.28, 2025-04..2026-10): PF 0.60-0.84 at 3 ticks.
Data: data/ES_5m.csv only (no ES 1m). ES history: 2025-04-14 -> 2026-11-26. So "REF" = 2025-04..12 only (NOT 2021-25; 2021-24 does not exist for ES).
Splits: PICK 2026-01-01..06-30; CHECK 2026-07-01..11-26; REF 2025-04-14..12-31.
Variants (ES-native point scale k = ES/NQ stop-range factor, same for stop min/max, BU tol, SR stop limits; 3 only):
  K28 = 0.28 (old, median price ratio), K40 = 0.40, K60 = 0.60. BE offset 0.75 ES pts kept. Per member, pick ONE k on PICK net $ only.
Sizing/costs: $250 risk at the stop, MES $5/pt, qty = floor(250/(risk_pts*5)), skip if 0; $1.90 per micro RT; stored pts already carry 1 tick market-entry + 1 tick stop slip;
  base case = that (1 tick a side); stress = +1 more tick each side (3 ticks total per RT incl. stop).
Gates (all must hold for an "extra stream" yes): PICK net>0 PF>=1.2; CHECK net>0 PF>=1.1; REF net>0 PF>=1.05; stress CHECK net>0; daily-$ corr with LIT / ATLAS book |r|<0.3;
  adds to LIT+ATLAS (better net and max DD on CHECK and REF). Report trades/week, PF, net $, $/month, max DD, corr. Books: research/factory/_books.json (ends 2026-10-16, so corr on its overlap).
Nothing is armed, no config touched.
