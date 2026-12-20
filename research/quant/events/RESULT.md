# Event days lane (day-1220-quant-events) - RESULT. Verdict: NO card. 0 of 8 bot variants, 0 of 4 event strategies pass.

Pre-registered in PREREG.md (commit 9decace4, before any run). Code: `python -X utf8 tools/quant/events_study.py` (~30 s) ->
results.json + tables.md; calendar `python -X utf8 tools/quant/event_calendar.py`; LIT fresh trades `research/quant/events/lit_fresh.py`.
Tests: `python -X utf8 -m tests.test_quant_events`. Paper only, nothing live touched.

## What is new vs the earlier news studies (11-26, 12-02, 12-10)
- Complete, bar-verified calendar 2021-10..2026-12: events.csv had CPI / NFP / PPI only from 2023-10. 69 dates rebuilt from the
  BLS schedules (Nov 2021 - Sep 2023); each checked on the bars (release 5m bar vs the same bar on normal days +-30 d): 68 pass
  (CPI median 8.6x a normal 08:30 bar, NFP 4.9x, PPI 2.9x); PPI 2021-11-09 (1.1x) dropped. FOMC 2026-03-18 (1.44x) is the
  official date, kept. Totals: 60 CPI, 61 NFP, 59 PPI, 42 FOMC days. calendar_check.md.
- Megacap earnings reaction days (NVDA MSFT AAPL AMZN AVGO META GOOGL TSLA, SEC 8-K times): 69 days, only 2023-12 .. 2026-12
  exist in the repo (no earlier history): a 2021-23 earnings test is not possible.
- The fresh window Oct 17 - Dec 17 (LIT 12 trades, ATLAS 32 trades), never used by any fit.
- Not available: retail sales, FOMC minutes, PCE, GDP, ISM (a handful of 2026 rows only) -> not studied.
- LIT replay note: tools/refresh_backtests.py drops LIT's fresh trades because the re-run of 2021-26 differs from the stored
  file in 2022 only (2 extra / 1 missing trade, 29 small R changes: the 12-14 back-adjust of the NQ history). The stored replay
  is used to 2026-10-14 and the re-run only after it (replays/lit_fresh.json, diff recorded).

## Plain words
- LIT does a bit WORSE on event days than on normal days in every period: avg R on event days -0.10 / +0.47 / -0.09 / -0.68
  vs normal days +0.04 / +0.83 / +0.92 / -0.61 (2021-25 / Jan-Jun / Jul-Oct / fresh). But it is not proven: 106 event-day
  trades vs 537 others, permutation p 0.12 (2026 only p 0.13). And in Jan-Jun 2026 event days still made money (+$117 a trade
  at $250 risk), so skipping them costs money in the pick window.
- ATLAS has no event-day pattern: better than normal days in 2021-25 (+0.17R vs 0.00R) and Jul-Oct, worse in Jan-Jun and the
  fresh window (p 0.63 over all periods).
- Earnings days: no pattern either (LIT +1.70R on 6 trades Jan-Jun, -0.04R on 23 in 2021-25).
- The 11-26 open lead "ATLAS skip news days, re-test once the 2021-23 CPI/PPI dates exist" is now closed: with the full
  calendar the skip is WORSE in 2021-25 too ($103 -> -$1 a month at $250 a trade; drawdown smaller, $15.7k -> $11.7k), and
  worse in both 2026 halves ($2,298 -> $2,047, $1,431 -> $843 a month). REJECTED.
- Fresh window alarm (not an event issue): in the replay LIT had 0 real winners in its 12 fresh trades (7 stops, 2 15-min
  cuts, 3 break-evens / +0.2R time exit; $-1,673 at $250 a trade, PF 0.03; at its own sizing 13 trades to Dec 18 = $-1,645).
  Only 3 were event-day trades. ATLAS made +$5,231 in the same window. The lead should look at this LIT drought separately.

## Tables
### LIT (Zlarior) on event days ($ = R x $250 a trade, costs in)

