# Order-flow HUNT pack (night-ofhunt 2026-12-14) - PRE-REGISTERED before any outcome was computed

Owner 2026-12-13 21:20 ET: "Find a profitable key order flow strategy, anything that deals with DOM, orderflow any type of that."
Brief: `PRO_METHODS.md` (17 practitioner methods; 11 already tested here, 2 need depth / MBO data, 6 new below). Paper research only:
nothing here trades, sizes, arms, routes or touches live config / control.

## Honesty note (what was known before this file)

- The PC's full-year verdicts of the EARLIER packs (all FAIL, PRO_METHODS.md), the 53-day studies' in-sample hints (brain P2
  exhaustion +10 pts, P4n trapped sweep +8.3, next RTH closes with the prior RTH delta only 33%), and the practitioner literature.
  DE and PD are built on those in-sample hints; that is why EVERY day the cloud has looked at is in-sample forever below.
- Before freezing, I ran ONLY feature frequencies on the cloud's 51 sessions (no trade, no outcome, no P&L): price events and
  flow conditions per rule. Two first-draft thresholds never fired and were set from the feature distribution, not from results:
  AB (the top 3 ticks of a new-extreme bar average 0.13 of the bar's mean volume per tick at the median, 0.33 at the 90th pct,
  0.54 at the 97th: the first draft's 1.5x never happens, so "heavy extreme" = >= 0.33, ~2.5x the typical thin tail), DE (a
  climax vs the session's median volume never fired after 10:00 because the open dominates; vs the 12 bars before it: 1.5x volume
  + |delta| >= their 75th pct + delta with the push = 11 events). Frequencies after that (days with a flow event, per week):
  AB 1.0, DE 1.1, SZ 0.9, VB 2.0, PD 1.3, LV 1.4.
