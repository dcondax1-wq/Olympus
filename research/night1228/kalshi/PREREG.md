# Lane kalshi, night of 2026-12-28: rules written before the first result was read

Written 2026-12-28 ~22:30 ET. Read so far: old reports in this repo, market counts, API shapes, start dates of series. No result of any new test.
Paper only. Kalshi public GET, no key, no order, the live paper ledgers are not touched.
K8 = gold DOWN 05:15 ET (London 10:15), gold UP and silver UP 16:45 ET, 15-minute markets, bought at +20 s, up to 70c, held to the result.

## Days
| block | days | who has seen it |
|---|---|---|
| BEFORE | first daily gold / silver ladder (late March 2026) - Jul 30 2026 | nobody. The 15-minute markets start Jul 31, the friend's record starts Aug 3 |
| FIND | Aug 3 - Nov 18 2026 | the friend picked the clock here, all older studies too |
| NEW | Nov 19 - Dec 28 2026 | after the find. K8's own legs were read there by older lanes; other windows only as a group win rate |

Weekdays only. Fee 0.07 x p x (1 - p) a contract, always the ask (NO ask = 1 - YES bid), never the middle. Entry for scans = the ask at the end of the first minute (older red team: about 0.9c
worse than the real +20 s price, so slightly against us). Spread over 10c or price over 70c = no bet. Ranges redraw whole days.

## L. How much of K8 is luck
- **L1 the BEFORE test.** Same clock, on KXGOLDD / KXSILVERD ("above X at 5 PM" ladders), which already traded.
  Evening legs (16:45 UP gold, silver): payout at 17:00 minus the middle price at 16:46 of the strike whose middle is nearest 50c (30-70c, spread <= 10c). Also as a real bet at the ask with the fee.
  Morning leg (05:15 DOWN gold) and the two paper legs (silver 05:15 DOWN, silver 16:00 DOWN): change of the middle price from the start to the end of the quarter hour, mean of the strikes with middle 20-80c at the start.
  No drift means zero on average in all of them. The day's three live legs are summed (each scaled by its own spread of outcomes), one number a day, one-sided t on days.
  **There before** = mean in the right direction with p < 0.05. **Not there** = mean at or below zero. Anything else = **unclear**. All other quarter hours of the same candles are the control group.
  First the method is checked on FIND days where the 15-minute markets give the true direction.
  If the settlement source of the ladder was another one before August, that is said next to the result.
- **L2 shrink.** All clocks (quarter hour x gold / silver): slope of NEW win rate on FIND win rate. The slope says how much of a FIND surplus survives; the K8 legs' honest win rate = that shrink applied, next to what NEW really showed.
- **L3** luck bar over all clocks, updated to Dec 28; NEW without its best 5 days; the same with one bet an evening (gold and silver are one bet).

## W. More windows of the day
- **W1 auctions (from theory, not from our data):** the quarter hour before each London / Shanghai metal auction DOWN, the quarter hour after it starts UP. Gold PM 15:00 London, silver 12:00 London, platinum and palladium 09:45 and 14:00 London,
  gold Shanghai 10:15 and 14:15 China time. 8 DOWN + 8 UP = 16 cells + 2 pools. (Gold AM is K8 itself.)
- **W2 the K8 evening on other markets:** 16:45 UP and 16:00 DOWN on WTI, Brent, natural gas, copper, platinum, palladium = 12 cells + 2 pools.
- **W3 a machine that picks clocks by itself:** every quarter hour x side x market with at least 40 days, picked when z over all days so far is at least 2.0 / 2.5 / 3.0 / 3.5, re-picked each Monday, bet in NEW only;
  gold + silver, or all 8 markets; K8's own legs left out. 8 versions, all shown.

## M. Last move -> next move, every 15-minute metal and energy market
Previous quarter hour's move at least 1x / 2x its usual size (mean absolute move of the last 20 windows), and 3 in a row the same way: follow or fade; 8 markets x 3 = 24 cells; gold's move -> silver's next and back, 1x / 2x = 4 cells.
Picked on FIND by results alone (z >= 2.5 and at least 55% right), then read on NEW at the real ask.

## C. Is the price right inside the quarter hour?
End of minute 3, 7, 11, 13; buy the side whose ask is 10-30 / 30-50 / 50-70 / 70-90 / 90-97c; metals, energy, S&P: 60 cells. First half of NEW picks, second half checks. (Resting orders and 15-minute currencies / Bitcoin stay closed.)

## D. The same drift through other Kalshi contracts
Daily ladder at 16:46, UP, strike asked nearest 50 / 30 / 70c, gold and silver: 6 cells, FIND and NEW (and BEFORE). Hourly ladder "above X at 6 AM", bought DOWN at 05:16, nearest 50c, gold and silver: 2 cells.

## N. S&P / Nasdaq
- N1 clocks: the 26 quarter hours 09:30-16:00, up or down, from NQ futures Oct 2021 - Dec 2025 (|z| >= 2.5 and the same side in both halves), then read on KXINX15M (from Nov 5).
- N2 published late-day momentum: at 15:00, 15:30, 15:45 go with (a) the move since yesterday's close, (b) the first half hour, (c) only when price is outside the noise area of research/noise27; settle 16:00. 9 cells. How often is it right in NQ 2021-25, 2026 H1, H2?
  Needs about 54% to pay a 50c ask + fee, about 56% with a normal spread. Only cells at 55%+ in 2021-25 are priced on Kalshi's 4 PM ladder.

## P. Entry price rules for K8's 3 legs
Price caps 50 / 55 / 60 / 65 / 70c (NEW block shown, FIND known). Wait for a dip: buy only when the ask touches 45 / 40 / 35 / 30c within 5 or 10 minutes, taker fee: 8 cells, FIND and NEW, against the plain rule on the same days (a day with no dip = no bet).

