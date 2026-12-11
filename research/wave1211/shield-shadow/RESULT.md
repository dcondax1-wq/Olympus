# shield-shadow (WAVE 1211): BUILT. The ATLAS shield SW1 now runs as a PAPER SHADOW on the PC: it logs, it never trades.
1. Every ATLAS signal the bot takes gets tagged "the shield would skip it: yes / no + why" (adx / v09 / ema03). Nothing is blocked, sized or routed differently.
2. The switch: ON when ATLAS's own last 40 closed trades sum below **-1.58R (about -$470)**, OFF again at **0R**. Before 40 trades it says "warming up".
3. The rule flags match the research exactly: **1,427 of 1,427 ATLAS trades 2021-26** (R1 ADX, R2 V09, R3 EMA 03h), same bars, same math.
4. Proof it cannot change money: the same real Jan 14 2026 signal that the shield WOULD skip is routed with **identical orders, ledger, position record and logs** with the shadow off, on, on in its own thread, and crashing.
5. Where you see it: PC health page, "ATLAS funded record" line: "Shield (paper shadow): off, last 40 ATLAS trades +3.10R; 4 signal(s) tagged, 0 it would have skipped". Going live needs your own phrase after ~2 weeks of shadow (atlas-shield RESULT.md).

## What was built
| file | what |
|---|---|
| `engine/atlas_shield.py` (new) | line (40-trade sum, hysteresis, recomputed from scratch), flags (ADX14 5m, V09 break-and-retest, EMA hour), `tag()` -> PC-only log, `hook()` (after the order, daemon thread), `tiny()` for the post |
| `engine/account_b.py`, `engine/combo25.py` | 5 lines each, AFTER `route(act)` and its result handling, inside try/except: `atlas_shield.hook(self, k, tb, d, df5)` |
| `tools/pc_report.py` | core `ab.sw` = `{"on","l","n","t","w","u"}` (<= 60 B worst case, 42 B typical) |
| `tools/web_public/nq/pchealth_core.js` | one sentence appended to check 13 "ATLAS funded record"; never changes its colour |
| `tests/test_atlas_shield.py` (new, 28 checks), `tests/test_pchealth_df.py` (+2) | parity, switch, lanes, log, block, orders identical |

## Definitions (exact, from the atlas-shield code)
- Line source = the bot's own closed ATLAS trades: every ATLAS lane state file (`account_b.lane_files`: account B, Rapid lanes, combo
  lanes) + kept eval files `live_state_acct*.eval_*.json`; one trade per (member, entry_t) across lanes; R per micro = (pnl / qty) /
  ((risk_pts + 0.25) x 2 + 1.90) (= fleet_sim net_r). Before each session: trades closed on EARLIER sessions only.
- No PC code for the AEGIS 40-trade line existed (AEGIS item 1 "Claude does it" was never built): `atlas_shield.switch()` IS that line now;
  the post shows it as `ab.sw.l`.
- Rules: R1 ADX14 5m < 20 (MACD member < 18); R2 V09 (filters-levels `br_against`, last 24 closed 5m bars, PDH/PWH/ONH for a short,
  lows for a long, ON only after 09:30); R3 EMA member outside 03:00-03:59 ET. would_skip = switch ON and any rule.
- Bars: the bot's own df5 (closed bars only, last 6,000 = ~3 weeks: settled ADX + weekly level). Parity run used the same 6,000-bar cut.

## Files on the PC (never pushed: the repo is public)
`logs/atlas_shield/shadow.jsonl` (gitignored `logs/`): one row per tagged signal {t, day, lane, key, m, entry_t, dir, on, line, n, adx,
r1, r2, r3, sh, would_skip, why, miss, paper}. Trimmed to its newest half past 2 MB.

## Honest limits
- The research switch ran on the BACKTEST stream (every base trade); the PC uses the trades ATLAS actually closed (missed / skipped
  signals do not count, real fills and costs do). Until the PC has 40 closed ATLAS trades it reads "warming up".
- If the shield ever goes live, its own skips stop feeding the line (the research counted skipped trades too): a live version should
  keep a shadow stream of skipped signals. Not needed for the shadow.
- `u` ($ of would-skip trades) counts only trades the log tagged and a lane closed: it starts at $0 from the day this ships.
- Page version: `pchealth_core.js` changed, so the lead bumps its `?v=` when landing (helpers never edit build/version files).
