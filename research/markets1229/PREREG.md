# New markets and longer holds: the rules, fixed before any price file is here (written 2026-12-28, 22:50 ET)

Paper research only. Nothing here arms, orders, sizes or changes a live model. When the files land the code runs once, as written. **No setting may be changed after seeing a result.**
Numbers of tries: A = 2 rules (one is judged, one is a second opinion). B = 2 rules x 2 markets = 4 judged tests (Holm).

## A. Trend on many markets (daily bars, own money, held for weeks)
**Markets (12):** gold GC, crude CL, natural gas NG, copper HG, euro 6E, yen 6J, pound 6B, 10-year note ZN, corn ZC, soybeans ZS, Nasdaq NQ, S&P ES. A market joins when it has enough history and never leaves.
**A1, the judged rule (Hurst, Ooi, Pedersen 2017, method of Moskowitz et al. 2012):**
- On the last trading day of each month look at each market's own profit over the last 1, 3 and 12 months (21, 63, 252 of its trading days) from holding the contract, rolls taken out. Up = long, down = short. Three signals, equal weight, always in.
- Each market gets the same risk: position = signal average / its yearly dollar swing per contract. Swing = exponentially weighted daily standard deviation, centre of mass 60 days, x sqrt(261) (the 2012 paper).
- The whole book is scaled to an expected yearly swing of 10% of the money, from the plain covariance of the last 36 months of monthly results (the 2017 paper). No trade before a market has 36 months. The scale is capped so that expected swing never needs a covariance from fewer than 24 common months.
- Trades fill at the NEXT session's open, plus costs. Positions change once a month.
**A2, second opinion (textbook Turtle channels, never judged alone):** long above the highest close of the last 20 days, out below the lowest of 10, mirrored short; the same with 55 / 20; the two averaged. Same risk sizing, checked every day, sizes refreshed at month end or on a flip, filled at the next open.
**Costs, per micro:** $2.50 a round trip (deliberately above a cheap broker) + 1 tick a side (NQ, ES, GC, CL, 6E, ZN) or 2 ticks a side (NG, HG, 6J, 6B, ZC, ZS). Each contract roll pays the same again: 12 a year CL and NG, 6 GC, 5 HG and ZC, 7 ZS, 4 the rest. Also shown at 3 x costs.
**Micros:** MGC 10 oz, MCL 100 bbl, MNG 1,000 mmBtu, MHG 2,500 lb, M6E 12,500 EUR, MJY 1.25M JPY, M6B 6,250 GBP, MZC and MZS 500 bu, MNQ $2, MES $5. There is no micro of the 10-year note: the nearest is MTN (micro ULTRA 10-year), counted as 1.35 x a tenth of ZN (an approximation from the margin ratio).
**Back-adjusted files (B-ADJ on).** TradingView moves all older prices by the gap at each roll. Day-to-day CHANGES in the held contract stay right to the cent; the price LEVEL of old years is wrong (it can even go below zero), so percent returns from it are wrong. Therefore everything here is done in **dollars per contract from price changes**; no percent return of a price is ever taken.
**Not adjusted files:** each roll adds a false jump (for crude or gas often several percent a month, always in the same direction while the curve keeps its shape, which looks like a trend). Such a file is run for a look only and can never give a verdict. The importer decides which kind a file is from the data, never from the name or the toggle.
**Verdict on A1, after costs:** needs 8 markets and 10 years, else NOT ENOUGH DATA. **PASS** = all of: t of the monthly results >= 2.0; first and second half of history both positive; the last 10 years positive; at least half the markets positive; beats timing-shuffled twins (500, signals of all markets rotated together in time by a random 12+ months) with p < 0.05. **WEAK** = positive but one of these missing. **FAIL** = zero or less. PASS means "worth trading on paper", never "worth money".
**Money tables:** $2,000 / $5,000 / $10,000 / $25,000 (and larger until it works), size fixed on the starting money, whole micros only (ordinary rounding), first-day margins at most half the money (NinjaTrader's list of 2026-08-31, today's figure used for all years), else the largest-margin positions are cut first. Shown: contracts per market today, how many markets really trade, worst drop in $, middle month, worst month, share of losing months, longest time under water. Also at 20% yearly swing, as a "twice the risk" line.
**"Smallest honest version"** = the smallest money at which the whole-contract book moves with the exact book at correlation >= 0.90 and at least 8 markets hold a position in the average month.

