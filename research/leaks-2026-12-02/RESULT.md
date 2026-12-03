# Leak ledger: live vs the backtest, every account, Oct 26 - Dec 2 2026 (find-leak-ledger)

Question: every $ the live accounts made differently from the backtest of the same trades (same model, same bars, costs in),
one bucket each, with the evidence. Read-only research + one bot fix (branch `find-leak-handmove`). Nothing live, no sizing,
no live_model*.json, no control file touched.

## Answer ($ = live minus backtest; minus = LEAKED, plus = came the other way)
| Bucket | Leaked | Windfall | Rows | What it is |
|---|---|---|---|---|
| Hand intervention | **-$675** | +$3,116 | 8 | 12-02 stop dragged to BE (-$675); 11-30 + 12-01 hand closes beat the twin (+$2,931 est.); 11-30 stuck record dodged a loser (+$140) |
| Platform error | **-$605** | +$690 | 3 | 11-27 torn NT state file -> STARTUP DISARMED (2 accounts); 10-27 wrong account name refused a loser |
| Not armed | **-$54** | $0 | 1 | 11-03 bot re-set up by hand after the 15:39 LIT signal |
| Late entry | **-$47** | $0 | 5 | Nov 6-20: price moved 3-22 ticks in the 3-5 s the market order took |
| Entry slippage | -$7 | +$29 | 5 | PC fill checks Nov 30 - Dec 2 (12-01 filled better) |
| Exit slippage | $0 | +$67 | 10 | stop fills / rounding after the entry part is taken out |
| Missed entry | -$1 | +$1,307 | 8 | PC bot OFF Nov 9-15: 7 twin trades, all losers (luck) |
| Size mismatch | $0 | $0 | 0 | every live size matched the account's own rule (missed-audit, lane sizes) |
| **Total** | **-$1,388** | **+$5,209** | | **net: live beat the backtest by +$3,821, almost all luck** |

Per week (Monday): Oct 26 +$690 · Nov 2 -$50 · Nov 9 +$1,307 · Nov 16 +$10 · Nov 23 -$601 · **Nov 30: -$682 leaked, +$3,148 the other way**.

Honest read: the bots themselves leak little now (-$47 late entries + -$7 slippage in 5 weeks). The real leaks were one bot bug
(fixed), one owner step (fixed) and one hand move. The +$3,821 is not skill: 7 missed losers while the PC was off and hand closes
that happened to land well. The research says hand exits lose over time (0 of 29 closer-target / lock / BE rules beat the far
target, research/targets-owner-2026-12-01; far targets pay for the reversals): 12-02 is what the other side looks like.

## Top 5 leaks (by $) and the fix
| # | $ | When / account | Cause + evidence | Fix | Status |
|---|---|---|---|---|---|
| 1 | -$675 (+$2 entry) | 12-02 02:30 ATLAS funded LONG 2 | owner dragged the stop to breakeven; NinjaTrader realized -$1 (PC post 12:45 ET) while the same trade hit +8R on the 50K / 25K #2 / Rapid (NT +$1,016 / +$339 / +$340). The bot also BOOKED it as TARGET +$676 and kept the account "in trade" | **Owner habit: never move a bot stop; the target alert (tpa) is the place for a hand exit.** Code: `find-leak-handmove` books a hand-moved stop / target at its real fill and frees the account at once | code fixed (branch); habit = owner |
| 2 | -$605 | 11-27 10:10 ATLAS funded + 25K #2 combo S/R LONG 1 | torn NinjaTrader state file after the 11-26 22:01 restart -> STARTUP DISARMED all day (gaps.json not_routed) | `ninjatrader._flat_by_account_row` clears it from NT's account row | fixed on pc (proved 12-01) |
| 3 | -$54 | 11-03 15:39 50K LIT | bot re-set up and re-armed by hand at 20:51, after the signal | auto-resume + Telegram /resume | fixed on pc |
| 4 | -$47 (5 fills) | Nov 6-20 ATLAS x4, LIT x1 | fills 3-21 ticks past the model, 3-5 s after the bar open = the price drifting during the order | fast entry (~1.8 s sooner): owner said YES 12-01, still OFF (PC-local switch): `python -X utf8 -m engine.fast_entry --on` at the PC. Worth ~$10-20/month | setting, owner |
| 5 | -$7 (net +$22) | Nov 30 - Dec 2 entry fills | PC fill check: +3 / +2 / -1 / -16.5 / -22 ticks | none needed (noise) | - |

## The code fix (branch `find-leak-handmove`, from origin/pc)
- `engine/ninjatrader.py`: a bracket stop / target fill retires the leg with its closing fill (`exit_fill_px`).
- `engine/hand_truth.py`: `moved_leg(h)` = a stop filled >= 1 pt on the PROFIT side of the bot's own stop (a slipped stop is
  always on the loss side, so it never trips) or a target filled >= 1 pt short of the bot's target; `outside_close(h)`.
- `LiveBot._hand_close_sync`, `AccountB.heal_hand_close`, `Account.heal_hand_close` use it: booked from the fill (exact,
  `pnl_src` "fill"), the account freed (no more "in trade" blocking the next signal), the model's later exit never booked.
  The bot's own stop / target fills (incl. its BE move, which updates the leg's stop) keep the old path.
- Gates: tests.test_hand_move 27/27, test_handclose, test_handclose_extras, test_atlas_miss 29/29, NT selftest 84/84 (+1),
  lit_live --quick, update_gate 3 sessions, smoke (see the commit / report).
- Not covered: a hand move filled after a restart (adapter history is per process; heal_stale + the 18:00 NT re-anchor own it).

## The repeatable tool
`python -X utf8 tools/leak_ledger.py` (read only) -> `research/leaks/ledger.json` (every row + buckets + weeks + top 5) and
`tools/web_public/trading/leaks.json` (phone card: "This week the bots leaked $682 vs the backtest: biggest = hand intervention
12-02 ($675, ATLAS 25K); +$3,148 came the other way (luck, not a plan)"). `--live` reads the PC's status post and appends
NinjaTrader's realized $ per flat account vs the bot's booked $ to `research/leaks/nt_days.jsonl`; a day >= $20 apart with no
evidence row shows as "other" until a cause is written in `research/leaks-*/evidence.json`. Suggested: run it in the nightly job
after `tools/livegap_daily.py` and once ~16:30 ET with `--live` (lead wires the phone card). Tests: tests.test_leak_ledger.

## Gaps (honest)
- 11-30 hand closes are the owner's "about +$900 / +$180 / +$180" (STATE), not NinjaTrader rows; ATLAS funded's 11-30 twin is
  assumed = the LIT stop (-1.01R). Marked est. in evidence.json.
- PC day folders in the cloud end Nov 26; a data ask was sent 12-02 12:50 ET (the PC answers after 16:00). Re-run the tool
  after `python tools/data_pull.py --latest` to replace estimates with fills / gaps.json.
- Exit slippage is "the rest" of each trade's gap after the measured entry part; trades with no twin row (12-01 Rapid LIT
  09:04 not closed in the post) are not in the totals.
- Sources: research/livegap/daily.json (Oct 26 - Oct 31), research/missed-audit-2026-12-01/rows.json (Nov 1 - Dec 1, lane
  sizes), research/atlasfill/forensics.json (fills), research/fastentry-2026-12-02 + the PC post of 12-02 12:45 ET (evidence.json).