| day type | 2021-25 | 26 Jan-Jun | 26 Jul-Oct16 | FRESH Oct17-Dec17 |
|---|---|---|---|---|
| CPI | 21 tr, 43% win, +0.11R, $+27/tr | 3 tr, 33% win, +1.57R, $+392/tr | 2 tr, 100% win, +0.01R, $+4/tr | 1 tr, 0% win, -1.02R, $-254/tr |
| Jobs (NFP) | 20 tr, 75% win, +0.05R, $+14/tr | 4 tr, 50% win, -0.51R, $-126/tr | 3 tr, 33% win, +0.46R, $+115/tr | - |
| PPI | 22 tr, 64% win, -0.36R, $-91/tr | 5 tr, 20% win, +0.86R, $+215/tr | 1 tr, 0% win, -1.02R, $-254/tr | 1 tr, 100% win, +0.01R, $+2/tr |
| FOMC decision | 20 tr, 60% win, -0.23R, $-58/tr | 4 tr, 100% win, +2.00R, $+501/tr | 1 tr, 0% win, -1.02R, $-254/tr | 1 tr, 0% win, -1.02R, $-256/tr |
| Any of these | 81 tr, 60% win, -0.10R, $-25/tr | 15 tr, 47% win, +0.47R, $+117/tr | 7 tr, 43% win, -0.09R, $-22/tr | 3 tr, 33% win, -0.68R, $-169/tr |
| Megacap earnings day | 23 tr, 65% win, -0.04R, $-11/tr | 6 tr, 50% win, +1.70R, $+426/tr | - | 1 tr, 100% win, +0.20R, $+51/tr |
| Normal day | 413 tr, 52% win, +0.04R, $+9/tr | 60 tr, 62% win, +0.83R, $+208/tr | 33 tr, 52% win, +0.92R, $+230/tr | 8 tr, 25% win, -0.61R, $-152/tr |
| All | 511 tr, 54% win, +0.01R, $+4/tr | 80 tr, 59% win, +0.85R, $+211/tr | 40 tr, 50% win, +0.74R, $+186/tr | 12 tr, 33% win, -0.56R, $-139/tr |

### ATLAS on event days ($ = R x $250 a trade, costs in)

| day type | 2021-25 | 26 Jan-Jun | 26 Jul-Oct16 | FRESH Oct17-Dec17 |
|---|---|---|---|---|
| CPI | 38 tr, 50% win, +0.80R, $+201/tr | 4 tr, 50% win, +1.31R, $+327/tr | 1 tr, 0% win, -1.02R, $-254/tr | 1 tr, 0% win, -1.02R, $-256/tr |
| Jobs (NFP) | 33 tr, 42% win, -0.26R, $-65/tr | 2 tr, 0% win, -1.01R, $-253/tr | 1 tr, 100% win, +3.73R, $+932/tr | 2 tr, 50% win, +0.48R, $+120/tr |
| PPI | 32 tr, 41% win, +0.34R, $+84/tr | 5 tr, 20% win, -0.83R, $-209/tr | 2 tr, 50% win, +2.81R, $+704/tr | 3 tr, 67% win, -0.34R, $-86/tr |
| FOMC decision | 18 tr, 28% win, -0.21R, $-54/tr | 4 tr, 75% win, +1.74R, $+434/tr | 1 tr, 100% win, +0.00R, $+0/tr | 3 tr, 0% win, -1.03R, $-256/tr |
| Any of these | 120 tr, 42% win, +0.17R, $+44/tr | 14 tr, 36% win, +0.43R, $+107/tr | 5 tr, 60% win, +1.67R, $+417/tr | 9 tr, 33% win, -0.46R, $-116/tr |
| Megacap earnings day | 30 tr, 43% win, -0.25R, $-62/tr | 6 tr, 67% win, +1.53R, $+381/tr | 3 tr, 67% win, +0.31R, $+77/tr | 4 tr, 25% win, -0.28R, $-70/tr |
| Normal day | 490 tr, 36% win, +0.00R, $+1/tr | 35 tr, 49% win, +1.10R, $+275/tr | 17 tr, 47% win, +0.65R, $+162/tr | 19 tr, 42% win, +1.38R, $+345/tr |
| All | 629 tr, 37% win, +0.03R, $+8/tr | 54 tr, 48% win, +1.01R, $+253/tr | 25 tr, 52% win, +0.81R, $+203/tr | 32 tr, 38% win, +0.65R, $+163/tr |

### Bot variants ($/month at $250 a trade; PF; max DD $) and LIT + ATLAS on one Builder 50K eval (pass %, median days)