## B. Gold and oil by day (MGC, MCL; flat the same day; minute files from NinjaTrader)
**Sessions (their own pit hours, ET):** gold 08:20-13:30, crude 09:00-14:30. Only full sessions. Everything is far inside MFFU's 16:10.
**B1, noise area exactly as `research/noise27` rule P:** average move from the session open at the same time of day over 14 sessions, x 1.0, around the open and the previous session's close; checks at every full and half hour, the first one at least 30 minutes after the open, none in the last 60 minutes; a close outside = go with it at the next 5-minute open; stop at the band / VWAP, moved only at checks and only tighter; no limit on re-entries; flat at the open of the session's last 5-minute bar.
The smallest stop is the larger of a quarter of the noise width and NQ's 10 points x k (k = the market's median 5-minute range / NQ's on the same days).
**B2, one opening-range rule (Zarattini and Aziz 2023, 5-minute ORB):** go the way of the session's first 5-minute bar at the next bar's open (no trade on a flat bar), stop at the other end of that bar, target 10 x the risk, else out at the open of the last bar.
**Costs:** MGC $2.20, MCL $1.16 a round trip + ticks as in noise27: 1 in / 1 out, **4 in / 2 out (the judge)**, 8 in / 4 out. One tick is $1 on both, against $0.50 on MNQ: the same tick count hurts twice as much here.
**Size:** 1 micro always. **Spans:** 2021-25, 2026 Jan-Jun, Jul 1 - Oct 16, since Oct 17; every year apart.
**ALIVE** = at 4 / 2 it makes money in all four spans and beats 400 random twins (same days, random side and entry check, same stop size and exits; for B2 random side) with p below 0.05 after Holm over the 4 tests. A span with fewer than 30 sessions is missing = NOT ENOUGH DATA, unless an available span already loses = DEAD.
EIA day (Wednesday 10:30) is not filtered; MFFU's news rule for energy is a note, not a test.

## C. Proof of the machine before real files (part of this lane)
B1 on our own NQ bars must give the trades of noise27. A planted trend must PASS; random walks must be refused (at most about 1 in 20 may pass); a planted intraday trend must be ALIVE and a random walk must not.

## E. Rough look on official data (a look, never a verdict)
Crude and gas: EIA daily NYMEX futures, contracts 1-4 (public domain, ends 2024-04-05), always holding contract 2, rolled the day after contract 1 expires. Euro, yen, pound: Federal Reserve H.10 daily rates (before 1999 the euro is absent) plus the interest difference from monthly overnight rates where they exist. 10-year note: bond return worked out from the Treasury's daily 10-year yield, less the 3-month bill. Rule A1 and A2 as above, filled at the next day's CLOSE (there is no open). Shown by decade with the number of markets. Six markets, three kinds: less spread than the real test.

**Addendum 1 (2026-12-28 ~22:55 ET, before any run; details the text above left open).**
(a) Covariance is taken from each market's monthly profit divided by its own expected swing at the start of that month; a market has 36 such months before it trades, so the 24-month line is moot.
(b) A2 can be flat, so its scale is 10% / the root of the average expected variance of its own signals over the last 36 months.
(c) Micros of today are far too small a bite of 1995 prices, so "smallest honest version" and the whole-contract tables use the **last 5 years** (worst drop: also the exact book over all history, in the same dollars).
(d) How the importer knows an adjusted file: it compares the file's yearly average prices with public yearly averages (World Bank, Fed, Treasury). Old years that fit = not adjusted; old years that drift away = adjusted; "cannot tell" is accepted for the three currencies only (their roll gaps are tiny) or when every other file is clearly adjusted.
(e) Twins for A1 are compared before costs on both sides (same rule, same turnover).

**Addendum 2 (2026-12-28 ~22:58 ET, after the rough look and the made-up files, before any real price file).** No rule, cost, span or verdict line of A or B was changed. Only the machine: the importer needs 2 (not 3) old years to call a file adjusted; parts of one chart are joined before their prices are judged; "last 10 years" and "costs x 3" are also printed.

## Addendum 3 (2026-12-29, before any real market file was read)
The importer also reads Databento files (raw contracts or endless symbols; rolls taken out by us). No rule, cost, period or pass mark changed.
Results from such files are written to a git-ignored folder because of the seller's terms.
