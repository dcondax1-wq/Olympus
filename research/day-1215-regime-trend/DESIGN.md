# Regime-gated TREND / momentum family (day-1215-regime-trend) - PRE-REGISTERED before any result

Owner 2026-12-15 ~12:00 ET: "I don't want tests before like 2024. Research when these strategies were peaking, why they were
peaking, not just a set rule ... Be smart about it." Paper research only. Nothing here trades, sizes, arms or touches live config.
A second lane (day-1215-regime-revert) does the reversion / absorption family; this lane does trend / momentum / continuation.

## Window (OWNER OVERRIDE of the repo's "2021-25 + both 2026 halves" check)
- Data used: **2024-01-01 .. 2026-12-11 only** (NQ1! 5m TradingView export `data/NQ_5m.csv`; daily `data/GEX_1d.csv`,
  `data/VIX_1d.csv`, `data/VXN_1d.csv`, `data/CBOE_vol_1d.csv`; `data/news/events.csv` for CPI / NFP / FOMC dates).
  The ADR / threshold warm-up may read 2023-12 bars only to compute 2024-01's 14-day ADR (no trades before 2024-01-02).
- **Walk-forward.** Every gate decision for month M uses only trades and regime values dated before the 1st of M.
  Look-back = the trailing **12 months** (2025-01 learns on 2024-01..2024-12, 2025-02 on 2024-02..2025-01, ...; refit monthly).
  **Out-of-sample (OOS) = 2025-01 .. 2026-12-11** (~23.4 months). 2024 is learning-only and is reported as "in-sample".
- Daily regime values are the **PRIOR trading day's** value (strictly date < session date). Intraday values are only those
  known at the signal bar's close.

## The 6 setups (frozen; definitions copied from prior lanes where they exist, not tuned here)
Mechanics as research/day-1215-amt/DESIGN.md: RTH = 09:30-15:55 ET bars, session needs bar 0 at 09:30 and >= 70 bars; signal on a
bar's close, entry at the next bar's open; stop fills at the stop (or the open if it gaps through); stop+target in one bar = stop;
flat at the 15:55 bar's close; one trade per setup per day; MNQ $2/pt, **$2.90 per micro round trip**; ADR = mean RTH range of the
prior 14 sessions. Skip if risk < 4 pts.
1. **HPX - first-hour direction held to the close** (research/day-1215-flow, engine/of_flow.py twin HPX). d = sign(close of the
   10:25 bar - 09:30 open). Enter at the 10:30 open; stop 1 tick beyond the 09:30-10:25 range on the far side; skip if risk > 200
   pts. Half off at +1R (touch), the rest moves to break-even and rides to the 15:55 close. $ = 1 micro-equivalent.
2. **IMOM - market intraday momentum (Gao, Han, Li, Zhou 2018).** r1 = prior session's 15:55-bar close -> today's 09:55-bar close
   (= prior close to 10:00). d = sign(r1). Enter at the 15:30 open, exit at the 15:55 close (16:00). Protective stop = entry -/+
   0.25 x ADR (the paper has none; needed for sizing). One target: none (time exit).
3. **ODR - opening drive (Dalton).** Bars 0..2 (09:30-09:44): |close[2] - O| >= 0.15 x ADR and the 15-min range on the side
   against the move stays within 0.05 x ADR of O (one-directional open). Enter with it at bar 3's open; stop 1 tick beyond the
   15-min range's far side; target 2R.
4. **IBX - initial balance extension.** IB = bars 0..11 (09:30-10:30). The first bar j in 12..47 (closes by 13:30) that CLOSES
   beyond the IB high (low). Enter with the break at bar j+1's open; stop 1 tick beyond the IB midpoint; target 2R; skip if risk
   > 120 pts.
5. **BALGO - multi-day balance breakout** (research/day-1215-amt/amt.py rule 5, copied verbatim).
6. **VMIG - value migration continuation** (research/day-1215-amt/amt.py rule 7, copied verbatim).

