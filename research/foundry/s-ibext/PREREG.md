# s-ibext PREREG (foundry wave 4, lane s-ibext, night 12-23). Written BEFORE any run of this lane.

Research only. Nothing here changes a bot, a model file or an account.

## Source (fixed, not re-fit)
- Setup = **IB_EXT exactly as `night-1223-d-playbook` defined it** (`research/discretion/d-playbook/run.py`, PREREG 4287fdea,
  commit d63a40a5): Dalton / Steidlmayer initial-balance range extension, mechanical version.
- Filter 1 (the playbook's best cell, `gapdir = with`): trade only in the direction of the opening gap.
- Filter 2 (the playbook's worst cell, `news = news`, PF 0.65 / 0.78): skip high-impact news days. Decided now, the only filter added.
- Checked first: TESTED_AND_REJECTED has IB breakout / IB extension unfiltered (popular-classic 11-23, edge-hunt A 11-22,
  regime-trend IBX x "big gap" 12-15 = gap SIZE gate on 2024+, not direction; foundry auction IBN narrow-IB 12-21). None tested
  "IB extension only in the gap's direction, no news days" on 2021-25 + 2026. Not a re-run.

## Rules (all values copied from d-playbook; none chosen here)
- Data: NQ 5m futures (data/NQ_5m.csv via tools/quant/harness.py), back-adjusted, roll seams respected.
- Day needs a 09:30 first RTH bar and >= 12 bars before 10:30 ET; ADR20 = mean RTH range of the prior 20 days; prior RTH close.
- IB = 09:30-10:30 high / low (bars 0..11). IB mid = (IBH + IBL) / 2.
- Gap = (RTH open - prior RTH close) / ADR20. |gap| < 0.10 = no gap = no trade. Gap up (>= +0.10) -> longs only;
  gap down (<= -0.10) -> shorts only.
- News day = a date with an `impact == high` row in data/news/events.csv (FOMC, CPI, NFP ...; scheduled, known before the open) -> no trade.
- Signal: the first 5m bar from 10:30 whose bar starts at or before 15:00 and CLOSES beyond the IB in the gap's direction
  (long: close > IBH; short: close < IBL). One trade a day at most.
- Entry: market at the open of the next 5m bar. Stop = IB mid. Target = signal close +/- 2 x (signal close - IB mid) (2R).
  Flat at 15:55 ET if neither is hit.
- Costs: $1.90 per micro round trip + 1 tick slippage on every fill (harness).

## Sizing (all three reported; the verdict uses $250 risk, the wave standard)
- **$250 risk**: micros = floor(250 / (|signal close - IB mid| x $2)), min 1, max 40 (playbook cap).
- **Fixed 1 MNQ** and **fixed 2 MNQ**. If the verdict would differ by sizing, say so.

## Gauntlet (WAVE_BRIEF + WAVE2_BRIEF, decided now)
- Periods = H.PERIODS: 2021-10..2025-12, 2026H1, 2026 Jul1-Oct16, FRESH Oct17-Dec17 (+ 12-18..12-22 shown, not judged).
- Placebo: H.placebo, 300 runs each, random side AND random time (same time of day, +-20 days).
- Deflated Sharpe (daily P&L, zero days in) with **n_variants = 315** = d-playbook's 300 cells + this lane's 15
  (5 signal sets x 3 sizings).
- ES: the same rules on ES 5m (data starts 2025-04-14, so "ES 2021-25" = Apr-Dec 2025) + ES 2026 shown.
- Neighbours (sensitivity only, never selection): gap threshold 0.05 / 0.15 ADR, target 1.5R / 2.5R. All four must be
  net > 0 on 2021-25 (stricter than "both").
- Month share: no single calendar month > 40% of total net (2021-10..2026-12-17).
- STRONG / WATCH / FAIL exactly as WAVE2_BRIEF.
- Prop: research/foundry/s-prop/mffu_sim.py (night-1223-s-prop, copied unchanged into this folder) with the s-prop bootstrap
  (5-day blocks, 4000 paths, 60 eval days, 126 funded days, seed 7): Builder 50K, Builder 25K, Rapid 25K and a funded 25K,
  pass odds, days to pass, first-payout odds and days, blow-up before first payout, owner $/month, EV per eval at the owner's
  prices. Pools: MAIN (2021-10..2026-12) and RECENT (2026 only). Sizing in the sim: s-prop's (B50 $500, others $250 risk) and
  fixed 1 / 2 MNQ. MAE per trade from 5m bars.
- Correlation with live LIT / ATLAS days: H.corr_with_current.
- Holding: intraday only, flat 15:55 -> prop_note "fits every MFFU account".
