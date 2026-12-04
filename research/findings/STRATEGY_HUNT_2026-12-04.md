# Strategy hunt 2026-12-04: one ranking (paper/research only, nothing live changed)
All per 1 MNQ, costs in. Periods: 2021-23 / 2024-25 / H1 2026 / H2 2026 where known. Detail: cloud scratchpad strat/<lane>/REPORT.md (not in repo; summaries below are complete).

| rank | idea | trades/wk | PF | $/month per micro | max DD | periods | verdict |
|---|---|---|---|---|---|---|---|
| 1 | Drive-T S3 (NY 09:30-10:00 drive, skip reversed/retraced >35%, BE +1R, 1 pyramid) | 1.8 | 1.50 | $422 ($681 with 2x on >=0.3 ATR, DD -$5.1k) | -$2.3k | PF 1.52/1.44/1.64/1.45 | SURVIVOR, shadow only. Stack chosen after seeing all periods (optimistic); drop-top-20 PF 1.04; placebo 0/300 |
| 2 | Drive-T base (same, no skip/BE/pyramid) | 2.3 | 1.28 | $330 | -$3.1k | 1.28/1.28/1.34/1.93 | SURVIVOR, shadow only; placebo p .009 |
| 3 | 1h NR7 squeeze trend-on, within 3h of session open | 5 | 1.30 | $801 (2026) | n/a | PF 1.30/1.39/1.22; positive every year 2021-26 | LEAD: top3 trades = 2026 net, holds ~10h, blocked 59% by LIT/ATLAS |
| 4 | All-day stack (Asia+London+NY legs) | 4.3 | 1.47 | $811 | -$4.0k | in-sample picks | LEAD: 45-49% blocked by LIT/ATLAS, lowers combined PF |
| 5 | Session-open ATR breakout (18:00/03:00/09:30) | 6 | 1.13-1.52 | $1,449-1,784 (2026) / $90-280 (2021-25) | n/a | fragile | FRAGILE: top5 trades = 90-94% of 2026 net; 2021-25 only +0.056R/trade; Asia leg best (PF 2.5) |
| 6 | ER60 regime VWAP fade/follow | 5-7 | 1.13-1.29 | $252-876 | n/a | 2022 carries 2021-25 | WEAK: +$200/mo to LIT+ATLAS, within MC noise |
| 7 | Asia 18:00 drive follow | n/a | 1.25 | $222 | n/a | fails 2021-23 (0.91) | shadow only |
| 8 | London break beyond prior-day extreme | n/a | n/a | +0.10..+0.29R | n/a | consistent, picked in-sample | LEAD |
| - | ORB60 opp-stop, 30min->last hour | n/a | 1.17 / 1.19 | n/a / $84 | n/a | all 4 periods >=1.1 | weak |

Closed (do not redo): generic sweep+reclaim (-0.10R/trade), small-stop 1m/5m scalps (costs), calendar/seasonal (470 hyps; leads: pre-CPI drift, DIX direction), Bollinger/RSI2/IBS/gap fade/Donchian, ES versions (PF 0.74-1.05), ORB failure, prior-day level, VWAP pullback/bands, vol regime, gap-and-go, equal H/L, EMA pullback, news-day, hourly seasonality, London/11:00/last-hour drives, re-entry, stop-and-reverse, limit-pullback entries. Price-feature day-type prediction: 220 cells, 0 pass.

LIT/ATLAS anatomy: 10,063 cells, nothing beats shuffle null. LIT loses slowly (71% never +0.5R, median stop 55 min); ATLAS fast (18.5% die <15 min); LIT target hits 12% of trades = 88% of win $. Leads only: ATLAS entries 05-08 ET (-$68/trade, p .054), ATLAS skip low VXN.

Sizing (Builder 50K, chosen on 2022-24, checked 2025-26): bigger fixed size goes negative 2025-26 and blows funded accounts 0.2 -> 4.9/yr. Eval 4 micros flat (~25 sessions to fund vs 84-125); funded floor(0.25 x room / stop$) = 1-2 micros, $53-57/mo, 0% blow. Not an eval pass accelerator; Drive-T collides with LIT/ATLAS 31% of the time (own account, skip opposite overlaps).

Order flow (53 tick days): stacked-imbalance bars in the first-30 drive predict continuation, rho +0.46 p .002, n=43 = LEAD (worth ~$100-300/mo per micro on Drive-T if confirmed). PC has ~313 days; needs `python -X utf8 -m engine.ofgitpush --signin`.

Next 3 angles: (1) confirm the order-flow stacked-imbalance lead on the PC's 313 days; (2) other futures (CL/GC/6E/RTY 1h exports, harness strat/multimarket); (3) forward paper-shadow results (strat/shadow) on Drive-T S3 / NR7 / London break.
Decide card: paper-shadow Drive-T S3 on its own account (4 micros eval, 1-2 funded). Never live without owner yes.
