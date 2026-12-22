# Foundry wave 2 lane s-dailyrev: daily mean reversion, pre-registration (2026-12-22, before any run)

Branch `night-1222-s-dailyrev`. `research/foundry/WAVE_BRIEF.md` + `WAVE2_BRIEF.md` apply (wave 2 wins). Written and committed
BEFORE any backtest of these rules; nothing below changes after a result is seen. Paper research only.

## Check first (rule 3)
- `python tools/mnemosyne.py search rsi2 ibs connors double`: Connors RSI(2) rejected 2026-11-17 (`rsi2_pub`: RSI2 < 10, exit
  close > SMA5, 1 micro: +$128 / +$451 / -$174 a month 2021-25 / 2026H1 / 2026H2) and 2026-12-07 (RSI2_A / RSI2_B as a
  one-session hold 18:00 -> 15:55 with a 1 x ATR10 stop); IBS rejected 2026-12-07 (IBS_A long < 0.2 PF 1.02 2021-24, IBS_B
  long/short); 3-day pattern rejected 2026-12-07 (PULL3_B, one-session hold). Double 7s: never tested.
- **Why re-tested anyway (marked "re-test"):** wave 2 allows multi-day / overnight holds, the lead assigned this family, and
  every earlier test either used a different parameter (RSI2 < 10, not the book's < 5), cut the hold to one session with an
  ATR stop instead of the source exit (12-07), or predates the FRESH Oct17-Dec17 period and the $250-risk sizing. Same data,
  so expectations are LOW: an earlier rejection stands unless every gauntlet line passes here.

## The four strategies (one parameter set each, from the source; daily bars = the RTH 09:30-16:00 session built from 5m)
| id | name | source | rule (long; short = mirror where stated) | main | neighbours |
|---|---|---|---|---|---|
| D1 | Connors RSI(2) | Connors & Alvarez, *Short Term Trading Strategies That Work* (2008), the 2-period RSI chapter | long: close > SMA200 and RSI(2, Wilder) < 5 -> buy at the close; exit at the first close > SMA5. Short: close < SMA200 and RSI(2) > 95 -> sell at the close; cover at the first close < SMA5 | 5 / 95 | 2 / 98 and 10 / 90 |
| D2 | Double 7s | same book, "Double 7's" chapter | long only (as the book): close > SMA200 and the close is the lowest close of the last 7 days -> buy at the close; exit at the first close that is the highest close of the last 7 days | 7 days | 6 and 8 days |
| D3 | 3-Day High/Low | Connors & Alvarez, *High Probability ETF Trading* (2009), "3-Day High/Low Method" (the brief's "3-day low") | long: close > SMA200, close < SMA5, and 3 days in a row with a lower high AND lower low than the day before -> buy at the close; exit at the first close > SMA5. Short: close < SMA200, close > SMA5, 3 days of higher highs and higher lows -> short; cover at the first close < SMA5 | 3 days | 2 and 4 days |
| D4 | IBS | Pagonidis, "The IBS Effect: Mean Reversion in Equity ETFs" (NAAIM 2014) | IBS = (close - low) / (high - low) of the RTH day. IBS < 0.2 -> buy at the close; IBS > 0.8 -> short at the close; exit at the next day's close | 0.2 / 0.8 | 0.15 / 0.85 and 0.25 / 0.75 |

## Common settings
- Bars: RTH daily OHLC from `H.load_bars(sym, "5m")` (back-adjusted, additive: SMA / RSI / IBS distances are unaffected).
  SMA = simple mean of the last N RTH closes incl. today; RSI(2) Wilder smoothing. Signals need full history (SMA200 = 200 days),
  so D1-D3 trade from about 2022-08 on NQ.
- "At the close" = the signal is known at the close of the day's last RTH 5m bar; market entry at the open of the next 5m bar
  (16:00 ET, = the close price) via `H.simulate`. Exit "at the close" of the exit day = the same (exit_time = that day's last
  RTH bar close). One position at a time: no new signal while in a trade (`one_at_a_time=True`).
- Costs: `H.simulate` unchanged ($1.90 per micro round trip + 1 tick slippage every fill). A position is forced out at a roll
  seam (harness rule, reason ROLL) and not re-entered.
- **Stop (main): none.** The sources trade without stops (Connors: stops hurt these systems), so the main version keeps the
  source exit only. Size: $250 per 1 x ATR(10) of the RTH daily range: micros = floor(250 / (ATR10 pts x $/pt)), min 1, max 40.
  (On NQ and ES this is 1 micro almost always: daily risk is wide.)
- **Extra reported variants (counted, never used to pick anything):**
  - S = the brief's default stop: 1 tick beyond the setup's extreme (long: the lowest low of the setup days, D1 / D2 / D4 the
    signal day, D3 the 3 pattern days; short: mirror), size = floor(250 / (stop distance x $/pt)), min 1, max 40.
  - L = the MFFU-legal form: same signals and exit days, but every day of the hold is one trade from the 18:00 reopen to 15:55
    ET (MFFU auto-closes at 16:10; the 18:00 -> 15:55 hold is inside one MFFU day), re-entered each 18:00 until the source
    exit fires at a close. Same size as main.
- Variants: 4 strategies x (main + 2 neighbours + S + L) = **20**. Deflated Sharpe uses n_variants = 20.
- Periods = `H.PERIODS` (2021-10..2025-12, 2026H1, 2026 Jul1-Oct16, FRESH Oct17-Dec17).
- ES: the same main rules on ES. ES 5m exists only from 2025-04-14, so SMA200 rules (D1-D3) have ES trades only from about
  2026-02; their "ES 2021-25 net > 0" line cannot be met with today's data (reported as "no ES history", which blocks STRONG
  until the ES history lands). D4 has no SMA and is checked on ES 2025-04-14..2025-12-31.
- Gauntlet + tiers exactly as WAVE2_BRIEF (STRONG / WATCH / FAIL; trade count never fails). Placebo n=200 side and time
  (`H.placebo`, the hold length is kept). Eval odds: bootstrap of trading days (zeros incl.) over all periods, 2,000 paths,
  120 days; 50K = +$3,000 with $2,000 EOD trailing (stops at +$100), 25K = +$1,500 with $1,000 (size capped 20 micros).
  Prices: Builder 50K $91.80, 25K $63 / $43, Rapid 25K $97.20. Correlation with live LIT / ATLAS days (`H.corr_with_current`).
- prop_note: main = overnight / multi-day holds: **no MFFU account allows them** (`docs/ACCOUNT_RULES.md`: every account is
  auto-closed at 16:10 ET). The L form is the only MFFU-legal version and is reported next to it.

## Re-run on the PC's data
`python -X utf8 research/foundry/s-dailyrev/run.py` (uses the full ES / NQ history automatically when `data/ltf/<SYM>NT_1m.csv`
exists: then ES gets its 2021-25 check).
