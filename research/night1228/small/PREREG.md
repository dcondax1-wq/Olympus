# Small money (night 12-28, lane small): plan, written before any result. 2026-12-28 22:55 ET

## A. Small futures prop accounts
- Trades: the published noise-area rule on NQ exactly as in research/noise27 (no new search), 1 MNQ, 4 ticks worse in, 2 out, $1.90. Every session counts, also the empty ones.
- Method: 5-session blocks drawn at random, 252 sessions, 5,000 paths, one purchase, no re-buy. Open losses count against the floor. Real-time trailing floors also count open profit (a loser is assumed to go up first, a winner down first).
- Pools: all days (Oct 2021 - Dec 2026) and 2025-26 alone. Three edges: as tested, HALF the average removed, ALL the average removed.
- **Headline = half the edge** (published rules usually keep less than half after publication; ours also loses on ES). The other two are shown next to it.
- Shown per account: chance to pass, chance of a first payout, middle days to pass, average dollars back per $1 of fees (fees = price + monthly fees + activation if passed), middle outcome. Payouts after the split, at the firm's payout limits.
- A firm rule we cannot model is written down, never ignored. Unknown rule = the row says so.
- "best" needs: bots allowed in writing, US allowed, more than $1.00 back per $1 at HALF the edge in both pools. "watch" = over $1.00 as tested only, or a rule open. Else "skip".
- Crypto prop accounts: no Bitcoin rule of ours passed (wave26 s-btc, kalshi28), so trades there have NO edge: coin-flip bets with the firm's own trading fees, best of a few bet sizes.

## B. Own money
- $100 / $500 / $1,000 / $2,500 / $5,000 with the same trades at 1 MNQ and at 1/10 (not tradable, shown only to compare): ruined = equity under the day margin. 1 year, same three edges, same paths.
- Zero-risk line: 13-week T-bill.

## C. Bitcoin carry (not a direction bet)
- C1: hold spot Bitcoin, short the same size of Coinbase's US perpetual-style future (BIP, 0.01 BTC, CFTC venue). Funding is not published as history, so funding per hour = hourly average premium over Coinbase spot / 24, checked against the live quoted rate. Span Jul 21 2025 - Dec 28 2026.
- C2: hold spot, short a dated future to expiry. US expired prices are not free, so Binance dated BTC futures (public files) stand in as a PRICE GAUGE ONLY, never a venue to use. 2021-2026.
- Costs: buying and selling spot 0.85% a side (small app customer), 0.40%, or a Bitcoin ETF at 0.03% a side + 0.25% a year; futures $0.20 a side + half a tick spread. Money tied up = 1.5 x the position (margin plus room for a 25% rise).
- Pass: beats the T-bill on the tied-up money after costs in both halves of the span AND in 60% of the quarters. Report the dollars a month on $500.
- One contract is about $490 of Bitcoin: if $500 cannot hold the position at all, say so first.

**Addendum 1 (22:50 ET, before its run).** Found while reading brokers: CME listed E-nano Nasdaq futures (NNQ, $0.20 a point = one tenth of MNQ) on Aug 24 2026, and spot-quoted QNDX ($0.10 a point). So 1/10 size IS tradable.
Run B again with the real fee per contract (NinjaTrader free plan and Interactive Brokers) for 1 NNQ and 1 QNDX, same slippage in points as MNQ (kind to it: the tick is bigger). Pass = money left after fees at half the edge, all days and 2025-26.

**Addendum 2 (12-28 23:00 ET, rules read, before the account runs).** Accounts, prices and rules: accounts.json. Every account three ways (as tested / half / no edge); half is the one to plan on.
Choices made now: first payout asked at the firm's minimum, later ones at least one loss-limit or the minimum; where the firm has no buffer, half the loss limit stays in the account above the floor; unknown daily-limit type = pause; targets count on closed trades.
Topstep Challenge = two rounds with a static limit, 63 sessions a round, fixed payout; Starter has 2 free resets in round 1. A bot there needs Topstep's own API ($14.50 to $29 a month): shown by hand and with $14.50.
Crypto firms also list a Nasdaq perp: same trades at 1 MNQ size with the firm's fee instead of ours, spread unknown = only a rough guide. Their main table is coin-flip bets (1 a day, win = loss, sizes 1/5, 2/5, 1/2 and all of the loss limit where the daily limit allows).
