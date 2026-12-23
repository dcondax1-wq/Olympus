# d-skip: sit-out rules on LIT + ATLAS (night 12-23, discretion wave) - PRE-REGISTRATION

Written and committed BEFORE any number of this lane was computed. Research only: no engine / live_model / server / sw.js file
is touched, nothing is armed, no order. Trading stays OFF (owner 12-22). Owner ask 12-22 22:20 ET: trade more like the pros, whose
edge is mostly NOT trading bad conditions.

## Already in docs/TESTED_AND_REJECTED.md (re-measured here only as part of the same table, NOT new ideas)
- Event days (skip / half / +-15 min / after-release): rejected 12-02, 12-10 (AEGIS), 12-20 (quant/events). R4 below is a NEW window
  (0..60 min AFTER the release) but the family is known-weak; flagged "prior family".
- LIT entry-tag skip rules (trend, EMA, chop, news, stop/ATR, late entry): 12-11 lit-autopsy, 0 of 14 pass. R3 (chop) flagged.
- ATLAS always-on chop shield (ADX): 12-11 atlas-shield rejected. R3 flagged.
- Day-type classifier routing: 11-26 rejected. R13 is a single fixed rule, not a classifier; flagged.
New ground (MNEMOSYNE: "nothing matches sit-out"): inside day, narrow overnight, holiday-thin week, VIX spike, 2-loss / big-win
daily stops, NQ-ES disagreement, into-10:00/14:00, Friday PM, lunch, first 15 min, 3-red-day cool-off, big gap.

## Trades (read-only replays, the same ones the 12-20 events lane used; engine NOT re-run)
- LIT: research/runs/lit_live.json (exact live-loop replay 2021-11..2026-10-14) + research/quant/events/replays/lit_fresh.json
  (to 2026-12-18). ATLAS: research/runs/atlas_base.json + replays/atlas_fresh.json. R incl. costs ($1.90 + 1 tick), as stored.
- $ = R x $250 fixed risk (like-for-like across periods); eval odds use the R stream (Builder 50K sim, tools/quant/events_study.eval_sim:
  target $3,000, EOD trailing $2,000, $1,000 soft day loss, risk = min(0.4 x room, $800) = owner-approved room_f 0.4).
- Near-miss book (research/foundry/s-book/book_trades.csv, the 8 wave-1 leaderboard near-misses): same rules, shown as a side table
  (no direction in that file -> R10 skipped there). Not a verdict on any live bot.
- LIT's "13-loss streak" = the 13 fresh LIT trades 2026-10-26 .. 12-18 (no target hit; the owner's "13 losses in a row").
- Honest limit: a rule REMOVES replayed trades; a setup that the engine would have taken later after a skipped one is not added.

## Periods
P0 2021-10-18..2025-12-31 | P1 2026 Jan-Jun | P2 2026 Jul 1-Oct 16 | P3 FRESH 2026 Oct 17-Dec 18 | ATLAS H2 = P2+P3.

## Context (every value known strictly before the trade's entry bar; NQ = data/NQ_5m.csv, ES = data/ES_5m.csv from 2025-04-14,
## VIX = data/VIX_1d.csv last close before the session date, events = research/quant/events/calendar_verified.csv use==True)
Session = CME day 18:00 -> 17:00 ET (harness.load_bars 'day'). RTH 09:30-15:55. ON = 18:00..09:25. ADR20 = mean of the prior 20
RTH ranges. A rule whose input is not known yet at the entry time (e.g. an RTH-open rule for a 03:00 entry) does NOT skip that trade.

## The 16 rules (fixed now; no thresholds tuned afterwards)
R1  inside day: prior RTH high < the RTH high before it AND prior RTH low > the RTH low before it -> skip the whole session.
R2  narrow overnight: ON range / ADR20 < 0.35 -> skip entries from 09:30 on (pre-09:30 entries unaffected).
R3  chop regime (prior family): daily ADX(14) on RTH day bars (Wilder), last value before the session < 20 -> skip the session.
R4  just after a big release (prior family): CPI / NFP / PPI (08:30) or FOMC (14:00) day, entry in [release, release + 60 min) -> skip.
R5  into the 10:00 / 14:00 releases: every weekday, entries 09:45-09:59 or 13:45-13:59 ET -> skip.
R6  holiday-thin weeks: the Mon-Fri week holds an NYSE holiday (weekday with no RTH bars) or a half day (< 70 RTH bars),
    or the date is Dec 20 - Jan 3 -> skip.
R7  VIX spike: prior VIX close >= 1.20 x the mean of the 20 closes before it, OR prior close >= +15% vs the close before -> skip day.
R8  two losses in a row: 2 trades of the same bot closed at a loss (R < -0.05) earlier this session, consecutively, both exited
    before this entry -> stop for the day.
R9  big win: a trade of the same bot closed at >= +3R earlier this session (exited before this entry) -> stop for the day.
R10 NQ and ES disagree: session change (last closed 5m bar before entry vs the 18:00 open) has opposite signs on NQ and ES -> skip.
    ES exists only from 2025-04-14: earlier trades are not skipped, so for ATLAS the 2021-25 test is incomplete (cannot pass).
R11 Friday PM: Friday entries at/after 12:00 ET -> skip.
R12 lunch: entries 11:30-13:29 ET -> skip.
R13 range-day forecast for trend trades (prior family): at/after 10:30, RTH open inside the prior RTH range AND first-hour
    (09:30-10:25) range < 0.35 x ADR20 -> skip entries from 10:30 on. Applied to every trade (LIT and ATLAS members alike).
R14 first 15 minutes: entries 09:30-09:44 ET -> skip.
R15 cool-off: the bot's last 3 trading days WITH trades each closed red (sum R < 0) -> sit out the next session.
R16 big gap: |RTH open - prior RTH close| > 0.5 x ADR20 -> skip entries from 09:30 on.

## Verdict rule (CLAUDE.md proof rules; 16 rules x 2 bots = 32 tests, 1 in 20 can win by luck)
- LIT PASS: net $ above live in P1 (pick) AND P2 (check). P0 and P3 reported as stress, not required.
- ATLAS PASS: net $ above live in 2026 H1, 2026 H2 (P2+P3) AND P0.
- Reported per rule and period: trades, trades/week, PF, net $, $/month, max DD $, $ saved (losers skipped) vs $ missed (winners
  skipped), Builder 50K eval pass % + median days (2026 starts), streak trades skipped (LIT).
- A PASS becomes an owner yes/no card. Nothing changes live without the owner. Fails get one dated line in TESTED_AND_REJECTED.md.
