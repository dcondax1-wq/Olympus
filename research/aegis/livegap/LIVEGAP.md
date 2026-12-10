# Live vs backtest gap: the 12-10 nightly rows, checked (night-livegap, 2026-12-10)

Read-only research. Nothing live was changed: no PC code, no live_model files, no sizing.

## Answer in one table

| Row the 12-10 nightly reported | What it really is | $ | Verdict |
|---|---|---|---|
| SIZE: 50K Dec 3 traded 2 micros, backtest twin 1 (-$105) | 2 micros is exactly the live sizing rule on the 50K's real balance (+$2,113 at the Dec 2 close: $887 still needed, 2 micros cover it). The twin's 1 comes from the twin's own pretend balance (-$1,693, only $306 room) | -$104.52 vs the twin | **EXPECTED (the rule says 2).** No double-size bug |
| EXTRA: 50K Dec 2 02:30 +$338, no twin | ATLAS's MACD signal, sent by the combo lanes. The +$338.10 was the 25K #2's 1-micro row. The 50K's own row was 3 micros, +$1,014.30, and the report dropped it | +$1,014.30 (50K), +$338.10 (25K #2) | Not an extra. The audit tool filed it on the wrong account and checked it only against the LIT twin (fixed) |
| MISSED: 9 new, "+$1,641" | +$1,641 is the all-time MISSED total, not the sum of the 9 rows. 4 of the 9 were traded live, 2 were skipped by the one-position rule, 2 are real misses, and the cause of 1 is unknown | the 9 rows net about +$114 | 2 real misses (both already fixed or explained) |
| Cause label "auto-update HELD BACK" | Out of date. It was an open-ended entry ("to: now") from Nov 24. The PC ran current code on Dec 1 (3ff3275) and on Dec 9 (e0a6989) | - | The label no longer counts as a cause of missed trades (fixed) |

## 1. What I re-ran and what I could reproduce

`tools/livegap_daily.py` gets the twins from `tools/livegap.audit()`: LIT is `engine/lit.run_x`, ATLAS is `engine/second.run` on
`data/NQ_1m/5m.csv`. It compares them with the live rows in `tools/web_public/trading/trades.json` and with `data/pc_days/` (not
present in the cloud). It does NOT read data/board, data/pc_live or the ntfy feed. I also pulled the PC's status feed: 88 posts
covering Dec 9 11:37 to 23:32 ET. Its `le-live-ext` block "at" holds the PC's own closed trades per account, and "mf" holds the
balance curve per account. The trade part is saved as evidence in `research/livegap/feed_at_2026-12-09.json` (no account numbers).

- Cloud bars end **Thu Dec 3 16:59 ET**. trades.json live rows: ATLAS to Dec 2, LIT to Dec 3. Its data-branch days are Dec 2-4.
- Reproduced exactly (old code, bars to Dec 3): 50K Dec 1 09:04 LIT +$101.90 · 50K Dec 2 05:34 LIT -$0.10 · 50K Dec 3 SIZE -$104.52
  · ATLAS Nov 27 10:10 S/R -$243.75 · ATLAS Nov 30 02:10 MACD +$126.29 · ATLAS Dec 1 03:00 EMA -$0.12 · ATLAS Dec 2 MACD SLIPPED
  -$16.10 · EXTRA 50K Dec 2 02:30 +$338.10. The build also made a second EXTRA line (+$1,014.30), and the journal dropped it
  because its key repeated (same account, day, time and kind).
- **Not reproducible here** (no cloud bars after Dec 3): Dec 8 S/R +$124, Dec 9 EMA +$125, Dec 9 MACD +$125, plus one more row. That
  row is inferred: an ATLAS S/R winner of about 2R on Dec 4 10:15, worth about -$244. The same code to Dec 3 gives a MISSED total of
  +$1,510.83. The 4 later rows add about +$130, which gives +$1,641. So the reported figure is the running total since Oct 19 (it
  includes the PC-off week Nov 9-15, about +$1,300 of losers it happened to avoid). It is not the new rows.

## 2. SIZE, Dec 3 04:29 LONG (the most important item, real money)