- Data check (features only): 2026-12-11 on the cloud is damaged (median RTH bar volume 126 vs 2,784-11,682 on every other
  day; +285 pts at 00:00 ET = the Dec->Mar roll inside the PC's file while it was asleep) -> frozen guard MIN_MED_VOL 300
  (keeps Thanksgiving 11-26 at 567).

## Data

- **Cloud (IN-SAMPLE SMOKE ONLY):** the 53 real tick-summary days of branch `of-days` (2026-09-27..11-26, restored with
  `python tools/of_backfill.py --restore-only`) + the 7 December days the PC sent (12-03..12-11, `data/pc_days`): 50 usable RTH
  sessions (12-11 dropped as thin). Far too few for any verdict; every one of these days is in-sample forever.
- **PC (the real test):** its own summaries `logs/datapipe/days/<day>/of/NQ_bars5m.csv.gz + NQ_fp5m.csv.gz` (~325 summary days
  from late 2025, ~258-267 RTH sessions to 12-11), nightly, outside `SAMPLE = 2026-09-27..2026-12-11` (~200 sessions + every new day).
- No 2021-25 order flow exists (ticks start with the PC's year), so the protocol's 2021-25 split is impossible for the flow
  condition. Context only (report, no verdict): the price-only twins AP / DP / BP / PP on TradingView NQ1! 5m bars
  (`data/NQ_5m.csv`, 2021-10..2026-12-03), per year and 2026 half, same mechanics. ZP / LP need the footprint: not possible.

## Mechanics (all rules; = engine/of_candidates.trade, frozen)

Weekday RTH 09:30-15:55 ET 5m bars (>= 40 bars), delta = aggressor buy - sell (quote rule), footprint = volume at every tick
per bar split bid / ask. Entry at the OPEN of the bar after the signal bar (DE: after its confirmation bar), 1 micro MNQ ($2 a
point), cost $2.90 a trade ($1.90 round trip + 1 tick slippage each side), stop 1 tick (0.25) beyond the named signal extreme,
ONE target 2R, else out at the 15:55 bar's close; a bar touching both = the stop; skip the event when its risk is outside
3..CAP points. One trade a day per rule:
- **candidate** = the FIRST price event of the day whose flow condition holds (and whose risk fits);
- **twin** (price only) = the FIRST price event of the day (risk fits), flow ignored;
- **pool** = every price event of every session as if taken (for the placebo).
Size follows the stop for money / eval numbers (below); the rule itself is 1 micro.

## The 6 candidates (code `engine/of_hunt.py`, exact)

1. **AB - absorption at a new session extreme, measured at price** (Jigsaw "3x the regular volume at a level, price will not
   move"; Axia absorption at the high / low). Price event: bar j, 10:00-14:55, spanning >= 8 price levels (ticks), makes a new RTH high (low) and
   closes in the lower (upper) half of its range. Flow: the top (bottom) 3 ticks of bar j traded, per tick, >= 0.33 x bar j's
   mean volume per tick AND the aggressive volume there >= the passive (buyers lifting into the high / sellers hitting into the
   low). Fade at bar j+1's open; stop 1 tick beyond bar j. CAP 60. Twin AP.
2. **DE - delta climax, then a reversal bar** (Wyckoff / VSA climax with real delta; brain P2 hint). Price event: bar j,
   10:00-14:50, makes a new RTH high (low); bar j+1 makes no new extreme beyond bar j and closes below (above) bar j's midpoint.
   Flow: vol[j] >= 1.5 x the median volume of the 12 bars before j AND delta[j] with the push AND |delta[j]| >= the 75th pct of
   those 12 bars' |delta|. Fade at bar j+2's open; stop 1 tick beyond bar j's extreme. CAP 80. Twin DP.
3. **SZ - stacked-imbalance zone, first retest** (Valtos / ATAS: stacked imbalances act as support / resistance on pullbacks).
   Zone: a bar k, 09:35-14:00, whose footprint has a diagonal stack >= 3 levels (buy at tick i: ask(i) >= 3 x max(bid(i-1), 0.5)
   and >= 5 lots; sell mirror; = engine/of_drivestack) on ONE side only, the bar closing that way; zone = the longest run's
   prices. Price event: the first bar j >= k+3, 10:00-14:55, that trades into the zone (each zone gets exactly one touch); it
   holds when it goes <= 1 tick through the zone's far edge and closes back outside the zone on the near side. Flow: delta[j]
   with the zone (buyers defend a buy zone). Long (short) at bar j+1's open; stop 1 tick beyond bar j. CAP 60. Twin ZP (the same
   retests, delta ignored).
4. **VB - VWAP 2-sd band absorption fade** (VWAP bands; fade only an absorbed push). Session VWAP and volume-weighted sd of the
   typical price over bars 0..j. Price event: bar j, 10:30-14:55, trades to VWAP +2 sd (-2 sd), closes back inside the band
   in the half of its range away from the band. Flow: delta[j] WITH the push (buyers were aggressive at the upper band and got
   nowhere). Fade at bar j+1's open; stop 1 tick beyond bar j. CAP 60. Twin BP.
5. **PD - the prior session's aggressors trapped at the open** (Dalton inventory correction; brain 33% hint). Price event: the
   09:30-09:55 drive (close of 09:55 bar - open of 09:30 bar) >= 0.10 x the prior RTH range. Flow: the drive is AGAINST the
   prior RTH session's CVD AND the 09:30-09:55 CVD is WITH the drive. Enter at 10:00 with the drive; stop 1 tick beyond the
   09:30-09:55 range. CAP 150. Twin PP (every such drive).
6. **LV - developing-profile LVN pullback with aggression** (Fabio Valentini: trend + pullback to a low-volume node + visible
   aggression). At bar j, 10:30-14:55: trend by price = the previous close above (below) both the session VWAP and the 09:30
   open. Today's footprint profile of bars 0..j-1 in 2-pt bins, 3-bin mean: an LVN = a bin <= 35% of the POC with a bin
   >= 60% of the POC on both sides; take the nearest LVN below (above) the previous close. Price event: bar j trades to it and
   closes back on the trend side in the trend half of its range. Flow: session CVD (bars 0..j-1) with the trend AND delta[j]
   with the trend. Enter at bar j+1's open; stop 1 tick beyond bar j. CAP 60. Twin LP (same touch, flow ignored).

Guard: a session with median RTH bar volume < 300 contracts is damaged and skipped (MIN_MED_VOL).

## Reports

- Cloud, 50 sessions, **IN-SAMPLE SMOKE ONLY**: per candidate and twin: trades, trades/week, PF, net $, $/month, max DD, win
  rate, mean R, both halves (sessions split at the median date), flow-against (first event whose flow disagreed), placebo p =
  share of 2,000 random same-size picks from the pool with mean R >= the candidate's (seed 1214), Holm over the 6.
- Money and eval speed (cloud, smoke): size follows the stop at the owner's eval sizing (risk = 40% of the room to the floor,
  micros = floor(risk / (stop pts x $2 + $2.90)), >= 1, <= the account's max), rolling starts on every session, each start run
  until pass / fail / data end: MFFU Builder 50K (+$3,000, $2,000 EOD trailing), Builder 25K (+$1,500, $1,000), Rapid EOD 25K
  (+$1,500, $1,000, best day <= 30% of the profit, >= 4 days); pass %, fail %, undecided %, median sessions to pass.
- 2021-25 context for the price twins AP / DP / BP / PP (above).
- PC full year: the frozen verdict below, per rule in `logs/orderflow/ofhunt_result.json`, a <= 120-byte line in the status post.

## Verdict (frozen here, before the year is seen)

On the PC's sessions OUTSIDE 2026-09-27..2026-12-11: weak while < 30 trades; **PASS** when PF >= 1.3, net > 0, each 2026 half
(Jan-Jun, Jul-Dec) with >= 5 trades has net >= 0, the candidate's mean R beats its twin's on the same sessions, AND the pool
placebo p < 0.10; else FAIL. Holm over the 6 is reported. A PASS is a LEAD (then: Holm < 0.10, eval-speed run at size, a paper
forward month, an owner yes/no card), never a live rule by itself. This is the project's ~9th order-flow pack (well over 150
order-flow tests so far): one PASS out of 6 here at p ~0.05 is what luck alone gives ~25% of the time; the Holm line says how much.

## The PC (how the real test runs)

`engine/of_hunt.py` (this pack, sha256 frozen in the runner) via `engine/of_hunt_night.py` from `engine/tickrec.autopilot`,
right after of_edge, the same safety as engine/of_cont_night: only outside 09:25-16:10 ET on weekdays, <= 150 s a kick and
<= 360 s an ET night, ends >= 15 min before 02:00 ET, cached per day file (a stopped run resumes), own files
`logs/orderflow/ofhunt_{result,tiny,state,cache}.json` only, reads summaries only (never ticks, never live config), imports nothing
that can trade, `LE_OFHUNT=0` = off, never raises. Its line rides the status post as ext block `ofh` (<= 120 B, after every other
ext block): `{"s": sessions, "o": oos sessions, "dp": summary days with depth, "AB": "<P|F|W><n> <PF> <net $> <halves +-.><y|n beats
twin>", ...}`; while computing `"p": [done, total]`. Sim / paper only: no account, no order, OFF for every live account by design
(it has no trading path at all).

## DOM

No depth day exists anywhere the cloud can read (`NQ_depth5m` 0 days). The forward recorder spec and the depth rules that will
be tested once >= 60 depth sessions exist: `DOM_SPEC.md`.
