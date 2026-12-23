# Discretion lane d-flow: pre-registration (night-1223-d-flow, 2026-12-23)

Written and committed BEFORE any run on any data (this file + SOURCES.md alone in their commit; the hash is the proof).
Paper research only: nothing here trades, sizes, arms or touches engine/, server.py, live_model*.json. Owner 12-22: "like these
traders that are making a lot of money, and less like a retail trader." Sources and the reasoning: SOURCES.md.

## Not repeated (already tested or waiting)
S01-S11 (research/foundry/orderflow/PREREG.md: CVD divergence, absorption, stacked imbalances, exhaustion, CVD-confirmed
breakout, OFI burst, book imbalance, pulling, walls, big-trade following, failed IB break), HC/HP first-hour CVD, DF delta flip,
LF big-lot fade, TRIDENT, POSEIDON, AJ/AS/AK/EX/VC/PB (day-1215-flow), order flow as a LIT/ATLAS filter (40+ versions), VPIN
as a filter, LVN, prior POC, VWAP-band fades. The 12 rules below are new reads of the same per-minute fields.

## Data (the PC's export: same files and columns as S01-S11; format read from research/foundry/orderflow/of_lab.py)
`data/of_private/ofx/<ROOT>/<YYYY-MM>/<ROOT>_<day>_{m1,fp1}.csv.gz`, ROOT = NQ (ES for D12).
- **m1** (one row per minute): `t` (minute open, unix s UTC), `o h l c`, `d` (= buy − sell), `vol`, `buy`, `sell`, `unk`,
  `n` (trade count), `nb`, `ns`, `vwap`, `mx`, `b1b b1s v1b v1s` (trades ≥ 10 NQ / 25 ES lots), `b2b b2s v2b v2s` (≥ 50 / 100).
- **fp1** (volume at price per minute): `t`, `k` (price = k × 0.25), `a` (bought at the ask), `b` (sold at the bid), `u`, `n`.
- Columns this lane USES: t o h l c d vol buy sell n vwap v1b v1s (m1), t k a b (fp1). No book (bk1) needed by any rule.
- If the real export names differ, only the loader (`dflow.load`) changes; the rules stay frozen.

## Common rules (frozen; identical to research/foundry/orderflow/PREREG.md "Common rules")
RTH 09:30-15:59 ET, ≥ 300 RTH minutes and the thin-file guard; signal at the CLOSE of minute m, market entry at the OPEN of m+1
filled 1 tick worse; stop order (gap = fill at the open), target limit, every exit 1 tick worse, stop checked before target;
flat at the 15:55 open; ≤ 1 trade a day per rule (first valid signal); skip if risk < 1.00 pt; target 2R unless stated; costs
$1.90 a micro round trip + 1 tick every fill; $ at $250 risk a trade, micros = floor(250 / (risk × $2 + 1.90)), 1..40.
"15-min extreme" = lowest low (long) / highest high (short) of minutes m−14..m, stop 1 tick beyond. "5-min extreme" likewise
m−4..m. CVD = cumulative d from 09:30. VWAP from 09:30 with the m1 vwap column. "Block end" = minutes ending :14 :29 :44 :59.
History thresholds use the 5 previous USED days (need ≥ 3, else the day is skipped).

## The 12 rules (ONE main parameter each; neighbours = one step down / up, sensitivity only)

**D01 OIR, 30-minute order-imbalance continuation.** Chordia & Subrahmanyam (2004); Chordia, Roll & Subrahmanyam (2002, 2005).
10:00-15:00, block ends only. OIR30 = Σd / Σvol over m−29..m. z = OIR30 / sd(OIR30 at all block ends of the 5 previous days).
Long: z ≥ **2.0** and close(m) > VWAP(m). Short mirror (z ≤ −2.0, close < VWAP). Stop 15-min extreme, 2R. Neighbours 1.5 / 2.5.