**Verdict: EXPECTED (the rule says 2).** Evidence:

1. **One trade, one order.** trades.json has one 50K row and the PC feed has one 50K row for Dec 3: entry 04:29 at 27,386.75, stop
   27,334.75, target 27,685.63, 2 micros, out at 04:52 on the STOP, -$212.80 = 2 x 53.2 pts x $2. The LIT twin has the same
   trade at the same entry, stop and target. `tools/live_trades.pair` keys rows by (account, entry time), so two separate
   orders could never show as one row with q = 2.
2. **Not two strategies.** The ATLAS twin has no Dec 3 trade, and ATLAS funded and the Rapids have no Dec 3 row (data branch and feed).
   On a combo account, the combo's one-position rule (`engine/combo50k.py:29-36`, first in keeps the account) would block a second
   entry anyway. On Dec 2 at 05:34 it did exactly that.
3. **Not a re-entry, partial fill or hand trade.** It was one fill at the limit price, the exit says STOP (not HAND CLOSE), and it is
   the only trade that day (LIT takes 1 a day).
4. **The rule gives 2.** `engine/live.py:2942-2966` (`_equity_qty` -> `engine/sizing.lit_qty` with `eval_state`) leads to
   `engine/sizing.two_week_qty`. live_model.json lit_sizing: two_week, base "need", room_f 0.4.
   - Real profit before the trade: **+$2,113**. Source: the PC feed's 50K balance curve (x.mf eq [..., 1,099, **2,113**, 1,900,
     1,961, 1,565]), ending at NinjaTrader cash $51,565 (x.nt).
   - `sizing.py:837`: need = $3,000 - $2,113 = $887. One micro pays 298.88 pts x $2 - $1.90 = $595.86. 887 / 595.86 = 1.49, rounded up to **2**.
   - `sizing.py:868`: room cap = 40% x $2,013 room / $106.40 for one micro's full stop = 7. `sizing.py:870-871`: soft daily loss cap = $1,000 / $106.90 = 9.
     Neither cap binds, so the result is **2**. Any real profit from $1,809 to $2,404 gives 2.
5. **Why the twin said 1.** `tools/livegap.eval_size` replays only the LIT twin's own trades from Oct 19. That pretend book is at
   **-$1,693** with $306 of room, so the 40% room cap leaves 1 micro. The real account is $3,806 higher, from ATLAS combo wins
   (Dec 2 +$1,014.30, Nov 27 +$304.10), the owner's hand closes and the losers skipped Nov 9-15. A SIZE row against the twin's
   book is therefore not proof of anything. The tool now also sizes the trade on the real balance where it is known. If the two
   agree, the row is labelled `SIZE_TWIN`.

**The 25K #2 (whose row the old tool actually compared, see section 3) is less clear: INSUFFICIENT EVIDENCE.** It also traded
2 micros (-$212.80). On its real +$914 at the Dec 2 close (feed eq, NinjaTrader cash $25,454 now), the rule gives **1**
(need $586 < $595.86). On the bot's own book it would be about 3: the book is $658 below NinjaTrader, mostly the owner's hand
closes on Nov 30 and Dec 1 that the bot never booked (research/missed-audit-2026-12-01). 2 fits a book anchored at the Nov 30
close that still lacked the Dec 1 hand close (+$335), but I cannot see the PC's `data/broker_balance.json` or its sizing log.
If 1 was right, the extra micro cost **$106.40**. This is not a double send (one row, one fill). It is a size computed from a book
that was behind the real balance. Round 2 (SIZING_BRIEF.md): the same sizer gives 2 for any book from +$310 to +$900
at the real room, so the book lagged by $14 to $604. A $10 lag is enough to flip 1 micro to 2, which is within the
reconstruction's +/- $40, so this stays unproven.

