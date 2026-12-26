# s-nightly PREREG (2026-12-26, second-round row; the commit time is the proof, pushed before any run)

**Job.** One command, `python tools/nightly_strategy.py`, read only, under 3 minutes, that says in 5 plain lines whether the bots still behave as tested.
It never sends an order, arms, sizes, writes to an account, or tells him to trade. Trading stays off.

**15 checks, 5 lines** (3 checks a line; the line shows its worst check)
1. Data: newest NQ bar is fresh, no missing sessions, bars are sane
2. Same code, same trades: live model files agree, ATLAS / LIT settings match what was tested, saved trade lists unchanged
3. ATLAS form: last 20 and 60 trades against its own history, current losing run, current drop against tested drops
4. LIT form: the same three
5. Market and safety: volatility regime inside the tested range, trading pause still on, results file not stale

**Alarm levels are set by false alarms, not by taste.** A form check goes AMBER when the bot's own tested history is this bad under 5% of the time, RED under 1%,
using shuffled 5-session blocks of its tested trades. A drop is judged against the tested drop over the same number of trades.
**Test of the tool, fixed now**
- False alarms: run the form checks on every past session; share of nights with AMBER or RED while the bot was in its tested period. Goal: RED under 2% of nights.
- Power: take the tested trades, remove the edge (mean R set to zero) and count how many trades until RED. Reported as it is, also when it is slow.
- Broken inputs: a missing file, an old bar, a changed setting and an unreadable file must each give a clear line, never a green one, never a crash.
- Time under 3 minutes on this machine; the git tree is unchanged after a run.
**A check that cannot run says "not checked"; it never counts as green.** No numbers from the trading PC, no account money, no real-time price in the output.

## Amendment 1 (before any alarm was computed): the exact rules
Trades = both bots re-run from the live code on the repo's bars (tools/prometheus_nightly `lit_trades`, `atlas_trades`; about 8 s). ATLAS = its 3 members,
one trade at a time, 2 a day (the rule that it never opposes LIT is left out). R after costs. **Tested basis = 2026-01-01 to 2026-10-16**, the months both bots were
judged on; 2021-25 is only named next to it. Nights are looked at after the last closed trade. Shuffles: 4,000, 5-session blocks, fixed seed.
| # | Check | Amber | Red |
|---|---|---|---|
| 1 | newest NQ 5-minute bar, in CME sessions behind | 2 | over 3 |
| 2 | last 20 sessions: whole sessions missing, bars missing inside a session, impossible bars | 1 session or over 2% of bars | impossible bar or 3 sessions |
| 3 | last 10 sessions: 1-minute bars rebuilt into 5-minute bars, closes over 1 tick apart | over 1% | over 5% |
| 4 | fingerprint of the settings of both bots against the tested ones; the two LIT files agree | - | differs |
| 5 | old trades come out the same (LIT all to 10-16, ATLAS members in their overlap window) | any difference | over 10% differ |
| 6 | trades in the last 40 sessions, each bot, against shuffled tested months (two sides) | 5% | 1% |
| 7, 10 | mean R of the last 20 trades | 5% | 1% |
| 8, 11 | mean R of the last 60 trades | 5% | 1% |
| 9, 12 | losing run now, and drop now from the best point of the last 60 trades (each at half the level) | 5% | 1% |
| 13 | NQ 20-session mean day range in % and VIX, against the lowest and highest seen in the tested months | outside | over 25% outside |
| 14 | entry pause: read from the bot's own pause file when this machine has it, else "not checked" | - | pause expected and off |
| 15 | age of the saved bot health numbers his pages read | over 3 sessions | over 10 |
False alarms are counted on shuffled tested months (true by construction) AND on the real nights of 2021-25 and 2026, before and after 10-16.

## Amendment 2 (after the first run; both changes said openly)
1. Bug: check 2 counted Saturdays and Sundays as missing sessions (6 "missing", really 0). Fixed; the bars are complete.
2. The goal "RED under 2% of nights" was missed for the form lines: 2.6% ATLAS, 2.5% LIT on shuffled good months, because three checks share one line.
   One change, no search: form checks go RED under **0.5%** instead of 1% (10,000 shuffles). Amber stays. Judged once on new random seeds. The trade count keeps 1%.

## Amendment 3 (rule written before its run): real winners instead of the 60-trade average
Lane s-decay found the share of real winners (over 0.3R) a sooner alarm for ATLAS than the average result. Test: check 8 / 11 becomes "real winners in the last 60
trades". Extra scenario for both versions: trades drawn from the real 2021-25 days. **Swap only if, for BOTH bots, red within 3 months in the 2021-25 market is higher
and red nights in good months stay under 2%.** Otherwise the average stays. One threshold (0.3R, theirs), no search.