| bot | variant | trades cut | 2021-25 | 26 Jan-Jun | 26 Jul-Oct16 | FRESH Oct17-Dec17 |
|---|---|---|---|---|---|---|
| LIT | live | - | $+36/mo, PF 1.03, DD $10,422 | $+2,845/mo, PF 3.38, DD $1,926 | $+2,096/mo, PF 2.63, DD $1,270 | $-822/mo, PF 0.03, DD $1,674 |
| LIT | V1 | 106 | $+77/mo, PF 1.08, DD $9,054 | $+2,550/mo, PF 3.78, DD $1,928 | $+2,140/mo, PF 3.15, DD $1,021 | $-572/mo, PF 0.04, DD $1,167 |
| LIT | V2 | 5 | $+41/mo, PF 1.04, DD $10,162 | $+2,889/mo, PF 3.51, DD $1,926 | $+2,096/mo, PF 2.63, DD $1,270 | $-822/mo, PF 0.03, DD $1,674 |
| LIT | V3 | - | $+57/mo, PF 1.05, DD $9,614 | $+2,697/mo, PF 3.55, DD $1,799 | $+2,118/mo, PF 2.86, DD $1,146 | $-697/mo, PF 0.04, DD $1,421 |
| LIT | V4 | 98 | $+74/mo, PF 1.07, DD $9,209 | $+2,550/mo, PF 3.78, DD $1,928 | $+2,140/mo, PF 3.15, DD $1,021 | $-572/mo, PF 0.04, DD $1,167 |
| ATLAS | live | - | $+103/mo, PF 1.05, DD $15,694 | $+2,298/mo, PF 2.96, DD $1,708 | $+1,431/mo, PF 2.9, DD $947 | $+2,568/mo, PF 2.02, DD $1,303 |
| ATLAS | V1 | 148 | $-1/mo, PF 1.0, DD $11,749 | $+2,047/mo, PF 3.62, DD $1,024 | $+843/mo, PF 2.4, DD $786 | $+3,080/mo, PF 2.75, DD $1,026 |
| ATLAS | V2 | 3 | $+114/mo, PF 1.06, DD $15,406 | $+2,298/mo, PF 2.96, DD $1,708 | $+1,431/mo, PF 2.9, DD $947 | $+2,568/mo, PF 2.02, DD $1,303 |
| ATLAS | V3 | - | $+51/mo, PF 1.03, DD $13,722 | $+2,172/mo, PF 3.22, DD $1,038 | $+1,137/mo, PF 2.68, DD $786 | $+2,824/mo, PF 2.32, DD $1,029 |
| ATLAS | V4 | 122 | $-12/mo, PF 0.99, DD $13,324 | $+2,129/mo, PF 3.73, DD $1,024 | $+771/mo, PF 2.14, DD $786 | $+3,324/mo, PF 2.88, DD $1,026 |
| LIT+ATLAS 50K eval | live | | 31.6% pass, 5 d (1087 starts) | 70.3% pass, 4 d (128 starts) | 94.9% pass, 6 d (78 starts) | 47.8% pass, 2 d (23 starts) |
| LIT+ATLAS 50K eval | V1 | | 28.2% pass, 6 d (1087 starts) | 71.9% pass, 6 d (128 starts) | 100.0% pass, 8 d (78 starts) | 100.0% pass, 2 d (13 starts) |
| LIT+ATLAS 50K eval | V2 | | 31.7% pass, 5 d (1087 starts) | 71.1% pass, 4 d (128 starts) | 94.9% pass, 6 d (78 starts) | 47.8% pass, 2 d (23 starts) |
| LIT+ATLAS 50K eval | V3 | | 30.1% pass, 5 d (1087 starts) | 71.1% pass, 5 d (128 starts) | 100.0% pass, 7 d (78 starts) | 91.7% pass, 2 d (12 starts) |
| LIT+ATLAS 50K eval | V4 | | 26.9% pass, 5 d (1087 starts) | 71.9% pass, 6 d (128 starts) | 100.0% pass, 8 d (78 starts) | 100.0% pass, 3 d (14 starts) |

### Event strategies (1 MNQ, costs in; PF / net $ / trades)

| strategy | 2021-25 | 26 Jan-Jun | 26 Jul-Oct16 | FRESH Oct17-Dec17 | trades/wk | placebo p dir / time | DSR (n=12) | survivor |
|---|---|---|---|---|---|---|---|---|
| S1 afternoon continuation (CPI/NFP/PPI) | PF 1.29, $+1,139 (53) | PF 3.04, $+945 (5) | PF 1.39, $+80 (2) | PF 1.09, $+47 (2) | 0.23 | 0.1443 / 0.0597 | 0.2408 | no |
| S2 intraday momentum last 25 min (all events) | PF 0.87, $-870 (173) | PF 0.46, $-783 (21) | PF 12.32, $+1,135 (12) | PF 0.92, $-67 (8) | 0.79 | 0.4478 / 0.4527 | 0.0233 | no |
| S3 overnight-range break holds (CPI/NFP) | PF 0.63, $-2,234 (59) | PF 0.0, $-430 (3) | PF 0.0, $-688 (5) | PF 0.0, $-202 (1) | 0.25 | 0.9801 / 0.995 | 0.0001 | no |
| S4 earnings-day opening drive | PF 1.53, $+1,682 (25) | PF 0.99, $-17 (7) | PF 1.74, $+224 (3) | PF 0.0, $-918 (1) | 0.13 | 0.5423 / 0.2139 | 0.1042 | no |

