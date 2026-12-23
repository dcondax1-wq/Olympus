# Strategy Foundry wave 2 (night 12-22): the brief

Owner 2026-12-21 22:45 ET: "I don't really care about like that has to trade certain amounts. If it's profitable, it's profitable.
... Launch a giant strategy search with the current data you have ... Find stuff that works, that traders use, that clearly will make money."

Read `research/foundry/WAVE_BRIEF.md` first: EVERYTHING there applies (research only, futures data only, non-tuned, PREREG committed
before any run, neighbours for sensitivity only, costs in, variant count, output schema, report) EXCEPT these changes:

## What changed for wave 2
1. **No trade-count rule.** Any number of trades a week is fine. Show trades/week; it never fails a strategy.
2. **Any holding time.** Intraday, overnight or multi-day are all allowed. Say plainly whether a strategy holds overnight or over a
   weekend, and check `docs/ACCOUNT_RULES.md` (source `research/lit/mffu_rules.json`) for what an MFFU account allows; put the answer in
   `prop_note` ("fits every MFFU account" / "needs overnight holds: <which accounts allow it>").
3. **Two winning tiers** (the foundry re-checks both from your numbers; your label is shown next to ours, never trusted):
   - **STRONG** = every gauntlet rule of WAVE_BRIEF.md (all periods net > 0 and PF >= 1.15, placebo side AND time p < 0.05, deflated
     Sharpe >= 0.95, ES net > 0 over 2021-25, both neighbours net > 0, no month > 40% of profit, prop numbers shown) minus the trade count.
     This is what "clearly will make money" means; only STRONG ever becomes a yes/no card for live money.
   - **WATCH** = net > 0 in every period, PF >= 1.10 over 2021-25 and over 2026 combined, a raw placebo p < 0.10 (side or time), both
     neighbours net > 0. WATCH goes to forward paper tracking (research/foundry/forward), never to live money.
   - anything else = FAIL (a dated line in docs/TESTED_AND_REJECTED.md, as before).
4. **$ in every row:** $/month at $250 risk a trade (size follows the stop), max drawdown $, 50K / 25K eval pass odds and days at the
   owner's real prices (Builder 50K $91.80, 25K $63 / $43; Rapid 25K $97.20), correlation with live LIT / ATLAS days.
5. Data you have NOW (no waiting for the PC): NQ / ES 5m, 15m, 1h, 1d 2021-10 -> 2026-12 in data/; NQ 1m from 2025-12-28; VIX / VXN
   daily; data/GEX_1d.csv (dealer gamma, daily). tools/quant/harness.py (read its docstring; do NOT edit it; copy what you need into
   your folder if you need a daily / multi-day simulator, same costs: $1.90 a micro round trip + 1 tick slippage every fill).

## The lanes (one cloud session each, branch night-1222-<lane>, folder research/foundry/<lane>/)
| lane | family | start from (named public sources) |
|---|---|---|
| s-momentum | intraday momentum + dealer gamma | Gao, Han, Li, Zhou 2018 "Market intraday momentum" (first 30 min -> last 30 min); Baltussen, Da, Lammers, Martens 2021 (hedging demand / gamma); GEX sign as the regime |
| s-volbreak | volatility breakouts | Toby Crabel NR4 / NR7 / ID-NR4 (Day Trading with Short Term Price Patterns); Larry Williams volatility breakout (open +/- k x prior range); Keltner / ATR channel breakout |
| s-vwap | VWAP family | VWAP pullback in a trend day; VWAP +/- 2 sigma band reversion; anchored VWAP from the prior day high / low and the overnight extremes (Brian Shannon "Maximum Trading Gains with Anchored VWAP") |
| s-trend | systematic trend (CTA) | Turtle / Donchian 20 / 55 (Faith, "Way of the Turtle"); Clenow "Following the Trend" (50/100 MA + ATR stop); Supertrend; on 1h / 4h / daily |
| s-dailyrev | daily mean reversion | Connors & Alvarez RSI(2), Double 7s, 3-day low ("Short Term Trading Strategies That Work"); IBS (internal bar strength, Pagonidis) |
| s-calendar2 | calendar effects not in wave 1 | turn of the month (Lakonishok & Smidt 1988); pre-holiday; overnight drift (close -> open); pre-FOMC drift (Lucca & Moench 2015); OPEX week; check research/foundry/calendar first, never repeat |
| s-atlasx | ATLAS's proven members, more sessions / ES | the exact member rules of live ATLAS (engine/second.py, engine/account_b.py: ema_lon_vix, macd_sweep, sr_nyreclaim; READ ONLY, copy the logic) run in the Asia and NY PM sessions and on ES, same parameters, nothing re-fit; check docs/TESTED_AND_REJECTED.md for 'atlasmore' and ATLAS-on-ES first |
| s-volume | volume / Wyckoff / VSA from bars | Tom Williams "Master the Markets" (no demand / no supply, climax bars); Wyckoff spring / upthrust; volume-spike breakout; check the 2026 1m volume-at-price as a second look |
| s-ml | walk-forward machine learning | gradient boosting or logistic regression on pre-registered features (returns, range, time of day, VIX, GEX, ES-NQ spread), purged walk-forward with an embargo (Lopez de Prado, "Advances in Financial Machine Learning"), threshold chosen on training folds only; plus meta-labeling of ATLAS's own signals (take / skip) |
| s-book | a portfolio of the wave-1 near-misses | research/foundry/leaderboard.json misses: choose members by a rule written in PREREG using 2021-25 numbers ONLY, equal risk, then judge the whole book on 2026 H1, 2026 Jul-Oct and fresh Oct 17-Dec 17; also the book + live ATLAS together |

## Done = pushed + reported
Push only to your branch. Report with send_message to session_0157vZy9yroQd2RyVxNCbDwo: branch + last commit, PREREG hash,
variants, STRONG / WATCH / FAIL counts, every STRONG and WATCH row with its numbers ($/month, PF, max DD, trades/week, pass odds,
prop_note), the 3 closest FAILs and why. Short and plain.

## Gate update 2026-12-23 (s-gatecheck, night-1223-s-gatecheck 1d262ca3): report CG-1 as the main verdict
The old gauntlet passed 0% of 18,036 planted-edge strategies, even true PF 1.50 at 10 trades/wk (placebo + Holm can never go below
p 0.62 with 200 shuffles over 125 strategies; DSR at n=1405 needs Sharpe ~2.2). From now on every lane reports CG-1 as its verdict
(and the old STRONG/WATCH only for reference). CG-1 = all six: (1) net > 0 in 2021-25, 2026 H1 and Jul1-Oct16, and over all of 2026
(FRESH shown, not judged alone); (2) raw placebo side p <= 0.05 AND time p <= 0.05; (3) DSR with n=1 >= 0.95; (4) ES net > 0 over
all ES data; (5) both neighbours net > 0 in 2021-25; (6) best month <= 40% of net. False-pass rate on random entries ~0.7% (about
1 lucky pass per 128-strategy wave), so a CG-1 pass = forward paper + red team, never live. Live money still needs CLAUDE.md's proof.
