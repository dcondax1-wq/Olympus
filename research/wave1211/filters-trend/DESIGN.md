# WAVE 1211 lane filters-trend: pre-registered design (committed BEFORE any result was looked at)

Owner 2026-12-10: "Look deeper into LIT, deeper into EMAs, MACD ...". Question: does a trend / momentum / regime filter at the
entry bar (EMA side / slope / stack, MACD histogram, ADX) remove LIT or ATLAS losers without removing more winners?

## What is new vs docs/TESTED_AND_REJECTED.md
Earlier single checks (2026-12-07 ORB grid: ATLAS 1h EMA50 trend per member; 2026-11 setup_grade daily SMA20 / 1h EMA 20/50
against; LIT 1h / 15m trend skip in the structure lane; 2026-12-08 20-day trend tercile gate) each tested ONE trend definition on
an older code / data cut. New here: one family of 12 rules on the CURRENT live LIT (live_model.json, identity-checked replay
research/dol-targets-2026-12-01/lit_run.py, 0 mismatches required) and the CURRENT 3 ATLAS members (identity-checked copies,
research/aegis/regime/run_round2.atlas_trades, 0 mismatches required), data to 2026-12-03, MACD on 3 timeframes, ADX (never
tested), a 5-signal vote, and one Holm correction over all 24 variants. Rules F01 / F04 overlap the earlier checks on purpose (the
owner named EMAs); if they lose again that is a confirmation, not a new finding.

## Features (no look-ahead: only bars whose CLOSE time <= entry time; a bar's time = its OPEN in data/*.csv)
Source: data/NQ_5m.csv, NQ_15m.csv, NQ_1h.csv (TradingView NQ1! futures). EMA = standard EMA (alpha 2/(n+1)) on closes, seeded at
the first bar. MACD = EMA12 - EMA26, signal EMA9, hist = MACD - signal. ADX14 / +DI / -DI = Wilder 14 on 5m. Side s = +1 long, -1 short.
"Price" = the close of the last closed 5m bar before entry.

## The 12 rules (each = SKIP the trade when the condition is true)
| id | skip when |
|---|---|
| F01 | price on the wrong side of the 1h EMA50 (long below / short above) |
| F02 | price on the wrong side of the 1h EMA200 |
| F03 | 5m EMA21 slope against the trade (EMA21 now vs 3 closed 5m bars ago, sign != s) |
| F04 | 1h EMA stack against (long: EMA9 < EMA21 < EMA50; short: EMA9 > EMA21 > EMA50) |
| F05 | 5m EMA stack against (same on 5m) |
| F06 | 5m MACD histogram against (sign != s) |
| F07 | 15m MACD histogram against |
| F08 | 1h MACD histogram against |
| F09 | 5m ADX14 < 20 (chop) |
| F10 | 5m ADX14 >= 25 AND the DI lines against (long: -DI > +DI; short: +DI > -DI) = strong trend against |
| F11 | 15m EMA21 side AND 1h EMA21 side both against (two-timeframe against) |
| F12 | vote: >= 4 of 5 against {F01, F03, F06, F07, F08} |

Each rule is run on LIT (1 variant) and on ATLAS as one book (EMA + MACD + S/R members together, 1 variant) = 24 variants.
Per-member ATLAS numbers are reported as information only (not extra picks).

## How a skip is applied
- LIT: Mode A (the live way): the skipped setup goes into the engine's skip_keys, the day stays free, a later passing setup may
  trade (fixed point, research/aegis/regime/run_regime.mode_a). Mode B (pure removal) reported as info.
- ATLAS: the trade is removed (members are independent; a member does not re-fire after its one signal), as run_round2 did.

## Money / costs / size
- LIT: live sizing + costs of lit_run.py (the 50K eval path, as all LIT lanes report). 2021-25 = LIT on 5m (no 1m data).
- ATLAS: $500 risk a trade, micros, backtest cost (12 ticks in / 10 out incl. 1 tick model) AND the measured cost (+4.9 ticks per
  entry, +1 exit; research/aegis/regime/run_round4 'measured mean (honest)'). Both reported.
- Eval speed: Builder 50K (rl.eval_speed: +$3,000, $2,000 EOD trailing) at the stated size; Builder 25K (+$1,500, $1,000 EOD
  trailing, lock +$100) at HALF the size (same risk share of the max loss). Median trading days to pass, pass % / fail % within 10
  and 30 sessions, every start.

## Pass rule (fixed now)
LIT (pick on 2026 Jan-Jun, check on Jul-Oct and Oct 17-Dec 3):
  PICK: Jan-Jun net $ > base AND PF >= base. CHECK: Jul-Oct net > base AND Oct 17-Dec 3 net >= base AND 2021-25 (5m) net >= base - $1,000.
ATLAS (pick on Jan-Jun 2026, check Jul-Dec 3 2026 AND 2021-25), under the BACKTEST cost:
  PICK: Jan-Jun net > base AND PF >= base. CHECK: Jul-Dec net > base AND 2021-25 net > base; same signs under the measured cost.
Both: trades/week stays >= 2 (LIT 2-4 band; ATLAS book >= 2), 50K 10-session pass % not lower by > 2 points in Jan-Jun.
Significance: paired sign-flip permutation on daily $ differences over the CHECK days (10,000, seed 7), Holm over all 24 variants;
a candidate PASSES only with all gates AND Holm p < 0.05. Anything that wins only in-sample is a REJECTION.
