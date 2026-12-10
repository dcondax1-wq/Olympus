# Strategy health (ORACLE) 2026-12-10

6 health warnings across LIT and ATLAS (warnings only, no bot was changed); only 7 live signals exist, so mostly the backtest twin can be judged.

Rules: `research/aegis/health/SPEC.md` (pre-registered). Bars end 2026-12-03. Warnings only: nothing here changes a bot.

| Strategy | Backtest window | Backtest $ | Live signals | Warnings |
|---|---|---:|---:|---|
| LIT (Zlarior) | 40 signals 2026-08-11..2026-12-03 | $8,283 | 3 | backtest mfe, backtest frequency |
| ATLAS EMA | 40 signals 2026-06-24..2026-12-01 | $7,054 | 2 | backtest frequency |
| ATLAS MACD | 40 signals 2026-02-25..2026-12-02 | $11,413 | 2 | none |
| ATLAS S/R | 40 signals 2026-02-23..2026-11-30 | $5,317 | 0 | backtest frequency |
| ATLAS (3 members pooled) | 40 signals 2026-09-23..2026-12-02 | $9,477 | 4 | backtest frequency |

## Checks

| Strategy | Stream | Check | Value | State | Rule / note |
|---|---|---|---|---|---|
| LIT (Zlarior) | backtest | Expectancy (mean R) | 0.567 | OK | mean R < 0 |
| LIT (Zlarior) | backtest | Realized PF | 2.15 | OK | PF < 1.0 |
| LIT (Zlarior) | backtest | Median MFE (R) | 0.831 | WARN | median MFE < P25 1.109 R |
| LIT (Zlarior) | backtest | Signals / week (last 40 sessions) | 1.5 | WARN | signals/week < P10 2.0 |
| LIT (Zlarior) | live | Expectancy (mean R) | -1.02 | INSUFFICIENT | only 3 signal(s) of the 10 needed |
| LIT (Zlarior) | live | Realized PF | - | INSUFFICIENT | only 3 signal(s) of the 10 needed |
| LIT (Zlarior) | live | Median MFE (R) | 0.697 | INSUFFICIENT | only 3 signal(s) of the 10 needed |
| LIT (Zlarior) | live | Signals / week (last 40 sessions) | 0.38 | INSUFFICIENT | this stream does not cover the last 40 sessions |
| LIT (Zlarior) | live | Entry latency vs twin (s) | 0 | OK | 0 of 3 matched signals late; worst 0 s on 2026-10-28; entry price vs twin: 0.0, 3.0, 0.0 ticks |
| LIT (Zlarior) | live | Live minus twin (mean R) | -0.002 | INSUFFICIENT | 3 matched pair(s) |
| ATLAS EMA | backtest | Expectancy (mean R) | 0.705 | OK | mean R < 0 |
| ATLAS EMA | backtest | Realized PF | 2.69 | OK | PF < 1.0 |
| ATLAS EMA | backtest | Median MFE (R) | 1.274 | OK | median MFE < P25 0.829 R |
| ATLAS EMA | backtest | Signals / week (last 40 sessions) | 1.5 | WARN | signals/week < P10 2.0 |
| ATLAS EMA | live | Expectancy (mean R) | 2.805 | INSUFFICIENT | only 2 signal(s) of the 10 needed |
| ATLAS EMA | live | Realized PF | - | INSUFFICIENT | only 2 signal(s) of the 10 needed |
| ATLAS EMA | live | Median MFE (R) | 4.107 | INSUFFICIENT | only 2 signal(s) of the 10 needed |
| ATLAS EMA | live | Signals / week (last 40 sessions) | 0.25 | INSUFFICIENT | this stream does not cover the last 40 sessions |
| ATLAS EMA | live | Entry latency vs twin (s) | 0 | OK | 0 of 2 matched signals late; worst 0 s on 2026-11-06; entry price vs twin: 9.0, 11.0 ticks |
| ATLAS EMA | live | Live minus twin (mean R) | -0.114 | INSUFFICIENT | 2 matched pair(s) |
| ATLAS MACD | backtest | Expectancy (mean R) | 1.141 | OK | mean R < 0 |
| ATLAS MACD | backtest | Realized PF | 2.94 | OK | PF < 1.0 |
| ATLAS MACD | backtest | Median MFE (R) | 0.919 | OK | median MFE < P25 0.639 R |
| ATLAS MACD | backtest | Signals / week (last 40 sessions) | 1.12 | OK | signals/week < P10 0.75 |
| ATLAS MACD | live | Expectancy (mean R) | 3.555 | INSUFFICIENT | only 2 signal(s) of the 10 needed |
| ATLAS MACD | live | Realized PF | - | INSUFFICIENT | only 2 signal(s) of the 10 needed |
| ATLAS MACD | live | Median MFE (R) | 4.497 | INSUFFICIENT | only 2 signal(s) of the 10 needed |
| ATLAS MACD | live | Signals / week (last 40 sessions) | 0.25 | INSUFFICIENT | this stream does not cover the last 40 sessions |
| ATLAS MACD | live | Entry latency vs twin (s) | 0 | OK | 0 of 2 matched signals late; worst 0 s on 2026-11-18; entry price vs twin: 15.0, 2.0 ticks |
| ATLAS MACD | live | Live minus twin (mean R) | 0.1 | INSUFFICIENT | 2 matched pair(s) |
| ATLAS S/R | backtest | Expectancy (mean R) | 0.532 | OK | mean R < 0 |
| ATLAS S/R | backtest | Realized PF | 2.15 | OK | PF < 1.0 |
| ATLAS S/R | backtest | Median MFE (R) | 1.853 | OK | median MFE < P25 0.896 R |
| ATLAS S/R | backtest | Signals / week (last 40 sessions) | 0.88 | WARN | signals/week < P10 1.0 |
| ATLAS S/R | live | Expectancy (mean R) | - | INSUFFICIENT | only 0 signal(s) of the 10 needed |
| ATLAS S/R | live | Realized PF | - | INSUFFICIENT | only 0 signal(s) of the 10 needed |
| ATLAS S/R | live | Median MFE (R) | - | INSUFFICIENT | only 0 signal(s) of the 10 needed |
| ATLAS S/R | live | Signals / week (last 40 sessions) | 0.0 | INSUFFICIENT | this stream does not cover the last 40 sessions |
| ATLAS S/R | live | Entry latency vs twin (s) | - | INSUFFICIENT | no matched live signal |
| ATLAS S/R | live | Live minus twin (mean R) | - | INSUFFICIENT | 0 matched pair(s) |
| ATLAS (3 members pooled) | backtest | Expectancy (mean R) | 0.948 | OK | mean R < 0 |
| ATLAS (3 members pooled) | backtest | Realized PF | 3.01 | OK | PF < 1.0 |
| ATLAS (3 members pooled) | backtest | Median MFE (R) | 2.146 | OK | median MFE < P25 0.813 R |
| ATLAS (3 members pooled) | backtest | Signals / week (last 40 sessions) | 3.5 | WARN | signals/week < P10 4.38 |
| ATLAS (3 members pooled) | live | Expectancy (mean R) | 3.18 | INSUFFICIENT | only 4 signal(s) of the 10 needed |
| ATLAS (3 members pooled) | live | Realized PF | - | INSUFFICIENT | only 4 signal(s) of the 10 needed |
| ATLAS (3 members pooled) | live | Median MFE (R) | 4.237 | INSUFFICIENT | only 4 signal(s) of the 10 needed |
| ATLAS (3 members pooled) | live | Signals / week (last 40 sessions) | 0.5 | INSUFFICIENT | this stream does not cover the last 40 sessions |
| ATLAS (3 members pooled) | live | Entry latency vs twin (s) | 0 | OK | 0 of 4 matched signals late; worst 0 s on 2026-11-06; entry price vs twin: 9.0, 11.0, 15.0, 2.0 ticks |
| ATLAS (3 members pooled) | live | Live minus twin (mean R) | -0.007 | INSUFFICIENT | 4 matched pair(s) |