**What could make a trade too big again tomorrow:** `engine/broker_balance.cap_state` (`broker_balance.py:343-360`) lowers the
*room* to the real number, but it never corrects the *profit* that the "need" rule uses. If the bot's book is below the real
balance (a hand close booked at the model's stop or at $0, or a missed day-close anchor because accounts.csv was stale at the close),
two_week sizes more micros than the rule would on the real balance. The 40% room cap and the soft daily loss still limit it, so it
cannot overrun the floor. The day-close auto-anchor (`broker_balance.py:264-300`) normally fixes this by the next session. Watch
the "Balance differs" push (drift over $50). Proposed fix (owner yes/no, it changes live sizing, and is NOT built): in an eval
mode, take the profit from fresh NinjaTrader cash when it is higher than the book.

## 3. EXTRA, Dec 2 02:30 LONG: which strategy, and why there was no twin

- **Sender: ATLAS MACD** (`macd_sweep`). All 4 accounts show the same trade: entry about 27,257, stop 27,236.25, target 27,427.5
  (about 8R), out on TARGET at 07:22. The ATLAS funded and Rapid rows carry m = MACD, and ATLAS funded only runs ATLAS. The ATLAS
  twin has MACD at 02:30 LONG, entry 27,257.5, stop 27,236.25, TARGET +7.955R. The LIT twin's Dec 2 trade is at 05:34. Sizes: 50K 3 micros
  +$1,014.30 (combo lane, `engine/combo50k.py`), ATLAS funded 2 micros +$676.20, Rapid 1 micro +$338.10, 25K #2 1 micro +$338.10 (`engine/combo25.py`).
- **Why no twin:** it was not missing data or different bars. Three problems in the audit tool caused it:
  (a) `tools/live_trades.ACCOUNTS` sets bot "LIT" for every 50K / 25K #2 trade, and `engine/live_board.py:901` tags every PC account
  trade "lit". `livegap_daily.extras` compared the row only with the LIT twin.
  (b) The 25K #2's rows say acct "zlarior" too, and `acct_of_row` mapped "zlarior" to the 50K.
  (c) The journal key (account | day | time | kind) then repeated, so the 50K's own +$1,014.30 line was dropped and the
  25K #2's +$338.10 line was kept under the 50K. The same account mix-up let `livegap.match` pair the 50K's Dec 3 twin trade
  with the 25K #2's row (both happened to be 2 micros).

## 4. MISSED: cause for each row (MISSED $ = minus the twin's $; plus = the miss avoided a loser)

| When (ET) | Account | Twin | $ | Cause | Evidence |
|---|---|---|---|---|---|
| Fri Nov 27 10:10 S/R LONG | ATLAS funded | TARGET +1.99R | -$243.75 | **real miss**: a stuck / torn position record, STARTUP DISARMED (fixed) | research/missed-audit-2026-12-01/RESULT.md; account_b.py:101-104; the 50K combo + Rapid took it, +$304 each |
| Mon Nov 30 02:10 MACD SHORT | ATLAS funded | STOP -1.03R | +$126.29 | **not missed**: traded; the owner closed it by hand at about +$180 (the cloud has no ledger for Nov 30) | missed-audit-2026-12-01 (the PC's fill check) |
| Tue Dec 1 03:00 EMA LONG | ATLAS funded | BE | -$0.12 | **not missed**: traded; the owner closed it, about +$333 | missed-audit-2026-12-01 (NinjaTrader realized) |
| Tue Dec 1 09:04 LIT LONG | 50K | STOP -1.0R | +$101.90 | **one-position rule**: the 03:00 EMA combo trade was still open in the bot's book | missed-audit-2026-12-01; the Rapid's LIT lane took it, -$101.90 (PC feed) |
| Wed Dec 2 05:34 LIT LONG | 50K | BE | -$0.10 | **one-position rule**: ATLAS MACD combo open 02:30-07:22 on the 50K | trades.json 50K row 02:30 to 07:22 |
| Fri Dec 4 ~10:15 S/R? LONG | ATLAS funded | ~+2R (inferred) | ~-$244 | **unknown**: the 25K #2 and both Rapids took the 10:15 S/R LONG (owner closed them by hand, +$18 to +$29); the feed's trade list has no ATLAS funded row, but that list is trimmed (it also lacks the 50K's +$61 day between Dec 4 and Dec 8 that its balance curve shows). The member is probably S/R: a 2R target at 10:15, like Nov 27 | PC feed "at" + "mf" |
| Tue Dec 8 S/R | ATLAS funded | STOP | +$124 | **real miss**: the PC bot froze 07:36-16:40 ET | STATE.md 2026-12-08 16:40 ET |
| Wed Dec 9 03:05 EMA SHORT | ATLAS funded | STOP | +$125 | **not missed**: traded on all 5 accounts (ATLAS 1 micro -$120.39) | PC feed "at" |
| Wed Dec 9 09:30 MACD SHORT | ATLAS funded | STOP | +$125 | **not missed**: traded (ATLAS 1 micro -$155.40; 50K and 25K #2 -$155.40 each) | PC feed "at" |

**$ by cause:** not missed, the cloud just lacks the ledger: +$376.17 (4 rows) · one-position rule (by design): +$101.80 (2) · real
misses: -$119.75 (2: stuck record -$243.75, Dec 8 freeze +$124) · unknown: about -$244 (1, inferred) · **total about +$114**.

Other causes checked:
- NinjaTrader down Dec 9 20:10-22:35: no LIT or ATLAS entry window then, so no effect.
- FEED STALE: the feed's verdicts show FEED blips on Dec 9 evening only, and no missed twin trade falls in one.
- account_b `MAX_AGE_S` = 45 s late-bar skip (`account_b.py:100, 1537`): seen once in the 12 h (Dec 9 22:30 ET, outside the windows).
  It is a candidate for Dec 4 but there is no evidence.
- Unarmed slot: the feed shows every account armed.
- Roll guard: the roll is Thu Dec 10, so it does not apply to these rows.

## 5. What I fixed (read-only research tools, not PC code)

`tools/livegap.py`, `tools/livegap_daily.py`, tests `tests/test_livegap_daily.py` (11/11 pass):
- Live rows go to the account in their trades.json key `ak`. Before this, the 25K #2's rows landed on the 50K. `match()` only looks at that account.
- A LIT-tagged row that matches an ATLAS twin trade is now kind `COMBO` on its own account, not `EXTRA`. Live trades after the last
  bar the twins have are no longer called EXTRA.
- A LIT twin trade that falls inside an open ATLAS combo trade on the 50K (the live row, or the ATLAS twin from Nov 27 on) is now
  kind `ONE_POSITION`, not MISSED.
- A twin trade on a day the cloud has no live ledger for (outside the data-branch days, after the Nov 26 day folders) is now
  `UNSEEN`, not MISSED. Known evidence from other audits is attached to the row.
- PC gaps: "auto-update HELD BACK" is info only and ends Dec 1 09:25. Added: Nov 27 stuck record (ATLAS funded and 25K #2 only), Dec 8 freeze,
  Dec 9 NinjaTrader closed.
- `data/pc_days` ledgers are now paired into trades with `tools/live_trades.pair`. Before, they were added raw with src "pc_days" and so
  never matched anything. The PC feed's saved trade lists (`research/livegap/feed_at_*.json`) are read too.
- SIZE: where the real balance before the day is known (`REAL_PROFIT_BEFORE`), the live rule is computed on it. If live equals
  that rule, the kind is `SIZE_TWIN`.
- research/livegap/daily.json and journal.jsonl were rebuilt to Dec 3 (+9 lines: 2 ONE_POSITION, 1 SIZE_TWIN, 1 MISSED, 2 UNSEEN,
  1 SLIPPED, 2 COMBO).

## 6. Open items and next steps

1. Get the PC's Dec 3-9 day folders (`python tools/data_pull.py --latest` after 16:05 ET) and the Dec 4-9 bars, then rerun
   `python -X utf8 tools/livegap_daily.py`. This settles the Dec 4 ATLAS funded S/R row and the 25K #2's Dec 3 book.
2. Owner yes/no (live sizing): make two_week's "need" use fresh NinjaTrader cash when it is above the bot's book (the 25K #2
   case, at most 1 micro, about $106 a trade).
3. Make the nightly save the feed's trade list every night, because the feed only keeps 12 h:
   `research/livegap/feed_at_<day>.json` (the format of the file saved here).
