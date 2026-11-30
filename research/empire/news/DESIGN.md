# Empire news: trade the news instead of sitting out (pre-registration, 2026-11-30, BEFORE any run)

PAPER RESEARCH ONLY. Follows the 2026-11-26 news playbook (N1-N6: first-range breaks, spike fades, holds: 0 pass). These 4
are NEW ideas (second move after a pullback / failed first move / FOMC drift). Code `research/empire/news/news2.py`.
Data: NQ 5m futures 2021-11..2026-11-27 (same bars everywhere; 1m only exists for 2026 = too short). Calendar:
`data/news/events.csv` via `research/news/news.py calendar()`: CPI / NFP / PPI 08:30 (130 days, 2021-23 incomplete, NFP by
first-Friday rule), FOMC 14:00 (41). n is small by nature; every cell reports n.
Costs: $1.90 a micro round trip; news slippage +4 ticks on every market entry and +4 on stop / market exits (targets fill
at the limit). Stress run 8 + 6. Sizing $250 risk a trade (MNQ), one trade per event, stop 1 tick beyond the named extreme.
Impulse bar r0 = the 08:30-08:35 bar (FOMC: 14:00-14:05), body >= 0.5 x ATR5(prior bar), direction D = sign(body).

- E1 08:30 SECOND MOVE (continuation after a pullback): the 08:35 or 08:40 bar closes against D without closing back through
  r0's open; the NEXT bar's open (08:40 or 08:45 only) enters D; stop 1 tick beyond the pullback extreme; target 2R; flat 10:30.
- E2 08:30 FADE OF A FAILED FIRST MOVE: the 08:35 or 08:40 bar closes back through r0's open (against D); enter -D at the
  next open (<= 08:45); stop 1 tick beyond the impulse extreme (r0 / pullback extreme); target 2R; flat 10:30.
- E3 FOMC DRIFT: D = sign(close of the 14:25 bar - open of the 14:00 bar), needs |move| >= 0.5 ATR5; enter D at the 14:30
  open; stop 1 tick beyond the 14:00-14:30 range's other side (skip if risk > 125 pts); no target, out 15:55.
- E4 FOMC SECOND MOVE: E1's rule with r0 = 14:00-14:05, pullback bar 14:05 / 14:10, entry 14:10 / 14:15, 2R, flat 15:55.
Judge by the owner's rule: pick on 2026 Jan-Jun, check Jul-Nov 20, check 2021-25: PF > 1 AND net > 0 in all three, plus the
placebo (same clock on non-event days) PF and a 12-tick stress. 4 variants only (a win in one of 4 is still weak with n < 30).
Trades/week will be ~0.1-0.3 (news days only) => cannot be a stand-alone strategy; best case = a paper add-on card.
MFFU news rule: Builder evals / Builder funded allow news; Rapid FUNDED bans orders -2 / +2 min around Tier-1. All entries here
are >= 5 min after the release (08:35+, FOMC 14:10+ / presser 14:30 is NOT the release, but is the minutes/presser: FOMC
ban = statement time only), so legal where news is allowed (Zlarior 50K / 25K evals, ATLAS 25K Builder funded) and legal on
Rapid funded as long as flat by 07:58-08:32 etc.; checked in docs/ACCOUNT_RULES.md.