## Live vs twin

| Strategy | Day | Live entry ET | Twin entry ET | Latency s | Price vs twin, ticks | Live R | Twin R | Live $ (fleet) | Accounts |
|---|---|---|---|---|---|---|---|---|---|
| LIT (Zlarior) | 2026-10-28 | 03:43 | 03:43 | 0 | 0.0 | -1.03 | -1.02 | -$437 | 1 |
| LIT (Zlarior) | 2026-11-16 | 06:16 | 06:16 | 0 | 3.0 | -1.01 | -1.01 | -$129 | 1 |
| LIT (Zlarior) | 2026-12-03 | 04:29 | 04:29 | 0 | 0.0 | -1.02 | -1.02 | -$426 | 2 |
| ATLAS EMA | 2026-11-06 | 04:00 | 04:00 | 0 | 9.0 | -0.98 | -1.03 | -$169 | 1 |
| ATLAS EMA | 2026-11-17 | 08:20 | 08:20 | 0 | 11.0 | +6.59 | +6.87 | $1,792 | 1 |
| ATLAS MACD | 2026-11-18 | 04:50 | 04:50 | 0 | 15.0 | -0.92 | -1.04 | -$113 | 1 |
| ATLAS MACD | 2026-12-02 | 02:30 | 02:30 | 0 | 2.0 | +8.03 | +7.96 | $2,367 | 4 |

