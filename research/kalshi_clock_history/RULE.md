# Written Dec 26 2026, before looking at any Binance number
Question: do gold and silver really rise 16:45-17:00 ET, and does gold really fall 05:15-05:30 ET, outside the dates the idea was found on?
Data: Binance USD-M XAUUSDT / XAGUSDT 1-minute bars (perpetuals that track spot). Weekdays, repo's own skip list.
Up = close of the last minute > open of the first minute. Ties count as not a win.
FRESH period = every day before Aug 3 2026 (the idea was found on Kalshi data from Aug 3 to Nov 18).
Check first: on days with a known Kalshi result, Binance must agree on direction at least 85 in 100. If not, the test says nothing.
Main test = 16:45 gold up + silver up together, resampled by day.
PASS  = fresh win rate 57% or more AND the low end of the 95% range above 50%.
FAIL  = the high end of the 95% range is under 58% (58% is the rule's own kill line), or the win rate is under 53%.
Anything else = UNCLEAR.
Second test (reported, does not decide): 05:15 gold down. Third: PAXG spot 2021-2025, only if its bars are not mostly flat.
