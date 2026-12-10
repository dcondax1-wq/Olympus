# Oversize risk: the bot's book vs NinjaTrader's real balance (owner decision brief, 2026-12-10)

Research only. Nothing in `engine/` was changed. Numbers come from calling the sizers the PC runs (`engine/sizing.lit_qty`,
`engine/combo50k.atlas_qty`, `engine/account_b.qty`) on the real balance before each trade. Script:
`python -X utf8 research/aegis/livegap/sizing_brief.py` writes `sizing_brief.json` next to it.

## Why a low book means a bigger trade

The eval sizer is a "need" rule. It asks: how much is still missing to pass? Then it sizes the trade so that one winner covers
that amount. If the bot's book shows less profit than NinjaTrader really has, the bot thinks more is missing and sizes up.
`engine/broker_balance.cap_state` caps the ROOM (distance to the trailing floor) at the real room. It never corrects the
PROFIT. Each day's close resets the book to NinjaTrader's cash (the day-close anchor), so a lag can last at most one trading
day. Inside that day it does nothing: when a trade is closed by hand and the bot books it at the stop or at $0, the book stays
low until the close.

## 1. Every eval trade since Oct 19 that the evidence covers (18 trades, Oct 28 - Dec 9)

"Rule on real" = the sizer run on NinjaTrader's real profit and room before the trade. "~" = balance inferred, less sure.
The $ risk of one micro = a full stop-out (stop + 2 ticks + $1.90).

