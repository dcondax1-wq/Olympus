# Globex session strategies (Foundry wave 3, lane s-overnight, 2026-12-23)

7 published overnight-session rules, pre-registered (PREREG 2dd69549) before any run, no tuning, costs in, $250 a trade, NQ 5m
2021-10..2026-12-17, ES 2025 Apr-Dec, NQ 1m 2026 as a second look. 35 variants. **0 STRONG, 0 WATCH, 7 FAIL.**

- Closest: O5 opening drive vs fade after a gap >= 0.5 ATR (Dalton): +$383 a month in 2021-25 (PF 1.66, time placebo p 0.01, ES +$2.9k),
  but loses 2026 H1 (-$176 a month) and the fresh window (-$428). O1 London continuation (Kathy Lien): small win in all 4 periods
  (+$54 / +$320 / +$299 / +$520 a month) but 2021-25 PF 1.06 and placebo p 0.3 = no proof.
- The recurring pattern (also seen in the 11-17 London fade and the 12-07 gap fades): overnight / gap rules that fade the night paid
  in 2021-25 and lost in 2026; going with the night is the mirror and does not pay in 2021-25.
- Skipped as already tested: Asia breakout / fade at London, London fade, ON sweep fade, ON inventory, Dalton open types, ATR gap fades.

Detail: research/foundry/s-overnight/RESULT.md, results.json, results.md. Re-run: `python -X utf8 research/foundry/s-overnight/run.py`.
