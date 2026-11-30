# Empire fills result (2026-11-30). Pre-registration: DESIGN.md (committed before fills2.py ran). Code: fills2.py -> fills2.json.

## 1. Every live fill we have (only 5 exist in the cloud; data/pc_days is not here, so fills after Nov 20 need a PC pull)
| lane | order type | fills | ticks worse than backtest | $ per fill | when (ET) | $/month (est.) |
|---|---|---|---|---|---|---|
| ATLAS | entry, market | 4 | 9 / 11 / 15 / 21 (mean 14; 1 already in model) | ~$11 over the model (1-2 micros) | 04:00, 04:50, 08:20, ~08:00 | ~$150-200 per ATLAS account (13 extra ticks x $0.50 x ~1.75 micros x 13-17 trades/mo) |
| LIT (Zlarior) | entry, market | 1 | 3 | $1.50 (1 micro) | 06:16 | ~$20-30 at 1-2 micros |
| both | stop-market / target limit exits | 0 | NOT RECORDED (ledger books exits at model prices) | unknown | - | unknown: needs engine/fill_audit send/ack/fill times from a Sim week |
- Time of day: all ATLAS fills are London/early-NY 5m closes; slippage rides the first minute's run (about 36% of it). Too few fills to split by hour.
- Caution: n = 5. The $/month is an estimate from 4 ATLAS fills, not a measurement. Across all 3 ATLAS accounts it is roughly $300-500 a month at today's sizes.

## 2. Cheaper entries (new ones; X2-X5 capped marketable limits were already rejected Nov 26)
2026 1m bars, same calibrated cost model as research/atlasfill, fixed $250/trade. Net $ vs today's market entry (X0):
| entry | H1 net (vs X0) | Jul-Oct net (vs X0) | limit fills | verdict |
|---|---|---|---|---|
| X0 market today | $22,038 | $6,945 | - | reference |
| Y1 limit at signal, 1 min, then market | $20,734 (-1,304) | $6,757 (-188) | 55% / 49% | worse both halves |
| Y2 same, 2 min | $20,560 (-1,478) | $6,424 (-521) | 68% / 71% | worse |
| Y3 same, 5 min | $20,701 (-1,337) | $6,637 (-308) | 79% / 80% | worse |
| Y4 limit +4 ticks, 2 min, then market | $20,281 (-1,757) | $6,340 (-605) | 70% / 75% | worse |
| Y5 limit +4 ticks, 5 min, then market | $20,413 (-1,625) | $6,501 (-444) | 82% / 82% | worse |
- Why: a limit only fills when price comes back, and it comes back on the LOSERS. The trades that run (winners) never fill and get chased at market later, worse than now. No variant lost a trade outright (target/stop rarely prints in 1-5 min), the whole loss is the chase.
- 2021-25: 5m bars only, a 1-5 min limit cannot be tested there (marked n/a, stays at X0).
- Enter on the bar close vs next open: not a variant. ATLAS fires on the CLOSED 5m bar, so the close is already the arrival price (= X0).
- Together with Nov 26 (capped limits X2-X5 all worse): **every limit-style entry loses. The only lever left is speed.**

## 3. Owner card
**Turn fast_entry ON after one Sim101 day** (it only wakes the poll on NinjaTrader's first tick, saves up to ~1.8 s; same decisions; engine/fast_entry --on / --off). Model value if it works: ATLAS funded +$21-25/mo, Builder 50K +$180-220 per 6 months, 2021-25 funded loss rate 4.5% -> 1.7%. Not provable on bars. Decide card id: fast-entry (already open).
Then: pull data/pc_days so the Sim day's send/ack/fill times land, and rerun fills (needs >= 10 fills; ATLAS had 2 more on Nov 30 02:10).
