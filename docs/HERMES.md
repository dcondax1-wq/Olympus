# HERMES: the NinjaTrader -> Python bar bridge

Night-hermes 2026-12-10, base `9d2ee59f1`. **Stage 1 is built** (`tools/hermes_check.py`, read-only). **Stage 2 is a proposal
only** (the exact diff is at the end; nothing in `ninjatrader/`, `engine/` or `server.py` changed). Name clash: `tools/hermes/`
is "OLYMPUS Wrapped" (a recap page), not this.

## Why it matters

| Fact | Source |
|---|---|
| Feed gaps cost about **$1,704 a month** (range $1,129-$4,583), measured over 38 sessions Oct 19-Dec 9; **~95%** of it is outages (bot off, or NinjaTrader frozen), not single missing bars | night-aegis-litbase `e2ac20aa6` |
| Dec 9 20:43-22:35 ET: the price stood at 26796.5 after NinjaTrader reconnected; only a restart fixed it (112 min) | night-argus `engine/argus.py` |
| FEED STALE right after the 18:00 ET reopen (Dec 8 18:30, also 05:15 / 07:15); blips Dec 9 03:21, 04:31, 08:33, 11:37 ET, each gone within 15 min; 08:30-08:45 ET flapping (backlog ASC-100) | `research/findings/LEDGER.md` |

## Today (audit)

**Producers (inside NinjaTrader).**

* `ninjatrader/LE_BarFeed.cs`, the chart indicator (the bot's bar source unless LE_Feed has been switched to live). `Calculate.OnBarClose`: a bar closes on the
  first trade of the next bar, so a minute with no trade has no bar. Stamping: NinjaTrader gives the bar's CLOSE in its display
  time zone; `OpenUnix()` converts it to UTC with `GeneralOptions.TimeZoneInfo` and steps back one bar, so files hold the bar
  OPEN in unix seconds UTC. History is queued while the chart loads and written in one swap at `State.Realtime`; after that one
  `File.AppendAllText` per closed bar; `open <= LastOpen` is dropped, so it never writes a duplicate or an older bar itself.
  A failed append loses that bar (logged, first 5 problems only). `<ROOT>_1m_open.csv` is rewritten on the first trade of each
  minute. **No heartbeat, no sequence number, no connection hook**: when NinjaTrader stops sending, the files just stop growing.
* `ninjatrader/LE_Feed.cs`, the no-chart add-on (in **shadow** since Nov 26 for the hands-free roll; whether it is live on the PC
  now was not checked from here). Same files, plus `le_feed_status.txt` once a minute (`time, last_1m, resubs, connected,
  started, mode, v`) = a heartbeat that already exists, and `le_feed_log.txt`. **Self-heal**: a series with no new 1m bar for
  3 min while connected and CME open is re-requested (backoff 2 -> 30 min), and everything is re-requested when a price
  connection comes back. Each re-request rewrites the history file, which fills the hole.

**Reconnect / back-fill.** Chart mode: when NinjaTrader reloads the chart's data after a reconnect, a new indicator instance
rewrites the whole file (holes filled). When it does not reload ("Connection lost to the Historical Data Server", noted in the
LE_Feed header; the Dec 9 frozen price), nothing writes and nothing re-requests until the indicator is re-added or NinjaTrader
restarts. Add-on mode re-requests by itself. Which NinjaTrader events fire on the owner's reconnects is **not verified** (no
NinjaTrader log here); stage 2's heartbeat line would show it.

**Consumer (Python).** `engine/ninjatrader.NinjaTraderBars.load` reads the whole file, keeps the LAST copy of a bar time and
sorts (duplicates, revised bars and out-of-order lines are absorbed silently) and skips a torn last line. `recent_bars` refuses
bars in the future and any bar stamped 17:00-17:59 ET (shifted stamps), calls the feed stale after max(bar + 120 s, 420 s)
without a bar while CME trades (FEED STALE blocks new entries), flags > 10% missing over 3 days, and builds 5m from 1m only up
to the last closed base bar. Other readers: `engine/ops_checks.check_feed` (1m > 4 min / 5m > 11 min = BAD), `last_1m_age`,
`engine/pcbars` (archive `data/nt_bars`), `engine/datapipe`, the BLITZ lane.

