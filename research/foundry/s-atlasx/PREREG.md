# s-atlasx (Strategy Foundry wave 2, night 12-22): live ATLAS members in other sessions. PRE-REGISTRATION

Written before any run of this lane. Research only (no engine/, server.py, live_model*.json, second_model*.json, sizing, arming).
Rules: research/foundry/WAVE_BRIEF.md + WAVE2_BRIEF.md (wave 2 wins).

## Checked first (docs/TESTED_AND_REJECTED.md + `python tools/mnemosyne.py search atlas`) -> ALREADY REJECTED, NOT re-run
| idea | where rejected | why not re-run |
|---|---|---|
| ATLAS 3 members on ES (MES) | 11-13 E3 (line ~536), 11-30, 12-21 beyond1221 A1-A3 (line 50) | ES 5m still starts 2025-04-14: no new ES data. 3x rejected. |
| ATLAS NY afternoon 13:30-15:45 (EMA+MACD+S/R) | 12-15 night-1215 sessions V6 (-$19.0k / -$0.9k / -$0.5k, PF 0.74-0.86) | same data (+11 days) |
| ATLAS S/R Asia 19-23 | 12-15 V7 (PF 0.51 / 0.44) | same data |
| ATLAS S/R London 02-05 | 12-15 V5 | same data, not in this lane's sessions anyway |
| ATLAS members at ANY time 00:00-15:55 | 11-24 notime; 12-11 freq-c (+1,425 trades -$20.6k) | covers 00:00-02:00 and NY PM per member |
| ATLAS on more accounts | 12-15 atlasmore | sizing, not a session test |
MACD and S/R already trade NY AM live (MACD 09:30-11:00, S/R 09:30-12:00): nothing to add there.

## What is genuinely untested (this lane)
The 12-15 V7 log says: "ATLAS Asia for EMA / MACD is 'engine cannot test', not 'tested and failed'" (the MACD simulator flats every
evening trade on its entry bar because its 15:55 flat test is minute-of-day >= 955, and 18:00 = 1080). And EMA's own research grid had
an "am" window, but EMA in NY AM never went through a gauntlet. So:

| id | member (EXACT live rules + params from second_model.json, nothing re-fit) | ONLY change: entry window (ET) | neighbours (sensitivity only) |
|---|---|---|---|
| X1 | EMA `ema_lon_vix` (15m+1h EMA21>50 trend, pullback to 5m EMA50 sweeping a swing, 5m CISD, stop beyond the sweep wick, VIX-band target capped 8R, BE+costs at 1R, no Mondays, 1 a day, flat 15:55) | Asia 18:00-02:00 | 19:00-02:00, 18:00-01:00 |
| X2 | MACD `macd_sweep` (gen tf 5 osc line lv all; LIT level swept by 0.5 ATR, 5m CISD with MACD-line divergence, market entry, stop beyond the sweep extreme, VIX target, 15-min check, 1 a day) | Asia 18:00-02:00 | 19:00-02:00, 18:00-01:00 |
| X3 | EMA `ema_lon_vix` as X1 | NY AM 09:30-12:00 | 09:30-11:00, 09:30-13:00 |

Variants = 9 (3 main + 6 neighbours). The verdict uses the main window only.

## How (code in this folder only; tools/second_ema.py, tools/second_md.py, tools/atlas_es.py, tools/quant/* used READ ONLY)
- Generators = the research twins of the live members (tools/second_ema.py / second_md.py, as tools/atlas_es.members and
  tools/quant/atlas_port.py run them), run in a child process with only the window dict extended at runtime
  (EMA WINS / MACD KZ). A wrapped window (18:00-02:00) = the union of 18:00-24:00 and 00:00-02:00.
- The one logged mechanical fix, decided now: the members' rule "flat at 15:55" is applied as 15:55 of the CME session the trade
  is in (session 18:00 -> 17:00), i.e. an evening entry is flat by 15:55 the next calendar day, never on its own entry bar.
  For MACD this is a copy of second_md.sim_x in this folder with ONLY that flat test changed. Everything else is unchanged.
- If a generator yields 0 candidates in a window because a feature is built only for 02:00-15:55 bars, the cell is reported
  "cannot be ported without changing a rule" (no rule is changed to force trades).
- Data: NQ1! TradingView 5m 2021-10 -> 2026-12-17 (futures only), VIX daily. 5m execution (1m only exists from 2025-12-28).
- Costs: $1.90 per micro round trip + 1 tick slippage on market fills (the generators' own cost model = harness's).
- $: size = floor($250 / (stop pts x $2)) MNQ, min 1 (size follows the stop). Periods = H.PERIODS (2021-10..2025-12, 2026H1,
  2026 Jul1-Oct16, FRESH Oct17-Dec17).
- Gauntlet (WAVE2): STRONG = every period net > 0 and PF >= 1.15, placebo side AND time p < 0.05 (H.placebo, 200 draws,
  harness sim of the same signals), DSR >= 0.95 at n_variants 9, ES net > 0 over 2021-25 (ES not run: already rejected 3x -> this
  line is reported as FAIL-by-prior-test for every cell), both neighbours net > 0 2021-25, best month <= 40% of profit.
  WATCH = net > 0 every period, PF >= 1.10 over 2021-25 and over 2026 combined, raw placebo p < 0.10 (side or time), both
  neighbours net > 0. Else FAIL.
- Prop: MFFU Builder 50K ($3,000 target, $2,000 EOD trailing) / 25K ($1,500, $1,000) pass % and median days within 40 sessions
  from every start day (copy of research/foundry/orb eval_odds), prices 50K $91.80, 25K $63 / $43, Rapid 25K $97.20.
  prop_note: Asia cells hold across the evening into the next morning inside one CME session (flat 15:55) -> check ACCOUNT_RULES.
- Correlation with live LIT / ATLAS days: H.corr_with_current.

## Re-run
`python -X utf8 research/foundry/s-atlasx/run.py` (re-reads data/; picks up any new NQ bars, and ES history if it ever arrives).
