# Launch day: Monday Nov 16 (2026-11-16)

> **OLD: a plan for Nov 16. Do not follow these steps now.** What is live or paused now: the first hard rule in `CLAUDE.md`, then `STATE.md`.

Zlarior (MFFU 50K eval, LIT) and ATLAS (25K eval) trade for real from 02:00 ET. You arm them yourself at the PC (tools/bat/GO_LIVE_EVAL.bat, you type the phrase); nothing on the phone can trade, start or stop a bot.

## Your 3 steps
1. At 01:45 ET open the Olympus link on the iPhone. The Launch card must say Ready: Zlarior and ATLAS "LIVE, armed", feed fresh, no flags.
2. In the ntfy app the "Ready for 02:00 ET" push is there (silent). A loud "NOT ready" names what is wrong and its fix.
3. Anything red: do the one action in its row below. Nothing red: you are done; every entry and exit sends a push.

## 01:45 ET: what to look for
| On the Launch card | Good | If not |
|---|---|---|
| Zlarior 50K | LIVE, armed | PC: double-click tools/bat/GO_LIVE_EVAL.bat and type the phrase |
| ATLAS 25K | LIVE, armed | PC: double-click tools/bat/GO_LIVE_EVAL.bat and type the phrase |
| Feed | fresh (1-minute bar under 3 min old) | NinjaTrader: open the MNQ 5-minute chart, right-click > Indicators > LE_BarFeed > Add |
| Drawdown left | the same as the MFFU dashboard | send Claude a photo of both |
| Flags | none | the action written under the flag |
| Phone alerts | "Phone alerts on: last check ... min ago" | PC: double-click tools/bat/BOTS_BACK.bat |

## What each push means
| Push (ntfy) | What it means | Do |
|---|---|---|
| Ready for 02:00 ET | both bots running and armed, feed fresh, drawdown left per account | nothing |
| NOT ready for 02:00 ET | something is wrong before the first entry | the fix written in the push (fixed before 02:00: a Ready push follows) |
| Zlarior 50K / ATLAS 25K trade opened | an entry: side, micros, entry, stop, target, $ risk at the stop | nothing |
| Zlarior 50K / ATLAS 25K trade closed | the exit: how, +/- $ and R, drawdown left, today's $ | nothing |
| ... fill check: ... | NinjaTrader did something else than the bot planned | see the fill check table |
| FEED STALE | no fresh NinjaTrader bars: no new entries | NinjaTrader: open the MNQ 5-minute chart, right-click > Indicators > LE_BarFeed > Add |
| Bot down | the bot server on the PC does not answer or report | PC: double-click tools/bat/GO_LIVE_EVAL.bat (it brings the bot back) and type the phrase |
| Bot stopped | the server runs but the bot is stopped in entry hours | PC: double-click tools/bat/GO_LIVE_EVAL.bat and type the phrase |
| NinjaTrader closed | NinjaTrader is not running on the PC | PC: open NinjaTrader and log in |
| 50% / 75% of the drawdown used | the eval used half / three quarters of its room | nothing: the bot sizes down by itself |
| Daily loss limit near | today's loss is at 70% of the daily limit | nothing: the bot keeps its stops |
| Day Mon Nov 16: +$... | the 16:05 ET day summary per account | nothing |
| Back to normal | the problem is gone | nothing |

## Fill check flags (after a real trade)
| Flag | What it means | Do |
|---|---|---|
| NO STOP at NinjaTrader | the position has no stop order | NinjaTrader now: no stop order on it -> Positions > right-click > Flatten |
| wrong size | NinjaTrader filled other micros than the bot sent, or the stop covers fewer | NinjaTrader > Positions: not what the bot sent -> flatten it there |
| entry slippage / stop slippage | a fill more than 2 ticks worse than planned | nothing; tell Claude if it repeats |
| stop price off / target price off | the bracket is more than 2 ticks from the plan | NinjaTrader > Orders: check the stop and the target |
| costs above plan | slippage + commission more than 2 ticks a micro above the plan | nothing; the Sunday review looks at it |
| entry not filled | NinjaTrader refused or never filled the entry: no position | NinjaTrader: Control Center > Connections connected, MNQ chart with LE_BarFeed |

**Stop everything: double-click STOP_BOT.bat on the PC (orders at NinjaTrader keep their stop and target).**

## For Claude (how it is built)
| Piece | File |
|---|---|
| The Launch card (per bot: armed, feed, trades, $, drawdown left, flags; phone alerts) | `tools/launch_card.py`, `GET /api/site/launch.json` in `engine/live_site.py`, `tools/web_public/gate/launch.js` (only when the PC serves the site) |
| Entry / exit pushes per account, the fill check pushes | `tools/pc_report.py` (every 15 min), `tools/fill_check.py` (real fills vs the live loop's plan, read-only) |
| The 01:45 ET ready push | `tools/launch_card.ready_push` through `tools/pc_guard.py` |
| This page and its card | `tools/launch_day.py` writes `docs/LAUNCH_DAY.md` and `tools/web_public/gate/launch_day.json` (`--check` in the tests) |
| Tests | `python -X utf8 -m tests.test_launch_kit` |
