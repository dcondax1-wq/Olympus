# Hyperprop Plan B: the 2 MFFU Rapid EOD 25K evals (research 2026-12-03)

## Owner summary (read this)
1. **$194.40 at stake** (2 x $97.20). MFFU refunds in full **only if NO trade has been placed and you ask within 14 days of purchase**. Do not place a single trade on them until MFFU answers.
2. Best: MFFU switches them to Tradovate (no cost, bot works as-is). Second best: refund ($194.40 back), then rebuy on Tradovate.
3. Clock: the eval inactivity rule is **7 calendar days with no trade -> account can be closed** (one-time-payment accounts bought after 25 Aug 2026). Tell support in writing if you will sit idle, and chase the switch inside 7 days.
4. NinjaTrader 8 **cannot** connect to Hyperprop (nothing in any source shows an NT8 or Tradovate/Rithmic login for Hyperprop accounts; it's a browser platform).
5. Good news: Hyperprop has a **free, self-serve personal API key** (Settings -> API keys) that can place orders, brackets, move stops, flatten, read positions and fills. MFFU allows bots on your own settings.
6. Plan B if refused: build a Hyperprop adapter in the bot, **$0/month, size M (about 1-2 weeks of helper work + paper/micro checks)**.
7. Paid copier (Tradesyncer, $49/month) is **not** a safe fit: its documented direction is Hyperprop -> other platforms, not NinjaTrader -> Hyperprop.
8. Trading by hand: free but loses the bot's edge and guards; only to stop the 7-day clock if the switch drags.

---

## 1. What Hyperprop is
- A browser trading platform licensed to prop firms; "not a prop firm", it "does not operate evaluations ... or make payouts".
  MarketFramework review, updated 2026-10-24: https://www.marketframework.com/reviews/hyperprop (note: MarketFramework is run by MFFU, a Hyperprop customer; it discloses this).
- Built by the Tradesyncer team: "Hyperprop is built by the team behind Tradesyncer." https://tradesyncer.com/blog/hyperprop-copy-trading-tradesyncer/ (2026-10-08).
- Own trading engine: "The Hyperprop Trade API is the trading engine itself: it executes orders, tracks positions, and enforces trading rules in real time." https://docs.hyperprop.com/introduction (read 2026-12-03).
- Data: MFFU says "drawdown tracked to the tick on live licensed CME market data". https://help.myfundedfutures.com/en/articles/8528335-overview-of-supported-platforms-at-mffu (dated 2026-10-08). Top One Futures says it "only shows top of book pricing", browser only, "no desktop or mobile app", market/limit/stop orders: https://thegodfunded.com/en/news/top-one-futures-adds-hyperprop-as-a-platform-and-launches-the-x-hyper-account/ (2026-11-23).
- **Not verified:** the data vendor (no CQG/Rithmic/Databento named anywhere) and whether fills are simulated in-house (MarketFramework quotes "Programs operated on the platform may take place in a simulated environment").
- **NinjaTrader 8:** no source mentions an NT8 connection for Hyperprop, and MFFU has no Hyperprop connection article (searched help center 2026-12-03). TradeDupe states MFFU accounts on Hyperprop cannot be copied by Tradovate-login copiers: https://tradedupe.com/myfundedfutures-copy-trading. Conclusion: NT8 cannot trade these accounts (high confidence, not officially stated).

## 2. Hyperprop API (docs read 2026-12-03)
- Personal keys, self-serve: "You create the key yourself, so you don't need a partner app or Hyperprop's approval." Settings -> API keys -> Personal Keys; "Read and write" or "Read only"; up to 5 keys; reaches all your accounts. https://docs.hyperprop.com/guides/personal-api-keys
- Auth: `POST https://api.hyperprop.com/trade/api-keys/session {"api_key":"hpp_..."}` -> Bearer token, `expires_in: 900` (15 min, must refresh). Browsers only from Hyperprop's own apps; server-to-server (our PC) is fine. https://docs.hyperprop.com/authentication
- Market data is **withheld** from personal keys ("market_data_withheld": true; mark price / unrealized P&L null). Our bot keeps its NT8 bar feed for signals; fine.
- Endpoints (base https://api.hyperprop.com/trade):
  - `POST /order` (market/limit/stop; account_id, contract e.g. NQH6, side, quantity, order_type, price), header `x-idempotency-key`. Example at https://docs.hyperprop.com/introduction
  - `POST /order/modify`, `POST /order/cancel`, `POST /orders/cancel-all`
  - `POST /order/attach-bracket`, `/order/detach-bracket`, "set position bracket", "link OCO" (server-side brackets exist; exact request fields **not read/verified**)
  - `POST /position/close`, `/position/reverse`, `/close-all`, `/flatten`
  - `GET /positions?account_id=`, `/orders`, `/orders/pending`, `/orders/history`, `/trades` (fills)
  - `POST/DELETE /account/lockout` (could be our kill switch), `/account/risk-settings`
  - WebSocket `wss://api.hyperprop.com/trade/ws?token=...`: OrderSubmitted, OrderFilled, OrderCancelled, PositionUpdate, AccountUpdate, RuleViolation. https://docs.hyperprop.com/trade-api/websocket/real-time-websocket-for-trading-events
- Rate limits (per account, token bucket): orders 10/s, modify/bracket/OCO 10/s, cancel 20/s, close/flatten 5/s, lockout 1/s; 30,000 req / 5 min per address. https://docs.hyperprop.com/concepts/rate-limits . Way above our 2-4 trades/week.
- MCP connector exists (place/modify/bracket/flatten tools, but futures **market orders refused** there, 20 orders/min) https://docs.hyperprop.com/guides/mcp-connector . Use REST, not MCP.
- Terms on bots: docs describe personal keys for "a trading bot, a script". Hyperprop ToS (hyperprop.com/terms) **not read**; MFFU's rules govern the account anyway.

## 3. MFFU rules for these accounts
- Bots: "Traders may make use of automated trading strategies tailored to their own specific settings"; HFT not allowed; tier-1 news trading restricted; hedging of any kind prohibited. https://help.myfundedfutures.com/en/articles/8444599-fair-play-and-prohibited-trading-practices (read 2026-12-03)
- Copy trading: "MyFunded Futures allows copy trading across all account types"; Tradesyncer is "our preferred trade copier partner"; "External copy trading solutions can also be used". Copying other people is banned. MFFU takes no responsibility for copier errors. https://help.myfundedfutures.com/en/articles/10771500-copy-trading-at-myfundedfutures (dated 2026-08-24). Cross-platform copying is not explicitly addressed.
- Inactivity: "If a trader does not place a trade for 7 consecutive calendar days, the account could be closed" (one-time payment model, purchases from 25 Aug 2026, includes evals). https://help.myfundedfutures.com/en/articles/16596524-inactivity-rule-one-time-payment-model . Notify support for breaks over 7 days.
- Refund: "A full refund is available when no trades have been placed after an account purchase and the account remains in an active status", request within 14 days, by email or live chat. https://help.myfundedfutures.com/en/articles/11542523-refund-cancellation-policy-transparent-and-trader-first (dated 2026-08-27)
- Hyperprop-specific limits on Rapid: none found. Platform switch after purchase: **no article found** (only support can say). Rapid EOD 25K article not read; rules above taken from the owner's brief.

## 4. Options ranked
| # | Option | $/month | Effort | Risk |
|---|---|---|---|---|
| a | MFFU moves both to Tradovate, or refunds $194.40 | $0 | owner: 1 chat | none; **don't trade them meanwhile** (kills refund) |
| b | Hyperprop adapter in the bot | $0 | M | new code path, only testable on the evals themselves (no Hyperprop sim) |
| d | Trade by hand / idle | $0 | owner time | idle >7 days can close them; hand trading off-model |
| c | Tradesyncer copier NT -> Hyperprop | $49 (Basic) | S | direction not documented; guards blind; no |

### (b) Adapter sketch: `engine/hyperprop.py`, same surface as `NinjaTraderAdapter`
NinjaTraderAdapter methods to mirror: `place_bracket, modify_stop, flatten, positions, position_for, read_order, add_fills, has_open_bracket, cancel_entry, cancel_all, kill, status, startup_problems`.
- Secret: personal key kept in a local file outside git on the PC (like other secrets), read-write; session refresh every ~13 min; retry on 401.
- `place_bracket`: `POST /order` (stop/limit entry, idempotency key = our order id) then attach bracket (stop 1 tick beyond sweep, one target) server-side; verify via `/orders/pending`; if bracket attach fails -> flatten at once.
- `modify_stop`: `POST /order/modify` on the stop leg. `flatten`: `/position/close` + `/orders/cancel-all`. `kill`: flatten + `/account/lockout`.
- `positions/fills`: WebSocket PositionUpdate/OrderFilled with REST `/positions` + `/trades` poll as backup; reconnect with backoff, resync from REST on every reconnect.
- Guards: one position, hedge guard, news flat, EOD flat and kill live in `engine/live.py`/account code and call the adapter, so they carry over if the adapter keeps the same method contract; add a test that runs the existing adapter selftests against a fake Hyperprop server.
- Contract names: Hyperprop uses `NQH6`-style roots, map from `nt_instrument()`.
- Unknowns to check before coding: exact bracket/OCO request bodies, whether personal keys may send futures market orders via REST (MCP refuses them), whether stop orders on Hyperprop trigger on our expected price.
- Size **M**: ~600-900 lines + fake-server tests; first live use on 1 micro.

### (c) Copier
- Tradesyncer documents Hyperprop **as leader** ("Your MyFundedFutures account on Hyperprop becomes the leader"), copying out to Tradovate/Rithmic/NinjaTrader/ProjectX. https://tradesyncer.com/blog/hyperprop-copy-trading-tradesyncer/ . NinjaTrader leader works via the Tradovate/Rithmic login behind it: https://tradesyncer.com/trade-copier/ninjatrader/ . **NT/Tradovate leader -> Hyperprop follower: not stated anywhere** (X post https://x.com/Tradesyncer/status/2108142133915918608 could not load).
- Price: Basic $49/mo, Pro $99, Flex $149 (7-day trial, card required). https://tradesyncer.com/ FAQ, 2026-12-03.
- Latency: "average speed of 20-40ms". https://help.tradesyncer.com/en/articles/16102191-how-fast-are-trades-copied
- Breaks: bot's guards don't see the follower (if a follower order fails or slips, bot doesn't know); help center says ATM/bracket/OCO not supported while marketing says brackets copy (conflict); a third-party review says Tradesyncer is "still in beta" and has no hedge guard. https://thegodfunded.com/en/tools/tradesyncer/ (2026-10-08).
- Hyperprop has a built-in copier (Hyperprop -> other MFFU Hyperprop accounts), so with (b) the bot could drive one account and copy to the second for free; or drive both directly.

### (d) Manual / idle
- Idle: 7 calendar days without a trade can close the eval. Hand trading 1 micro to reset the clock ends refund eligibility.

## Could not verify
Hyperprop data vendor and fill model; NT8 support (inferred no); bracket/OCO request bodies; Hyperprop ToS; MFFU platform-switch policy; NT -> Hyperprop copying; Rapid EOD 25K article text.
