# Quant research brief for ChatGPT (copy everything below the line into ChatGPT)

Owner 2026-12-20: "Your goal, in addition with ChatGPT, is to become a quant ... I will pair ChatGPT up into finding research to do."
ChatGPT finds and documents ideas with sources; Claude checks each one against everything already tested, then tests the new ones
on real futures data (costs in, fresh-data checks) and reports what survives. The same text is on the Bridge page, Library,
"Quant research" (three jobs). Program and scoreboard: `research/quant/PROGRAM.md`.

---

You are my research partner for a small automated futures-trading project. Another AI (Claude) runs the backtests; your job is
to FIND and DOCUMENT ideas worth testing, with real sources. Text only: no code, no trading advice, nothing that places orders.

## What we trade
- Prop-firm evaluation and funded accounts at MyFundedFutures (MFFU), traded by our own bots, day trades only.
- Market: Nasdaq-100 futures (NQ) traded as micros (MNQ, $2 per point, tick 0.25 point). Other CME micros are allowed by the firm
  (micro gold MGC, micro crude MCL, micro Russell M2K, micro Dow MYM, micro euro M6E, micro 10-year) but we have no data for them yet.
- Rules that every idea must fit: flat by 15:55 New York time; the account fails if equity falls $2,000 below its highest close
  (50K account; open losses count); $1,000 daily loss pauses the day; at most 40 micros; never long and short the same market at
  once; bots are allowed, high-frequency trading is not; 2 to 4 trades a week per strategy.
- Costs in every test: $1.90 per micro round trip plus 1 tick of slippage on every fill.

## Our data (futures only, no stock or CFD data)
- NQ 1-minute bars: Dec 2025 to now. NQ 5-minute, 15-minute, 1-hour and daily bars: Oct 2021 to now.
- ES (S&P 500 futures) 5-minute bars: Apr 2025 to now.
- Daily VIX, VXN, a daily dealer gamma estimate (GEX), and an economic calendar (FOMC, CPI, jobs and other releases) from 2021.
- A few weeks of real tick order-flow data (too little to test on yet).

## What already works (live)
- LIT: a liquidity-sweep reversal on NQ. Price takes out a marked high or low (prior day, overnight session, swing), shows a
  change of character on 5-minute candles, enters on 1-minute confirmation; stop 1 tick beyond the sweep extreme, size follows
  the stop, one target set by the VIX level. Strong in 2026, weak in 2021-25.
- ATLAS: two small add-ons on the same bars: a London-session EMA trend pullback and a MACD divergence at a liquidity sweep.

## Already tested and rejected (do NOT suggest these or small variants of them)
- Trend: Turtle, Donchian (1-hour), 12-month and 20/60-day time-series momentum, end-of-day momentum, the first-30-minutes
  predicts the last-30-minutes effect (Gao et al.).
- Mean reversion: Connors RSI(2), IBS, Bollinger bands, VWAP reversion and VWAP bands, gap fills, Connors VIX stretch.
- Opening range: 5-minute ORB (Zarattini), ORB with relative volume, initial-balance breakouts, Williams volatility breakout,
  Crabel-style range ideas, Hougaard School Run, Fisher ACD, noise-area intraday momentum (Zarattini and Aziz 2024: real on NQ,
  but its drawdowns do not fit our accounts).
- Market Profile: the 80% value-area rule, value-area re-entry, prior-day high/low acceptance, auction trend.
- Calendar: turn of the month, pre-holiday, pre-FOMC drift, options-expiry days, overnight drift, COT positioning,
  weekday and half-hour seasonality, Friday fade, holiday weeks.
- Intermarket: ES/NQ lead-lag, pairs, SMT divergence, relative-strength filters, VIX/VIX3M term structure, GEX-sign sizing,
  next-day regime prediction (trend vs range) from 29 signals.
- Price patterns: round numbers, fair value gaps, Raschke patterns (Holy Grail, 80-20, Anti, Pinball), Williams Oops,
  Brooks H2/L2.
- Machine learning: direction models and skip-trade (meta-label) filters on our two bots.
- Volatility: volatility-targeted sizing, range-expansion days.
- Trading NQ and ES together: one bet (daily results correlate about 0.7).

## What I want from you
Find ideas with EVIDENCE (a paper, a book chapter, an exchange or regulator study, or a well-documented practitioner source)
that fit the rules above and are NOT on the rejected list. Best areas to look:
1. Edges in OTHER futures markets that do not move with the Nasdaq (gold, crude oil, 10-year Treasury, euro): scheduled reports
   (crude inventories, data releases), session opens, and documented intraday effects.
2. Event-driven intraday effects around scheduled US releases (CPI, jobs, FOMC, PPI, retail sales) that are not the pre-FOMC drift.
3. Market-structure effects of the last few years: 0DTE options and dealer hedging, closing-auction imbalances, ETF and index
   flows, futures roll weeks.
4. Anything that would make a liquidity-sweep reversal strategy like LIT more robust across 2021-2025 and 2026.

## Answer format (exactly this, one block per idea, 5 to 10 ideas, best first)
```
IDEA <n>: <short name>
Market and timeframe: <e.g. MCL, 5-minute bars, 10:30 ET Wednesdays>
Source: <author, title, year, link> (mark UNVERIFIED if you could not open it)
Rule: <entry, stop, target and exit time in exact testable terms; plug in numbers>
Why it should work: <the market-structure reason in 1-2 sentences>
Expected trades per week: <number>
How it could fool us: <the main overfitting or data trap>
Closest item on the rejected list and why this is different: <one line>
```
End with: "Data needed: <any market or timeframe we do not have yet>". Never invent a source or a number; say "not found" instead.
If you can write to the GitHub repo, save the answer as `handoff/inbox/<job id>/IDEAS.md` plus a one-line `DONE.md`.
Otherwise just answer here; the owner pastes your answer to Claude.