**Watchers on other night branches (not duplicated).** ARGUS (`night-argus`): the live state machine; "frozen" = NinjaTrader
running + a connection file says CONNECTED + no new 1m bar for > 5 min -> DATA_STALE, HUMAN_ACTION_REQUIRED after 10 min.
CHRONOS (`night-chronos`): the nightly archive; per-day gaps, duplicate count, coverage. Neither checks the stamp convention,
the write order, flat "frozen" runs, or the heartbeat line against the file. That is what stage 1 adds.

## HERMES spec vs today

| Spec (NIGHT_BRIEF, DATA INTELLIGENCE doc) | Today | |
|---|---|---|
| Producer does minimal work in NinjaTrader's callbacks | one line appended per bar | ok |
| Bounded queue; overflow recorded, coverage marked incomplete | no queue; a failed append = a lost bar | missing |
| Named pipe / localhost TCP | CSV files (append + history swap) | files kept on purpose |
| Message: version, type, source, seq, epoch, ts, length, checksum | 6 columns, nothing else | missing (stage 2: seq + epoch in a side file) |
| Heartbeats | add-on: 1 status line a minute; chart: none | chart missing (stage 2) |
| Ack watermarks, replay after consumer restart | the bot re-reads the file: the file is the replay | ok for bars |
| Producer replay after reconnect | add-on: yes; chart: only if NinjaTrader reloads | partial |
| Consumer validates, dedups, detects gaps, tracks freshness | dedup silent; gaps only as a 3-day ratio; stale rule | partial (stage 1 reports) |
| Contract identity | `<ROOT>_instrument.txt` + the roll guard | ok |
| Completed bars only | OnBarClose, torn-line skip, 5m-from-1m rule | ok |
| UTC inside, America/New_York for sessions (DST aware) | UTC open stamps; ET via ZoneInfo | ok, but depends on NinjaTrader's time-zone option (stage 1 checks it) |
| Provider / receipt / evaluation / submit / ack / fill times | bar open only | missing (stage 2: receipt time of the last trade) |
| Recovery never executes an old signal as new | not audited here | open question for stage 3 |

## Gap table

| # | Missing | What it costs | Risk to change |
|---|---|---|---|
| 1 | Offline audit of the files: gaps, duplicates, order, stamp convention, frozen runs, heartbeat vs file | no after-the-fact proof that a day's bars were sound; the Dec 9 stamp audit took a night by hand | **none**: stage 1, read-only, built |
| 2 | Chart heartbeat with seq + epoch + last trade time | a freeze looks like "no bar"; NinjaTrader frozen vs no trades vs append failing cannot be told apart; ARGUS needs 5 min of silence | **low**: a new file only, the bar files unchanged (stage 2) |
| 3 | Self-heal in chart mode (re-request a stale series) | the outages: most of the ~$1,704 a month | **medium**: LE_Feed already does it; finish the switch to LE_Feed live (`engine/roll_auto.py`) instead of copying it into the chart |
| 4 | Retry / bounded queue for a failed append | one lost bar until the next history rewrite; no sign it has happened | low-medium (the live write path) |
| 5 | Lateness per bar (receipt time) | unknown; the 08:30 ET flapping (ASC-100) | low with stage 2, more in stage 3 |
| 6 | Pipe/TCP, ack, checksum | nothing measured: files work | **high**: rewrites the live path; not now |

## Staged plan

