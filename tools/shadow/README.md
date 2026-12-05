# Paper shadow (strat/shadow): forward evidence for the hunt's survivors

Paper only. Pure Python 3.9+ stdlib. No orders, no accounts, no live code touched.

## The one command
    python run_daily.py        # after the close; safe any time, any number of times, catches up over missed days
Does three things: `shadow.py` (append newly CLOSED hypothetical trades to `ledger.jsonl`), `shadow_report.py`
(`SCORECARD.md`, `phone_card.json`, `decide.json`), `shadow_learn.py` (monthly; skips itself the rest of the month).
Other commands: `python shadow.py --replay` (self-test, 2 s: regenerates 2026 YTD and compares with `reference/*.csv`),
`python smoke_test.py` (8 s: replay, tamper guard, idempotent catch-up, open-trade guard, kill rules, report, learning).
Data: `SHADOW_DATA=<dir with NQ_5m.csv, NQ_1d.csv, VIX_1d.csv, news/events.csv>`; default finds `../data` or the scratchpad copy.

## What is registered (strategies.json v1, frozen 2026-12-04, sha256 checked on every run)
drive_base, drive_s3 (skip reversed drive + BE at +1R + one pyramid), sob_asia, sob_ny_f (gap>=0.25 and prior range<48th pct),
nr7_1h_f (<3h from session open), lonny_f (price already beyond prior-day extreme), asia_follow. 1 micro each, costs as in the
backtests. Editing a rule breaks the sha and the engine refuses to run: a change = a new `strategies_v2.json`, never an edit.
Forward starts `forward_start_day` (2026-12-04); earlier days are never logged (that is the backtest).
Each strategy is its own hypothetical book (one position at a time inside it; overlaps between strategies are not blocked).
Filters apply before the one-position rule (how it would trade live). Trades still open at the end of the data are not logged until closed.

## Ledger row
id, strat, ver, day, side, t_in/t_out (epoch), entry, stop, exit, why, pyramid, stop_pts, usd_micro, R, feat{move_atr, gap, vix, dow, ovn_ext, econ}.
`ovn_ext`: for 09:30+ entries, price beyond the overnight (18:00-09:29) extreme in the trade direction; earlier entries, beyond the prior session's high/low.
`econ`: high-impact event on that ET date (news/events.csv; refresh it or the flag silently reads 0).

## Scorecard rules (explicit, in strategies.json -> kill_rules)
KILL: PF < 0.8 after 40 trades; forward max DD > 2x the backtest max DD (from 10 trades); 3 losing months in a row.
WATCH: PF < 1 after 20 trades; DD above the backtest max; 2 losing months in a row; CUSUM alarm.
CUSUM: lower CUSUM on z=(trade $ - backtest mean)/backtest sd, k = half the expected edge, h = 10 (about 200+ trades between false alarms): "is it still the same edge".
Fewer than 20 trades = TOO EARLY. Status is advice; nothing retires itself. The backtest mean/sd are frozen in the registry.
Honest limit: filters on sob_ny_f / nr7_1h_f / lonny_f were chosen after looking at the hunt data, so expect forward PF below the backtest.
Weak spot: bar-based fills (open of the next 5m bar + slippage) say nothing about real MNQ slippage; check that on the paper account.

## Learning (shadow_learn.py)
Monthly, per strategy with >= 30 forward trades: 6 entry features, median split (weekday: best day vs rest), max-|effect| permutation null (2000 shuffles), so one p-value covers all 6. p < 0.10 = a LEAD in `LEARNING.md` and a line in the Decide list. It never edits a rule; a lead must pass the strategy-test protocol on the full backtest first.

## How to run it daily
PC: add one scheduled line after 17:05 ET (daily bars are in `data/` by then): `python tools/shadow/run_daily.py` with `SHADOW_DATA=data`
(copy this folder to `tools/shadow/`; keep `ledger.jsonl` + `strategies.json` in git so the history survives a PC rebuild).
Cloud alternative: a scheduled task, weekdays 17:30 ET: "pull Olympus pc, run python tools/shadow/run_daily.py, commit ledger.jsonl + SCORECARD.md + phone_card.json to pc". If a day is missed nothing is lost; the next run replays it.

## Wires the lead must add (these are forbidden files for helpers; nothing here edits them)
1. PC tool hook: call `python tools/shadow/run_daily.py` from the PC's end-of-day routine (the same place the bars import / `context_refresh` runs, after it).
2. Phone card: publish `phone_card.json` to `tools/web_public/<app>/shadow_card.json` (ship.py copy), then add one fetch + tile in the app that reads it
   (fields: headline, decide, strategies[].name/status/n/pf/net/dd/words). Registering the tile means `jarvis/apps.js` / `build_web_dashboard.py` / the `olympus.js` APPS table: lead only.
3. STATE.md "Waiting on the owner": show `decide.json` entries (max 5).