| Day (ET) | Account | Trade | Live micros | Rule on real | Real profit before | Book vs real | Extra risk | $ effect |
|---|---|---|---|---|---|---|---|---|
| Oct 28 03:43 | 50K | LIT | 5 | 6 | ~+$168 | book at least $52 ABOVE (or an older cap) | -$87.90 | lost; saved $87.40 |
| Nov 6 04:00 | ATLAS 25K eval | EMA | 2 | 2 | ~+$323 | equal | $0 | - |
| Nov 16 06:16 | 50K | LIT | 1 | 3 | ~-$678 | room cap, not profit (bot's room was under ~$657 vs real $1,154) | -$262.80 | lost; saved $258.80 |
| Nov 17 08:20 | ATLAS 25K eval | EMA | 2 | 2 | ~+$154 | equal | $0 | - |
| Nov 27 10:10 | 50K | ATLAS S/R | 1 | 1 | -$786 | equal | $0 | - |
| Nov 30 02:10 | 50K | ATLAS MACD | 3 | 3 | -$482 | equal | $0 | - |
| Dec 1 03:00 | 50K | ATLAS EMA | 2 | 2 | +$437 | equal (ledger alone: 3) | $0 | - |
| Dec 2 02:30 | 50K | ATLAS MACD | 3 | 3 | +$1,099 | equal (ledger alone: 6) | $0 | - |
| Dec 3 04:29 | 50K | LIT | 2 | 2 | +$2,113 | equal | $0 | - |
| Dec 9 03:05 | 50K | ATLAS EMA | 2 | 2 | +$1,961 | equal | $0 | - |
| Dec 9 09:30 | 50K | ATLAS MACD | 1 | 1 | +$1,961 | equal | $0 | - |
| Nov 30 02:10 | 25K #2 | ATLAS MACD | 1 | 1 | +$24 | equal | $0 | - |
| Dec 1 03:00 | 25K #2 | ATLAS EMA | 1 | 1 | +$241 | equal | $0 | - |
| Dec 2 02:30 | 25K #2 | ATLAS MACD | 1 | 1 | +$576 | equal (ledger alone: 2) | $0 | - |
| **Dec 3 04:29** | **25K #2** | **LIT** | **2** | **1** | **+$914** | **BELOW: book +$310 to +$900** | **+$106.90** | **lost; cost $106.40** |
| Dec 4 10:15 | 25K #2 | ATLAS S/R | 1 | 1 | +$701 | equal | $0 | - |
| Dec 9 03:05 | 25K #2 | ATLAS EMA | 1 | 1 | +$730 | equal | $0 | - |
| Dec 9 09:30 | 25K #2 | ATLAS MACD | 1 | 1 | +$730 | equal | $0 | - |

What it shows:
- **One oversized trade in 18.** The 25K #2 on Dec 3 took 2 micros where the rule on its real +$914 says 1. It was a knife
  edge: $586 still needed, and 1 micro's winner covers $595.86. A book only $10 below the real balance flips 1 micro to 2. The
  extra micro risked $106.90 and lost $106.40. The real +$914 is reconstructed (about +/- $40), so this case is "book lagged at
  least $14, or rounding of the reconstruction". It is not proven either way.
- **The day-close anchor already prevented 3 bigger entries.** The bot's own ledger (hand closes booked at the stop or $0)
  would have sized 50K Dec 1 at 3 (not 2), 50K Dec 2 at 6 (not 3), and 25K #2 Dec 2 at 2 (not 1). The live sizes matched the
  real balance, so the anchor worked on those days.
- **The two older mismatches went the safe way** (smaller than the rule, $346.20 less lost). Oct 28 ran an older sizer
  (room_f 0.8). On Nov 16 the size came from the room cap, not the profit. Both balances are inferred.
- Funded (ATLAS funded 25K) and Rapid accounts are not "need" sized. A low book makes them SMALLER, so they are out of scope.

## 2. The change: "eval sizing uses fresh NinjaTrader cash when it is above the bot's book"

What it does: when a fresh, sane NinjaTrader cash row shows MORE profit than the book, the sizer uses the cash. The change can
only make an eval trade smaller or the same, never bigger: more profit means less is needed, and the room stays capped as today.
It closes the same-day gap between a hand close and that day's close.

Today (Dec 10, after the Dec 9 day-close anchor, so book = NinjaTrader cash):

| Account | Real profit / room | Typical trade | Micros now | $ risk now | With the change | If the book lags $300 (no change) | If it lags $634 (no change) |
|---|---|---|---|---|---|---|---|
| 50K | +$1,564.94 / $1,464.94 | LIT 52-pt stop | 3 | $320.70 | 3, $320.70 | 4, $427.60 (+$106.90) | 4, $427.60 (+$106.90) |
| 50K | | ATLAS EMA 60-pt | 2 | $245.80 | 2, $245.80 | 2 | 2 |
| 50K | | ATLAS MACD 40-pt | 1 | $82.90 | 1, $82.90 | 1 | 2, $165.80 (+$82.90) |
| 25K #2 | +$454 / $540 | LIT 52-pt stop | 2 | $213.80 | 2, $213.80 | 2 | 2 |
| 25K #2 | | ATLAS EMA 60-pt | 1 | $122.90 | 1, $122.90 | 1 | 1 |
| 25K #2 | | ATLAS MACD 40-pt | 1 | $82.90 | 1, $82.90 | 1 | 1 |

- **Today it changes nothing** on either account, because the anchor just reset both books.
- **It matters on a day with a hand close.** On the 50K, a book lag of $300 or more (one hand-closed winner booked at the stop)
  adds a LIT micro (+$106.90 risk). A lag of $360 or more adds an ATLAS MACD micro (+$82.90). The 25K #2 is protected for now
  by its small room: 40% of $540 allows at most 2 LIT micros.
- In the evidence, the change would have saved $106.40 (the Dec 3 25K #2 micro). It would have changed nothing else.

## 3. Owner decision (yes / no)

**Yes**: the lead builds it on a branch. When the fresh NinjaTrader cash profit is above the book, `cap_state` also lifts the
profit to it (eval modes only). The work covers tests, a red-team pass, and then landing. Risk: a wrong-high cash row makes a
trade smaller, never bigger.
**No**: keep today's day-close anchor. Worst case found: +1 micro (about $107-$110 extra risk) on a day after a hand close.

## Method and limits

- Real balances come from the PC's own posts (x.mf eq curve, NinjaTrader cash, hand-close $), STATE_HISTORY and trades.json.
  From Nov 27 they are good to about +/- $40. Before that they are inferred (marked ~).
- Sizers are called as the PC calls them, with today's `live_model.json`: two_week room_f 0.4 (0.8 on Oct 28),
  combo atlas_size_factor eval 0.5, and the 25K #2 on the builder25k preset.
- "Book range" = book profits (same real room) at which the sizer gives the live micros. The bot's book itself is not in the
  posts, so it is bracketed, not read.
- Not covered: trades with no size or balance in the evidence (Oct 19-23 and the unseen early winner, the Dec 8 freeze day).