## PC board trades from the feed archive (days no trade file has yet; not in the checks)

| Day | Entry ET | Account | Board tag | Side | Qty | R | $ | Counted as | Why |
|---|---|---|---|---|---|---|---|---|---|
| 2026-12-09 | 03:05 | lit | lit | SHORT | 2 | -0.98 | -$241 | ATLAS EMA | the PC's ATLAS board line says EMA went short at 03:05 ET that day |
| 2026-12-09 | 09:30 | atlas | macd_sweep | SHORT | 1 | -1.02 | -$155 | ATLAS MACD | the record names the ATLAS member |
| 2026-12-09 | 09:30 | lit | lit | SHORT | 1 | -1.41 | -$155 | ATLAS MACD | ATLAS MACD opened the same minute and side on the ATLAS account |

## 50K eval pass chance by market (AEGIS fleet lane, today's policy)

| Market | Pass 30 d | Fail 30 d | Pass 60 d | Fail 60 d | Pass 6 mo | Median sessions to pass |
|---|---|---|---|---|---|---|
| normal (2026 Jul-Oct-like) | 79.4% | 8.0% | 86.9% | 11.4% | 88.2% | 7 |
| good (2026 Jan-Jun-like) | 84.9% | 4.3% | 93.5% | 5.7% | 94.1% | 8 |
| bad (2021-25-like) | 30.9% | 42.5% | 36.8% | 57.8% | 37.9% | 10 |

## LIT litbase lines (warnings only)

| Line | Label | Red below | Amber below | Backtest twin | Live | Status | Action |
|---|---|---|---|---|---|---|---|
| alarm_10 | Last 10 LIT trades | -4.19R (-$1,256) | -3.45R | RED -6.25R (-$1,382) since 2026-10-26 | PENDING (4 of 10 trades) | RED | look closer (not a stop) |
| watch_20 | Last 20 LIT trades | -1.31R (-$512) | -0.96R | OK +12.79R ($5,452) since 2026-09-28 | PENDING (4 of 20 trades) | OK | watch: if RED, look closer; not proof on its own |
| confirm_30 | Last 30 LIT trades | +2.84R ($594) | +2.84R | OK +16.81R ($6,142) since 2026-09-04 | PENDING (4 of 30 trades) | OK | confirms a broken LIT together with broken_next10 |
| broken_next10 | The 10 LIT trades after 2026-12-03 | -4.19R (-$1,256) | -4.19R | PENDING (0 of 10 trades) | PENDING (0 of 10 trades) | PENDING | probably broken: pausing LIT is the owner's call |

## Reference (the registered period of the backtest)

- LIT (Zlarior): 2026-01-01..2026-10-16, 120 trades over 206 sessions; MFE P25 of rolling-40 medians 1.109 R; signals/week P10 of rolling 40 sessions 2.0.
- ATLAS EMA: 2021-10-01..2026-10-16, 636 trades over 1293 sessions; MFE P25 of rolling-40 medians 0.829 R; signals/week P10 of rolling 40 sessions 2.0.
- ATLAS MACD: 2021-10-01..2026-10-16, 387 trades over 1293 sessions; MFE P25 of rolling-40 medians 0.639 R; signals/week P10 of rolling 40 sessions 0.75.
- ATLAS S/R: 2021-10-01..2026-10-16, 372 trades over 1293 sessions; MFE P25 of rolling-40 medians 0.896 R; signals/week P10 of rolling 40 sessions 1.0.
- ATLAS (3 members pooled): 2021-10-01..2026-10-16, 1395 trades over 1293 sessions; MFE P25 of rolling-40 medians 0.813 R; signals/week P10 of rolling 40 sessions 4.38.

## Findings