1. **Stage 1, built, no live change.** `tools/hermes_check.py` reads `le_feed\` (and `le_feed\shadow\`) or any bar CSV and
   reports: gaps on the CME clock (Sun 18:00 -> Fri 17:00 ET, the daily break, holidays via `engine/cme_calendar`, DST aware;
   1m misses under 3 minutes count as quiet), duplicates / revised bars / out-of-order lines in write order, bad OHLC or
   off-tick prices, stale or future bars (the bot's own FEED STALE rule), flat runs at one price and repeated bars, the stamp
   convention (bars at CME-closed times and the one shift that empties them: close-stamped, one bar early, a whole-hour time
   zone error), 1m vs 5m alignment (the 5m close must equal the minute-4 1m close; lags of 1 minute and 1 bar), the add-on's
   status line (age, connected, restart, last_1m vs the file) and its re-subscribe log, and the stage-2 heartbeat file when it
   exists. It never writes, locks or renames a NinjaTrader file; the report names files relative to `le_feed\` only.
   `python -X utf8 tools/hermes_check.py [--dir <folder>] [--days 3] [--json] [--out r.json]`; exit 0 OK/WARN, 1 BAD, 2 no files.
   **Callers later (lead wiring, not done):** ARGUS on a DATA_STALE / frozen alarm (`audit(folder, now=...)`, add the verdict
   lines to the alert); CHRONOS per archived day (`check_bars(rows, 60)` -> stamps verdict + frozen runs into the manifest);
   research before trusting a date range. Under half a second on a 16,000-line 1m file (measured).
2. **Stage 2, proposal: the chart writes a heartbeat line** (below). Then stage 1 tells frozen (connected, no trade for 2 min)
   from quiet, sees restarts, missed beats, and bars NinjaTrader closed that never reached the file.
3. **Stage 2b:** the same `Heartbeat` class in `LE_Feed.cs` (one more file per root next to its status line).
4. **Stage 3 (only with stage 1-2 evidence):** ARGUS reads `<ROOT>_hb.csv` (frozen after 2 min without a trade instead of 5 min
   without a bar); finish the LE_Feed live switch for self-heal; a retry queue for failed appends; receipt / decision / submit
   times in the bot's audit log; check that a back-filled bar can never fire an old signal as new.
5. **Not now:** pipe/TCP transport with ack / replay / checksum.

## Stage 2 proposal: the exact change (NOT applied)

New file `le_feed\<ROOT>_hb.csv`, one line every 15 s and at once on a price-connection change, newest 2000 lines kept (~8 h,
~160 KB):

```
utc,epoch,seq,conn,last_1m,last_5m,n_1m,n_5m,tick_utc,px
```

`utc` PC clock; `epoch` when this writer started (new epoch = NinjaTrader, the chart or the indicator restarted, or the files were
rewritten); `seq` 1, 2, 3 ... inside an epoch (a missing number = a missed beat); `conn` a price connection is up; `last_*` the
newest bar OPEN closed; `n_*` bars closed since the epoch started, counted BEFORE the append (more than the file got = a failed
append); `tick_utc`, `px` PC time and price of the last trade seen. hermes_check derives: heartbeat gaps, missed beats,
restarts, **frozen** (connected + CME open + no trade for > 2 min), **bars stuck** (trades arrive, no 1m bar for > 3 min),
appends missing from the file.

Safety: the bar files, `_1m_open.csv`, `accounts.csv` and every Python reader are unchanged. A `seq` column in the bar files
was ruled out: readers that use the 6-name header (`engine/pcbars`, `engine/blitz_paper`, CHRONOS `parse_bars`) would get rows
with 7 fields, which pandas reads as an index column plus shifted prices. So the sequence lives in the heartbeat file (`n_1m`). No heartbeat while the add-on covers the root
(its status line is the heartbeat then). One ~70-byte append per beat under the existing `FileLock`; every call is in try/catch.
C# 5 only. One LE_BarFeed chart per root (two charts of one root would share the file; the checker would show epochs flapping).
NinjaTrader API used: `OnConnectionStatusUpdate` (an indicator event method), `OnMarketData` (already used),
`Connection.Connections` (as in LE_Feed). Checked here: the diff applies to `LE_BarFeed.cs` at `9d2ee59f1`; the `Heartbeat` class
compiles with `mcs -langversion:5` and the lines it writes read back cleanly in hermes_check (`tests/test_hermes_check.py` g2-g6).
Not checked: the whole indicator inside NinjaTrader (no Indicator stubs here), so the first F5 is the real compile.

**What stage 2 needs from the owner:** a yes/no. Then the lead lands the diff on `pc`; `engine/ns_sync.py` copies
`LE_BarFeed.cs` into `bin\Custom\Indicators` by itself (outside 01:50-16:00 ET, flat). If NinjaTrader does not compile it by
itself: NinjaTrader > New > NinjaScript Editor > F5, once, after 16:00 ET while flat. Proof it runs: `le_feed\MNQ_hb.csv`
appears and grows every 15 s (`python -X utf8 tools/hermes_check.py` shows a heartbeat section).

```diff
--- a/ninjatrader/LE_BarFeed.cs
+++ b/ninjatrader/LE_BarFeed.cs
@@ -111,6 +111,7 @@
         private static System.Reflection.MethodInfo hubAccounts;
         private string root;                  // the chart's instrument root ("MNQ"): the file names
         private bool muted;                   // the add-on wrote this root's files while this chart skipped them
