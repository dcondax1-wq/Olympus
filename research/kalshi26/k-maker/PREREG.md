# k-maker: can a small account earn by RESTING orders on Kalshi? (written 2026-12-26 17:20 ET, before the first run)

Known before: K5, rewards backtest and best shot (Nov 2026): rewards were real, bad fills ate them. New here: every category instead of 8 reward
series, six newer weeks, the real displayed queue tonight, and rewards spread over what $100 / $1,000 can really park.
Paper only. Public GET data only, all through `kx`.

## A. Who pays whom (the whole exchange)
- Sample: 2 random moments a day (seed 26), 2026-11-15 .. 2026-12-25; the 1,000 public trades just before each moment. Combos (KXMVE*) left out: nobody can rest there, they are quote requests.
- For each trade the resting side is the other side of the taker: it paid its price, gets $1 or $0 at settlement, minus the maker fee where the series charges one.
  A market with no result yet is marked at its bid for that side today and also shown apart.
- Cut: category x price band of the resting side (under 15c, 15-50, 50-85, over 85) x side (yes / no). This is the AVERAGE resting order, including the fastest professionals: an upper limit, not our result.

## B. The simulator (settled history)
- Orders: at each of the same moments, 5 markets drawn at random from those that traded on that page (one per category first), known at that moment. Book = last closed 1-minute candle (bid / ask).
  In each: a YES bid and a NO bid, 10 contracts, placed (a) `join` at the best bid, (b) `improve` one tick better when that does not cross.
- Fill rule: only a real public trade by a taker on the other side, after the order, at my price (the queue ahead trades first, then me) or through my price
  (the queue is gone; I get no more than that trade's size). Order lives 60 minutes or to the close (10 minutes when the tape is over 4,000 trades an hour). Nobody ahead ever cancels.
- Queue ahead for `join`: history has no sizes, so the typical displayed size from tonight's real books for that category and price band, x1 (main). Shown too: x0.25, x4, and "only trades through my price".
  `improve`: queue 0.
- After a fill: middle price 1 / 5 / 30 minutes later minus my price; result held to settlement minus maker fee; and a second exit: sell at the bid 30 minutes later with the taker fee.
- Placebo: the same orders "filled" at once without waiting for a trade. Placebo minus real = the cost of being picked off.
- Main questions (3): H1 all `join` orders held to settlement > 0. H2 `join` NO bids at 80c or more (selling long shots) > 0. H3 all `improve` orders > 0.
- Side cells: 2 placements x 2 sides x 4 price bands x category groups (sports, crypto, financials+economics+commodities, weather, entertainment+mentions, politics+rest) = 96, plus 3 queue settings,
  1 exit, 1 lifetime (5 minutes). Every cell counts. A cell is carried only if positive on Nov 15 - Dec 5 with 20+ fills; then judged once on Dec 6 - 25.
- Luck: whole days redrawn 10,000 times. PASS = lower end of the range above 0 after dividing 5% by the number of cells looked at, both halves positive, still positive with queue x4.

## C. Rewards (live, tonight)
- Every active liquidity program from `incentive_programs`, the real books, Kalshi's published scoring (`research/kalshi_best_shot/lip.py`): each side paid separately, whole levels down to Target, $1 minimum per program, one tick below = x discount.
- Best use of $100 and of $1,000: $ a day before bad fills, by a greedy choice that counts our own dilution; then minus the fill cost measured in B / D. Repeated later the same evening: does the share hold?
- Programs' end dates decide how long it can last.

## D. Forward tonight with the real queue
- Books every few minutes for a fixed list chosen at the start; paper orders at the best bid with the REAL size ahead; afterwards the public tape fills them.
  The size ahead can only shrink by trades or when the whole level shows less than what was ahead (a real cancel). Measures: fill odds, minutes to fill, price after 1 / 5 / 30 minutes.

## Rows
`bets.json`: simulated fills (join x1, then improve) up to 1,500, for the captain's re-check. No live order of any kind.

## Change before any result was seen (17:24 ET)
Kalshi answers this machine at about 0.7 requests a second for all lanes together, not 2. So: one moment a day first (the first of the two), 5 markets each; the second moment
only if time allows. Part A looks up results for 60 random markets a page instead of all. Rules, cells and pass marks unchanged.

## Second change before any result was seen (17:42 ET)
Machine-wide speed fell to about 0.4 requests a second, so: (1) the typical queue now comes from tonight's full listing (8,068 best bids in markets that traded in the last day), not from 100 books;
(2) part B uses the moments whose page was already fetched (23 days, spread by the calendar, stops at any point), and part A the same pages; (3) reward books: 500 markets (100 random, the rest the most
promising by pot and thin book), so the best-use number is an optimist's number and the random 100 give the average.

## Third change before any result was seen (18:02 ET)
Part D follows the best price and the size shown there (plain listing, 100 markets in one cheap request) instead of full books: the size ahead can only be corrected for cancels while my price is still the best one.
Part C reads 800 full books: 150 random reward markets (the honest average) + the most promising ones (the optimist's best use).

## Added 18:06 ET, after the first look at part C (books only) and before any trade tape or later book was read
The first books say $100 could collect about $120 a day before fills: too good to believe, so it gets its own test. The orders are frozen as of the first books and never re-picked:
(1) the same orders scored on every later book tonight (does the share hold?); (2) the public trades of the 3 days before and of tonight: how often a bid at that price, behind the size shown, would have been filled
within a day; every filled contract counts as a TOTAL loss of its price (the hardest case) and, softer, at the later bid; (3) the same sum on the 150 random reward markets;
(4) believed only if (reward x share kept) minus fills is positive on the random set too. Nobody has seen a real payout: that stays an open point.

## Added 18:16 ET: a blind spot found in part C
Half of the best-looking orders go where NOBODY rests now (for example a 1c NO bid in a market whose YES bid is 98c). Such a bid offers the near-certain side at 99c, and a taker who knows the answer eats it at once;
the old trades cannot show that, because nobody was there to be eaten. So a stricter set is judged as the main one: `crowd` = only at prices where at least 1,000 contracts of others already rest at that price or better
(they survive there, and the tape shows how fast they get eaten). Picked from the same first books, before its trades were read. The free choice stays listed as "cannot be believed".
