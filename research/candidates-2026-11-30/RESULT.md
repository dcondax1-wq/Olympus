# Two stop-hunt candidates re-checked: Asia resweep hunt (sh_asia) and trend inducement hunt (sh_trend), 2026-11-30

Research only. No live file was changed: `live_model*.json`, `second_model.json`, `engine/` and account_b are untouched.

## Answer in one line

**Neither goes on money.** sh_asia = **WATCH** (paper only, see the gate below). sh_trend = **NO**.
The stored numbers re-run exactly, but they do not hold in the 6 weeks since the research. The audit already found that the
research picked these settings after seeing the "untouched" check period. In today's wild market the Asia hunt almost never fires.

## Why they are not trading money (the paper trail)

| where | what it says |
|---|---|
| `research/writeups/stophunt-audit.md` (2026-10-23, same day as the research) | 7 checks to break them. The code is clean (an independent rewrite gives 558/558 and 467/467 identical trades, no look-ahead). **The proof is not.** The two picks were number 9 and number 10 of their 12-pick shortlists, and they had the 2nd-best and the best Jul-Oct result of those 12, so the "untouched" Jul-Oct was in view when picking. A search re-run on data up to 2024 does not find them, and its trend picks lose in both 2025 and Jul-Oct. **Asia = WEAK, paper only. Trend = NOT REAL.** |
| `research/writeups/atlas-v2.md` (2026-10-25) | Best ATLAS lead = both hunts at half size. **Paper first**, for four reasons: the hunts were picked using 2025 and 2021-24, the audit called the trend pick luck, the trend hunt needs a limit order (account B only sends market orders), and 2025 still loses. Running as the ATLAS v2 PAPER SHADOW; the rule is to decide after 20+ hunt trades. |
| `docs/TESTED_AND_REJECTED.md` (2026-11-19, atlas-more-money) | Rejected: the hunts at half size on the FUNDED 25K (+$18 to +$93 a month, but more accounts lost: Jul-Oct 10.5% -> 12.2%, Jan-Jun 0 -> 3.8%) and the Asia hunt alone (Jul-Oct 18% of accounts lost). The fresh Oct 19 - Nov 19 hunt trades made -1.1R and 0R. |
| `second_model.json` | `"candidate": true` forces `"route": false` (never routed, never on account B). It shows the research numbers, not a forward record. |
| Forward paper record | Not reachable from the cloud: the shadow's state `data/live_state_atlas_v2.json` stays on the PC and is gitignored, and no PC day file has a hunt. The paper code is the backtest code (live replay 78/78 and 59/59, below), so the forward rows here are what the shadow logged. |

## Re-verified with today's code and data (to 2026-11-27)

Rules as stored. $500 risk a trade. Costs: $1.90 a micro round trip, plus 1 tick slippage on market entries and on stop / BE /
time / flat exits. Splits: H1 = Jan-Jun 2026, H2 = Jul 1 - Nov 27 2026. FWD = Oct 17 - Nov 27, the only period nobody had seen.

| hunt | split | trades | /week | win % | PF | net $ | $/month | max DD $ |
|---|---|---|---|---|---|---|---|---|
| **Asia** | H1 | 38 | 1.5 | 71 | 2.60 | +8,139 | +1,335 | -1,431 |
| | H2 | 43 | 2.0 | 58 | **1.30** | +2,474 | **+481** | -2,334 |
| | 2021-25 | 480 | 2.2 | 55 | 1.32 | +33,695 | +657 | -6,360 |
| | **FWD** | **3** | **0.5** | 67 | 0 | **-442** | -309 | -442 |
| **Trend** | H1 | 35 | 1.4 | 66 | 2.18 | +6,536 | +1,072 | -1,385 |
| | H2 | 30 | 1.4 | 63 | 1.82 | +4,273 | +831 | -1,027 |
| | 2021-25 | 408 | 1.9 | 60 | 1.51 | +39,733 | +775 | -4,968 |
| | **FWD** | **6** | 1.0 | 50 | 0.55 | **-643** | -450 | -998 |
| Both (1 position) | H1 / H2 / 2021-25 | 68 / 68 / 822 | 2.7 / 3.2 / 3.8 | 69 / 60 / 57 | 2.33 / 1.47 / 1.38 | +12,883 / +5,856 / +65,023 | +2,114 / +1,139 / +1,268 | -1,886 / -1,439 / -6,001 |
| | FWD | 9 | 1.5 | 56 | 0.42 | -1,084 | -759 | -1,439 |