+        private Heartbeat hb;                 // HERMES stage 2: le_feed\<ROOT>_hb.csv (Realtime only, never while muted)
 
         protected override void OnStateChange()
         {
@@ -190,10 +191,12 @@
                         if (f.History != null)
                             WriteHistory(f);
                 StartAccounts();
+                StartHeartbeat();
             }
             else if (State == State.Terminated)
             {
                 StopAccounts();
+                StopHeartbeat();
             }
         }
 
@@ -428,6 +431,7 @@
             if (Headless())                         // no-chart mode: the LE_Feed add-on writes this file
             {
                 muted = true;
+                StopHeartbeat();                    // the add-on's le_feed_status.txt is the heartbeat then
                 return;
             }
             if (muted)                              // the add-on stopped covering this root: take the files back
@@ -435,8 +439,11 @@
                 muted = false;
                 for (int k = 0; k < feeds.Length; k++)
                     RewriteFromSeries(feeds[k], k);
+                StartHeartbeat();                   // a new epoch: the rewrite is the new start
                 return;                             // this bar is in the rewrite (series s is processed up to it)
             }
+            if (hb != null)
+                hb.Bar(f.Minutes, open);            // counted BEFORE the append: n_1m above the file's lines = a failed append
             lock (FileLock)
             {
                 try
@@ -463,6 +470,8 @@
                 return;
             if (Headless())
                 return;
+            if (hb != null)
+                hb.Tick(marketDataUpdate.Price);    // proof that trades still arrive (the frozen-price check)
             long minute;
             try
             {
@@ -698,6 +707,180 @@
             }
         }
 
