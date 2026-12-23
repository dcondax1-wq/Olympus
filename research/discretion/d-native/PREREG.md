# d-native PREREG: template vs native management, family by family (committed BEFORE any run)

Lane d-native (wave 5, night 12-23). Research only: no engine/, server.py, live_model*, config/ file is touched; nothing is armed.
Owner 12-23: "Some strategies need to be risked differently ... backtest like you're a stock financer instead of a robot."
Question: does managing each setup the way its own practitioners do (entry type, stop, exits, sizing) turn a CG-1 fail into a
pass, or make a passer better / safer, compared with our one-size template?

Rules come from `rulebooks/<family>.md` (sources cited there, written before this file). **No tuning on our data:** every number
below is the source's number or, where the source leaves it open, a reading fixed here before any result is seen.

## Data, costs, fills (same for every version)
- NQ 5m futures 2021-10-18 .. 2026-12-22 (`data/NQ_5m.csv`), ES 5m 2025-04-14 .. 2026-12-22 for the ES check. NQ 1m exists only for
  2026; the 2021-25 1m history (private repo dcondax1-wq/olympus-data) was **not reachable** (add_repo: no access) -> 5m only.
- $1.90 per micro round trip + 1 tick slippage on EVERY fill (entry, each partial, each exit). MNQ $2/pt, MES $5/pt.
- Market entry = open of the next 5m bar after the signal bar closes.
- Stop entry: fills when a bar trades through the stop price, at max(stop, bar open) (long); +1 extra tick when the fill bar is
  fast (its range >= 2x the median range of the 20 bars before it). The stop is checked on the fill bar too (worst case).
- Limit entry: fills only when price trades THROUGH the limit (low <= limit - 1 tick for a buy), at min(limit, open). Only the stop is
  checked on the fill bar.
- Inside one bar the stop is assumed hit before any target. Gaps through a stop fill at the bar open. Roll seam = forced exit.
- Flat by 15:55 ET (close of the 15:50 bar) unless a version holds overnight (marked). No new entry after 15:30 unless stated.

## The template (a) = what the foundry does today
Same trigger as the native version (same signal bar, same side), then: market entry at the next open, stop 1 tick beyond the setup's
extreme (named per version below), ONE target at 2R from the signal close, flat 15:55, no partials / trailing / time stop,
size = floor($250 / (stop pts x $/pt)) clipped to 1..40 micros. Neighbours of every template twin: target 1.5R and 2.5R.

