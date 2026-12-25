# m-futures: pre-registration (Fri 2026-12-25, committed before any return was computed)

**Question.** In real, liquid, exchange-traded futures, do the order flow families (flow imbalance, book imbalance, delta continuation,
divergence, absorption, exhaustion, large trades) predict the next 1, 5, 15, 30, 60 minutes, before and after costs? Method lab only:
nothing here is an NQ result.

## Source (changed, and why)
- NOT used: `dwjoeikr/cn-futures-ticks` (2018-2026). Licence tag "other", no terms in README, reader or card = research use not clearly
  allowed. README and file list were read; no tick file was downloaded.
- NOT used: Zenodo 3886895 (INFORE, CC-BY, 2019). Sampled: broker quote feed (cash indices, crypto, "NoExpiry"), size always 1, no bid / ask. No order flow in it.
- USED: https://huggingface.co/datasets/EdisonFU2025/Domestic_Futures_ticks , README line `license: mit`, commit
  12c4bb2a0a34ba449b5d9d1c7b72b3d88a7c64c5. Main-contract series ("9999"), snapshots at best every 500 ms, last / cumulative volume / turnover / open interest / best bid and ask with size.
- Limits: **2025-01-02..2025-08-22 only, so "per year 2018-2026" cannot be answered**; the MIT tag is the uploader's own and the original
  vendor is not named; no true aggressor side (flow is INFERRED); one level of book; no single trades. Best grade possible: C (captain's rule).

## Seen before this file (units only, no return, no signal)
Rows, dates, tick size, multiplier, mean spread, median volume, share of trades inside the quote, for 200,000 rows per contract.

## Markets
- IDX: IF IH IC IM (stock index futures).
- COM: AG AL AO AU BU C CF CU EB EG FG FU HC I J JM L LC M MA NI P PP RB RU SA SI SN SP SR TA UR V Y ZN (35).
- T and TL (bonds) dropped, to keep the test count down.
- Halves: H1 = 2025-01-02..04-30, H2 = 2025-05-01..08-22 (stand in for years).

## Building the minute table (all in the temp folder, never committed)
- Clock = exchange local time (Shanghai). A snapshot after 20:00 and up to 03:00 belongs to the next trading day (first later date with a day session).
  Cumulative volume resets there; negative differences and the first snapshot of a trading day carry no flow.
- Only continuous trading: index 09:30-11:30, 13:00-15:00; commodities 09:00-10:15, 10:30-11:30, 13:30-15:00, night from 21:00. Auction rows are dropped.
  A segment ends at a gap over 20 minutes (lunch, day / night); the 15-minute tea break does not end it. No window or holding period crosses a segment.
- Rolls: the main contract changes between trading days only; nothing is held or measured across trading days. Volume scales use the 5 previous trading days.
- Price limits: snapshots without both a bid and an ask are dropped; no entry or exit there.
- Inferred side, per snapshot: average trade price = turnover change / (volume change x multiplier); buy share = its position between the PREVIOUS
  snapshot's bid (0) and ask (1), clipped. CZCE contracts (CF FG MA SA SR TA UR) publish a rounded average price, so there buy share = 1 / 0 / 0.5 for
  last price above / below / at the previous mid. d = volume x (2 x share - 1).
- OFI = Cont-Kukanov-Stoikov on consecutive snapshots' best bid / ask. Book imbalance = (bid size - ask size) / (sum), mean over the minute.
- "Large" = a snapshot whose volume is >= the 99th percentile of non-zero snapshot volumes of the 5 previous trading days (single trades are not visible).
- Proof line to report: correlation of d / volume with the same minute's move (must be clearly positive).

## Part A: signal scan (8 signals x 5 horizons x 2 groups = 80 tests)
Known at the close of minute m. z = value / its standard deviation over the 5 previous trading days of that contract (>= 3 needed). Side = the family's own claim.
| signal | family | event and side |
|---|---|---|
| A1 | OFI | 5-minute OFI, abs z >= 2: follow |
| A2 | BOOK | 1-minute mean book imbalance, abs z >= 2: follow |
| A3 | CONFIRM | 5-min delta / volume, abs z >= 2, 5-min price change same sign: follow |
| A4 | DIVERGENCE | new 60-min high (low), the previous 60-min extreme >= 15 min old, CVD below (above) its value there: fade the new extreme |
| A5 | ABSORPTION | 5-min delta / volume abs z >= 2 and 5-min price change zero or against it: fade the aggressor |
| A6 | EXHAUSTION | new 60-min high (low), 5-min volume <= 0.7 x the mean 5-min volume of the last 60 min: fade |
| A7 | LARGE | 5-min net large volume, abs z >= 2: follow |
| A8 | CONTROL (no flow) | 5-min price change, abs z >= 2: follow. A flow family must beat this |
- Entry quote = first snapshot of minute m+1; exit quote = last snapshot of minute m+h.
- gross = mid to mid. After spread = buy at the ask, sell at the bid. Net = after spread minus fees. All in bp of price.
- Fees, round trip: IDX 2.53 bp (0.23 open, an assumption; 2.3 same-day close, CFFEX notice 2023-03-17); COM 1.0 bp (assumption; real ones differ by contract). Because the
  Chinese same-day fee is special, gross is also set beside the 0.6 bp that one micro NQ round trip costs, as a yardstick only.
- Test: mean gross against zero, two-sided, errors clustered by trading day (all contracts of one day together). Overlapping events stay in; the cluster handles them.
- Also reported, not extra tests: H1 and H2, entry one minute later, number of contracts with the right sign.

## Part B: the frozen rules S01-S11, D01-D12 (main parameter only; 2 groups)
The code in `research/foundry/orderflow/of_lab.py` and `research/discretion/d-flow/dflow.py` is imported and runs UNCHANGED. Only the input is translated:
1. Day session only. Its first (N - 120) trading minutes sit on 09:30, 09:31, ...; its last 120 on 14:00..15:59 (N = 240 index, 225 commodities), so every
   "minutes from the open" and "minutes to the close" keeps its length. The US middle of the day is missing. Breaks are joined; a gap through a stop fills at the open.
2. Price = ticks x 0.25, so "1 tick" and "1.00 point = 4 ticks" keep their meaning in ticks.
3. Volume, delta, large volume x (1047.6 / the contract's median minute volume over the 5 previous days): 1047.6 = NQ's median US-session minute in our own file. Keeps "10 lots" and "9 lots" meaningful.
4. Guard: 200 minutes instead of 300 (the session is shorter); thin-day rule unchanged.
| rule | change forced by the data |
|---|---|
| S03 S04 D09 D11 | volume at price = each snapshot's volume at its rounded average (CZCE: last) price, not every trade |
| S06 | OFI from 500 ms snapshots, L1 imbalance |
| S07 | one book level instead of five, threshold 0.30 kept |
| S08 | NOT RUN: pulled and stacked orders need five levels and every order |
| S09 | biggest order size replaced by the largest displayed best-level size in the minute |
| S10 D04 | large = 99th percentile snapshot (above), not trades >= 10 lots |
| D10 | trade count replaced by volume |
| D12 | leader ES replaced by IF, followers IH IC IM only; COM not run |
Result per trade: gross bp = simulator exit minus entry with its 2 slippage ticks added back; after spread = minus the contract's mean spread of that day;
net = minus fees. Also the directional mid move 1, 5, 15, 30, 60 min after the signal. Test: mean gross bp against zero, clustered by day.
**Tests: 22 rules x 2 groups, minus D12 on COM = 43.** Parameter neighbours are run only for a rule that passes, and are then counted.

## What counts
Mechanism = p < 0.05 after Benjamini-Hochberg inside this lane (80 + 43 = 123 tests), same sign in H1 and H2, and better than A8 for Part A. Tradable =
mechanism and net > 0 in both halves with the one-minute-later entry. Everything else is "no edge shown". A rule with under 100 trades = "waiting", not "false".
Ranking of the 22 rules: by t of gross bp, IDX and COM averaged. Nothing is changed after the first look; anything added later is marked "after the fact".

Families shared with m-crypto: OFI = S06 D01 D12; BOOK = S07 S08 S09; DIVERGENCE = S01; ABSORPTION = S02 D02; EXHAUSTION = S04 D11; LARGE = S10 D04;
CONFIRM = S03 S05 D05 D06 D08 D10; TOXIC = D03; FADE = D07; TRAPPED = S11; VALUE = D09.
