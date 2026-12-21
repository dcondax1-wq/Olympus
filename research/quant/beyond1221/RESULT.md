# Beyond NQ (night-1221-beyond): result

Paper research only: no bot, engine, live_model or sizing file was touched. Rules written first (PREREG.md, commit a3c406d9;
addendum A for the one post-hoc check, committed before it ran). Costs in ($1.90 per micro + 1 tick every fill). Periods P1
2021-10..2025-12 (**ES data starts 2025-04-14, so every ES P1 = 2025 Apr-Dec only**), P2 2026 Jan-Jun, P3 Jul 1-Oct 16, P4 fresh
Oct 17-Dec 17. Re-run (about 15 min): `python -X utf8 research/quant/beyond1221/tests.py` (+ `addendum_a.py`; ES ports:
`python -X utf8 tools/quant/lit_port.py MES --out research/quant/beyond1221/lit_es.json`, `python -X utf8 tools/quant/atlas_port.py MES`).

## Bottom line
- **Survivors: 0 of 17** (no yes/no card tonight).
- **F7 works on ES too** (the pre-registered test): unchanged rule, profitable in all four ES periods, PF >= 1.24, placebo p
  0.005 / 0.005. **But** ES and NQ make the same move on the same nights (0.94), so this proves the signal is not an NQ contract
  quirk; it does **not** give a second, independent edge. DSR 0.93 (needs 0.95) and 0.8-1.8 trades/wk keep it a paper lead.
- **ES copies of LIT and ATLAS add nothing:** they lose (4th time for LIT). Adding LIT-ES to a 50K cuts the 2-week pass from 46% to 39%.
- **Structural flows:** only **turn of month** shows life (ES pre-registered, NQ post-hoc): all periods positive, placebos pass,
  DSR fails. Triple witching, rebalance close, Sunday-gap continuation, OpEx week, pre-holiday, quarter turn: nothing.
- New lead card: cards/FEAR_CALENDAR_LEAD.md (F7 + turn of month as one add-on pack, paper tracking, no money).

## Every test (1 micro; $/month over all covered months; eval = Builder 50K rolling-start pass in 2026 Jan-Jun)
| Test | Mkt | PF P1 / P2 / P3 / fresh | $/month | Trades/wk | Placebo p (side / day) | DSR | Eval pass P2 | Verdict |
|---|---|---|---|---|---|---|---|---|
| E1 F7 overnight long, exact NQ rule | ES | 4.76 / 1.68 / 5.71 / 1.24 | +$403 (~$400 at $250 risk) | 0.8-3.0 | 0.005 / 0.005 | 0.93 | 100% / 37 d | works on ES; **lead**, not a card (DSR, frequency, same bet as NQ) |
| (ref) F7 on NQ, same ES-era nights | NQ | 3.92 / 1.98 / 3.58 / 1.23 | +$1,029 | 1.1-3.2 | - | - | - | reference |
| L1 LIT port (live settings scaled) | ES | 0.68 / 0.75 / 1.21 / 0.48 | -$52 (-$648 at LIT size) | 1.0-2.2 | 0.62 / 0.85 | 0.00 | 2-wk 3% | rejected (4th time) |
| A1 ATLAS EMA port | ES | 0.77 / 0.68 / 2.53 / 0.01 | -$1 | 0.3-2.4 | 0.12 / 0.06 | 0.01 | - | rejected |
| A2 ATLAS SR port | ES | 1.25 / 0.79 / 0.59 / 1.18 | -$10 | 0.9-1.5 | 0.18 / 0.41 | 0.01 | - | rejected |
| A3 ATLAS MD port | ES | 1.49 / 0.98 / 0.66 / 1.54 | +$30 | 1.1-1.6 | 0.22 / 0.09 | 0.04 | - | rejected |
| S1 triple-witching week long | NQ | 1.28 / 0.38 / 1.07 / 1.41 | +$26 | 0.4 | 0.51 / 0.44 | 0.11 | - | rejected |
| S1 triple-witching week long | ES | 0.46 / 0.21 / 0.34 / 1.41 | -$76 | 0.4 | 0.94 / 0.94 | 0.00 | - | rejected |
| S2 rebalance close momentum (TW Fri 15:00) | NQ / ES | 1.01 / 1.42 (P1; 1-4 trades a period after) | +$2 / +$0 | 0.1 | 0.39 / 0.22 | 0.11 | - | rejected (too few) |
| S3 day-after-rebalance reversal | NQ / ES | 0.38 / 1.25 (P1) | -$30 / -$10 | 0.1 | 0.97 / 0.94 | 0.00 | - | rejected |
| S8 Sunday 18:00 gap continuation | NQ | 1.87 / 0.40 / 2.06 / 1.17 | +$51 | 0.2-0.7 | 0.23 / 0.08 | 0.15 | 0% | rejected |
| S8 Sunday 18:00 gap continuation | ES | 1.59 / 0.17 / 0.99 / 1.47 | -$80 | 0.4-0.7 | 0.83 / 0.81 | 0.01 | 0% | rejected |
| S4 turn of month long | ES | 1.27 / 1.90 / 1.38 / 2.22 | +$144 | 0.8-1.0 | 0.01 / 0.01 | 0.49 | 100% / 92 d | **lead** (fails DSR + frequency) |
| S5 monthly OpEx week long | ES | 0.75 / 1.27 / 0.34 / 0.38 | -$139 | 1.0-1.3 | 0.92 / 0.94 | 0.00 | 34% | rejected |
| S6 pre-holiday long | ES | 1.40 / 0.00 / 0.00 / inf | +$13 | 0.1-0.2 | 0.45 / 0.31 | 0.07 | - | rejected |
| S7 quarter turn long | ES | 3.41 / 5.22 / 0.21 / - | +$44 | 0.1-0.2 | 0.15 / 0.05 | 0.25 | - | rejected |
| A1 turn of month long (POST-HOC) | NQ | 1.29 / 2.55 / 1.27 / 1.69 | +$219 (~$110-375 at $250 risk) | 0.9 | 0.03 / 0.015 | 0.68 | 100% / 18 d | **lead** (post-hoc; fails DSR + frequency) |
Context: plain "long every NQ day" 09:30-15:55 earns +0.04 R a trade and loses Jul-Oct; turn of month earns +0.14 R (3x).

## What an ES copy would add (owner's question)
- LIT on ES: daily $ correlation with LIT-NQ 0.13 (because it trades on other days), but ES and NQ prices move together 0.94.
  It loses in 3 of 4 periods. On one Builder 50K ($91.80) LIT-NQ + LIT-ES: 2-week pass 46% -> 39%, funded $922 -> $443 a month
  (2026 H1). **Adds minus money.**
- ATLAS on ES: correlation with ATLAS-NQ 0.24 / 0.00 / 0.15 (EMA / SR / MD), all three near $0 a month. **Adds nothing.**
- F7 on ES: same nights as NQ (0.94). Its value is size: ES's 2026 stop is ~$277 a micro vs ~$587 for 1 MNQ, so at a $250 risk
  budget F7 only fits on MES.

## Other markets
Not testable tonight (no data). One owner export list + one command: EXPORTS.md (`python -X utf8
research/quant/beyond1221/run_markets.py`; it runs LIT, ATLAS, native, F7-style and turn-of-month on each market). Ranked ideas: IDEAS.md.

Files: PREREG.md, tests.py, addendum_a.py, run_markets.py, results.json/.md, addendum_a.json/.md, lit_es.json, atlas_es.json,
trades_*.csv, cards/FEAR_CALENDAR_LEAD.md, EXPORTS.md, IDEAS.md.
