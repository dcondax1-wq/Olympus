# LIT by session slot: is the Asia slot (18:00-02:00) worth it? (research-litasia, 2026-12-02)

Report only. No live file, size or switch touched. Code: `run.py` (pre-registered in its docstring), numbers: `result.json`.

## First, the fact the question rests on
**Live LIT does not trade from 18:00.** `live_model.json` / `live_model_lit.json` "lit" window = **02:00-15:30 ET**, 1 a day.
The Asia slot exists only as `lit_asia` in `second_model.json`: a **cloud paper shadow** (`route: false`, `cloud_only: true`); the
PC route for it was fixed 2026-10-22 and is still OFF. Every real entry the cloud can see (PC status rows Nov 27 - Dec 2) is
between 02:10 and 11:25 ET. So there is no live-vs-backtest for Asia: it has never traded real money. The 02:00-03:00 entries the
owner sees on the 50K / 25K #2 are ATLAS (MACD/EMA, London), not LIT.

## $ per month by slot (LIT size rule: $800 risk, costs in; 2026 = 1m bars; 2021-25 = Oct 2021 - Dec 2025, 5m)
Live LIT (A):

| Slot (entry ET) | 2026 Jan-Jun | 2026 Jul-Nov 27 | 2021-25 |
|---|---|---|---|
| London 02-08 | 63 tr, PF 4.58, **+$4,813/mo** | 37 tr, PF 2.85, **+$2,033/mo** | 339 tr, PF 1.04, +$55/mo |
| NY AM 08-12 | 15 tr, PF 6.37, +$793/mo | 7 tr, PF 0.47, **-$137/mo** | 133 tr, PF 1.14, +$66/mo |
| NY PM 12-15:30 | 2 tr, +$325/mo | 3 tr, +$117/mo | 49 tr, PF 0.76, -$26/mo |
| **All** | 80 tr (3.3/wk), PF 4.98, +$5,931/mo, DD -$2,196 | 47 tr (2.4/wk), PF 2.49, +$2,013/mo, DD -$1,396 | 521 tr, PF 1.05, +$95/mo, DD -$19.4k |

With the Asia slot on (B = the `lit_asia` shadow: from 18:00, max 2 a day, Asia banked at 3R):

| | 2026 Jan-Jun | 2026 Jul-Nov 27 | 2021-25 |
|---|---|---|---|
| Asia 18-02 alone | 45 tr, PF 1.40, +$421/mo | 29 tr, PF 1.98, +$987/mo | 184 tr, PF 0.66, **-$410/mo (-$20.6k)** |
| All (B) vs live (A) | +$6,065 vs +$5,931/mo, DD -$2,755 vs -$2,196 | +$2,788 vs +$2,013/mo | **-$247 vs +$95/mo**, DD -$23.4k vs -$19.4k |

## Answers
- **Asia slot: NO (again).** Small plus in 2026 (+$134/mo H1, +$775/mo H2) but it loses $20.6k over 2021-25 (PF 0.66), deepens
  drawdown, and no slot test survives Holm (best Asia p 0.15 -> Holm 0.60). Same verdict as 2026-10-22 and 2026-11-25. Keep OFF.
- **Does any live slot lose money after costs?** Not on both 2026 halves. Closest: **NY AM 08-12** lost in Jul-Nov (-$137/mo,
  7 trades, PF 0.47) but made +$793/mo in Jan-Jun and +$66/mo in 2021-25 -> no change (7 trades is noise; cutting it would have
  cost ~$4.5k in H1). NY PM is tiny (5 trades in 2026).
- **Where LIT's money comes from:** London 02-08 = 79% of 2026 trades and ~100% of the Jul-Nov profit. LIT is a London bot.
- Honest limits: 2026 halves are 3.4-5.7 months each; at the slot level only London H1 has p < 0.05 raw (Holm 0.15). 2021-25 LIT is
  ~flat overall (it was tuned on 2026), so 2021-25 is a guard rail, not a profit claim. $ are at the engine's $800-risk size; the
  eval accounts trade smaller (two_week sizing), so real $ scale down.

Re-run: `python -X utf8 research/litasia-2026-12-02/run.py` (~1 min with the candidate cache).