- [evidence] The repo holds 7 live decisions (11 account fills) across LIT and ATLAS, from the PC's last trades export. That is far below the 40-signal window: live expectancy, PF and MFE checks say 'not enough yet' for weeks, and only the backtest (shadow) stream can be judged today.
- [math] LIT backtest last 40 signals (2026-08-11..2026-12-03): Expectancy (mean R) 0.567 OK; Realized PF 2.15 OK; Median MFE (R) 0.831 WARN; Signals / week (last 40 sessions) 1.5 WARN.
- [evidence] All 7 matched live signals entered on the backtest twin's own bar (latency 0 s): the 'entry 2 bars late' risk from the entry-delay research is not showing in the few trades on record.
- [evidence] Attribution: the PC's board (engine/live_board.py) tags EVERY trade on a LIT account as LIT, ATLAS combo trades included (Dec 9's two '50K LIT' losses, -$240.79 and -$155.40, were ATLAS; LIT took no trade that day). So a 'LIT' fill counts as LIT only when a LIT backtest twin exists; with an ATLAS member twin it counts for that member; with neither it is 'unattributed' and counted nowhere. This run: 3 LIT by twin, 0 re-attributed to ATLAS, 0 unattributed. A tagging fix is coming on another branch.
- [unverified] The repo's live rows carry the bar time the PC logged, not the broker's acknowledgement time: true order latency (signal -> submit -> ack -> fill) needs HERMES timestamps from the PC.
- [evidence] ATLAS live entries vs the backtest twin's price: +9, +11, +15, +2 ticks (+ = worse; mean +9.2). LIT: +0, +3, +0 ticks. Each tick is $0.50 a micro; the twin's R already includes its own modelled costs, so the live-minus-twin R column is what the gap costs.
- [evidence] Backtest signals since each strategy's first live fill with no live fill: LIT (Zlarior) 5, ATLAS EMA 4, ATLAS MACD 1. Usually the bot was busy (one position per account, LIT 1 a day, ATLAS block) or not armed; the PC's own skip log would say which.
- [evidence] Dec 9 from the feed archive (the PC's own status posts, the scratchpad copy; the repo is public): lit lit 03:05 ET SHORT 2 MNQ -$241 -> ATLAS EMA; atlas macd_sweep 09:30 ET SHORT 1 MNQ -$155 -> ATLAS MACD; lit lit 09:30 ET SHORT 1 MNQ -$155 -> ATLAS MACD. A 'LIT' fill counts for an ATLAS member only when the ATLAS account opened that member the same minute and side; the rest stay unattributed (no prices in the posts, bars end 2026-12-03). None of them enters the six checks.
- [hypothesis] Shadow signals (recorded even when a bot is off) come from: (1) this backtest twin on the newest bars, every night in the cloud; (2) the PC's own paper ledger (engine/second.run records every ATLAS member signal, routed or not; the data branch trades.jsonl.gz rows tagged mode paper) once the PC can push again; (3) the cloud's LIT paper twin (research/odeon/cloud_trades.json).
- [math] 50K eval pass chance (AEGIS fleet lane, 1000 simulated paths, today's policy P0, night-aegis-fleet 2a962d81f (pinned copy)): normal (2026 Jul-Oct-like) 88.2% within 6 months, 86.9% pass / 11.4% fail within 60 days; good (2026 Jan-Jun-like) 94.1% within 6 months, 93.5% pass / 5.7% fail within 60 days; bad (2021-25-like) 37.9% within 6 months, 36.8% pass / 57.8% fail within 60 days. A model of the eval rules on resampled trades, not a promise; the bad-market row uses LIT's 5m entries (2021-25 has no 1m LIT).
- [evidence] LIT's litbase lines (research/aegis/litbase/lines.json, 2026-12-10T04:57:33Z): overall RED (look closer (not a stop)); alarm_10 RED (twin RED -6.25R (-$1,382) since 2026-10-26, live PENDING (4 of 10 trades)); watch_20 OK (twin OK +12.79R ($5,452) since 2026-09-28, live PENDING (4 of 20 trades)); confirm_30 OK (twin OK +16.81R ($6,142) since 2026-09-04, live PENDING (4 of 30 trades)); broken_next10 PENDING (twin PENDING (0 of 10 trades), live PENDING (0 of 10 trades)). Warnings only: the owner decides; no rule, size or arming changes by itself (LIT-R04).

## Live sources read

- trades.json: 11 live account fills (built 2026-10-25 15:38, data branch to 2026-12-04)
- data/pc_days: none pulled in this checkout
- lit_journal.jsonl: 0 non-backtest rows
- board: 0 trade rows
