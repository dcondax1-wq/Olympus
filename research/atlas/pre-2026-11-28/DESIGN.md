# ATLAS NY pre-market / London member variants - pre-registered 2026-11-28 BEFORE any number was computed
Research only, paper. Data: stored live-code ATLAS trades `research/anatomy/trades_atlas.json` (1,288 trades 2021-10..2026-10-13, costs in, $250 risk).
Expected verdict: NO (CLAUDE.md "time windows add money"; ATLAS x1.25 in 03:00 hour already a near miss; NY-pre history tiny).
Variants (3, no more; Bonferroni-ish: a win needs BOTH 2026 halves and 2021-25 better):
- V1: EMA member size x1.25 (usd scaled; no rounding to micros) when entry 08:00-09:30 ET.
- V2: skip MACD and S/R entries 02:00-05:00 ET (London).
- V3: V1 + V2 together.
Spans: 2021-25, 2026 Jan-Jun (picked), 2026 Jul-Oct13 (checked). Report trades/wk, PF, net $, $/mo, max DD, 25K funded-style payout timing
(sessions to first +$2,100 net... simplified: first day cumulative >= $2,100 on 25K at x0.5 size).
Caveat: re-weighting stored trades; skipped trades free no replacement trade; one-position clashes ignored.
