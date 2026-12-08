# Project Omega: incident history

Real incidents recorded in `STATE.md`, `docs/STATE_HISTORY.md` and `research/findings/LEDGER.md`, newest first, so the same failure is not rediscovered. Each row names its source.
Dollars or exposure are as the source states them; none are invented. Account ids are omitted. Status is the source's status at its date.
Add a row for every new incident (what happened, how found, fix, what now prevents it).

| Date | What happened | Impact | Fix / status | Source |
|---|---|---|---|---|
| 2026-12-07 | The nightly learning task never shipped since 11-28 (10 nights): a `KeyError usd_month` in `build_research_hub` and one ntfy 429 on the owner ask | No nightly learning output for 10 nights, silent | Fixed; `data_pull` retries 30/90/240 s; the trigger now reports SHIPPED / NOT SHIPPED to the lead | LEDGER.md 12-07 21:30 |
| 2026-12-07 | Health watch showed 4 warnings: truth_check read only 2 of 6 accounts from the lite PC post; paper twin by design; fleet plan monthly; keep-alive-covered clock | False warnings | All 4 resolved to 0 (pc 0c5c4d35f) | STATE.md 12-07 21:30 |
| 2026-12-07 | Rapid 50K #3 slot armed with keep-alive but NinjaTrader shows no account behind it | Keep-alive would fail on Dec 9-10 | Owner asked whether he bought it | STATE.md 12-07 |
| 2026-12-07 | Scroll lag on Market Brain and map pages (47 fps) | Phone lag | Hotfix 16:00 (pc 8058fb00a): 63 fps | STATE.md 12-07 |
| 2026-12-06 | PC update gate held a landing because the pc head failed its own self-test (stale expected dict; 9 engine modules with a bare `os.replace`) | A landing did not reach the PC | Fixed | LEDGER.md 12-06 |
| 2026-12-03 | Bot stopped from 18:58 ET (NinjaTrader closed, flat); `board.py` showed the cloud paper twin ($49,193) instead of the last live balance ($51,867): misleading by $2,674 | Wrong number while the bot was stopped | Board line fixed to prefer the last LIVE balance; owner told 19:51, 20:32, 20:47 | LEDGER.md 12-03 |
| 2026-12-03 | Remote Control folder on the owner's PC listed but not available to cloud sessions | The session could not run UPDATE or restart for the owner | Open (needs a Claude desktop update) | LEDGER.md 12-03 |
| 2026-11-30 | A position the owner closed by hand stayed "in trade, $0" and, on the combo 50K, blocked Zlarior until ATLAS's model exit | Missed-trade risk | Fixed on day-handclose e0ffc57ff, gate SAME 2,304 polls | LEDGER.md 11-30 |
| 2026-11-26 | The cloud rehearsal sandbox posted a fake "bot stopped / paper" status to the public topic on 11-25 19:43 ET | False alarm to the owner | Fix queued (day-noleak) | LEDGER.md 11-26 |
| 2026-11-25 | Server hung from about 17:22 to 00:36-00:45 ET and nobody was told | 7+ hours blind | `engine/hang_guard.py` restarts a hung server when flat and sends one Telegram line; stack dump to `logs/hang_stacks.txt` | STATE.md 11-26; docs/ERROR_SWEEP_2026-11-26.md |
| 2026-11-24 | PC update BLOCKED: the PC held the update back every 15 minutes; blocker `research/orderflow/results.json` | Fixes did not reach the PC | Root cause found; auto-park of hand edits (zero-touch 2) | STATE_HISTORY.md; LEDGER.md 11-24 |
| 2026-11-20 | PC auto-update rolled back every hour since about 01:01 ET: two screenshots named `hub_?h=bots-*.png` (Windows refuses `?`) | No landing reached the PC | Renamed (pc ef2862c2) + guard `tools/win_paths.py` | LEDGER.md 11-20 |
| 2026-11-20 | ntfy per-IP daily cap (250) hit at 09:45 ET; the PC went silent, alerts lost | Lost alerts on a live day | Fixed 58d8d701 (quota reserve) | LEDGER.md 11-20 |
| 2026-11-20 | MFFU 7-day inactivity risk: Zlarior 50K and 25K #2 last fill 11-16 | Sim profits forfeited at 7 days | Keep-alive built and switched ON (owner said yes) | LEDGER.md 11-20 |
| 2026-11-20 | ATLAS's passed-eval trades booked as "ATLAS funded 25K" (Trading page +$2,024, Friday push +$2,193, real funded profit $401) | Wrong $ on screens and wrong payout advice | Fixed that night | LEDGER.md 11-20 |
| 2026-11-20 | Home / Glance / Helios showed the cloud paper twin ($49,900) as Zlarior | Wrong numbers | Fixed (day-nqdash3) | LEDGER.md 11-20 |
| 2026-11-20 | The Olympus repo was public although the owner asked on 11-19 for private | Strategy and notes readable | Owner step pending (ASC-123); `history_scan` run first | LEDGER.md 11-20; STATE.md |
| 2026-11-20 | Rapid EOD 25K "refused: start config is not armed" after STOP/START | The Rapid traded nothing | Weekend landing fixed START BOT arming | LEDGER.md 11-20 |
| 2026-11-18 | The 25K #2 eval could trade opposite to ATLAS's funded 25K while ATLAS's close was slow (MFFU cross-account hedging) | Hedge breach risk for every account | HIGH FIX shipped (night-rehearse, `engine/multi_account.py`); evals need UPDATE.bat | STATE.md |

## Patterns worth keeping in mind

1. **Silence is the most expensive failure** (ntfy cap, server hang, nightly learning): every job needs a heartbeat and a SHIPPED / NOT SHIPPED line (CITADEL objectives).
2. **Wrong numbers on screens** (paper twin as live, eval trades as funded): reconcile three ways (NinjaTrader, MFFU, `trades.json`), label sim vs real (MIDAS objectives).
3. **Update path fragility** (Windows file names, held updates): the update gate and self-test are production safety, not paperwork.
4. **Hand actions the bot cannot see** (hand close, hand trades, hedges): guards must model them (AEGIS objectives).