- **Same trades as stored:** 558/558 (Asia) and 467/467 (trend) identical up to 2026-10-16, every $ the same.
- **Cost stress:** stop exits at 2 ticks (the factory's costs) and +1 tick each way keep 93-98% of every split. Costs are not the problem.
- **Look-ahead (re-derived on data cut at each signal close):** 23/23 Asia and 26/26 trend identical. This includes all 9 FWD trades.
- **Live paper code = backtest:** `tests.test_second_stophunt --quick` 18/18, replay 78/78 and 59/59.
- **The FWD trades:** Asia Oct 27 BE, Nov 13 BE, Nov 24 stop (-$442). Trend Oct 22 stop, Oct 23 target (+$796), Oct 28 two stops (-$999), Nov 2 BE, Nov 17 BE.
- **Why the Asia hunt went quiet:** the 5m ATR is 38 pts since mid-October, against 24 in Jan-Oct (the same wild regime that starves LIT). Most hunts now need a stop wider than the 80-pt cap, so they are skipped. The raw signals are still there (17.5 a week vs 18.6). Lifting the cap does not help: at 200 pts, FWD is 14 trades and -$1,292.
- **Trades per week:** both are below the owner's 2-4 a week on their own. Trend runs at 1.4 in both 2026 halves and Asia at 1.5 in H1. Only together do they reach 3.

### Eval speed (MFFU, a new eval started every session)

| setup | 2-week pass Jan-Jun / Jul-Oct | dead in 2 weeks Jul-Oct / 2025 / 2021-24 | eval path $ less $63 fees (H1 / H2 / 2025 / 2021-24) |
|---|---|---|---|
| ATLAS today, Builder 25K (today's executor, `tools/atlas_v2.score`) | 61.3% / 43.5% | 0 / 6.8 / 11.3% | +8,956 / +2,083 / -2,250 / -4,474 |
| ATLAS + Asia hunt (full) | **74.8% / 47.8%** | 0 / **11.6** / 13.2% | +11,714 / +3,034 / **-4,013** / +1,533 |
| ATLAS + trend hunt (full) | **58.8%** / 58.0% | 0 / 9.2 / 12.7% | +8,762 / +5,114 / -417 / +7,130 |
| ATLAS + both at half size (the v2 shadow) | 62.2% / 43.5% | 0 / 7.6 / 10.7% | +8,870 / +2,794 / -254 / +2,809 |
| Asia hunt alone, own 25K ($250) or 50K ($500) | 0% / 0% (median pass 31 sessions) | Jul-Nov 27% of evals fail | - |
| Trend hunt alone, own 25K / 50K | 1.6% / 0% (median 30 sessions) | 2021-25 32% fail | - |

- **Asia on ATLAS:** it lifts 2026 passes (+13.5 / +4.3 points). But 2025 money gets worse (-$1,763 on the path) and more evals go dead in 2025 (6.8% -> 11.6%).
- **Trend on ATLAS:** Jan-Jun passes get worse (-2.5 points). It fails the "both halves better" rule.
- **The v2 shadow (both at half size):** with today's ATLAS members it no longer adds 2026 passes (62.2 vs 61.3, 43.5 vs 43.5). The +12 points it showed on Oct 25 came from the older ATLAS.
- **Next to LIT on the 50K:** the research already found it adds eval fails (Asia: H1 fails 5.9% -> 12.6%; trend: 2021-24 fails 6.8% -> 12.0%). In FWD, LIT + hunts on one account = -$2,529 / -$2,731 vs LIT alone -$2,088.
- **ATLAS funded 25K:** already rejected on 2026-11-19 (more accounts lost, +$18 to +$93 a month). Today's executor agrees: 2026 payouts are flat or a bit higher, but in 2025 / 2021-24 51-77% of funded accounts are lost within 3 months, against 74% for ATLAS alone.

### Does it ADD to the portfolio or duplicate?

| daily $ correlation (H1 / H2 / 2021-25) | LIT | ATLAS | EMA | MACD | S/R | other hunt |
|---|---|---|---|---|---|---|
| Asia hunt | 0.08 / -0.02 / -0.01 | -0.10 / 0.11 / -0.03 | 0.00 / 0.09 / -0.04 | -0.09 / 0.02 / -0.03 | -0.11 / 0.07 / 0.06 | -0.03 / 0.01 / 0.02 |
| Trend hunt | 0.06 / -0.07 / 0.02 | 0.08 / -0.03 / 0.04 | 0.07 / 0.05 / 0.05 | 0.05 / -0.11 / 0.00 | -0.01 / -0.08 / 0.00 | |

- **Not a duplicate.** Every correlation is between -0.11 and +0.11.
- **But they crowd the one position.** On 55-79% of hunt days ATLAS also trades. On ATLAS's account (one position, first in wins), the hunts push out 2-14 ATLAS trades a half.
- **FWD on the ATLAS account ($500 a trade, first in):**

| ATLAS account | net $ | max DD $ |
|---|---|---|
| ATLAS alone | +$6,388 | -$2,740 |
| + Asia hunt | +$5,947 | -$2,739 |
| + trend hunt | +$5,438 | -$3,690 |
| + both | +$4,997 | -$3,690 |

  Since the research, the hunts cost ATLAS money.

## Verdicts

| strategy | verdict | why, in plain words |
|---|---|---|
| **sh_asia, Asia resweep hunt** | **WATCH (paper only)** | It is real-looking as a family and positive in every year 2021-26. But Jul-Nov is thin (PF 1.30, +$481 a month; -$461 without its 3 best trades; random-time placebo p 0.25). It is 3 trades and -$442 since the research. It barely fires in today's 38-pt-ATR market. On ATLAS it lifts 2026 passes but makes 2025 worse. |
| **sh_trend, trend inducement hunt** | **NO** | The audit found it NOT REAL: it was picked with Jul-Oct in view, a fresh search does not find it, and its family is below chance. Alone it is under 2 trades a week. On ATLAS it lowers Jan-Jun passes (61.3 -> 58.8%). It is 6 trades and -$643 since the research. It also needs a limit order that account B cannot send. |
| ATLAS v2 shadow (both at half size) | **NO** | With today's ATLAS it no longer adds 2026 passes: +0.9 / 0.0 points, Jan-Jun path -$86, Jul-Oct +$711. Forward it costs money. |

**WATCH gate for sh_asia** (all of these before any yes/no card):
1. 20+ forward trades after 2026-10-16. At today's ~0.5 a week that is months away.
2. Forward PF >= 1.3.
3. The 5m ATR back under ~30.
4. On ATLAS's account: neither 2025 money nor dead evals worse than ATLAS alone.

No owner card today. There is nothing to promote.

## Found on the way (for the lead)

- **A numba cache trap breaks the live hunts.** `tools/stophunt.py` compiles with `cache=True`. If anything imports it as a top-level `stophunt` (with `tools/` on sys.path), numba writes `tools/__pycache__/stophunt.*.nbi/.nbc`. After that, the live plugin (`engine/second.py` `_sh_run`, `from tools import stophunt`) fails with "No module named 'stophunt'" and both hunts read **error**. I triggered it here (the parity test went 9/18). Deleting those cache files fixed it (18/18). On the PC this would silently blank the shadow. A one-line guard in `_sh_run` (on that error, delete the stophunt cache files and retry) would make it safe. Not done here: this branch is research only.

## Files

All in `research/candidates-2026-11-30/`:
- `rerun.py`: the re-run on today's data, writes `trades_*.json`.
- `analyze.py`: splits, stress, evals, correlation and one-account combos, writes `analyze.json`.
- `atlas_eval.py`: ATLAS 25K paths with today's executor, writes `atlas_eval.json`.
- `lookahead.py`: writes `lookahead.json`.
