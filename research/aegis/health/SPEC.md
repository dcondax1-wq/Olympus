# ORACLE strategy health monitor (AEGIS Doc 1, LIT-R04): pre-registered rules

Written and committed 2026-12-10 ~00:00 ET BEFORE the first run of `tools/strategy_health.py` (night-prometheus, lane
`health`). The thresholds below are fixed: they are not tuned after seeing results. A change is a new version of this file
with its own date and the reason, never a silent edit.

**What it is:** a WARNING light per strategy. It never switches, sizes, arms or stops a bot and never edits
`live_model*.json`, `second_model.json` or any engine file. Warnings go to the owner as plain words; any live change still
needs the full proof protocol (`.claude/skills/strategy-test/SKILL.md`) and the owner's yes.

## Strategies
LIT (Zlarior, `live_model.json` "lit") and each ATLAS member: EMA (London EMA pullback, `ema_lon_vix`), MACD (divergence at a
sweep, `macd_sweep`), S/R (NY sweep-and-reclaim, `sr_nyreclaim`). ATLAS as a whole is reported too (the three, pooled).

## Streams (one "signal" = one completed trade of one strategy, counted once however many accounts copied it)
1. **Backtest / shadow stream** = the registered baseline re-run on the newest futures bars in the repo
   (`tools/prometheus_nightly.py`, TradingView NQ1! exports in `data/`): LIT = `engine/lit.run_x` with the live settings;
   ATLAS members = the stored research trades (`research/second/{ema,md,sr}_best.json`, to 2026-10-13) + the live code
   `engine/second.run` replayed on the newer bars. This is the shadow record: every signal the rules gave, whether or not a
   bot was armed. Completed = the trade has an exit.
2. **Live stream** = broker fills the PC logged, from the repo only: `tools/web_public/trading/trades.json` (src "live"),
   `data/pc_days/*/trades.jsonl.gz` via `tools/live_trades.py` when pulled, `data/lit_journal.jsonl` rows whose source is
   not "backtest", `data/board/shared.jsonl` rows of kind "trade". Copies of one decision on several accounts (same entry
   minute, side, stop and target) are ONE signal; its $ is the fleet sum. A copy on a LIT account with the same entry, stop
   and target as an ATLAS member trade is attributed to that ATLAS member (ATLAS runs on every account).

## Window and reference
- Window: the **last 40 completed signals** of each stream (fewer when fewer exist; then the count is shown).
- Reference ("historical") = the backtest stream inside the registered period: LIT 2026-01-01 .. 2026-10-16 (picked on
  Jan-Jun, checked on Jul-Oct; 2021-25 is shown as a second line only, it used 5m entries); ATLAS members 2021-10-01 ..
  2026-10-16.
- Minimum sample to judge a check: 10 signals (below it the check says INSUFFICIENT, never OK).

## The six checks (each WARN or OK or INSUFFICIENT; warnings only)
| # | Check | Rule (WARN when) |
|---|---|---|
| 1 | Expectancy | mean net R per signal over the window < 0 (costs in) |
| 2 | Realized PF | gross won R / gross lost R over the window < 1.0 |
| 3 | Entry latency | any matched live signal entered more than **1 bar** after its backtest twin: 1 bar = 60 s for LIT on 1-minute-entry days, 300 s otherwise and for every ATLAS member (the entry-delay research `research/atomic/ROUND2.md`: 1 bar late ~ neutral, 2 bars late cut LIT Jul-Dec $8,454 -> $2,443). Price slippage vs the twin is shown in ticks (info). |
| 4 | MFE | the window's median MFE (best open profit before the exit, in R, from the bars) is below the **P25** of the reference distribution of rolling-40-signal median MFE |
| 5 | Signal frequency | signals in the last 40 sessions (as signals a week) below the **P10** of the reference distribution of the same rolling 40-session count |
| 6 | Live vs backtest | at least 5 matched pairs, the mean (live R - twin R) <= -0.25 R AND at least 60% of the pairs worse: persistent deterioration. Live signals with no twin and twin signals with no live fill are counted and shown (info: the bot may have been off) |

