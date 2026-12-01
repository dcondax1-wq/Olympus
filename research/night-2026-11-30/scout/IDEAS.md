# Scout lane: 12 testable NQ intraday ideas from famous traders (2026-12-01 night)

PAPER RESEARCH ONLY. Nothing here was run for P&L. These are rule sets for the factory / lane coders to pre-register and test.
Read first: `docs/TESTED_AND_REJECTED.md` (all 262 lines) and `.claude/skills/strategy-test/SKILL.md`.

## How the list was cut
- About 60 famous ideas were checked against TESTED_AND_REJECTED.md. Already rejected, NOT on this list: ORB 5/15/30 with a 2R target,
  ORB-15 gated on high ATR, IB break / fade / break-retest, VWAP 2SD fade, VWAP pullback, VWAP reclaim, Connors RSI(2), Donchian /
  Turtle, Turtle Soup, NR7 / NR4 / NR7-ID, Bollinger / Keltner / TTM squeeze, Crabel stretch (positive but failed Holm), gap fill /
  gap-and-go / Monday gap, 9/21 EMA pullback, last-30-min momentum (Gao), Turnaround Tuesday, every ICT model (Silver Bullet, Judas,
  PO3, 2022, OTE, Unicorn, SMT, macros, killzones, IPDA), Market Profile 80% rule / VAH-VAL fades / value-area re-entry / POC touch /
  LVN rejection / single prints / poor highs, Dalton open types via opening drive and failed-IB, Wyckoff spring, Camarilla / floor
  pivots, TD Sequential, round numbers, RSI / MACD divergence, the Zarattini noise area (real but not a prop strategy), news / FOMC
  playbooks, month-end, turn of month, day-of-week, overnight drift, NQ/ES divergence, daily-bias machines, setup grades,
  breakeven / partials / trails / time stops, daily stops and loss pauses.
- The idea mill already scored generic triggers (inside-bar break, volume spike, EMA cross, RSI(14) extremes, displacement candle,
  FVG retest, 3-bar reversal, exhaustion bar, ATR-band break, opening drive, prior-day / week / month sweeps and breaks).
- What is left and still has a published track record: Raschke's Street Smarts setups (Momentum Pinball, Holy Grail, 80-20, Anti),
  Larry Williams (volatility breakout, Oops), Fisher's ACD with the pivot range, Hougaard's 4th-bar breakout, the Zarattini/Aziz
  5-minute ORB with a relative-volume gate and a hold-to-close exit, Connors/Alvarez VIX stretch, Al Brooks's second entry, and the
  Valentini auction-market "trend model" (continuation out of balance, the side that was NOT tested).
- Honest prior: the last month rejected ~60 textbook ideas, so expect most of these 12 to fail too. Each one below either has a
  NEW angle against a near relative (stated) or is not in the list at all. The ranking is my best guess of the chance to pass.

## Day-level trigger rates measured tonight (frequency only, no P&L; `freq_check.py`, NQ 5m RTH, 2021-11..2026-11-27)
| condition | 2021-25 /wk | 2026 H1 /wk | 2026 Jul-Nov /wk |
|---|---|---|---|
| LBR/RSI(3) of the 2-day change < 30 or > 70 (Pinball day) | 1.92 | 1.67 | 2.07 |
| ...and price breaks the first-hour range that day in the signal direction | 58% of signal days | | |
| RTH open outside prior RTH range by >= 0.1 x ATR14 (Oops setup) | 1.46 | 1.59 | 1.92 |
| ...and price trades back to the prior extreme (Oops trigger) | 0.88 | 0.89 | 0.82 |
| prior RTH day was an 80-20 day (open/close in opposite 20%) | 1.25 | 1.06 | 0.96 |
| RTH open +- 0.6 x prior RTH range touched (Williams breakout) | 3.28 | 3.33 | 3.22 |
| VIX >= 5% above its 10-day SMA for 3+ closes (Connors stretch) | 0.63 | 0.33 | 0.48 |
| VIX up >= 15% on the day | 0.20 | 0.20 | 0.24 |
| narrow central pivot range (< 20-day 25th pct) | 1.37 | 1.26 | 1.49 |
| first 5m RTH bar volume / 14-day avg: median 0.99, 80th pct 1.18, 90th 1.28 | | | |
Medians: first 5m RTH range 52 / 92 / 106 pts; daily ATR14 250 / 381 / 422 pts (2026 is ~1.6x 2021-25: stops in points must scale
with ATR, never fixed points).

