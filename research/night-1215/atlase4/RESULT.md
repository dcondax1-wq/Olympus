# ATLAS E4 "protected late entry": built, OFF (night-1215 lane atlase4, 2026-12-15)

Research that picked E4: `research/night-1215/atlaslate/RESULT.md`. Branch `night-1215-atlase4` (from pc 1bf8c3f9, **built on top of
night-1215-loopspeed d9714f7f**, merged in at the lead's request). Not landed, not armed. Nothing changes on the PC until the owner says yes and types the switch line.

## What changed

| What | Where | In plain words |
|---|---|---|
| E4 late entry | `engine/account_b.py` (`late_limit`, `entry`, `late_cfg`, `_limit_capable`, `_late_sanity`, `_drop_unfilled_limit`) | When ATLAS first sees a 5m open 45 to 120 s late, it still enters, but only with a LIMIT order no more than min(2 NQ points, 10% of the stop) worse than the open. |
| The switch | `data/account_b.json` key `late_entry` (PC-local, gitignored) | Missing = OFF = exactly today's bot. Same pattern as the `time_size` switch. |
| Switch command | `python -X utf8 -m engine.account_b --late-entry on / off / status` | `on` asks for `I ACCEPT LIVE RISK`; `off` never does. |
| Data fix | `tools/atlas_fills.py` (`sane_unit`, `units`, `capped_units`) | 18 ATLAS "HEDGE" research units lost up to 314 pts on a 41-pt stop (a fake -$1,900 trade). Each is now booked as a stop-out at its stop. |
| Tests | `tests/test_atlas_e4.py` (36 checks), `tests/test_atlas_fills_cap.py` (8 checks), both in `run_area.py pc` | |

### E4 rule as built (flag ON)
1. An open first checked 45-120 s late is probed. Its price comes from the market AT the open (the forming 1m bar's open, else
   the closed 1m bar at the open). The price now is never used as the open. No 1m bar at the open means the signal expires.
2. Limit = open + min(2 pts, 0.10 x stop distance) for a long (minus for a short), rounded one tick TOWARD the open, so the cap
   is never exceeded.
3. The signal **expires** (held with a reason, nothing sent, never chased) when the price now is past the limit, the stop or
   the target, when there is no price now, or when less than 1:1 reward-to-risk is left from the limit.
4. Size goes through loopspeed's `AccountB.size_risk` (one sizing path): E4 passes its limit price (the worst fill) as one
   more price, so the size comes from the largest of the open's, the price now's and the limit's distance to the
   **unchanged** structural stop. Reward is counted from the limit. Backstop: never more micros than the same signal on time. The order-sanity $-at-risk and stop-distance caps are checked
   from the limit too.
5. The order uses the NinjaTrader adapter's existing opt-in `entry_limit`: one `PLACE;...;BUY|SELL;q;LIMIT;<price>;0;DAY;;<id>E;;`
   line. The stop (STOPMARKET) and target (LIMIT) OCO go in **only after NinjaTrader reports the fill**, exactly as now.
   An unfilled limit gets a CANCEL after `nt_pending_timeout_s` (45 s, the adapter's existing limit-entry path). Once the
   adapter retires it with 0 filled and NinjaTrader shows the account flat, account B drops it: nothing open, no P&L, and
   it does not count toward the 2 trades a day. A fill that arrives while the cancel is pending gets its bracket. A fill
   after retirement is closed at once by the adapter's existing watch, with an alert.
6. Only ATLAS's own account (class `AccountB`). Never the Rapid, lit25 or combo ATLAS lanes (subclasses), and only on an
   adapter that sends real limit entries (NinjaTrader, or paper). On Tradovate or TradersPost (market orders only) a late
   open is skipped as today.
7. Oldest open entered = 120 s. The file may lower that number but never raise it. Loopspeed's clock re-check right before
   the order uses 45 s with the flag OFF (unchanged) and the E4 window only for an E4 limit entry. An open first seen on time
   whose order is ready after 45 s is still held, as in loopspeed. E4 covers only opens first SEEN late.

## How to turn it on (owner, after a yes on the Decide card)
On the PC: `python -X utf8 -m engine.account_b --late-entry on`, then type `I ACCEPT LIVE RISK`. The running bot picks it up at
its next poll. Off: `python -X utf8 -m engine.account_b --late-entry off`. The research says Sim101 first. The switch covers
ATLAS's account, so the safest path is a Sim day with ATLAS on Sim before it runs on the funded 25K.

## Tests (this branch)
| Suite | Result |
|---|---|
| `python tests/smoke.py` | 10/11. Only `test_atlas_deep` is red (16/17), the known red on pc |
| `python -X utf8 -m tests.test_atlas_e4` | 36/36 |
| `python -X utf8 -m tests.test_atlas_fills_cap` | 8/8 |
| others | see the lane message (filled in below) |

E4 test highlights:
- **Flag OFF = today.** A replay of 13 real ATLAS signals from the last 40 days of NQ bars, probed at +12, +62, +90 and +130 s.
  It gives the same orders and the same held reasons as the pre-E4 base (loopspeed d9714f7f, loaded from git) byte for byte.
  Before the merge the same check passed against pc 1bf8c3f9.
  The flag changes nothing for an on-time open. With the flag OFF every late open is held "late (max 45 s)".
- Limit math (2-pt cap vs 0.10 x stop, tick rounding toward the open, long and short). Expiry past the limit, stop or target,
  under 1:1, no price, no 1m bar, older than 120 s, and a market-only adapter. Sizing from the limit, never above the on-time
  size.
- The real NinjaTrader adapter against its fake NinjaTrader: the OIF line is a grammar-checked `LIMIT` with the price and
  `DAY`. Filled: the OCO goes in only after the fill. Not filled: no stop or target sent, CANCEL after the timeout, and
  account B drops it.

## Red team of this diff (what could make a live order wrong, too big or naked)
| Risk | Found / fixed |
|---|---|
| Wrong price: the open taken from the price a minute later (what day-latefix's E2u did) | The open comes only from the 1m bar AT the open. No bar = expired (tested). |
| Too big: sizing from the open's stop distance while the fill is worse | Sized from the limit. Also capped at the on-time size (tested with a sizing spy that tries 99). The $-at-risk sanity check also runs from the limit. |
| Too big: `entry_limit` silently ignored by a market-only adapter (Tradovate has `place_bracket` but no `entry_limit`): an unprotected MARKET order 60-120 s late | **Fixed before it could happen**: E4 runs only on NinjaTrader or paper adapters. Others skip the late open as today (tested). |
| Naked: stop/target before the fill, or a vanished order file read as a fill | Unchanged adapter path: the bracket goes in only on NinjaTrader's fill report. B drops an entry only after the adapter retired the leg unfilled AND `entry_never_placed` confirms no leg open/filled, nothing withdrawn, the account FLAT. |
| Ghost position: a cancelled limit kept "open" in B's book (the adapter answers OK for a working limit, so the old reconcile, which only drops NOT-OK answers, would never drop it, and B would book model P&L for a trade that never happened) | **Found and fixed**: `_drop_unfilled_limit` (tested end to end). |
| A cancelled limit blocking a later trade (counted in the 2 a day) | **Found and fixed**: `entries_today` skips an E4 limit marked not placed. That changes nothing when the flag is OFF. |
| The switch leaking to other ATLAS lanes (Rapid, lit25, combo) | Only the exact `AccountB` class reads it (tested). |
| A block rewrite (`--to-funded`, `--min-room`) wiping the switch | `write_local` keeps `late_entry`, like `time_size` (tested). |
| Late fill after the cancel | Existing adapter paths: a fill while CANCEL is pending gets its bracket. After retirement, the watch closes it at market with an alert. |

**Residual risks (not fixed, small):**
1. If a marketable limit fills only partly, the bracket covers the filled part and grows if the rest fills later. The
   unfilled rest is not cancelled at 45 s (the adapter's timeout cancel only covers a fully unfilled entry). The position
   can never exceed the ordered size and is never naked. At 1-3 MNQ, a partial fill is unlikely.
2. On the **funded** stage, B books its P&L from the model trade (the open price). A late fill up to 2 pts worse is booked up to
   $4 per micro too well. The real balance (hand_truth / broker) is the truth, and the gap is at most $12 a trade at 3 micros.
3. The late share of signals on the PC is still unknown (research caveat 1), so the monthly $ estimate (+$750 to +$900 at 1 in 4
   late on the funded 25K) is a range, not a promise.

## The data fix (tools/atlas_fills.units)
18 short HEDGE units (2021-2026, 5 of them in the 2026 base units) had a HEDGE exit read by `tools/second_mix.cut_at` from a
path whose prices sit 270-300 pts off the entry (it looks like a contract-roll offset). The same path's worst price already
showed the stop hit in its first minute. `units()` now books each one as a STOP at the stop (+ the stored 1 tick), at the first
path minute that reached the stop, and keeps the raw values (`raw_pts`, `raw_exit`, `capped`). `capped_units()` lists them.
Other tools that read `tools/atlas.account_units` / `second_mix.cut_at` directly (second_mix, bholds, scalp_na_combo) still
carry the artifact. The root fix belongs in `cut_at` and needs its own research re-run.

## Risk in one line
Flag OFF: zero (proved byte-for-byte on real bars). Flag ON: a late ATLAS entry can lose at most its structural stop plus 2
points per micro. The research's worst 2026 stop-out under E4 is $350, below the $600 day stop and the $752 room.
