# Lane day-1220-quant-levels: pre-registration (written and committed 2026-12-20 BEFORE the first run)

Paper research only. No engine/, server.py, control/ or live_model*.json edit. Live bots are not touched.

## The question
data/NQ_*.csv is additively back-adjusted to the newest contract (data/NQ_rolls.json). Point distances are exact, but the
VIX band target (VIX / 100 / sqrt(252) x the 18:00 open) is a % of PRICE, so in old years it was computed on a price that is
too high: 2021 +25%, 2022 +31% (up to +36%), 2023 +25%, 2024 +14%, 2025 +7%, 2026 +2.5% (to 0 at the newest roll), measured
on data/NQ_1d.csv opens. LIT and ATLAS (EMA, MACD members) aim at that band. Does the "LIT / ATLAS only work in 2026" base
rate change once the targets sit where they really were?

## Variants (5, counted; nothing else will be reported as a result)
| id | bot | change | execution |
|---|---|---|---|
| V0-LIT | LIT live_model.json "lit" | none (today's backtest, adjusted levels) | 1m in 2026 where clean, else 5m (as live research) |
| V1 | LIT | VIX/VXN band from the TRUE 18:00 open (open18 - cumulative roll offset) | as V0 |
| V0-ATLAS | ATLAS members EMA + MACD + S/R (second_model.json) | none | members' research path (tools/atlas_es.members route, MACD 1m where clean) |
| V2 | ATLAS | true-level band for EMA and MACD (S/R aims at 2R, so it does not change) | as V0-ATLAS |
| V3 | LIT | V1 on 5m-only execution (tf 5m) so 2021-25 and 2026 are like for like | 5m |
| V4 | LIT | V0 on 5m-only execution: the control V3 must be compared with (justification: without it V3 mixes two changes) | 5m |

Plus one CHECK (not a variant): LIT with the band computed at the stored file's anchor (gaps of rolls added after the
stored research/lab/backtest_live.json was built, i.e. the 12-11 NQH27 roll, taken off) must reproduce every stored trade,
prices compared modulo the uniform +276.75 offset. That is the roll-aware parity for tools/refresh_backtests.py.

## Costs and sizing
$1.90 per micro round trip (engine LIT uses $1.40: LIT pnl is re-costed at +$0.50 per micro) + 1 tick slippage on entries
and stop exits (the engines' own). LIT size: its base rule ($800 up to a 20-pt stop, max 40). ATLAS: $250 a trade (the stored
book's) and per 1 micro. Eval: Builder 50K for LIT at the owner-approved live sizing (two_week, room_f 0.4, kept to session
80; tools/uprisk.Eval), Builder 25K for ATLAS at $250 a trade, price $91.80 / $63. 

## Periods
2021-10..2025-12 (and per year 2021..2025), 2026 Jan-Jun, 2026 Jul 1-Oct 16, FRESH 2026 Oct 17-Dec 17.

## Decision rule (fixed now)
- "The base rate changes" for a bot = its true-level 2021-25 run has PF >= 1.15 AND net $ > 0 in at least 3 of the 4 full
  years 2022-2025, while today's (V0) does not. Otherwise the conclusion "only works in 2026" stands.
- Any change would only be a research correction (the live bot trades real prices, so its targets are already true-level):
  no live change can come out of this lane. If a true-level result suggested a live change anyway it becomes a yes/no card.