**D02 IMPR, impact-residual absorption (price moved less than flow says).** Cont, Kukanov & Stoikov (2014); Hasbrouck (1991).
10:00-15:00. Fit β by least squares through the origin of 1-min price change on d over the 60 previous RTH minutes (need ≥ 45;
β ≤ 0 → no signal). R15 = c(m) − c(m−15), X15 = Σd(m−14..m), e = R15 − β·X15, s = sd(1-min residuals in the fit) × √15.
Short: X15 > 0, e / s ≤ −**2.0**, close(m) in the top 25% of the RTH range so far (a high, where offers absorb). Long mirror
(X15 < 0, e / s ≥ +2.0, bottom 25%). Stop 15-min extreme, 2R. Neighbours 1.5 / 2.5.

**D03 VPIN, toxic informed flow continues.** Easley, López de Prado & O'Hara (2012); direction is our reading [R].
10:00-15:00. Bucket size V = mean RTH volume of the 5 previous days / 50. Minutes are poured into buckets in order (a minute is
cut across buckets pro rata by its own buy / sell shares). VPIN(m) = Σ|B−S| / (10·V) over the last 10 completed buckets of the
day (need 10). Threshold = the **90th** percentile of VPIN at all bucket ends of the 5 previous days. Signal at the minute that
completes a bucket with VPIN ≥ threshold: side = sign of Σ(B−S) over those 10 buckets, only if price agrees (close(m) minus the
open of the first of those buckets has the same sign). Stop 5-min extreme, 2R. Neighbours 85 / 95.

**D04 SMD, big lots against small lots: follow the big.** Kaniel, Saar & Titman (2008); Barber, Odean & Zhu (2009); Lee &
Radhakrishna (2000). 10:00-15:00, block ends. Big30 = Σ(v1b − v1s), Small30 = Σd − Big30 over m−29..m. Thresholds = the **80th**
percentile of |Big30| and of |Small30| over block ends of the 5 previous days. Long: Big30 ≥ thrB and Small30 ≤ −thrS. Short
mirror. Stop 15-min extreme, 2R. Neighbours 70 / 90.

**D05 IMOMF, market intraday momentum confirmed by flow.** Gao, Han, Li & Zhou (2018); Baltussen, Da, Lammers & Martens (2021).
r30 = close(09:59) − open(09:30); f30 = CVD(09:59) / Σvol(09:30-09:59). Signal at the close of 15:29: side = sign(r30) when
sign(f30) = sign(r30) and |f30| ≥ **0.05**. Entry 15:30 open, stop 1 tick beyond the 15:00-15:29 extreme, no target, out at the
15:55 open. Neighbours 0.00 / 0.10. (Deviation from the paper: RTH open, not the prior close; no prior-day file is guaranteed.)

**D06 META, metaorder persistence.** Lillo & Farmer (2004); Tóth et al. (2015); Bouchaud et al. (2004) predict it FAILS.
10:00-15:00. Long: at least **K = 15** of the minutes m−19..m have d > 0, CVD(m) > CVD(m−20) and close(m) > close(m−20). Short
mirror (d < 0). Stop 15-min extreme, 2R. Neighbours 14 / 16.

**D07 LIQ, balanced-flow price shock fades (liquidity, not information).** Llorente-Michaely-Saar-Wang (2002); Campbell-
Grossman-Wang (1993); Grossman & Miller (1988); Nagel (2012). 10:00-15:00. R5 = c(m) − c(m−5); σ = sd of 1-min changes over
the 60 previous RTH minutes (need ≥ 45); z = R5 / (σ√5). Shock: |z| ≥ **3.0** and Σvol(m−4..m) ≥ 2 × mean 5-min volume of the
previous 60 minutes. LIQ: |Σd(m−4..m)| / Σvol(m−4..m) ≤ 0.10. Side = −sign(R5). Stop 5-min extreme (the shock extreme), target =
c(m) − 0.5·R5 (half the shock back). Neighbours Z 2.5 / 3.5.

**D08 INF, one-sided-flow price shock continues (information).** Same papers. Same shock as D07 (Z **3.0**), but Σd / Σvol over
m−4..m ≥ 0.30 in the direction of R5. Side = sign(R5). Stop 5-min extreme (start of the shock), 2R. Neighbours Z 2.5 / 3.5.