## Common rules for all 12 (factory contract, `research/factory/SPEC.md`)
- NQ 5m bars (`data/NQ_5m.csv`, 2021-10-18 ->), RTH = 09:30-16:00 ET, `flat_by` 15:55. 15m bars = aggregate the day's 5m bars
  inside `signals()` using only bars <= i. ATR_d = `context["atr_d"]` (prior sessions only). Prior RTH H/L/C = `context["prev"]`.
- Decide on a 5m CLOSE (bar i), enter at the next bar's open (market, 1 tick slip) unless a limit is stated. Stops are 1 tick beyond
  the stated structural extreme; size follows the stop ($250-500 risk; skip if 1 micro risks more than the cap).
- Costs: factory defaults ($1.90/micro RT, stop / time exit 2 ticks, target fills 1 tick through) + a stress run at +1 tick a side.
- Splits: PICK 2026 Jan-Jun, CHECK 2026 Jul-Nov, REF 2021-11..2025-12. Placebo (direction flips), Holm across the batch, max 6
  pre-registered variants each (fewer is better), portfolio add test vs LIT + ATLAS.
- Pass bar (owner): better than zero / baseline in BOTH 2026 halves, not losing on 2021-25, 2-4 trades a week (or adds to
  LIT + ATLAS without lowering eval pass rates).

---

## 1. Williams volatility breakout from the RTH open (hold to the close)
- **Source:** Larry Williams (volatility breakout; used in his 1987 Robbins Cup run; *Long-Term Secrets to Short-Term Trading*);
  K = 0.5-0.6 of the prior range from the open is the classic setting.
- **Near relative:** Crabel stretch (popular-classic 2026-11-23) was the ONLY textbook rule positive in H1 / H2 / 2021-25 ($603 / $147 /
  $406 a month) but failed Holm and ES H2. New angle: the band is a share of the PRIOR DAY'S FULL RTH RANGE (not the 10-day
  open-to-extreme stretch), first touch only, held to 15:55 (trend-day capture), structural stop at the open.
