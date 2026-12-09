# Order-flow CONTINUATION pack (day-ofcont 2026-12-09) - PRE-REGISTERED before any run

Owner, 2026-12-09: "Instead of fading strategies learn something that CONTINUES. Figure out how to study order flow."
Why continuation: on the PC's 263-session tick year (status post 2026-12-07) the fades lost or split (LF large-lot fade PF 0.77
-$1,261; DF delta flip +- halves; TRIDENT PF 1.08) and the only rule positive in BOTH 2026 halves was HC, the first-hour CVD
CONTINUATION (96 trades, PF 1.22, +$1,973, "++"). POSEIDON drive-stack (also continuation) PF 1.21 +$2,071. So we test more
ways of trading WITH the flow - and, every time, the SAME trade without the flow condition (price-only twin), because the
question is not "does trend-following work" (the price-only versions are mostly already rejected: ORB, IB breakout, 15-minute
drive, Gao intraday momentum, last-30-min momentum, trend continuation - docs/TESTED_AND_REJECTED.md) but "does ORDER FLOW pick the
continuation days better than price alone".

Honesty note: this direction was chosen AFTER seeing the PC's full-year verdict on the fades and on HC (that is why we look at
continuation at all). The rules below are new and none of them was run on any data before this file was committed. Thresholds
are fixed numbers from first principles. Before writing this file I looked only at FEATURE frequencies on the 53 cloud days (no
outcome, no trade, no P&L): |bar delta| / bar volume is small on NQ (median 0.033, 90th pct 0.088), first-hour |CVD| / volume
median 0.008, prior-day RTH range median 482 pts, first-hour range median 236 pts. That is why the flow conditions below use the
SIGN of delta and session-internal ranks, not absolute delta ratios.

## Data and mechanics (all candidates; identical to engine/of_candidates.py = the frozen PC candidates)

- Sessions: `engine/of_candidates.sessions` (frozen): weekday RTH 5m bars 09:30-15:55 ET, >= 40 bars; per bar o h l c vol,
  delta = buy - sell (aggressor side), b20; levels PDH/PDL (prior RTH session high/low), ONH/ONL (15.5 h before 09:30).
  Bar i opens at hm[i]; index 0 = 09:30, 11 = 10:25, 29 = 11:55, 53 = 13:55.
- Trade: `engine/of_candidates.trade` (frozen): entry at the OPEN of the bar after the signal bar, 1 micro MNQ ($2 a point),
  cost $2.90 a trade ($1.90 round trip + 1 tick slippage each side), stop 1 tick (0.25) beyond the named structural extreme,
  ONE target at 2R, else out at the 15:55 bar's close; a bar touching both = the stop; skip the day if the risk is outside
  3..CAP points. One trade a day per candidate (its first event only). Per micro; 1 NQ = 10 micros.
- Twin: every candidate is (price event) AND (flow condition). The twin is the SAME price event, the SAME first event of the
  day, the SAME entry / stop / target, WITHOUT the flow condition. So the candidate's trades are a subset of the twin's trades,
  and "flow adds something" = the candidate's mean R beats the twin's.

## The 6 candidates (code, price event, flow condition, stop, CAP)

1. **IB - initial-balance break with initiative delta.** IB = bars 0..11 (09:30-10:25; the session needs hm[11] = 10:25).
   Event: the first bar j with 10:30 <= hm[j] <= 14:55 that CLOSES beyond the IB (c > IB high: long; c < IB low: short).
   Flow: the breakout bar's delta is with the break AND |delta[j]| >= the 80th percentile of |delta| of bars 0..j-1
   (an initiative bar by this session's own standard). Stop: 1 tick beyond the breakout bar's opposite extreme. CAP 80.
   Twin IP. Mechanism: a range break done by aggressive market orders (initiative) is real demand / supply, one done on
   passive drift is a probe that gets faded.
2. **SG - sweep-and-GO.** (The opposite of the LIT / DF fade.) For each level ONH, ONL, PDH, PDL (in that order): m = the
   first bar (index >= 1, 09:35-14:55) that trades through the level for the first time in the session (high > level with
   every earlier high <= level; mirror for lows); j = the first bar of m..m+2 that CLOSES beyond the level (acceptance),
   hm[j] <= 14:55. The day's event = the earliest such j over the four levels (ties: the order above). Long above ONH/PDH,
   short below ONL/PDL. Flow: delta[j] with the break AND the summed delta of bars m..j with the break (buyers kept pushing
   through the stops instead of being absorbed). Stop: 1 tick beyond the opposite extreme of bars m..j. CAP 80. Twin SP.
3. **OD - opening drive, first pullback, CVD agrees.** Drive = bars 0..5 (09:30-09:55; needs hm[5] = 09:55 and PDH/PDL).
   d = sign(c[5] - o[0]); price needs |c[5] - o[0]| >= 0.15 x (PDH - PDL) (the repo's Drive-T size, prior RTH range as the
   ATR stand-in). Pullback: the first bar p >= 6 (10:00 on) that closes against d (c < o for a long). Resumption: the first
   bar k > p with hm[k] <= 11:55 that closes beyond the previous bar's extreme in d (c[k] > h[k-1] for a long). Dead if any
   bar 6..k trades beyond the drive's opposite extreme (below min l[0..5] for a long) before k. Flow: drive CVD (delta
   0..5) with d AND the pullback's summed delta (bars p..k-1) against d is less than half of |drive CVD| (sellers were
   responsive, not initiative) AND delta[k] with d. Stop: 1 tick beyond the pullback's extreme (min l[6..k] for a long).
   CAP 120. Twin OP.
