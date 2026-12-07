# of2 battery: frozen BEFORE any result was computed (2026-12-07)
Data: 53 order-flow day files 2026-09-27..11-26 (data/pc_days, 5m bars + footprint). A = first 30 files (pick), B = last 23 (check).
Common trade mechanics (every strategy): signal on a 5m bar close, entry next bar open, 1 MNQ ($2/pt), cost $2.90/trade.
Stop 1 tick beyond the named structure; ONE target 2R; else out at the 15:55 bar close. Bar touching stop+target = stop.
Signals only 09:35-14:55 ET on weekday RTH. Max 1 trade per strategy-variant per day (first signal). Risk must be 3..80 pts.
Levels: PDH/PDL = prior RTH (09:30-15:55) high/low; ONH/ONL = 18:00-09:25 high/low. Stack = >=3 consecutive diagonal 3:1 imbalances, min 5 lots.
S1 CVD divergence at PDH/PDL/ONH/ONL: bar trades through a level and closes back inside (sweep+reclaim).
   a: bar delta against the sweep (buy-sell <0 at a high). b: session CVD (from 09:30) at this bar below its value at the bar
   that set the prior session high (mirror for lows). c: a with |delta| >= 10% of bar volume. Fade; stop 1 tick beyond bar extreme.
S2 Absorption: vol >= 2x mean vol of prior 12 bars and range <= 0.6x mean range of prior 12 bars.
   a: bar high/low = 12-bar extreme -> fade. b: a + delta pushes into the extreme (neg at low / pos at high). c: within 2 pts of a level -> fade.
   Stop 1 tick beyond the bar extreme.
S3 Stacked imbalance (3+): a: buy stack & green bar -> long (sell mirror), stop 1 tick beyond bar. b: a and close = new 12-bar high/low.
   c: fade: stack at a 12-bar extreme in the extreme's direction -> opposite way.
S4 Delta flip after a sweep of PDH/PDL/ONH/ONL: within 3 bars after the sweep bar, a bar closes back inside with delta against the
   sweep (flip) -> fade; stop 1 tick beyond the sweep extreme. a: any flip. b: flip bar |delta| >= 10% vol. c: flip + sweep bar delta WITH the sweep (trapped).
S5 Initial hour CVD (09:30-10:25 bars), entry 10:30 open, stop 1 tick beyond 09:30-10:25 range. a: CVD sign = price sign -> follow.
   b: a with |CVD| >= 5% of the hour volume. c: CVD disagrees with price -> follow CVD.
S6 Large lots: b20 (signed vol of trades >= 20 lots). Threshold = 98th pct of |b20| on RTH bars (set from the feature only).
   a: follow, stop beyond bar. b: fade. c: follow only when the bar closes at a 12-bar extreme.
S7 Prior-day value area (real volume per price, 70%) and POC. a: 80% rule: open outside value, 2 consecutive closes inside -> long/short
   to the far edge (target = far VA edge, not 2R), stop 1 tick beyond the day extreme so far. b: 2 consecutive closes outside VA after open
   inside -> continuation, stop 1 tick beyond the 2-bar range. c: a with a 2R target instead.
Robustness for every variant: A vs B, PF bootstrap 90% CI (5000), drop best trade, day-shuffle luck (same time-of-day, direction, stop
pts placed on a random other session; 1000 draws; p = share >= observed net).
Filters on LIT/ATLAS trades (repo books, costs in) in the window: skip when F1: last 3 bars' delta sum against; F2: session CVD (or
12-bar CVD if before 09:30) against; F3: stack >=3 against in the last 3 bars. $ per micro = R x risk pts x $2; also at $500/R LIT, $250/R ATLAS.
Pass bar for the PC list: positive in A and B, PF >= 1.3, >= 10 trades, shuffle p <= 0.10.