- **Rules:** upper = RTH open + k x prior RTH range, lower = open - k x range. Window 09:35-12:00. Long on the first 5m close >= upper
  (short on the first close <= lower); only the first side that triggers, max 1 trade a day. Stop: 1 tick beyond the RTH open
  (variant: 1 tick beyond the day's opposite extreme so far). Target: none, exit 15:55 (variant: 3R).
- **Variants (6):** k in {0.35, 0.5, 0.6} x exit {15:55, 3R}.
- **Expected:** ~2.5-3 trades a week. Corr with LIT should be low (LIT is a sweep-reversal).

## 2. Raschke Momentum Pinball (day-2 first-hour break)
- **Source:** Linda Raschke & Larry Connors, *Street Smarts* (1995); MQL5 article 2825 coding of it.
- **Near relative:** Connors RSI(2) (rejected) is a pullback-buy on 5m/15m or daily-overnight; Pinball is a different oscillator
  (RSI(3) of the 2-day change) and a DAY-2 FIRST-HOUR RANGE BREAK entry, intraday only. Not in the list.
- **Rules:** LBR/RSI = RSI(3) of (RTH close - RTH close two sessions back), computed on prior RTH closes only (context["daily"]).
  < 30 -> today is long-only; > 70 -> short-only. First-hour range = 09:30-10:30 high/low. Long: first 5m close above the first-hour
  high between 10:30 and 13:00 -> enter next open. Stop 1 tick below the first-hour low (variant: 1 tick below the first-hour midpoint,
  if that stop is wider than 0.15 x ATR_d). Exit 15:55 (Raschke holds overnight; MFFU cannot) or 2R. Mirror for shorts.
- **Variants (4):** threshold {30/70, 25/75} x exit {15:55, 2R}.
- **Expected:** ~1.1 trades a week (1.9 signal days x 58% break). Add-on stream, not a stand-alone eval passer.

## 3. Williams "Oops" (gap beyond yesterday's range, then back inside)
- **Source:** Larry Williams (Oops!, 1970s-80s; *Long-Term Secrets to Short-Term Trading*); community codings on TradingView / MQL5.
- **Near relative:** plain gap fade (rejected), G1 gap fade (paper lead: PF 1.14 / 1.34, 2021-25 placebo p 0.003, failed 2026 p 0.22),
  value_area_reentry (rejected). New angle: only gaps that open OUTSIDE the prior RTH range, entry only on the trade back THROUGH the
  prior extreme (the failed-gap proof), stop at the day's extreme, target the prior close.
- **Rules:** setup if RTH open < prior RTH low - g x ATR_d (long) or > prior RTH high + g x ATR_d (short). Window 09:30-11:30. Long: first 5m
  close >= prior RTH low + 1 tick -> enter next open. Stop 1 tick below the session low so far (RTH). Target the prior RTH close (gap
  fill), else 15:55 (variant: 2R). One trade a day.
- **Variants (4):** g in {0, 0.1} x target {prior close, 2R}.
- **Expected:** ~0.85 trades a week (measured). Add-on.

## 4. Zarattini/Aziz 5-minute ORB with relative volume and a hold-to-close exit
- **Source:** Zarattini & Aziz, "Can Day Trading Really Be Profitable?" (SSRN 4416622, 2023) and Zarattini, Barbon & Aziz, "A Profitable
  Day Trading Strategy for the U.S. Equity Market" (SFI 24-98, 2024: stocks in play = high relative volume, stop 10% of ATR).
  Independent replication (MQL5 blog 776235): on NQ +0.13R gross, ~0R net at 2.5 pts cost, but beats a random-direction bracket by
  +0.10-0.13R net (|t| >= 2): the first candle carries a direction signal about the size of the costs.
- **Near relative:** ORB 5/15/30 with a 2R target (lane A, rejected), orb_breakout factory card, EMPIRE ORB15 with an ATR gate
  (rejected; "the gate helps but not enough"). New angle, three parts the earlier tests lacked: (a) relative-volume gate (index
  "in play"), (b) stop floor = max(first-candle range, 0.10 x ATR_d) so costs fall to ~2-4% of R, (c) 10R / close exit, no 2R cap.
- **Rules:** first RTH 5m bar (09:30). Skip a doji (|close - open| < 0.1 x its range). Direction = the bar's colour. Gate: its volume >=
  r x mean of the same bar's volume over the prior 14 sessions. Enter at the 09:35 open. Stop 1 tick beyond the other side of the first
  bar, or entry -/+ 0.10 x ATR_d if that is wider. Target 10R, else 15:55. One trade a day.
- **Variants (4):** r in {1.0 (no gate), 1.15} x stop floor {off, 0.10 ATR_d}.
- **Expected:** ~1.2 trades a week with the 1.15 gate (top ~25% days), 5 a week ungated (too many: owner cap). Red flag: costs.

## 5. Raschke Holy Grail (first pullback to EMA20 after an ADX thrust), 15m
- **Source:** Raschke & Connors, *Street Smarts* (1995); Raschke interviews; codings in MQL5 article 24280.
- **Near relative:** 9/21 EMA pullback, VWAP pullback with trend, ATLAS ema_lon_vix. New angle: the ADX(14) > 30 thrust gate and
  FIRST pullback only (the trend must be strong before any pullback is bought), 15m frame. Not in the list.
- **Rules (15m bars built from 5m, RTH + 08:00-09:30 allowed):** ADX(14) > 30 and rising 2 bars, with a 20-bar high (low) made
  while ADX > 30 -> armed long (short). First 15m bar whose low <= EMA20 (high >= EMA20) after arming = touch bar. Long when a later
  5m close > touch-bar high within the next 2 15m bars. Stop 1 tick below the pullback low. Target the swing high that preceded the
  pullback (retest), variant 2R. Disarm when ADX < 20 or after one trade. Window 08:00-15:00, max 2 a day.
- **Variants (4):** ADX gate {30, 25} x target {prior swing high, 2R}.
- **Expected:** ~1.5-2.5 trades a week (to measure).

## 6. Al Brooks second entry (H2 / L2) with-trend pullback, 5m
- **Source:** Al Brooks, *Trading Price Action Trends* (2011) / *Reading Price Charts Bar by Bar*; "watch and wait for a High 2
  pullback in a bull trend"; entry 1 tick above the H2 signal bar, stop below the pullback low.
- **Near relative:** EMA / VWAP pullbacks (rejected), idea-mill 3-bar reversal. New angle: the TWO-LEG pullback count (the first
  attempt H1 is skipped; the second attempt is taken) plus a strong-close signal bar near EMA20. Not in the list.
- **Rules (5m RTH):** bull context: EMA20 rising over the last 6 bars and >= 15 of the last 20 closes above EMA20. Pullback starts at
  the first bar with a lower high. H1 = first later bar whose high > prior bar high; then another lower-high bar; H2 = the next bar
  whose high > prior bar high AND closes in its top third AND its low is within 0.3 x ATR5(14) of EMA20. Enter at the next open.
  Stop 1 tick below the pullback low. Target 2R (variant: the trend's high before the pullback). Window 09:40-15:00, max 2 a day.
  Abort the count if a close is > 0.5 x ATR5 below EMA20 (trend broken). Mirror for L2.
- **Variants (4):** context closes {15/20, 12/20} x target {2R, prior high}.
- **Expected:** ~2-4 trades a week (to measure).

## 7. Connors/Alvarez VIX stretch, day-2 intraday long
- **Source:** Connors & Alvarez, *Short Term Trading Strategies That Work* (2008): VIX >= 5% above its 10-day MA for 3+ days -> buy
  (SPY above 200-day; exit RSI(2) > 65, a multi-day hold).
- **Near relative:** VIX regime sizing / skips on LIT (rejected), VIX filters in the idea mill. A stand-alone VIX-panic long day-trade
  is not in the list. New angle: the panic signal from daily VIX, but an intraday-only entry (MFFU flat by 16:10).
- **Rules:** signal at the prior close: VIX close >= 1.05 x SMA10(VIX) for 3 consecutive closes (variant: VIX 1-day change >= +15%).
  Today: long only. Opening range 09:30-10:00. Long on the first 5m close above its high between 10:00 and 12:30. Stop 1 tick below the
  session low so far. Exit 15:55 (variant: 2R). Optional Connors filter: NQ prior close above its 200-day SMA (pre-registered both ways).
- **Variants (4):** signal {stretch3, jump15} x exit {15:55, 2R}.
- **Expected:** 0.3-0.6 trades a week (measured signal days 0.33-0.63). Too rare alone; only as a portfolio add-on.

## 8. Raschke 80-20 next-day failure
- **Source:** Raschke & Connors, *Street Smarts* (1995): day 1 opens in the top 20% of its range and closes in the bottom 20%; day 2
  trades 5-15 ticks below day 1's low, then a buy stop at day 1's low; stop near the day's low; trail.
- **Near relative:** prior-day high/low sweep (ICT PDH/PDL, turtle soup, idea mill: rejected) and LIT itself. New angle: ONLY after an
  80-20 trend day (exhaustion of a one-way day), which the sweep tests never conditioned on.
- **Rules:** prior RTH day: (open - low) / range <= 0.2 and (close - low) / range >= 0.8 = bull 80-20 -> today short setup; mirror for
  bear. Today 09:30-11:30: price must trade >= 0.03 x ATR_d beyond the prior RTH extreme (scaled from 5-15 ticks), then the first 5m
  close back inside the prior range -> enter next open. Stop 1 tick beyond today's extreme. Target the prior RTH midpoint (variant 2R).
  15:55 exit. One a day.
- **Variants (2):** target {prior midpoint, 2R}.
- **Expected:** ~0.3-0.5 trades a week. Add-on only; low prior (sweep family).

## 9. Fisher ACD with pivot-range bias and acceptance
- **Source:** Mark Fisher, *The Logical Trader* (2002): A-up / A-down = opening range +- an A value, trade ACCEPTANCE (held for about
  half the OR period), daily pivot range (= central pivot range) as the bias; failed A -> opposite C.
- **Near relative:** ORB family (rejected), ORB 2nd side after a failed break (E2, rejected). New angle: the acceptance time + the
  pivot-range side filter; and narrow-CPR days (Ochoa, *Secrets of a Pivot Boss*: narrow CPR -> trend day).
- **Rules:** OR = 09:30-09:45 (3 bars). A = 0.10 x ATR_d. Pivot range from prior RTH: P = (H+L+C)/3, M = (H+L)/2, band = [min(M, 2P-M),
  max(M, 2P-M)]. Long: two consecutive 5m closes >= OR high + A between 09:45 and 11:30 AND the second close is above the pivot band
  top -> enter next open. Stop 1 tick below the OR midpoint. Exit 15:55. Short mirror. One a day.
- **Variants (4):** A {0.10, 0.15} x CPR gate {any day, narrow CPR only (width < 20-day 25th pct)}.
- **Expected:** ~2 a week any day; ~0.5 on narrow-CPR days. Low-moderate prior (ORB family).

## 10. Hougaard Advanced School Run (4th 5m bar breakout)
- **Source:** Tom Hougaard, School Run / Advanced School Run Strategy (tradertom.com, DAX; the 4th 5-minute bar of the session,
  5th bar if the 4th is tiny); Hougaard adds to winners and cuts losers fast.
- **Near relative:** ORB 5/15/30 (rejected). New angle: the range is ONE bar after the opening noise (09:45-09:50), not the opening
  range, so stops are ~1/3 of an ORB30 stop; and the fallback bar rule.
- **Rules:** signal bar = 09:45-09:50 bar; if its range < 0.3 x the mean range of the first 3 RTH bars, use the 09:50-09:55 bar. From
  the bar after, first 5m close above its high + 1 tick -> long (below its low - 1 tick -> short), until 11:00. Stop 1 tick beyond
  the other side of the signal bar (floor 0.05 x ATR_d). Target 2R (variant 15:55 exit). One a day.
- **Variants (2):** exit {2R, 15:55}.
- **Expected:** ~4 a week (most days trigger) - above the owner's 2-4 band; a 3rd variant with the narrow-CPR gate from #9 brings it
  to ~1.3 if needed (pre-register it or don't run it).

## 11. Valentini auction-market TREND model (out of balance, continuation), bars + 1m
- **Source:** Fabio Valentini (NQ scalper; interviews summarised on briefread / recapio): location (market out of balance),
  validation (volume profile + aggression), execution; trend model in NY, target the previous balance; be wrong quickly.
- **Near relative:** his MEAN-REVERSION model = value_area_reentry / 80% rule / VAH-VAL fades (all rejected); LVN rejection
  (rejected); prior-day level break-retest limit (edge2, rejected). New angle: continuation AFTER ACCEPTANCE outside the prior value
  area, with an aggression filter, entering on the first pullback that holds the value-area edge.
- **Rules:** prior RTH 70% value area (VAH/VAL) from 5m volume-at-price (reuse `research/orderflow/of_lvn.py` profile code, prior
  day only). NY 09:30-12:00: acceptance = two consecutive 5m closes above VAH; the breakout bar's volume >= 1.5 x its 20-bar median.
  Then the first 5m bar whose low <= VAH + 0.25 x (highest high since acceptance - VAH) and closes back above VAH -> enter next open.
  Stop 1 tick below that pullback low (skip if below VAL). Target the prior RTH high if above entry by >= 1R, else 2R; 15:55 exit.
  Mirror below VAL. One a day. Tick version (POSEIDON, 2026-11 ticks only): require the pullback bar's delta >= 0 (forward paper only;
  51 tick days cannot be judged).
- **Variants (2):** volume gate {on, off}.
- **Expected:** ~1-1.5 a week. Low-moderate prior.

## 12. Raschke "Anti" (stochastic hook with the slow line), 15m
- **Source:** Raschke & Connors, *Street Smarts*; Raschke's stochastic 7 / %D 10 (smoothing 4) reading; exits within 2-4 bars.
- **Near relative:** RSI / MACD divergence (rejected, big losses), idea-mill RSI(14) extremes. New angle: with-trend %D slope plus a
  %K hook, short holding time. Not in the list.
- **Rules (15m from 5m, 08:00-15:00):** slow stochastic %K(7, smoothing 4), %D = SMA10(%K). Long setup: %D rose over the last 3 15m bars;
  %K fell for >= 2 bars toward %D (pullback) and the latest 15m bar's %K turns up -> enter on the next 5m close above that 15m bar's
  high. Stop 1 tick below that 15m bar's low. Exit after 4 15m bars (60 min) or 1.5R. Max 2 a day.
- **Variants (2):** exit {60 min, 1.5R}.
- **Expected:** ~3 a week. Lowest prior (oscillator family; short holds = high cost share).

---

## Ranking (my chance-to-pass guess, most likely first)
1 Williams breakout (closest cousin of the only textbook rule positive in all 3 spans) > 2 Momentum Pinball (new, two-day structure,
time-diversified) > 4 RVOL ORB5 (published direction signal ~ cost size; the cost floor is the fix) > 3 Oops (G1 gap-fade lead) >
5 Holy Grail > 6 Brooks H2 > 7 VIX stretch (rare) > 9 ACD > 10 Hougaard > 11 Valentini trend > 8 80-20 > 12 Anti.

## What discretionary pros do that a bot can copy (and what our tests already say)
| pro habit | who | status here |
|---|---|---|
| Only the A+ setup, skip B/C | Raschke, Valentini, Brooks | grades A+/A/B/C rejected 2026-11-28 (grades flip between halves) |
| Daily stop / stop after N losers | most prop desks | rejected for ATLAS / BLITZ (costs $; 2026-11-18, 11-27) |
| Be wrong quickly (BE fast, time stop) | Valentini, Brandt | rejected for LIT / ATLAS / BLITZ (kills 8R winners) |
| Add to winners | Hougaard, Valentini | LIT scale-in after BE = adopt-candidate, off until the Sim round trip |
| Risk ~0.5-1% a trade, never more | Brandt (60-100 bp) | matches room_f 0.4 sizing; bigger room rejected |
| Trade the session that fits the model (trend NY, mean-revert London) | Valentini | per-session windows tested; windows add money, keep them |
Conclusion: the management side is largely mined; new money has to come from new ENTRIES (above) or real tick order flow (forward only).

## Sources
- Raschke Holy Grail: https://www.mql5.com/en/articles/24280 , https://www.ebc.com/forex/holy-grail-trading-setup
- Raschke 80-20: https://technical.traders.com/tradersonline/display.asp?art=2527 , https://therighttrader.com/learn/trading-strategies/eighty-twenty-setup
- Raschke Momentum Pinball: https://www.mql5.com/en/articles/2825 , https://www.whselfinvest.de/en/trading-platform/free-trading-strategies/tradingsystem/48-momentum-pinball-trading-indicator-raschke-linda-connors-larry
- Raschke Anti: https://therighttrader.com/learn/trading-strategies/anti-setup , https://www.mql5.com/en/forum/198172
- Williams Oops: https://www.luxalgo.com/library/concept/classic-bar-setups.md , https://traderlion.com/quick-reads/the-oops-reversal-entry-setup-tactic-traders-handbook-educational-article/ , https://www.mql5.com/en/articles/21867
- Williams volatility breakout: https://www.luxalgo.com/library/concept/volatility-breakout.md , https://in.tradingview.com/script/ZHInQrDP-Larry-Williams-Volatility-Breakout-Jayadev-Rana/
- Fisher ACD / pivot range: https://www.luxalgo.com/library/concept/acd-method.md , https://nexusfi.com/a/strategies/acd-trading-method , https://www.tradingview.com/education/acdsystem/
- Al Brooks H2/L2: https://nexusfi.com/a/strategies/two-legged-pullback-trading , https://www.tradingview.com/script/YUixSlPL-Al-Brooks-Second-Entry/
- Zarattini/Aziz ORB: https://papers.ssrn.com/abstract=4416622 , https://alexandria.unisg.ch/handle/20.500.14171/122125 , replication https://www.mql5.com/en/blogs/post/776235
- Zarattini noise area / VWAP (already rejected here, context): https://www.alexandria.unisg.ch/server/api/core/bitstreams/a99aba00-f967-49b3-aceb-f544dc386e0b/content , https://concretumgroup.com/volume-weighted-average-price-vwap-the-holy-grail-for-day-trading-systems/
- Connors VIX stretch: https://chartschool.stockcharts.com/table-of-contents/trading-strategies-and-models/trading-strategies/cvr3-vix-market-timing , https://c.mql5.com/forextsd/forum/56/sttstw_chap10.pdf
- Hougaard School Run / ASRS: https://www.scribd.com/document/690993408/Advanced-School-Run-Strategy , https://www.tradingview.com/script/GT7L59eE-COG-Advanced-School-Run-Strategy
- Dalton open types (context): https://www.luxalgo.com/library/concept/open-types.md
- Valentini: https://briefread.pages.dev/en/summary/trading-live-with-the-1-scalper , https://blog.pickmytrade.trade/fabio-valentini-pro-scalper-nasdaq-scalping-strategy/
- Brandt risk: https://peterlbrandt.com/tag/risk-management/page/2 , https://chatwithtraders.com/video/how-a-50-year-veteran-thinks-about-risk-management-peter-brandt
- Order-flow literature already in the repo: `research/orderflow/LITERATURE.md`
Caveat: most rule details come from secondary write-ups (books not checked); every parameter above is fixed here BEFORE any run.