**D09 POCM, pullback to a migrating developing POC.** Dalton, *Mind Over Markets* (value migration); Steidlmayer.
11:00-14:30. dPOC(m) = the price with the most volume from fp1 over 09:30..m (ties: closest to VWAP(m)). IB = 09:30-10:29
range. Long: dPOC(m) − dPOC(10:29) ≥ **F = 0.50** × IB range, VWAP(m) > VWAP(m−30), low(m) ≤ dPOC(m) + 1 tick, close(m) >
dPOC(m), d(m) > 0. Short mirror. Stop 5-min extreme, 2R. Neighbours 0.35 / 0.65.

**D10 INT, trade-intensity burst.** Jones, Kaul & Lipson (1994); Bacry, Mastromatteo & Muzy (2015, Hawkes order flow).
10:00-15:30. Long: n(m) ≥ **3.0** × median n of the 60 previous RTH minutes (need ≥ 30), d(m) / vol(m) ≥ 0.25, close(m) ≥
high(m) − 0.25 × range(m). Short mirror. Stop 5-min extreme, no target, out at the open of m+11 (10 minutes held).
Neighbours 2.5 / 3.5.

**D11 PBS, P / b profile bar at a 60-minute extreme (old business leaving).** Dalton (P = short covering, b = long liquidation);
ATAS footprint patterns. 5-minute footprint bars, 10:00-15:00. b-bar: bar low = lowest low of the last 12 bars (incl. this one),
range ≥ 8 ticks, POC (most volume, ties: lowest) within the bottom 25% of the range, delta < 0, bar volume ≥ **1.5** × mean of the
6 previous bars → LONG next minute, stop 1 tick below the bar low, 2R. P-bar mirror at a 60-minute high → SHORT. Neighbours
1.25 / 2.0.

**D12 ESL, ES flow leads NQ.** Hasbrouck (2003); Cont, Cucuringu & Zhang (2023). Needs ES m1 the same day (else not run).
10:00-15:00. ES OIR5 = Σd / Σvol of ES over m−4..m; zE = ES OIR5 / sd(ES OIR5 over the 60 previous minutes, need ≥ 30). NQ
z5 = (c(m) − c(m−5)) / (σ_NQ √5), σ from the 60 previous minutes. Long NQ: zE ≥ **2.0**, ES close(m) > ES close(m−5), |NQ z5|
≤ 0.5 (NQ has not moved yet). Short mirror. Stop 5-min extreme, no target, out at the open of m+11. Neighbours 1.5 / 2.5.

**Variant count: 12 × 3 = 36** (used in the deflated Sharpe).

## Gauntlet (identical to the foundry order-flow lane; verdict on the main set only)
SURVIVOR needs ALL: net > 0 and PF ≥ 1.15 in OF-A, OF-B and each H.PERIODS window with ≥ 20 days; placebo p < 0.05 for random
side AND random time (200 each); deflated Sharpe ≥ 0.95 (n = 36); ES net > 0 (no ES order flow = FAIL "ES not recorded"); both
neighbours net > 0; no month > 40% of the profit; 2-4 trades a week. Also reported: max DD, $/month, 50K / 25K eval pass % and
days (owner prices 50K $91.80, 25K $63). 2021-25 = n/a (no order flow exists before the PC's tick year).

## Runs
1. **Synthetic** (code test only, never a number to read): `python -X utf8 research/discretion/d-flow/run.py --synthetic`.
2. **Proxy on data/NQ_1m.csv** (volume only, 2025-12-28..2026-12-22): **PROXY, NOT ORDER FLOW, never a verdict.**
   Delta is built by bulk volume classification (Easley, López de Prado & O'Hara 2016): buy share = Φ(Δc / σ), Δc = c(m) −
   c(m−1), σ = sd of Δc over the 60 previous RTH minutes. Trade count n := volume (D10 becomes a volume burst). Volume at price
   := each minute's volume at its rounded (h+l+c)/3 tick (D09, D11 coarse). Big lots: none → D04 n/a. ES 1m: none → D12 n/a.
   D02 n/a (BVC delta is a function of price, so the impact residual is meaningless). Runs D01 D03 D05 D06 D07 D08 D09 D10 D11.
   Because BVC delta is computed FROM price, a proxy result is a price-pattern test; it can kill nothing and prove nothing.
3. **The real one** (the moment the PC's export lands): `python -X utf8 research/discretion/d-flow/run.py`.
