# ZEUS on other markets: gold (MGC), crude (MCL), Russell (M2K)

> **2026-12-29:** the same gold and crude exports also feed `python -X utf8 research/markets1229/run.py` (noise area + opening range by day, slow trend on 12 markets). `tools/other_markets.py` now uses MFFU's listed costs by itself: MGC $2.20, MCL $1.16, M2K $1.90.

**Why:** Zlarior (LIT) on markets that don't move with NQ = more winning days on the account, which the MFFU
consistency / best-day rules like. Paper research only: nothing changes live until the owner says yes.
ES was already tested and rejected (`docs/TESTED_AND_REJECTED.md`, "E3 same edge, more markets").

## Owner: export the data (once per market, about 10 min)

Do it on the PC, in NinjaTrader 8, any time the market is open or closed. Gold first, then crude, then Russell.

1. **Check the merge policy (already right for the bot):** Control Center > **Tools > Options > Market data** >
   **Merge policy = "Merge back adjusted"**. If it says something else, stop and tell Claude (the bot needs this one).
2. **Get the history onto the PC:** Control Center > **New > Chart**, instrument **`MGC ##-##`** (type `MGC`, pick the
   one ending `##-##`), Type **Minute**, Value **1**, Load data based on **Days**, Days to load **2000**, OK.
   Wait until the chart stops loading, then close it (NinjaTrader keeps the bars).
3. **Export:** Control Center > **Tools > Historical Data** > the **Export** part:
   - Instrument: **`MGC ##-##`**
   - Data type: **Last** - Interval: **Minute** (1)
   - Start date: **01/01/2021** - End date: **today**
   - Click **Export** and save the file in the bot folder's **`data`** folder (the same folder as `NQ_1m.csv`). Keep the
     name NinjaTrader offers (it starts with `MGC`, e.g. `MGC ##-##.Last.txt`).
4. Same for **`MCL ##-##`** and **`M2K ##-##`**.
5. In the bot folder (once the PC has updated to this code), one line per market:

```
python -X utf8 tools/other_markets.py MGC
```

   It imports the file, runs the whole proof (a few minutes) and ends with a short table and **VERDICT**. Send Claude the
   last lines (or the file `research\other_markets\MGC.json`).

If NinjaTrader will not take `##-##` in step 3: export each contract instead (e.g. `MGC 02-26`, `MGC 04-26`, ...) into
`data\nt_export\MGC\`; the tool stitches them and works out the rolls itself. If NinjaTrader gives less than 2021: fine,
2026 is the must-have (both halves); 2021-25 is then shown as "not in the export".

## What the one command does

`tools/other_markets.py <SYM>`: imports the export if it is newer than `data/<SYM>_1m.csv`, then the full proof, then one
short table and a verdict. Results: `research/other_markets/<SYM>.json`. `--n 300` = quicker, `--comm 2.10` = MFFU's real
commission for that micro (see "Costs"). `python -X utf8 tools/other_markets.py selftest` runs the whole chain on a fake
export (works today, no real data needed). Test: `python -X utf8 -m tests.test_other_markets` (nq area, ~1 min).

| Step | What |
|---|---|
| Import (`tools/nt_import.py`) | NinjaTrader `yyyyMMdd HHmmss;open;high;low;close;volume` (bar CLOSE stamp) -> open-stamped UTC `data/<SYM>_1m/5m/15m/1h.csv` (reuses `data/import_futures.py`). Time zone found from the data (every market here halts 17:00-18:00 ET; the zone that puts no bar in that hour wins: PC Eastern, exchange Chicago, UTC all work; `--tz` forces one). Continuous `##-##` = already back-adjusted by NinjaTrader, `data/<SYM>_rolls.json` says so with no gaps. Per-contract files = volume roll (the session after the next contract trades more), gap at the last common minute, additive back-adjustment to the newest contract, written in the `NQ_rolls.json` shape. Also `data/<SYM>_rv_1d.csv` (20-day realized vol, the gold / crude target band) and `data/<SYM>_import.json`. A run rebuilds the market's files from the export. |
| Strategy | `engine/lit.py` exactly as live (`live_model.json` "lit": 1m CISD entry, VIX-band target banked at 8R, 15-min check, Monday rule, weekly stop), with the market's tick, $ per point, commission and 1-tick slippage (`engine/lit_markets.py`). |
| Money | LIT rule size ($800 risk, max 40 micros, weekly stop) in $: trades/week, win %, PF, net $, $/month, max DD, costs as % of R; 2026 Jan-Jun, Jul-Dec, 2021-25 when present. |
| Eval | Its own Builder 50K at the live eval sizing (two_week room_f 0.4 to session 80): 2-week pass / fail, median days (`tools/uprisk.eval_mc`). |
| Together | Daily $ correlation with LIT-NQ (the live ledger) + LIT-NQ and LIT-<SYM> on ONE Builder 50K, same Monte Carlo paths: eval speed, funded $/month, first payout, sessions held by the 50% best-day rule, account lost in 6 months, winning days a month (`tools/uprisk.funded_mc`, fleet preset UP50). |
| Verdict | Pass = both 2026 halves positive with PF > 1 at any trade count (owner 12-21), 2021-25 positive if present, and together better than NQ alone on eval AND funded $ in both halves. A pass goes to the lead / owner; nothing is switched on. |

