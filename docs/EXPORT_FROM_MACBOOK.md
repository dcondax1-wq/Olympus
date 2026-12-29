# Get the 10 price files from TradingView on the MacBook (about 15 minutes, once)

**Not needed now. Only if you ever want the slow-trend answer:** nothing in it fits an account under $25,000, and a rough look gave +1.0% a year over the last ten years.

Ten daily charts, ten downloads, drop them all into the Claude chat. Nothing is traded.

**Before you start:** log in at tradingview.com in Chrome or Safari. Downloading chart data needs the **Plus** plan or higher (Basic and Essential do not have it; TradingView's price page, 2026-12-28). Nasdaq files were downloaded this way before, so your plan may already have it. **Do not buy anything for this:** see "No download line?" below.

## Set the chart once
1. Open any chart (**Products > Supercharts**). Plain candles, no Bar Replay.
2. Click the time frame at the top and choose **1 day** (or type `1D` and press Enter).
3. Open the first symbol: click the symbol name top left, type `COMEX:GC1!`, press Enter.
4. Bottom of the chart, right side: click **B-ADJ** so it is **lit up (on)**. This is the one setting that matters.

## Then ten times the same
1. Type the symbol, press Enter. Look that it still says **1D** and **B-ADJ** is still lit.
2. Get all the history: click the chart, then hold **Option + left arrow**, or zoom out by pinching and drag right, until no older candles appear. At least back to **2010**, older is better.
3. Top bar: click the small arrow beside the **layout name** (it may say "Unnamed"), choose **Download chart data...** (older name: Export chart data), leave the time setting as it is, click **Download**.

| # | Type this | Market | | # | Type this | Market |
|---|---|---|---|---|---|---|
| 1 | `COMEX:GC1!` | gold | | 6 | `CME:6J1!` | yen |
| 2 | `NYMEX:CL1!` | crude oil | | 7 | `CME:6B1!` | pound |
| 3 | `NYMEX:NG1!` | natural gas | | 8 | `CBOT:ZN1!` | 10-year note |
| 4 | `COMEX:HG1!` | copper | | 9 | `CBOT:ZC1!` | corn |
| 5 | `CME:6E1!` | euro | | 10 | `CBOT:ZS1!` | soybeans |

Two more if you have two minutes (they make the test better): `CME_MINI:NQ1!` and `CME_MINI:ES1!`.

## Hand them over
Open **Finder > Downloads**. The files are called like `COMEX_DL_GC1!, 1D.csv`. Select them all and **drag them into the Claude chat** with the words: `Here are the market files, run markets1229`. Do not rename or open them. If the chat takes only a few at once, send them in parts. Claude checks each file and says which one, if any, to do again.

## No download line, or it asks for an upgrade?
Do not pay. Tell Claude "no export". The free way is NinjaTrader on the PC once it is back on: **Tools > Historical Data > Export**, instrument `GC ##-##`, type **Last**, **Day**, from 2000. The same test reads those files too.

## On the iPhone?
Not a good way. TradingView only describes the download on the full website, not in the app. If the MacBook is not there: Safari > tradingview.com > page menu > **Request Desktop Website**, then the same steps; files land in the **Files** app under Downloads. This was not tried.

## What Claude could not click through itself
No TradingView login here, so these come from TradingView's help pages and our older notes, not from doing it: the exact spot of **B-ADJ** and of the layout arrow, the **Option + left arrow** shortcut, whether B-ADJ stays on when the symbol changes, the file names, how far back each chart goes, and everything on the iPhone. An older export here had B-ADJ "on" in the name but not in the prices; the test now sees that from the prices and says so.

*For Claude:* save the files in `data/markets_in/` (never committed) and run `python -X utf8 research/markets1229/run.py`. Minute bars for gold and oil: `docs/OTHER_MARKETS.md`, same folder, same command.
