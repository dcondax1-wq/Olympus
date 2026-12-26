# k-index: S&P 500 and Nasdaq-100 markets against five years of NQ / ES moves. Rules written before the first run

Written 2026-12-26, before any price of the new block was scored. Only an API shape check (one settled page a series, fee fields) was read first.
Paper only. Futures numbers only from `data/*.csv`. Every Kalshi price is a real ask (YES ask, or 1 - YES bid for NO), fee in, never the middle.

## What was tried before and why this is not the same
- K1 (hourly above/below): one bell-type curve whose width was FITTED on 2026 Kalshi rows, basis from ONE last print. -5.7% NQ, -3.3% ES a dollar.
- C (daily ranges): curve centred on the market's own median, so only the width was tested.
- New here: (1) the move table comes only from futures bars BEFORE 2026-01-01 (NQ from Oct 2021, ES from Apr 2025, nothing fitted on Kalshi rows), so all of 2026 is
  unseen by the model; (2) the width depends on the clock, the last hour, the day so far and the fear index; the shape is the real standardised move, skew and tails kept;
  (3) level = future minus a basis measured over many earlier prints; (4) tails and middle judged apart; (5) range market against above/below market with the SAME settle
  value; (6) slow quotes after a futures move; (7) a block no lane has ever seen: settled Nov 14 to Dec 24 2026.

## Data blocks
| block | what | use |
|---|---|---|
| T (choose) | K1 hourly quotes Jan 2 to Jun 30 2026; C daily quotes to Jun 30 | pick |
| V (check) | the same files Jul 1 to Nov 9 | must agree. Older lanes already looked at it, so it is not clean |
| F (fresh) | hourly + daily, Nov 14 to Dec 24, fetched tonight | read once, for all variants together |

## Model
Sigma of log(close / now): exp of a linear fit (least squares on log |move|, moved to unit variance) on log rv last 60 min, log rv since 09:30 (or the last 3 h before it),
log usual rv of exactly this clock window over the last 20 sessions, log prior-day VXN / VIX. One fit per (decision clock, close clock). Shape: pooled standardised moves
of the same hours-to-close, both signs kept, smoothed with a small kernel. Basis: futures at the settle minute minus the published settle value, same contract only; the
rule (last print / median of last 7 / earlier days only) is picked by error on index prints alone, no market price involved.

## Bets
One contract a market a decision time, side with the larger model value. Bet when value - ask - fee(0.07 p (1-p)) >= threshold. Spread <= 10c, ask 2c to 98c.
Zones: middle = strike (or bucket centre) within 0.75 sigma of the level, tail = beyond.

| family | variants |
|---|---|
| A hourly above/below: 2 indexes x {55, 30, 10 min} x {3, 6, 10c} x {all, middle, tail} | 54 |
| B daily ranges: 2 indexes x {1, 2, 4, 6 h} x {3, 6, 10c} x {all, middle, tail} | 72 |
| C same settle value twice: range bucket against the two above/below strikes, and an above/below strike against the buckets above it; locked profit after both fees, 2 indexes x {60, 30, 10 min} | 6 |
| D does the model ADD to the price: logit(result) on logit(mid) and logit(model), fitted on T, bets from the blend at 2c and 4c; hourly and daily, 2 indexes | 8 |
| E price only, no model: buy NO where YES bid is 3 to 10c, buy YES where ask is 90 to 97c; hourly at 30 min, daily at 2 h and 6 h, 2 indexes | 12 |
| F slow quotes: hourly, any minute 60 to 5, future moved >= {0.05, 0.10}% in the last 2 minutes and the model says >= {4, 8}c, paid at the ask ONE MINUTE LATER; 2 indexes | 8 |
Total 160. Anything added later is listed as "added after seeing data" and counted.

## What counts as an edge
1. T: at least 40 bets on 20 days and profit a dollar above zero. 2. V: above zero. 3. F: above zero with at least 20 bets.
4. T+V+F days redrawn (whole days, 10,000): lower 95% end above zero, AND the best t of 160 beats the 95% point of the best t when results are drawn from the market's own
middle price (luck of 160 tries). 5. Placebo: the same rule with the futures move table of a random other day (level kept) must be clearly worse.
Fail any = no edge, said plainly. Then: markets a week, cents a contract, contracts on offer, worst streak, what kills it.

## Amendment 1, 2026-12-26 17:22 ET: after the T and V blocks were read, before any fresh row was scored
- Changes made while building, before any Kalshi price was scored: the width is fitted on log realised variance of the window (not log |move|, too noisy) and the ES fit is
  pulled towards the Nasdaq weights (nine months of data only). Basis rule picked on index prints: ES last print (0.9 pt), NQ median of 7 (4.4 pt). Half days (13:00 close) left out of the 16:00 clocks.
- **Fault found in the older data (lane C):** before Sep 2026 the daily file kept only strikes within 1.4% of the CLOSE, a choice made with the result. It makes far YES
  buckets look like winners (YES 10 to 25c six to eight hours before: +1.6 to +2.5c before September, -1.5 to -4.1c in the full files after). Daily rows before Sep 1 are only used for strikes within
  0.5% of the level; what is left is still tilted, so daily T results are weak evidence and the fresh block decides.
- Families C needs both series at the same minute: only the fresh block has that.
- **G, added after seeing T and V (12 more variants, 172 in all):** buy the favourite bucket of the daily range, YES ask 45 to 80c, 2 / 3 / 4 h before the close, 2 indexes; with and without "the model gives
  at least the ask". Seen so far: mostly positive, thin counts (results.json holds each half). The fresh block is its only honest test.
- F fresh hourly strikes: a fixed grid (5 points S&P, 20 points Nasdaq) around the futures level one hour before the close, never around the result.

## Amendment 2, 2026-12-26 17:56 ET: a fault in my own level, found after the first read of part of the fresh block
The S&P level leaned on the LAST print and the Nasdaq level on the last 7, both with the 16:00 value in them. That value holds the closing auction (noise 2.4 points S&P, 8 points Nasdaq, three times
the other hours). New rule, picked on index prints alone (no Kalshi price): median of the last 7 prints that are not 16:00 ones, and the 16:00 noise is added to the width of 16:00 settles.
Everything is run again; the first run stays in `verdict_before_fix.json` (repeat: BASIS1=1) and all its variants count: 172 more, 344 looks in all. The luck line is raised to the 97.5% point for the two runs.
Also found: Nasdaq settle of Dec 8 2026 16:00 is the same number as Dec 7 16:00 and 0.9% under the futures level (`settle_check.py`). It is what was paid, so it stays in.

## Amendment 3, 2026-12-26 18:00 ET: one lead frozen, tested only on settle hours not fetched yet
After amendment 2 one family F cell stands out: S&P hourly, S&P future moved at least 0.05% in the last 5 minutes, model value at least 8c over the ask with the move, paid at the ask one minute
later: +12.8c on 80 bets, 43 days. Reasons to doubt it: 16 of the 23 fresh bets are ONE settle (Nov 20 16:00), 4c and 12c thresholds show nothing, Nasdaq shows nothing, about 400 looks.
Frozen as it is. The rest of tonight's requests go to S&P hourly markets alone (17 strikes, 3 settle hours a request, days in random order). Its verdict = only the settle hours that were not on disk at
18:00 (`data/seen_before_amendment3.json` lists the ones that were), one bet a market. Pass = above zero after fees there AND the lower 95% end above zero on everything without Nov 20.
