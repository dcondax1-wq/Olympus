# s-relearn: should ATLAS re-learn its settings every quarter? (written BEFORE any run, 2026-12-26 17:20 ET)

Research only, nothing live changes. Continues s-truth (same tape, costs, book code). Grep of docs/TESTED_AND_REJECTED.md: walk-forward was tried for ML filters,
regime gates and fades, never for ATLAS's own settings.
Already known: the live settings were picked on 2026 Jan-Jun and screened on 2021-25, so "fixed live settings" has seen every quarter it is judged on except after Oct 16 2026.
It is therefore a too-strong rival before that date; the fair fixed rival is "picked once at the start and never touched".

## Method
Versions: the small grids of `s-truth/research_search.py` (EMA 3,072, MACD 3,456, S/R 1,920). NQ 5m, one position at a time, 2 entries a day, no LIT rule, $250 a trade.
On the first session of each calendar quarter from 2022-10-01 to 2026-10-01 (17 quarters) each member takes the version with the best t of R a trade over the look-back that ended the session
before, among versions with 1-5 trades a week there; those settings trade the next quarter. Stitched together = the re-learned ATLAS.
- Main: look-back 12 months. Neighbours (reported, never picked): 6 months, 24 months, everything so far (24 months and everything start with what exists, at least 11 months).
- Rivals: FIXED-START = the version picked on the first 12 months (to 2022-09-30), never changed. LIVE = the live settings. AVERAGE = the mean result of 200 random eligible versions
  per member and quarter (the luck line; also gives a p value: share of random stitched books that do as well).
- 4 re-learn variants x 3 members + book, 3 rivals. Costs C1 (1 tick a side) and CM (8 in / 1 out).
Splits: 2022-10..2025-12, 2026 Jan-Jun, 2026 Jul-Dec 22 (LIVE's only clean part: after Oct 16).

## Report and verdict (fixed now)
$ a month, PF, max drawdown, trades a week per split; how often the settings changed; does the past t predict the next quarter (rank correlation over versions, per quarter).
YES (a card) only if the main variant beats FIXED-START and AVERAGE (p < 0.05) in all three splits at C1 and CM, and beats LIVE in 2022-10..2025-12 and in 2026 Jul-Dec. Else NO: keep the settings still.