Matching a live signal to its twin: same strategy, same side, twin entry within 30 minutes of the live entry on the same
trading day (nearest wins).

## Honest limits (said on the page)
- Live signals are few (a handful a strategy), so live checks 1, 2, 4, 5 will mostly say INSUFFICIENT for weeks.
- The repo's live rows carry the bar time the PC logged, not the broker's acknowledgement time: entry latency here = live bar
  vs twin bar. True order-ack latency needs HERMES (PC timestamps: receipt, decision, submit, ack, fill).
- The cloud's bars end when the PC last pushed / the last TradingView export: the shadow stream stops there too.

## Addendum 2026-12-10 ~01:30 ET (before any result was read for it): attribution of "LIT" fills
Lead's data warning: the PC's board (`engine/live_board.py`) tags EVERY trade on a LIT account as LIT, ATLAS combo trades
included (Dec 9's two "50K LIT" losses, -$240.79 and -$155.40, were ATLAS; LIT took no trade that day). So a "LIT" tag from
a LIT account is not proof. Rule: a LIT-tagged live signal counts as LIT only when a LIT backtest twin exists (same day and
side, entry within 30 minutes; a LIT twin with the same stop within 1 point wins, then the closer stop, then the closer
time); with an ATLAS member twin instead it counts for that member; with neither it is **unattributed** and counted for no
strategy (shown as its own card). A signal the record names as an ATLAS member (bot ATLAS + member) keeps that member.
Thresholds unchanged.

## Addendum 2026-12-10 ~00:00 ET (round 2): shown, never in the six checks
- **Feed archive** (`research/feed_archive/`, `tools/feed_archive.py`): the PC's own closed board trades from its ntfy status
  posts are listed for the days no repo trade file has yet. They carry no prices, so they never enter a check. A LIT-tagged
  fill is shown as an ATLAS member only when the ATLAS account opened that member the same minute and side, or the PC's ATLAS
  board line says that member went that way at that minute; else **unattributed**.
- **Litbase lines** (`research/aegis/litbase/lines.json`, the litbase lane): LIT's "watch" and "probably broken" lines are
  shown as cards (warn when crossed); a crossed line adds one to the headline's warning count. Warnings only (LIT-R04).
Thresholds unchanged.

## Round 3 addendum (2026-12-10, lead)
- **Litbase lines, real shape** (`research/aegis/litbase/lines.json` from night-aegis-litbase e2ac20aa6): overall `status` / `action` /
  `probably_broken` / `say` = one card; each line (alarm_10, watch_20, confirm_30, broken_next10) = one card with its red / amber
  line in R and $, and the backtest twin and live states. A line's state = the worse of twin and live (RED > AMBER > OK; PENDING
  when neither has enough trades). RED / AMBER = warning, OK = ok, PENDING = info. Warnings only (LIT-R04): nothing is changed.
  `--litbase PATH` reads a copy (the committed health.json was built from a copy of that branch's file). Fixture:
  `tests/fixtures/litbase/lines_small.json`.
- **50K eval pass chance** (AEGIS fleet lane `research/aegis/fleet/results.json`, today's policy P0, row Z50): two cards (normal =
  2026 Jul-Oct-like, bad = 2021-25-like) + a table (30 / 60 days, 6 months, median sessions). A pinned copy of night-aegis-fleet
  2a962d81f is used while the file is not in the checkout: 88.2% vs 37.9% within 6 months. The 87.8% in the lead's note is the
  N1 / CA500 policies' Jul-Oct row; a 47.5% is not in the fleet results.
- **Feed archive location**: while the repo is public the archive stays in the scratchpad (tools/feed_archive.py gate);
  `--feed-archive DIR` or `FEED_ARCHIVE_DIR` points the health build at it; findings then say "the scratchpad copy".