## The native versions (b) - one per family + at most 2 source-named variants
Sizing default for natives = fixed fractional $250 on the native stop (the sources' "risk a fixed %" reading), clipped 1..40.

| id | family | source | trigger (signal bar) | native entry | native stop | native exits | sizing | template "setup extreme" | neighbours (main -> down / up) |
|---|---|---|---|---|---|---|---|---|---|
| ORB-N | orb | Zarattini & Aziz 2023 [M] | 09:30 5m candle green (close > open) -> long, red -> short, doji (open = close) skip | market 09:35 open | AT the first candle's low/high (no extra tick) | 10R target else 15:55 | $250 (= 1% of $25k) with leverage cap 4x of $25k: max micros = floor($100,000 / (price x $2)) | first candle low/high | target 10R -> 7.5R / 12.5R |
| ORB-C | orb | Crabel 1990 [P] | none: buy-stop at RTH open + stretch, sell-stop at open - stretch (stretch = 10-day mean of min(H-O, O-L), RTH daily), first fill only, orders live 09:30-11:30 | stop order | the opposite stretch level | 15:55 (MOC) | $250 on 2 x stretch | template trigger = the bar whose high/low crosses the level; extreme = that bar's opposite end | stretch x0.75 / x1.25 |
| IBX-N | ib_break | Dalton / Steidlmayer [P] | s-ibext MAIN exactly: gap >= 0.10 ADR20, first 5m CLOSE beyond the IB (09:30-10:30) in the gap's direction, 10:30-15:00, high-impact news days skipped | market next open | hard stop IB midpoint; ALSO exit at the next open when a 30-minute bar (aligned 10:30, 11:00 ...) CLOSES back inside the IB | hold to 15:55, no target | $250 on the IB-mid stop | IB midpoint (= s-ibext; reproduces the CG-1 pass) | re-entry check bar 30m -> 15m / 60m |
| IBX-V | ib_break | Dalton normal-variation day [P/O] | same as IBX-N | market | IB midpoint | target = IB extreme + 1.0 x IB width, else 15:55 | $250 | IB midpoint | extension 1.0 -> 0.75 / 1.25 IB |
| OD-N | opening_drive | Dalton Open-Drive [P] | d-playbook OPEN_DRIVE_A: 09:30-09:45 move >= 0.10 ADR20 from the open with no pullback past the open by more than 0.05 ADR20 | market 09:45 open... (next open after the 09:40 bar) | 1 tick beyond the drive's opposite extreme (09:30-09:45) | NO target, hold to 15:55 (trend-day assumption) | $250 | same extreme | drive threshold 0.10 -> 0.075 / 0.125 ADR |
| OD-T | opening_drive | Dalton (TPO trailing) [O] | same as OD-N | market | same | trail: after each completed 30-minute bar (10:00, 10:30, ...) the stop moves to 1 tick beyond the PRIOR completed 30-minute bar's low (long) if tighter; 15:55 | $250 | same | trail bar 30m -> 15m / 60m |
| OD-G | opening_drive | Gao, Han, Li, Zhou 2018 [M] | sign of (price at 10:00 - prior RTH close) | market 15:30 open | none in the paper; disaster stop 1.0 x ADR20 (never expected to bind; needed for sizing math only, not used for size) | exit 15:55 | vol-scaled: floor($1,000 / (ADR20 x $/pt)), 1..40 | template: stop 1 tick beyond the 09:30-10:00 extreme on the wrong side, entry at 10:05 open, 2R | first window end 10:00 -> 09:45 / 10:15 |
| EMA-N | trend_pullback | Brooks 2012 [P] | d-playbook EMA_PULLBACK signal bar (trend day: EMA9 > EMA20, above VWAP, IB already broken that way; bar's low touches EMA20 and closes above; 10:30-14:30; once per side per day) | buy-stop 1 tick above the signal bar high, valid ONE bar (next bar) | 1 tick below the signal bar low | 50% at 1R (actual risk from fill), then stop to breakeven, rest to 15:55; 1 micro = no partial, BE rule still after 1R | $250 on actual stop | d-playbook stop (min(low, close - 0.05 ADR) - 1 tick) | partial at 1R -> 0.75R / 1.25R |
| VA-N | value_reversion | Dalton 80% rule [P] | prior RTH day's 70% value area (volume-at-price from 5m bars, each bar's volume spread evenly over its ticks); RTH open outside value; two consecutive 30-min bars (from 09:30) CLOSE inside value; trigger by 13:00 | market next open | 1 tick beyond the extreme of the two 30-min periods | target = opposite value edge, else 15:55 | $250 | same extreme | value area 70% -> 60% / 80% |
| VW-N | value_reversion | VWAP sigma band (convention) [O] | 5m close beyond session VWAP +-2 sigma (volume-weighted st.dev. of typical price since 09:30), 10:00-15:00, once per side per day | market next open | the 3-sigma band at signal time | target VWAP (live, checked each bar close... as a price: VWAP at the signal bar), else 15:55 | $250 | signal bar's extreme | entry band 2.0 -> 1.5 / 2.5 sigma (stop = entry band + 1 sigma) |
| GAP-ON | gap | Larry Williams "Oops!" [P] | RTH open < prior RTH low (long) / > prior RTH high (short) | buy-stop at prior low (+0 ticks) good till 15:30 | 1 tick beyond the day's extreme before the fill | first profitable RTH open (09:30 open beyond the fill), max 5 days then out 15:55 of day 5; HOLDS OVERNIGHT (no MFFU account allows) | $250 | day's extreme before the fill | max hold 5 -> 3 / 7 days |
| GAP-OI | gap | Williams "Oops!" day-trade form [O] | same | same | same | 15:55 | $250 | same | stop 1 tick -> 4 / 8 ticks beyond the extreme |
| GAP-F | gap | Carter gap fill (secondhand) [P?] | gap = RTH open - prior RTH close, 4 ticks < abs(gap) < 0.75% of the prior close | market at the 09:30 open (signal = 09:25 bar close) | gap size against the trade (1:1) | target = prior RTH close, else 15:55 | $250 | gap-side overnight extreme (ONH for a gap-up fade) | max gap 0.75% -> 0.5% / 1.0% |
| SW-N | sweep_reversal | ICT [O] | d-playbook SWEEP of PDH / PDL / ONH / ONL (wick through by >= 1 tick, close back inside), 09:30-11:00 only (NY AM kill zone); high-impact news days skipped | then within 6 bars a displacement close beyond the high (long) of the 3 bars before the sweep bar leaving an FVG (low of displacement bar > high two bars earlier); LIMIT at the FVG's upper edge (long), valid 6 bars | 1 tick beyond the sweep extreme | draw = nearest opposite pool (PDH / ONH for longs) beyond entry by >= 1R, else no trade; 50% at half way, stop to BE, rest at the draw, else 15:55 | $250 | the sweep wick | displacement window 6 -> 4 / 8 bars |
| R-82 | raschke | Raschke 80-20 [P] | prior day opened in top 20% of its range and closed in bottom 20% (long; mirror short); today trades >= 5 ticks below the prior low before 14:00 | buy-stop at the prior low, after the probe, till 14:30 | 1 tick below today's low before the fill | stop to breakeven at +1R, out 15:55 | $250 | today's low before the fill | probe 5 ticks -> 3 / 10 ticks |
| R-HG | raschke | Raschke Holy Grail, 5m [P] | 5m bars (RTH-only series), ADX(14) > 30 and rising, +DI > -DI and the bar touches EMA20 (long; mirror short), 10:00-15:00 | buy-stop 1 tick above that bar's high, valid next bar | the pullback low - 1 tick (lowest low of the last 5 bars) | target = the 20-bar swing high before the pullback; else 15:55 | $250 | same low | ADX 30 -> 25 / 35 |
| ON-I | overnight | Dalton overnight inventory [P/O] | at 09:30: open in the top 20% of the overnight (18:00-09:30) range AND above the prior RTH close (net long -> short); mirror | market at the 09:30 open | ONH + 0.5 x (ONH - ON mid) for shorts (mirror) | target ON midpoint; time stop 10:30 open | $250 | the overnight extreme | top fraction 20% -> 15% / 25% |
| ON-F | overnight | Dalton failed auction at the ON extreme [P] | d-playbook FAILED_AUCTION: 5m close beyond ONH/ONL before 12:00, back inside within 6 bars | market next open | 1 tick beyond the excess extreme | target = the opposite overnight extreme, else 15:55 | $250 | excess extreme | return window 6 -> 4 / 8 bars |

Not testable: order-flow absorption (no 2021-25 order-flow data here; see rulebooks/orderflow_absorption.md).

## Count (honest)
18 native-side versions + 18 template twins = **36 versions**, each with 2 neighbours (72 neighbour runs) and an ES run. CG-1 uses
DSR with n = 1 (WAVE2_BRIEF gate update); the wave-wide DSR with n = 36 is shown next to it for reference only.

## Verdict = CG-1 exactly (WAVE2_BRIEF "Gate update 2026-12-23"), via research/foundry/s-gatecheck/rescore.py cg1()
(1) net > 0 in 2021-10..2025-12, 2026H1, 2026 Jul1-Oct16, and over all 2026 (FRESH Oct17-Dec17 shown); (2) placebo side p <= 0.05 AND
time p <= 0.05 (tools/quant/harness.placebo logic, re-implemented on this lane's simulator because natives need partials/trailing:
same nulls = random side at the same times; same time of day on a random day within +-20 days; stops/targets as distances; 200 each);
(3) DSR(n=1) >= 0.95 on daily $; (4) ES net > 0 over all ES data; (5) both neighbours net > 0 in 2021-25; (6) best month <= 40% of net.
Report per version: trades/week, PF, net $, $/month, max DD $, win %, avg win / avg loss, CG-1 checks passed; MFFU eval odds
(research/foundry/s-ibext/mffu_sim.py, owner prices Builder 50K $91.80, 25K $63, Rapid 25K $97.20) only for CG-1 passers.
A CG-1 pass = forward-paper candidate + red team, never live. Sanity: the IBX template twin must reproduce s-ibext's $250 numbers
(within a few trades: our fill engine is re-written).