## Decisions (pre-registered: nothing is tuned on the results)

- **Contracts:** MGC tick 0.10 = $1, $10/pt (COMEX); MCL tick 0.01 = $1, $100/pt (NYMEX); M2K tick 0.10 = $0.50, $5/pt (CME).
- **Costs:** MFFU's MNQ is $1.90 a micro round trip. M2K = $1.90 (same CME equity-micro fees). **MGC / MCL = $2.40 is an
  ESTIMATE** (higher COMEX / NYMEX fees): check MFFU's commission table and re-run with `--comm`. Slippage 1 tick on
  market entries and stop / breakeven / end-of-day exits, like NQ. The ES failure was costs (7-13% of R); the report
  prints this market's cost share so it is visible at once.
- **Point settings re-scaled by volatility, not price:** k = the market's median 5m ATR / NQ's over the same 2026
  Jan-Jun days (crude at $70 vs NQ at 25,000 makes a price ratio meaningless). Min / max stop 8 / 80 NQ pts x k on the
  tick grid, build-up tolerance 1.5 x k. Stop **1 tick** beyond the sweep extreme (the rule). Breakeven = 1 tick + the
  commission in whole ticks (NQ's live 1.25 comes out of the same formula; MGC 0.40, MCL 0.04, M2K 0.50). Sizing in
  NQ-equivalent points ($ per point / $2) so the $800 rule, the eval and the funded sizing stay the live ones and every
  trade's $ is exact.
- **Session levels (Asia / London / NY boxes, PDH/PDL, PWH/PWL, gaps):** kept as NQ's for all three. They are
  clock-time liquidity pools of the three regions, and gold and crude trade all three on CME Globex 18:00-17:00 ET with
  the same 17:00 halt (gold is London-centred, so the London box matters most there; crude is NY-centred). Gold and
  crude have their own pit / day sessions (COMEX gold 08:20-13:30 ET, NYMEX crude 09:00-14:30 ET) and liquidity thins
  after the settle, so ONE pre-registered "pit" variant stops new entries 30 min before the settle and goes flat 5 min
  before it (gold entries to 13:00 / flat 13:25, crude 14:00 / 14:25). No new "pit open" box is added (that would be a
  search); possible later as a lit EXTRA_BOXES entry with its own proof.
- **Target band:** NQ and M2K use the VIX move (equity index, as live). Gold and crude use their own 20-day realized vol
  from the futures bars (no GVZ / OVX file, no web data); the VIX band is shown as a neighbour.
- **Variants are neighbours, not a search:** main, stops x0.8, stops x1.25 (+ pit and VIX band for gold / crude). The
  one used for the eval / together test is picked on 2026 Jan-Jun only (trades/week 2-4 first) and checked on Jul-Oct.
- **Not modelled yet:** crude's Wednesday 10:30 ET inventory report and gold's 08:30 data releases (the backtest has no
  news filter, like NQ's research runs); the 1m export means 1m execution in every year (NQ before 2026 was 5m).
- **Safety:** `engine/lit_markets.use()` swaps lit.py's market numbers only inside one research block, always restores
  NQ's (also on an error) and refuses to run in a process with the live loop loaded. NQ output is byte-identical
  (checked: all NQ setups + live trades hash, `tests.test_lit_live --quick`, and the test re-runs NQ after each market).

## Battery: the AMT / Market Profile rules on the same export

Same NinjaTrader export as above (also works for **`MYM ##-##`**, **`6E ##-##`** and **`ZN ##-##`**), one more line:

```
python -X utf8 tools/other_markets_battery.py MGC
```

(or `python -X utf8 tools/other_markets.py MGC --battery`; **`python -X utf8 tools/other_markets_battery.py all`** = every
exported market in one go: MCL, MGC, M2K, MYM, 6E, whichever have an export, with MFFU's real round trips, plus one summary
line each; ZN is left out of `all` because MFFU lists no Treasuries). It imports the export if needed, then runs every pre-registered
Auction-Market-Theory rule on that market in about a minute and prints one line per rule plus a **VERDICT** line. Send Claude
those lines (or `research\other_markets\MGC_battery.json`). Paper research only: nothing is switched on.

- **What runs:** the 7 AMT rules of `research/day-1215-amt` (ORR, OTD, ONI, NPOC, BALGO, BALFAIL, VMIG), tonight's TPO rules
  (`research/edge_1217/tpo.py`: EXF, PRB, SHAPE + PORT; POF / EXB shown as controls; SPIKE / NEX only on 09:30-16:00 markets) and,
  for the markets it knows, the research helper's other-market rules (`research/edge_1217/xmarket.py`, its CANDIDATES v2.1:
  C02 volatility-state opening-range breakout + pit-open drive (crude 09:00, gold 08:20), C03 crude EIA Wednesday (front-run,
  fade, break, 10:30-11:00 momentum), C07 FX-fix cycle (+ high-VIX variant), C09 euro London break, C10 round numbers, C14 gold
  "Asia up, US down" (with an always-long benchmark), C24 crude momentum into the settle, C25 gold flat-day breakout; rows start
  with `XM`, its own bar decides; euro is scored as the **6E mini**, xmarket uses MFFU's real round trips: MCL $1.16, MGC $2.20,
  6E $5.12).
- **What it prints:** per rule, trades a week in 2026 Jan-Jun | Jul-Oct, net $ per contract in Jan-Jun, Jul-Oct, 2021-25 and
  Nov-Dec, profit factor, max drawdown, the coin-flip p and the verdict with its first reason. The json adds win %, $ a month
  and the MFFU Builder 25K / 50K eval pass / fail (0.4 x room, max 20 / 40 micros).
- **The bar (PASS):** net > 0 and PF >= 1.15 in 2026 Jan-Jun, Jul-Oct and 2021-25 (when the export reaches back), >= 10 trades
  in each 2026 half, 2-4 trades a week, and the coin-flip test (same signals, random sides) p < 0.05 after Holm.
  **WEAK** = the money bar is met but it could be luck. **FAIL** = anything else.
- **Per market (pre-registered):** the session used as "RTH" for the profile: Russell / Dow / ES 09:30-16:00, gold 08:20-13:30
  (COMEX pit), crude 09:00-14:30 (NYMEX pit), euro and 10-year notes 08:20-15:00 (pit hours) ET; a day needs 90% of its 5-minute
  bars. Rules count bars from that open (e.g. ORR's "first 15 minutes" on gold = 08:20-08:35). Profile bin and the 4-120 pt
  risk window are NQ's x k (the same volatility ratio as LIT above). Costs per round trip = commission + 1 tick each side:
  M2K / MYM / MES $2.90, MGC / MCL $4.40 (commission **ESTIMATE**), euro as M6E micros $4.40 (**ESTIMATE**), ZN = one full
  10-year note (no micro on its price scale) $35.93 (**ESTIMATE**); `--comm` puts in MFFU's real number (instrument list
  2026-08-24): **`python -X utf8 tools/other_markets_battery.py MCL --comm 1.16`**, **`... MGC --comm 2.20`** (the LIT tool too:
  `tools/other_markets.py MCL --comm 1.16`).
  Export **6E** rather than M6E (same price, real volume for the profile).
- **Checked:** `python -X utf8 tools/other_markets_battery.py nq-check` runs NQ through the same code and gets
  `research/day-1215-amt/results.json` back exactly (every rule, span, trade count, $ and eval number); the TPO rows on NQ equal
  `research/edge_1217/results_tpo.json`. `... selftest` = the whole chain on a fake gold export.
  Test: `python -X utf8 -m tests.test_other_markets_battery` (nq area, ~20 s).
