# Execution quality lab (night-1215-execlab, owner directive section 10)

Paper and analysis only. Nothing live, no live file, no order. Tool: `tools/execlab.py` (re-runnable), tests `tests/test_execlab.py`
(48/48). Output: `research/night-1215/execlab/execlab.json` (per trade: ticks, seconds and $ only, no prices) and the aggregate
`tools/web_public/nq/execlab.json` (`--web`). Re-run: `python -X utf8 tools/execlab.py --feed <feed day-file folder> --web`.

What it measured: all **24 real trades** (Oct 28 to Dec 9, 38 micros, 5 accounts) in `trading/trades.json`. The intended price is the
PC's own model entry from its status posts (15 trades), otherwise the entry minute's 1m open. NQ1! is back-adjusted, so the bars
were un-adjusted with `data/NQ_rolls.json`. The un-adjusted Dec 9 open matched the PC's model price to 1 tick.

## The answer in $ (real micros, $0.50 a tick a micro, MFFU $1.90 a micro round trip)

| What | LIT (12 trades, 22 micros) | ATLAS (12 trades, 16 micros) |
|---|---|---|
| Entry vs intended, ticks: p50 / p90 / p95 | 0 / +6.7 / +8.1 | +6.5 / +19.6 / +24.5 |
| Extremes | -85 (better) .. +9.5 | -117 (better) .. +30 |
| **Normal minutes** (8 trades each): p50 / p90 | **+0.5 / +7.8 ticks** | **+13 / +23 ticks** |
| $ lost to entry slip beyond the backtest, normal minutes | **$9** | **$66** |
| Spike minutes (Dec 4 10:15, Dec 9 09:30 cash open) | 4 trades, **$134 better** | 4 trades, **$116 better** |
| Commission paid | $41.80 | $30.40 |

- **The brief is right about ATLAS and too harsh on LIT.** In normal minutes ATLAS fills a median 13 ticks (p90 23) worse than its
  intended price. That is $6.50 a micro, or about 12 ticks beyond the backtest's 1. LIT is about 0.5 tick, not 4.
- **In real $ it is small, because the real size is small.** ATLAS traded 16 micros over 12 trades (1.3 a trade), not 20.
  Entry slip cost **$75 in 6 weeks (about $50 a month)** across both bots in normal minutes, $66 of it ATLAS. At the assumed
  20 micros it would have been about $130 a trade.
- **Do not average the spike minutes in.** On 2 fast minutes our market orders filled 30 to 117 ticks *better* than the plan
  (the price ran our way before the fill). That luck is $250 and turns the 6-week total into "+$175 better than the backtest".
  That is noise, not an edge. It could have gone the other way.

## Counterfactual, the 24 trades ($ net, real micros)

| Scenario | All trades | Normal minutes only |
|---|---|---|
| Backtest execution (intended + 1 tick) | +$1,688 | +$2,167 |
| **Observed live entries** (exits as booked) | **+$1,863** | **+$2,092** |
| Fast entry ~0.85 s (diffusive model) | +$1,768 | +$2,132 (**+$40 vs observed**) |
| Fast entry, bad case (keeps 80% of slip) | +$1,828 | +$2,107 (+$15) |
| Stressed (p90 entry + stops 4 ticks or the minute's extreme) | **+$1,289** | +$1,952 |

- **Fast entry** is worth about **$40 in 6 weeks in normal minutes (about $25-30 a month) at today's sizes**. On the spike minutes it
  would have given back $135 of luck. The idea is right (less ATLAS slip), but the money is small. This matches the Dec 2 study
  ($10-20 a month). It is not proven: no tick data.
- **Stressed** costs **$574** over 6 weeks against observed. Most of it is the Dec 9 09:30 cash-open stop (next section).

## Stops: the one real unknown

- 14 stop exits. 11 had a calm stop minute (the bar went 0-7 ticks past the stop, p50 4).
- **3 (Dec 9 09:30, all three LIT/ATLAS accounts) were stopped in the entry minute itself, a 108-pt cash-open spike. The bar went
  87 ticks past the stop.** A stop-market there could have filled up to **$43.50 a micro** past the stop ($130 on those 3 micros).
- **No real exit fill reaches the cloud.** The ledger books every stop and target at the model's price: the same $ is copied to every
  account (Dec 9 03:05: -$120.39 on 4 accounts with 4 different fills). So exit and stop slippage are **not measured**, only bounded.

## Delays (distributions)

| Step | What we have | p50 / p90 / max |
|---|---|---|
| Bar close to fill written (ledger, upper bound on send + fill) | 5 fills (Nov) | 4.0 / 4.6 / 5 s |
| PC's own audit, latency median | feed `fq` | 4.0 s |
| Bar close to the loop's first look (only when late, >45 s) | 10 holds on Dec 14 | 62 / 112 / **231 s** |
| Signal to order, order to ack, ack to fill | **none** | not in the cloud |

Partial fills: none seen, but the field never reaches the cloud. Rejections and no-fills: 1 (rapid3, entry not filled in 5 s, cancel
sent; that slot was removed Dec 13).

## Timestamps missing today (for CHRONOS / HERMES)

These are needed per order, entry AND exit, in the PC's post or a pulled day file:

1. `decision_t`: when the bot finished deciding. Today only the BAR time (`signal_t` = `entry_t`) exists.
2. `first_check_s`: bar close to the loop's first look, on every bar. Today it is only the text of LATE holds (`ab.h`).
3. `send_t`, `ack_t`, `fill_t` per account leg. They exist in `fills.jsonl` (engine/datapipe FILL_FIELDS) but only in PC day folders.
   The `data` branch is gone and `pc-data` has not arrived, so the cloud has none since Nov 24.
4. `exch_fill_t`: the exchange's own fill time. Today it is only NinjaTrader file mtimes.
5. `quote_at_send`: bid / ask when the order left (LE_TickRec ticks never pulled).
6. `exit_send_t`, `exit_fill_px`, `exit_fill_t`: real stop / target / close fills. CLOSEPOSITION has no price at all.
7. `filled_qty` vs planned (partials). Feed `fq.fc` exists but is cut to 0 rows in all 80 posts.
8. `reject_reason` per order. Feed `op` keeps only the newest one.
9. `commission_usd` per fill. The ledger books a model $2.40 a micro; MFFU's real fee is $1.90.
10. `acct_pnl_usd`: each account's own $ for the trade (balance delta). Today the booked $ is the model's.

## Also found

- **trades.json is missing real trades.** The Dec 2 fast-entry study saw 50K eval fills on Nov 30 02:10 and Dec 1 03:00, and a Rapid fill
  on Nov 27 10:10. None of them is in `trading/trades.json` (z50k shows 7 trades). The Trading page and any live-vs-backtest check
  under-count.
- **The PC's own execution audit is nearly blind.** Feed `fq.ex` covers 2 trades since Oct 19 (slip -$1.50), while 24 trades happened.
- The `at` block's ATLAS-slot entry is not a price (its stop is on the wrong side). The tool ignores it and uses the other accounts'
  model price for the same signal.

## Honest limits

24 trades in 6 weeks, 1m bars only, no tick data, no exit fills. The fast-entry gain is a model (sqrt of the delay ratio), not a
measurement. Re-run the tool when `data/pc_days/*/fills.jsonl.gz` arrives: it fills in the real delays, the stop slips, partials and
rejections by itself.