## S. Size and stops, $55 and $500
Flat 4.5% (today's rule), quarter Kelly and half Kelly on (honest win rate - price - fee); stops: today's (day 15%, week 25%, 35% from the best), none, half as wide. 9 versions, 20,000 paths of 3 months each,
day blocks redrawn, three worlds: NEW repeats, honest shrink from L, no edge. Shown: middle month in $, chance down after 3 months, chance switched off, worst fall. Whole contracts, fee rounded up to the cent per order.

## What counts
- **Add to the paper book:** above zero after fees in FIND and in NEW at real asks, at least 20 NEW bets, and better than the family's luck bar (best of all its cells when days are reshuffled) with p < 0.05.
- **Watch:** a cell with a reason written above, above zero in both, not past the luck bar.
- Everything else = no. Every cell is counted and shown. If only K8 is left, that is the answer, with its honest $ a month.

## Amendment 1, 2026-12-28 22:32 ET (seen so far: strike steps, days on file, settlement text; no result)
- 72 weekdays are on file BEFORE (Mar 24 - Jul 30), gold steps are $10 (22 hundredths of a percent), wider than a normal quarter hour. A strike near 50c is often missing at 16:46, so the main evening measure becomes:
  **price at 16:45 read from the two strikes around it** (straight line in normal-score of the two middles, both 3-97c, spread <= 10c) against the 17:00 settle; per day the move in hundredths of a percent (bp) and its sign. The bet at the ask on the strike nearest 50c stays as the second line.
- Strikes to download are picked from the previous settle and from prices at or before 05:15 / 16:44 only, never from the day's own settle.
- Method check on FIND: the price read from the ladder at 16:45 against the 15-minute market's own start price (error in bp), and the ladder's 05:15 -> 05:30 change against the 15-minute market's result.
- April's text rounds the settle to whole dollars (2 bp), later to cents. It does not name Pyth as source on the early days; said next to the result.

## Amendment 2, 2026-12-28 22:36 ET (read so far: L2, L3, W, M, C, N and a first run of S; not read: the BEFORE test, P, D)
- S, added after a first look: K8 wins MORE often when it costs more (FIND: 59% won under 45c, 86% over 60c), so a Kelly bet on one fixed win rate over-bets cheap asks. Added: Kelly on (price + honest edge).
  Every bet is capped at $30, about what silver's best ask holds (cloud record: median $32). Added stops: **evidence** = day and week stops + the 10-to-1 stop line of research/kalshi26/k-cap (instead of the drop from the best point);
  **re-set** = the same, and bet size and stops are worked out again from the account every 2 weeks. 5 bet rules x 5 stops = 25 versions a bankroll (9 were planned).
- The auction cells came out with the opposite sign after platinum and palladium auctions in FIND (64-78% DOWN). "After, DOWN" is read on NEW at the ask as 4 extra cells, sign taken from FIND only.
- The first S run used 63% as the honest win rate as a placeholder. The final number comes from the days nobody picked from: BEFORE and NEW.

## Amendment 3, 2026-12-28 22:40 ET (BEFORE, P, D still not read)
- Added after seeing the first results: `drift.py` (the size of the metal's move instead of won / lost: less noise), `why.py` (price minute by minute inside the window), and a sixth stop for S: evidence line plus **a floor: off for good when half of the starting money is gone**. 30 size versions a bankroll in all.

## First read of the BEFORE test, 2026-12-28 22:52 ET (written before the method check on Aug 10 - Sep 4 was read)
- Three live legs together, Mar 25 - Jul 30: mean -0.07, t -0.32, 65 days. By the rule fixed above: **NOT THERE BEFORE.**
- Leg by leg: gold 05:15 DOWN there (58% right of 60, t 2.05, p .02); gold 16:45 UP not (45% of 42, t -1.8); silver 16:45 UP not (47% of 38, t -1.4).
- The verdict stands only if the ladder can see the evening move at all. Rule for the method check, set now: on Aug 10 - Sep 4 the ladder's 16:45 price must sit within 3 bp (gold)
  and 6 bp (silver) of the 15-minute market's own start price in the middle case, with no lean of more than 1.5 / 3 bp to one side. If it fails, the evening part becomes "could not be checked" instead of "not there".

## Second read, 2026-12-28 22:58 ET
- Method check PASSED on all four limits: gold typical error 0.94 bp, lean +0.72; silver 1.66 bp, lean -0.56 (13 and 11 evenings); the 05:15 change on the ladder has the same direction as the real one 94% of the time (32 mornings). So the verdict stands: **not there before**, Mar 25 - Jul 30 taken together. With gold's lean taken out it is zero (t -0.04), not negative.
- AFTER the look, so a lead and not a test (`before_months.py`): March-June 40 right of 97 (41%), July 32 of 43 (74%). July is outside the friend's days.
- Correction to Amendment 1: the settle was rounded to cents all along (`rules.json`), never to whole dollars, and the rule text did not change from April to August. A change of price source does not explain July.
- Honest win rates for S, set before these runs were read (a first run at 65% had been seen): "goes on" = 52.1c mean price + the new days' own 12.1c = 64.2%; "cautious" = 52.1c + 5.1c (March-July and the new days weighed by number of bets) = 57.2%.
- Check of the July lead at real prices, 2026-12-28 23:01 ET: evening bets at the ladder's ask won 7 of 29 to the end of June, **3 of 10 in July**, 7 of 10 on Aug 10 - Sep 4. By leg July is gold 05:15 14 of 17, gold 16:45 7 of 11, silver 16:45 11 of 15. So July is weak support only.
