# Should ATLAS re-learn its settings every quarter? No. Leave them still.

**Money first (NQ, $250 a trade, ATLAS alone, $ a month).** "Cheap" = 1 tick lost on each side. "Real" = 8 ticks in, 1 out, the planning cost measured on his live fills.

| | Oct 2022 - Dec 2025, cheap / real | Jan-Jun 2026, cheap / real | Jul - Dec 22 2026, cheap / real |
|---|---|---|---|
| **Re-learned every quarter (last 12 months)** | $592 / $177 | $103 / -$148 | $923 / $798 |
| Picked once in Sept 2022, never touched | -$660 / -$1,171 | $211 / -$63 | $262 / $26 |
| Random settings, average of 200 | -$168 / -$606 | $525 / $285 | $9 / -$192 |
| Today's live settings (see limit 1) | $227 / -$166 | $3,459 / $3,260 | $1,719 / $1,591 |

**Verdict: NO** by the rule written before the run. Re-learning had to beat "picked once" and random settings in all three periods, and the live settings in the first and last. It missed both:
in Jan-Jun 2026 it made less than random settings do on average, and in Jul-Dec it made about half of what the live settings made.

## Why not to trust the good-looking $592
- **It hangs on one choice.** Look back 12 months: $592. Look back 6 months: -$78. 24 months: -$480. Everything so far: -$401. (Oct 2022 - Dec 2025, cheap costs.) A real effect does not flip sign like that.
- **Past winners do not repeat.** The rank link between a setting's past score and its next quarter is about zero and changes sign from quarter to quarter in all three parts.
- **It never settles.** The settings changed in 13 to 15 of 16 quarters. A bot that is a different bot every quarter can never build up a track record.
- The drawdown at real costs over the whole period was $16,913. That is many 25K accounts, not one.

## Honest limits
1. The live settings were chosen on Jan-Jun 2026 and screened on 2021-25, so their row is flattered. Only days after Oct 16 2026 are clean for them.
2. Small settings lists were searched (EMA 3,072, MACD 3,456, S/R 1,920), not the full 616,000 of the first search. A bigger list gives luck more room, not less.
3. No "never opposite LIT" rule here, so these dollars differ a little from the s-truth book.
4. Tries counted: 4 look-backs (1 main), 3 parts, 2 cost levels. Nothing was picked after the fact.

Files: `PREREG.md` (before the run), `relearn.py`, `results.json`. Test: `tests/test_w26_s_relearn.py`. Nothing live was changed.
