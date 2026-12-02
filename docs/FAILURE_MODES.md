# Execution failure modes (wave-execfail, 2026-12-02)

What happens to a trade when the plumbing between the bot and the broker breaks. Each case was run against a simulated
NinjaTrader (the real ATI folders: `incoming\`, `outgoing\`, `le_feed\`) in `tests/test_exec_failures.py`
(`python -X utf8 -m tests.test_exec_failures`, 49 checks, about 10 s). The bar for every case: **never a naked position, never a
double close, never stuck, never silently not trading.** Older map of the whole chain (PC, feed, alerts): `docs/FAILURE_MAP.md`.

All fixes are in `engine/ninjatrader.py` (the adapter every account uses: LIT 50K, ATLAS, 25K #2, the Rapids, BLITZ). Nothing here
places a new kind of order: the only orders it adds are a CLOSEPOSITION of a position that should not exist any more and CANCELs
of the bot's own leftover orders. Sizing, strategy and `live_model*.json` are untouched.

## Summary
| | count |
|---|---|
| Cases checked | 14 |
| Already safe (test added) | 8 |
| Gaps found and fixed here | 6 |
| Left (known limits, see the end) | 3 |

## The cases
| # | Case | What happened before | Fixed? | Test |
|---|---|---|---|---|
| 1 | **NinjaTrader DISCONNECTED mid-trade** | Stop / target stay at the broker. Phone alert (every 10 min while it lasts), new entries refused. A model exit while down is not confirmed: the trade stays "closing" (never written off blind) and is retried every 30 s until NinjaTrader reconnects, then it closes and trading resumes by itself. | already safe | a1-a7 |
| 2 | **The same: the retry alert** | Every 30 s retry pushed "FLATTEN NOT CONFIRMED" to the phone: a 10-minute disconnect = ~20 pushes. | **FIXED**: first attempt always alerts, then at most once per 5 min per trade (still logged every retry) | n1-n2 |
| 3 | **PC / server restart mid-trade (same day)** | The open bracket is written to `data/ninjatrader_state*.json` BEFORE the order file goes out (write-ahead): the new process restores it with the same order ids and keeps managing it. A crash between the entry file and its fill: the restored leg finds the fill and places the stop + target. | already safe | b1-b3 |
| 4 | **Restart on a new trading day with a trade still open** (PC off at 15:55 so the flat-time flatten never ran, back the next morning; or a stuck "closing" trade over the weekend) | The state file of an earlier day was **ignored whole**: the open trade was forgotten. Its stop / target are DAY orders that expire at the session end, so the position could sit **naked**, and new entries were allowed on top of it. An "unreadable state" block was also lifted just by the clock passing 18:00. | **FIXED**: the old trade is carried over. Still held -> flattened at once + alert. NinjaTrader shows FLAT -> written off, leftovers cancelled. No position file at all (NinjaTrader restarted too) -> new entries blocked until flat is proven (the existing account-row proof or `--confirm-reset`) + alert. The block survives the day change. | c1-c5 |
| 5 | **NinjaTrader restarted with "Connect on startup" OFF, mid-trade** | NinjaTrader wipes its reports: the bot never reads that as flat. Alert, new entries refused, the trade kept and managed. When the owner connects, the position report comes back and everything clears by itself. | already safe | d1-d5 |
| 6 | **NinjaTrader up, but this account is not in its list** (its connection is off, or the Name changed: eval -> funded, a passed / closed account) | The entry was sent anyway into nothing: 45 s wait, a "not confirmed" alert, then a "cancel pending" leg that **blocked every entry for up to 15 min**. | **FIXED**: refused up front with the reason ("connect it in NinjaTrader, or fix the Name") + alert. Only when NinjaTrader's account list (`le_feed\accounts.csv`) is fresh; no list / stale list = unknown = never blocks. Real accounts only. | e1-e3 |
| 7 | **Partial fills** | The stop + target cover only what filled and grow (CHANGE qty) as the rest fills. A partial exit shrinks the other leg so a later full fill can never reverse the position. | already safe | f1-f4 |
| 8 | **Entry fills on one account, rejected on another** | Each account has its own adapter. The rejected one is provably "never placed" (no P&L row, no open record); the model's exit there is a harmless CLOSEPOSITION on a flat account; the filled account is managed normally. | already safe | g1-g3 |
| 9 | **The same signal sent twice to one account** (a restart that lost a lane's "seen" list re-sends it) | Only the daily cap (8 entry files) stopped it: the signal could be traded twice. | **FIXED**: one entry per signal per account per trading day, saved in the state file before the order goes out. An entry withdrawn unprocessed or rejected on every leg (it never traded) may still be sent again. | h1-h3 |
| 10 | **Duplicate fills: two brackets on one contract** (an entry the bot withdrew that NinjaTrader ran anyway, next to a newer trade) | When one bracket's stop filled, its "remainder" check counted the OTHER bracket's contracts as unprotected and **closed them too** (a double close of a trade that had its own stop). | **FIXED**: the remainder counts only that bracket's contracts | i0-i2 |
| 11 | **Orphan working orders after a crash** | Torn state file: already handled (entries blocked, the bot's working orders cancelled once flat). **Lost** state file (a re-clone, a wiped `data\`): treated as a clean start, so a stop of ours still working on a flat account was left there and **opens a naked position when hit**. Also: on an account two lanes share (combo 25K, the Rapids), the torn-file cleanup could cancel the OTHER lane's working order. | **FIXED**: a missing state file + an order of this lane (its own file tag in the OIF audit log) that NinjaTrader still shows working = entries blocked + alert, the orphan cancelled once the account is flat. The cleanup only ever touches its own lane's orders. Real accounts only (Sim101 is shared by the self-tests). | j1-j5 |
| 12 | **OCO leg lost** (stop or target cancelled / rejected at the broker, or never reported) | Flattened at once (never hold without both legs); a stop NinjaTrader never reports is flattened after 30 s. | already safe | k1 + selftest |
| 13 | **Stale price feed mid-trade** | The stop / target sit at the broker and the flat time runs on the clock, so a dead feed cannot leave a trade open past 15:55. New entries are blocked (FEED STALE) and the fast alarm pushes in 2-2.5 min. | already safe (limit below) | l1 |
| 14 | **Two bots on one NinjaTrader account** | A second bot PROCESS gets an OS lock refusal and sends no order. Two lanes in ONE process (combo / Rapid, by design) share the account: an entry is refused while NinjaTrader shows a position on it. | already safe | m1 |

Internal: the adapter's 30-second retry timers (flatten retry, orphan cancel, flat-time CLOSEPOSITION) now run on the adapter's
clock instead of the wall clock. On the PC they are the same clock (no change); in a simulation they now advance with it.

## Left (known limits, not changed here)
- **Stale feed and the model's own exits** (case 13): breakeven at 1R, the giveback / time stops are decided on bars. With a dead
  feed they wait for the feed; the broker stop / target and the flat time still protect the trade.
- **The carried-over flatten (case 4) books no row in the bot's ledger** of the new day (the old day's ledger is closed). MFFU's
  own balance (`le_feed\accounts.csv`, engine/broker_balance) still carries the real number.
- **A position on an extra account with no bot leg at all and no orphan order** (state lost AND the stop gone): blocked for new
  entries by the position check, flagged by the start reconcile, but not flattened by itself (FAILURE_MAP gap G10).
- Out of this lane: the hand-moved stop / hand-close records (engine/account_b heal paths, engine/hand_truth: branch day-atlasmiss).

## New phone texts (all kind "guard", the same channel as the other NinjaTrader warnings)
- "the LONG 2 MNQ ... trade of <day> is STILL OPEN after a restart ... Flattening now."
- "the ... trade of <day> was still open in the state file and NinjaTrader shows no position for it now (position unknown ...)"
- "NinjaTrader no longer lists the <label> account ...: its connection is down (Connect on startup off?) or the account Name changed ..."
  (the account label, never its id; only when that account WAS in accounts.csv within 7 days)

## Red team (wave-execfail-rt)
- **Carried trade vs the owner's hand trade**: a carried leg is flattened only when the position file was not written since the
  bot last saved that trade. A position that changed while the bot was down (the owner's own trade, another lane, a fill) is
  never closed blind: entries blocked + alert ("changed while the bot was down"), cleared once flat or --confirm-reset.
- **Account-not-listed false refusal**: LE_BarFeed's "Accounts to write" may list only some Names; an account never seen in
  accounts.csv (e.g. a Rapid bought today) is unknown, not missing. Refused only if listed within 7 days (`listed_seen`, kept
  in the state file across days).
- **Own-order filter and the socket transport**: audit names `socket#<tag>N` count as this lane's (the unreadable-state
  orphan cancel found nothing under socket mode).
- "no state file, but N order(s) of the bot are still working at NinjaTrader with no trade of its own ..."
