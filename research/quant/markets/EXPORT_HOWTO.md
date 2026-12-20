# New markets: your one-time export (about 10 minutes, TradingView on the Windows PC)

**Why:** NQ and ES move together (their bots' daily P&L is 0.73 correlated), so a real second leg has to be a market that does
not follow the Nasdaq: gold, crude oil or the euro. We have no data for them yet. Your export gives us that data the same day,
and the cloud does everything else (import, tests, report). Nothing changes on your accounts.

## The honest limit first
TradingView only exports the bars the chart has loaded. Your past exports held about 11,000-15,000 bars each, which is:
- **5-minute chart: about the last 8 weeks.** Enough to check the import and the fresh window (Oct 17 - Dec 17), **not** enough to
  prove a strategy (that needs 2021-25 and both 2026 halves).
- **1-hour chart: about the last 2 years.** Enough for the "does it move with NQ" check and daily-level ideas.
- The deep history (1-minute bars from 2021) comes free and fast from **NinjaTrader**: already on your to-do list
  (docs/OTHER_MARKETS.md, about 10 minutes a market, crude and gold first). TradingView today + NinjaTrader later = complete.

## What each market adds
| Market (TradingView symbol) | What it adds | Trade it as |
|---|---|---|
| **Crude oil `CL1!`** | the most different from NQ (2026 daily -0.28); a clean clock (09:00 open, Wed 10:30 oil report, 14:30 settle) | MCL micro, $1 a tick, MFFU $1.16 round trip |
| **Gold `GC1!`** | nearly unrelated to NQ (0 to +0.2); London + New York sessions | MGC micro, $1 a tick, $2.20 (MFFU caps micro metals at 3 / 5 on a 25K / 50K) |
| **Euro `6E1!`** | calm, London-centred, unrelated (+0.09) | 6E mini or M6E micro |
| Russell `RTY1!` | cheap to add, but mostly the same bet as NQ (+0.75) | M2K micro, $1.90 |
| Dow `YM1!` | same: mostly the same bet as NQ (+0.66) | MYM micro, $1.90 |
| 10-year note `ZN1!` (optional) | **MFFU does not offer Treasuries**: research only, skip it if short on time | not tradable at MFFU |

## Steps (same for every file)
1. In TradingView open a chart and type the symbol (first row of the list below), e.g. `CL1!`, pick the one from NYMEX / COMEX / CME / CBOT.
2. Set the time frame (the second column: `5` minutes or `1h`).
3. Make sure, once: **ETH** is on (bottom right of the chart: extended hours), the **Volume** indicator is on the chart, and
   **B-ADJ** is off (bottom right; not highlighted). The importer handles the contract rolls itself (either way works, off is the known one).
4. Click on the chart and hold the **left arrow key** (or drag the chart to the right) for about 10 seconds so it loads as far
   back as it will go.
5. Layout menu (the arrow next to your layout name, top right) > **Export chart data...** > Time format **UNIX timestamp** > **Export**.
   **Keep the file name TradingView gives** (like `NYMEX_CL1!, 5.csv`): the importer reads the market and bar size from it.

## The list (10 files; 2 optional extras)
| # | Symbol | Time frame | File name you will get |
|---|---|---|---|
| 1 | `NYMEX:CL1!` | 5 | `NYMEX_CL1!, 5.csv` |
| 2 | `NYMEX:CL1!` | 1h | `NYMEX_CL1!, 60.csv` |
| 3 | `COMEX:GC1!` | 5 | `COMEX_GC1!, 5.csv` |
| 4 | `COMEX:GC1!` | 1h | `COMEX_GC1!, 60.csv` |
| 5 | `CME:6E1!` | 5 | `CME_6E1!, 5.csv` |
| 6 | `CME:6E1!` | 1h | `CME_6E1!, 60.csv` |
| 7 | `CME_MINI:RTY1!` | 5 | `CME_MINI_RTY1!, 5.csv` |
| 8 | `CME_MINI:RTY1!` | 1h | `CME_MINI_RTY1!, 60.csv` |
| 9 | `CBOT_MINI:YM1!` | 5 | `CBOT_MINI_YM1!, 5.csv` |
| 10 | `CBOT_MINI:YM1!` | 1h | `CBOT_MINI_YM1!, 60.csv` |
| extra | `NYMEX:CL1!` and `COMEX:GC1!` | 1 | `NYMEX_CL1!, 1.csv`, `COMEX_GC1!, 1.csv` (last ~2 weeks on 1-minute: LIT's entry timing) |
| optional | `CBOT:ZN1!` | 5 and 1h | research only (not at MFFU) |

## Getting the files to us (no code, no CMD)
1. On the PC open **github.com/dcondax1-wq/Olympus** in the browser (signed in).
2. Click **Add file > Upload files**, drag all the CSV files from your Downloads folder onto the page.
3. At the bottom choose **"Create a new branch"**, name it `markets-export`, click **Propose changes / Commit**. (Not into `pc`.)
4. Tell Claude "market exports are up". The cloud imports them (`tools/quant/import_markets.py`: it reads the names, finds the
   rolls, back-adjusts and writes `data/MCL_*.csv`, `data/MGC_*.csv` ...), runs the pre-registered tests
   (`research/quant/markets/PREREG.md`) and sends you a short table. You never run anything.

Later, for the full proof: the NinjaTrader 1-minute exports of docs/OTHER_MARKETS.md (steps 1-4 there), same upload route
(drop the `.txt` files into the same `markets-export` branch).