+        // ---- HERMES stage 2 hooks: start at Realtime (not while the add-on covers this root), stop on Terminated / mute
+        private void StartHeartbeat()
+        {
+            try
+            {
+                if (hb != null || !active || feeds == null || Headless())
+                    return;
+                hb = new Heartbeat(Path.GetDirectoryName(feeds[0].FilePath), root, FileLock, PriceConnected());
+                hb.Start();
+            }
+            catch (Exception e)
+            {
+                Report(null, "heartbeat not started: " + e.Message);
+            }
+        }
+
+        private void StopHeartbeat()
+        {
+            Heartbeat h = hb;
+            hb = null;
+            if (h != null)
+                h.Dispose();
+        }
+
+        // a price connection that drops or comes back is written at once, not only on the next 15 s beat
+        protected override void OnConnectionStatusUpdate(ConnectionStatusEventArgs connectionStatusUpdate)
+        {
+            Heartbeat h = hb;
+            if (h != null)
+                h.SetConnected(connectionStatusUpdate.PriceStatus == ConnectionStatus.Connected);
+        }
+
+        private static bool PriceConnected()
+        {
+            try
+            {
+                lock (NinjaTrader.Cbi.Connection.Connections)
+                {
+                    foreach (Connection c in NinjaTrader.Cbi.Connection.Connections)
+                        if (c.PriceStatus == ConnectionStatus.Connected)
+                            return true;
+                }
+            }
+            catch (Exception)
+            {
+            }
+            return false;
+        }
+
+        // ---- HERMES stage 2 (docs/HERMES.md): one heartbeat line every 15 s -> le_feed\<ROOT>_hb.csv
+        //   utc,epoch,seq,conn,last_1m,last_5m,n_1m,n_5m,tick_utc,px
+        // utc = PC clock (unix s); epoch = when this writer started (a new epoch = NinjaTrader / the chart / the indicator
+        // restarted or the files were rewritten); seq = 1, 2, 3 ... inside one epoch (a missing number = a missed beat);
+        // conn = a price connection is up (1/0); last_* = the newest bar OPEN this chart closed; n_* = bars closed since the
+        // epoch started, counted BEFORE the append (n_1m > the lines that reached <ROOT>_1m.csv = an append failed);
+        // tick_utc / px = PC time and price of the last trade seen (connected + market open + tick_utc old = frozen).
+        // Never throws; one tiny append per beat under the same FileLock as the bars; kept to the newest 2000 lines (~8 h).
+        private sealed class Heartbeat : IDisposable
+        {
+            private const int EveryMs = 15000;
+            private const int KeepLines = 2000;
+            private static readonly long Epoch0 = new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc).Ticks;
+            private readonly object sync = new object();
+            private readonly object fileLock;
+            private readonly string path;
+            private System.Threading.Timer timer;
+            private long epoch, seq, last1m, last5m, n1m, n5m, tickUtc;
+            private double px;
+            private bool conn;
+            private int lines = -1;
+
+            public Heartbeat(string folder, string root, object fileLock, bool connected)
+            {
+                path = System.IO.Path.Combine(folder, root + "_hb.csv");
+                this.fileLock = fileLock;
+                conn = connected;
+                epoch = Now();
+            }
+
+            public static long Now()
+            {
+                return (DateTime.UtcNow.Ticks - Epoch0) / TimeSpan.TicksPerSecond;
+            }
+
+            public void Start()
+            {
+                timer = new System.Threading.Timer(OnTimer, null, 1000, EveryMs);
+            }
+
+            public void Bar(int minutes, long open)
+            {
+                lock (sync)
+                {
+                    if (minutes == 1) { last1m = open; n1m++; }
+                    else { last5m = open; n5m++; }
+                }
+            }
+
+            public void Tick(double price)
+            {
+                lock (sync) { tickUtc = Now(); px = price; }
+            }
+
+            public void SetConnected(bool connected)
+            {
+                lock (sync) conn = connected;
+                Beat();
+            }
+
+            public void NewEpoch()
+            {
+                lock (sync) { epoch = Now(); seq = 0; n1m = 0; n5m = 0; }
+            }
+
+            private void OnTimer(object state)
+            {
+                Beat();
+            }
+
+            public void Beat()
+            {
+                try
+                {
+                    System.Globalization.CultureInfo c = System.Globalization.CultureInfo.InvariantCulture;
+                    string line;
+                    lock (sync)
+                    {
+                        seq++;
+                        line = Now().ToString(c) + "," + epoch.ToString(c) + "," + seq.ToString(c) + "," + (conn ? "1" : "0") + ","
+                             + last1m.ToString(c) + "," + last5m.ToString(c) + "," + n1m.ToString(c) + "," + n5m.ToString(c) + ","
+                             + tickUtc.ToString(c) + "," + px.ToString("0.########", c) + "\n";
+                    }
+                    lock (fileLock)
+                    {
+                        if (lines < 0)
+                            lines = System.IO.File.Exists(path) ? System.IO.File.ReadAllLines(path).Length : 0;
+                        if (lines == 0)
+                            line = "utc,epoch,seq,conn,last_1m,last_5m,n_1m,n_5m,tick_utc,px\n" + line;
+                        System.IO.File.AppendAllText(path, line);
+                        lines += lines == 0 ? 2 : 1;
+                        if (lines > KeepLines + 500)
+                        {
+                            string[] all = System.IO.File.ReadAllLines(path);
+                            int skip = Math.Max(0, all.Length - KeepLines);
+                            string tmp = path + ".tmp";
+                            System.IO.File.WriteAllText(tmp, "utc,epoch,seq,conn,last_1m,last_5m,n_1m,n_5m,tick_utc,px\n"
+                                + string.Join("\n", all, skip, all.Length - skip) + "\n");
+                            System.IO.File.Copy(tmp, path, true);
+                            System.IO.File.Delete(tmp);
+                            lines = all.Length - skip + 1;
+                        }
+                    }
+                }
+                catch (Exception)
+                {
+                }
+            }
+
+            public void Dispose()
+            {
+                try
+                {
+                    if (timer != null)
+                    {
+                        timer.Dispose();
+                        timer = null;
+                    }
+                }
+                catch (Exception)
+                {
+                }
+            }
+        }
+
         #region Properties
         [Range(500, 100000)]
         [Display(Name = "Max bars in file", Description = "Bars of the chart kept in its CSV (8000 five-minute bars = about 29 trading days)", Order = 1, GroupName = "LE_BarFeed")]
```