### Add-on test: LIT + ATLAS + the strategy on one Builder 50K eval (pass %, median trading days)

| book | 2021-25 | 26 Jan-Jun | 26 Jul-Oct16 | FRESH Oct17-Dec17 |
|---|---|---|---|---|
| S1 | 31.5%, 5 d | 71.1%, 4 d | 94.9%, 6 d | 44.0%, 2 d |
| S2 | 28.9%, 5 d | 71.1%, 4 d | 97.4%, 5 d | 44.0%, 2 d |
| S3 | 29.9%, 5 d | 64.1%, 4 d | 83.3%, 5 d | 47.8%, 2 d |
| S4 | 31.8%, 5 d | 67.2%, 4 d | 97.4%, 7 d | 47.8%, 2 d |
| none (LIT+ATLAS) | 31.6%, 5 d | 70.3%, 4 d | 94.9%, 6 d | 47.8%, 2 d |

Eval sim (rough, same rule for every row): rolling start each trading day, Builder 50K target +$3,000, EOD trailing $2,000,
$1,000 soft day, risk a trade = min(0.4 x room, $800), stuck under $100 of room = fail, paths run on to Dec 17 and an eval
still open at the end is not counted (so the fresh-window rows have few, biased starts). It is cruder than the live sizing
(one winner covers the rest): the 11-26 study with the real sizing found the OPPOSITE for LIT skip-news (50K pass 84 -> 72%).

## Verdicts (strategy-test rule)
- LIT V1 skip event days: Jan-Jun $2,845 -> $2,550 a month (worse in the pick window). REJECTED (= 12-02 / 12-10 again).
- LIT V2 no entries +-15 min of the release: cuts 1 trade in 2026 (LIT enters before 08:30), Jul-Oct identical. No-op. REJECTED.
- LIT V3 half size on event days: Jan-Jun $2,845 -> $2,697 (worse), Jul-Oct $2,096 -> $2,118, 2021-25 $36 -> $57. Fails the
  pick window. Nearest miss for LIT (event days are its weaker days everywhere but Jan-Jun). REJECTED, watch.
- LIT V4 only after the release bar: same trades as V1 in 2026 (LIT's event-day entries are all before 08:35). REJECTED.
- ATLAS V1 / V3 / V4: worse $ in BOTH 2026 halves; V1 and V4 also worse in 2021-25. V2: cuts 0 trades in 2026. REJECTED.
- LIT + ATLAS on one 50K: V1 / V3 / V4 pass a bit more in 2026 in this crude sim (70 -> 71-72%, 95 -> 100%) but less in
  2021-25 (31.6 -> 27-30%), slower (median 4 -> 5-6 days Jan-Jun), and the real-sizing study said the opposite. Not a card.
- S1 afternoon continuation: positive in all four periods (PF 1.29 / 3.04 / 1.39 / 1.09) but the fresh PF is under 1.15,
  only 2-5 trades per 2026 period, 0.23 trades a week, placebo p 0.14 / 0.06, DSR 0.24. Add-on to LIT + ATLAS: no change in
  pass odds (31.5 / 71.1 / 94.9 / 44.0% vs 31.6 / 70.3 / 94.9 / 47.8%). REJECTED (paper watch: too rare to prove).
- S2 intraday momentum on event days: PF 0.87 / 0.46 / 12.3 / 0.92, placebo p 0.45. REJECTED (one lucky period).
- S3 overnight-range break holds on CPI / NFP: loses in every period (PF 0.63 / 0 / 0 / 0). REJECTED.
- S4 earnings-day opening drive: PF 1.53 / 0.99 / 1.74 / 0 (one -$918 fresh trade), 0.13 a week, placebo p 0.54. REJECTED.

Survivor rule (net > 0 and PF >= 1.15 in every period, both placebo p < 0.05, DSR >= 0.95): none.