4. **TD - trend-day order-flow persistence at noon.** At bar 29 (11:55; needs hm[29] = 11:55): d = sign(c[29] - o[0]);
   price needs c[29] in the outer quarter of the session range so far (bars 0..29): (c - L) / (H - L) >= 0.75 long,
   <= 0.25 short. Flow: session CVD (bars 0..29) with d AND at least 18 of the 30 bars (60%) have delta with d. Entry
   12:00 open. Stop: 1 tick beyond the extreme of bars 18..29 (11:00-11:55, the last hour's swing). CAP 120. Twin TP.
5. **AC - afternoon CVD trend into the close.** At bar 53 (13:55; needs hm[53] = 13:55): d = sign(c[53] - o[0]); price
   needs c[53] in the outer third of the session range so far ((c - L) / (H - L) >= 2/3 long, <= 1/3 short) AND c[53]
   beyond c[29] in d (the afternoon extended). Flow: session CVD (0..53) with d AND the afternoon CVD (bars 30..53,
   12:00-13:55) with d. Entry 14:00 open. Stop: 1 tick beyond the extreme of bars 42..53 (13:00-13:55). CAP 80. Twin AP.
6. **VW - VWAP pullback in a flow trend.** Session VWAP_i = cumsum((h+l+c)/3 x vol) / cumsum(vol) over bars 0..i.
   Event: the first bar j with 10:30 <= hm[j] <= 13:55 such that the 12 previous closes (bars j-12..j-1) were all above
   their VWAP (long; all below: short), bar j trades to VWAP (l[j] <= VWAP_j long) and closes on the trend side
   (c[j] > VWAP_j). Flow: session CVD (bars 0..j) with d AND delta[j] with d (buyers defend VWAP). Stop: 1 tick beyond
   bar j's opposite extreme. CAP 80. Twin VP.

Expected rate: 1-4 trades a week each (twins more). Not tuned: if a candidate fires outside that, it is reported as is.

## Reports

- Cloud, 53 days (2026-09-27..11-26, ~44 RTH sessions): IN-SAMPLE SMOKE TEST ONLY (too few days for any verdict). Per
  candidate and twin: trades, trades/week, PF, net $, $/month, max DD, win rate, mean R; "flow-against" = twin trades the
  flow condition rejected; placebo p = share of 2,000 random same-size subsets of the twin's trades with mean R >= the
  candidate's (does flow pick better than a coin).
- The PC (full tick year, ~313 days, nightly from Wed 2026-12-09 evening): `engine/of_cont.py` (this pack, sha256 frozen in
  the runner) via `engine/of_cont_night.py` from `engine/tickrec.autopilot`, next to `engine/of_cands`.

## Verdict (frozen here, before the year is seen)

On the sessions OUTSIDE the 53-day sample (2026-09-27..2026-11-26, never out-of-sample): weak while < 30 trades; PASS when
PF >= 1.3, net > 0, each 2026 half (Jan-Jun, Jul-Dec) with >= 5 trades has net >= 0, AND the candidate's mean R beats its
twin's mean R on the same sessions; else FAIL. Twins get no verdict. 6 candidates are tested at once: a PASS is a lead for
the quant bar (PF >= 1.15 in every period, placebo p < 0.05, DSR >= 0.95, Holm over the 6), not a live rule. Nothing goes
near an account without the owner's yes and the strategy-test protocol (both 2026 halves + 2021-25 is impossible here: no
order flow before the PC's tick year).

READ-ONLY + PAPER: nothing here trades, sizes, arms, routes or touches live config / control.
