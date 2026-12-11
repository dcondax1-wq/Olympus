# wave1211 bot-errors: design (written before any result)

Three jobs (BRIEF lane row). No strategy change here: fixes and an audit only.

## 1. Never-bought slot (Rapid #3 phantom -$155)
- Cause seen in code: `engine/ninjatrader._account_not_listed` refuses an entry only for an account NinjaTrader listed within
  7 days and lost. An account it has NEVER listed (a slot whose Name was saved but the account never bought) counted as
  "unknown" forever, so every entry went out, never filled, and the lane ledger booked the twin's loss.
- Fix: a fresh accounts.csv that lists other REAL (non-Sim) accounts but never this one starts a clock (`unlisted_since`,
  kept in the state file). Still never listed `nt_unlisted_block_h` later (default 24 h, 0 = off) -> entry refused up front
  with an alert that says "remove the slot on /add-account/ or fix its Name". Listed once -> clock cleared.
  A list with only Sim accounts, a stale / missing file, or a read error proves nothing (never blocks).
- Tests: tests/test_exec_failures.py e4-e8 (Sim-only list, first look sends, 25 h refuses across a restart, listing clears, off switch).

## 2. Known reds (STATE.md line 37): fix each at the root, page or stale test, one helper.

## 3. Live vs backtest since Nov 1 (cloud data ends 2026-12-03)
- Backtest twin: research/twins-2026-12-02/collect.py re-run on data to 12-03 (identity-checked live simulators: LIT, ATLAS
  EMA / MACD / S/R), copy `collect_bt.py` -> `bt_trades_full.json` (not committed if large; the Nov-Dec slice is).
- Live: tools/web_public/trading/trades.json rows with src "live" (the PC's daily upload), day >= 2026-11-01.
- Match rule (fixed now): same bot (ATLAS member by its label), same side, entry within 30 minutes. Unmatched twin = MISSED,
  unmatched live = EXTRA, matched with |live R - twin R| > 0.25 R or a different exit kind = MISMATCH.
- $: live $ as booked; twin $ = twin R x the live trade's own risk $ (matched) or the prior audit's lane size (missed).
- Causes: research/missed-audit-2026-12-01 for Nov 1 - Dec 1 (taken as is, not re-derived); Dec 1 - Dec 3 from the code /
  labels / the board. Anything the cloud cannot see = "not measured" (PC day folders end Nov 26 in the cloud).
