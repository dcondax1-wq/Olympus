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