## Regime variables and the pre-registered hypotheses (sign stated BEFORE any result)
Thresholds marked "trailing median" = median of that variable over the trailing 252 sessions ending the prior day (no look-ahead).
| id | variable (known before entry) | favoured bucket (the hypothesis) | why (WHY.md has the sources) |
|---|---|---|---|
| H1 | prior-day SqueezeMetrics GEX | GEX < trailing median ("low/negative dealer gamma") | Baltussen et al. 2021: dealers short gamma hedge WITH the move -> momentum into the close |
| H2 | prior-day VIX close | VIX >= 20 | Gao et al. 2018: intraday momentum stronger on high-vol days; trend days cluster in stress |
| H3 | prior-day VIX / VIX3M | >= 0.95 (flat or inverted term structure) | stress regime = forced flows, hedging with the move |
| H4 | today is a CPI / NFP / FOMC day (data/news/events.csv) | event day | Gao et al.: momentum stronger on macro-news days; information arrives in one direction |
| H5 | overnight range / ADR | < trailing median (quiet, compressed overnight) | compression -> RTH expansion; balance-to-imbalance |
| H6 | ADR5 / ADR20 (prior days) | > 1 (range expanding) | volatility clustering: trend days follow trend days |
| H7 | |today's open - prior close| / ADR | >= trailing median (big gap) | gap = new information / imbalance at the open |
| H8 | the setup's OWN trailing 3-month net $ (trades closed before the 1st of the month) | > 0 ("the setup is in season") | regime persistence; the owner's "when were they peaking" asked directly |

## Variants (counted; nothing added after the first run)
- Per setup: **U** = ungated; **G1..G8** = trade only in the favoured bucket of H1..H8 (fixed sign, walk-forward thresholds);
  **WF** = the learned selector: each month, among {U, G1..G8, and the 8 OPPOSITE buckets G1'..G8'} pick the one with the best
  trailing-12-month net $ per micro, requiring >= 20 trailing trades in that bucket; apply it to the next month only.
- Counted variants: 6 setups x (8 fixed gates + 1 WF) = **54 gated variants** (+ 6 ungated references). Holm over the 54.

## Report (OOS 2025-01 .. 2026-12-11, and 2024 in-sample for reference)
Per variant: trades, trades/week, win %, PF, net $ per micro, $/month, max DD $, stress net (-$2.45 a trade, ATLAS's measured
slippage), OOS by span 2025 / 2026H1 / 2026H2. WHEN table: per setup, monthly net $ and PF 2024-01..2026-12 (per micro), and the
Spearman correlation of monthly net $ with the month's mean regime value (descriptive, in-sample by nature, labelled so).
Eval speed (MFFU Builder per docs/ACCOUNT_RULES.md): 25K +$1,500 / $1,000 EOD trailing, 50K +$3,000 / $2,000 (floor locks at
start + $100, open losses count); risk = 0.4 x room per trade (owner-approved), micros = floor(0.4 x room / (risk_pts x $2 +
$2.90)), 0 = no trade; a start on every OOS session; pass % / fail % within 10 and 30 trading days. Overlap with LIT / ATLAS
(research/wave1211/bot-errors/bt_trades_full.json, to 2026-12-03): share of the variant's trade days on which neither bot traded.

## Statistics and the frozen bar
- p_dir (is it an edge): the same OOS trades with coin-flip directions (stop / target mirrored), 2,000 seeds; p = share with net
  >= actual. **Holm over the 54 gated variants.**
- p_gate (does the gate add anything over the ungated setup): 2,000 random subsets of the ungated OOS trades of the same size;
  p = share with net >= the gate's.
- **SURVIVOR** only if, OOS: >= 40 trades, PF >= 1.30, net > 0 in each of 2025 / 2026H1 / 2026H2, stress net > 0,
  Holm-adjusted p_dir < 0.05 AND raw p_gate < 0.10. Everything else is REJECTED or at most a "lead".
- A survivor gets a paper module (OFF by default, imported by nothing in server.py / engine/live.py / engine/lit_live.py, with
  tests) and a $/month estimate at eval size. Nothing goes live without the owner's yes.
