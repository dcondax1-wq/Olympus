# Hyperprop (Plan B for the 2 Rapid EOD 25K evals bought on Hyperprop)

Only if MFFU will NOT switch them to Tradovate or refund them (research/hyperprop-2026-12-03/RESULT.md on branch
`research-hyperprop`). Do not trade them while the refund is still possible: one trade ends it.

NinjaTrader cannot reach a Hyperprop account. The bot can, through Hyperprop's free personal API key
(`engine/hyperprop.py`). It is **OFF by default**: nothing changes for your NinjaTrader accounts, and a Hyperprop
account trades only after you type the live phrase at START, like every other account.

## Your 3 steps

1. **Make the key in Hyperprop.** Settings -> API keys -> Personal Keys -> Create Key -> access **Read and write** ->
   copy it (it starts with `hpp_`, shown once). Never paste it in a chat.
2. **Paste it on the PC.** TRADE_HOME -> M -> 44 (Hyperprop key) (or double-click `tools\bat\HYPERPROP_KEY.bat`).
   Paste, Enter. It is saved in `%LOCALAPPDATA%\Olympus\hyperprop_key.txt` (outside the bot folder, never in GitHub); the
   window says "Key ending ..xy12 saved" and lists your Hyperprop accounts by their last 4 characters.
3. **Add the account.** TRADE_HOME -> 1 (add account) -> type **H** -> pick the account's number (1 = ..ab12) -> Enter
   (plan **8, Rapid EOD 25K on Hyperprop**, is marked). It is added HELD and NOT armed. Then Stop bot / Start bot and type
   the live phrase yourself.

Back to NinjaTrader later: `python -X utf8 -m engine.hyperprop --unuse "<id>"` (helpers run this, not you).

## Go-live checklist (helpers tick these before the owner types the phrase)

- [ ] `python -X utf8 -m engine.hyperprop --check` on the PC: `ok: true`, `positions_shape` and `order_fields` printed.
      Compare with the UNVERIFIED lines of the mapping table at the top of `engine/hyperprop.py` (see below) and fix the
      table if a name differs. Nothing is placed by `--check`.
- [ ] One **paper day** first: if Hyperprop gives a practice / SIM account, add THAT one with plan 8 and run a full day.
      Watch for: the stop seen WORKING after each entry, a stop move at 1R, the target / stop booked, the 15:55 flat.
      No SIM available: keep the eval on paper (bot adapter paper) for a day and run `--check` hourly.
- [ ] `python -X utf8 -m tests.test_hyperprop_adapter` green on the PC.
- [ ] The key is "Read and write" (a read-only key refuses every order: the bot alerts).
- [ ] `NINJATRADER_LIVE=1` is already in `.env.local.ps1` (the same live lock as NinjaTrader).
- [ ] First live trade on the smallest size; the owner watches the Hyperprop Orders tab once.

## What the bot does on Hyperprop

- One request per entry: a MARKET order with its stop and target attached (Hyperprop keeps them at the server as an OCO pair,
  sized to the fill). The order's own id is the idempotency key: a retry can never double the entry, and an answer lost for
  longer than Hyperprop's 60 s window is never sent again (the next poll looks for it instead).
- After the fill it checks the stop is WORKING at the bot's price. If not: sets it again once; still not: flattens at once and
  alerts you.
- Can't read positions / orders (Hyperprop down, network, a stale read): NO entry, on this account and (hedge guard) on any
  other account, until it reads again. Never assumes flat.
- Same guards as every account: one position per account, no long + short across ALL your accounts (NinjaTrader ones too,
  hand trades included), news flat, 15:55 flat, the Rapid's $500 daily loss and $427 best-day cap, the kill switch.
- Kill switch: closes THIS account (never "flatten all accounts") and locks it for the rest of the trading day.
- The 15-minute session is renewed by itself; the live event stream reconnects by itself; every poll re-reads the account.
- A slow or hanging Hyperprop never holds up your other accounts: reads wait at most 3 s, then the bot stops asking for
  45 s (no entry anywhere meanwhile) and tries again.
- A read hiccup right after a fill never closes your trade by itself: the bot only flattens when Hyperprop clearly shows
  the stop missing, or when it stays unconfirmed for 2 minutes.

## UNVERIFIED Hyperprop fields (check on the first paper day)

| What | Assumed | Fallback if wrong |
|---|---|---|
| positions envelope | `data.positions` or `data` list | both accepted; anything else = unreadable (no entry) |
| order echoes our id | `client_order_id` on the order | exact match: account, contract, side, qty, market, executed within 5 min of the send, not claimed by any lane on that account, exactly one. Without the echo, a HAND trade of the same size within those 5 min after a lost entry cannot be told apart: do not trade the Rapid by hand while the bot runs it |
| bracket child -> entry link | `parent_order_id` | the one working `stop_loss` / `take_profit` child on the contract |
| order id in the submit answer | `data.order.id` | command status, then the exact match |
| order id in the command status | `order_id` | the exact match |
| WebSocket payload keys | `order` / `trade` / `position` | only used as a wake-up; REST is the truth |
| `account_id` on every position / order row | present | a row without it = unscoped: no entry, the stop is unprovable (closed after 2 min) |
| account display name | `name` / `nickname` / `label` | not used: the account is picked by number (TRADE_HOME > 1 > H) |
