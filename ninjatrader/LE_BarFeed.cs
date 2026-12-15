// LE_BarFeed - Liquidity Engine bar feed for NinjaTrader 8 (NinjaScript indicator)
//
// Writes every CLOSED bar of the chart it runs on to
//     Documents\NinjaTrader 8\le_feed\<ROOT>_<N>m.csv          e.g. MNQ_5m.csv
// and, on a chart of more than 1 minute with "Also write 1-minute bars" on (the default), every closed 1-minute bar of the
// same instrument to a second file in the same folder and format:
//     Documents\NinjaTrader 8\le_feed\<ROOT>_1m.csv            e.g. MNQ_1m.csv   (LIT enters on 1-minute bars)
// one line per bar:  time,open,high,low,close,volume   with time = the bar's OPEN time in unix seconds (UTC).
// It also keeps ONE line in <ROOT>_1m_open.csv: "time,open" of the minute that has just started (its first trade), rewritten
// once a minute. LIT decides an entry when its 1-minute CISD candle closes and sends a market order at once; the bot sizes
// that order from this open, the price the backtest fills at (research/writeups/lit-live-fills.md).
// The Python bot (engine/ninjatrader.py, data_source "ninjatrader") reads these files instead of Yahoo, so it trades on
// the same real CME bars NinjaTrader shows.
//
// Cheap on a low-end PC: the chart's history is written ONCE when the chart has finished loading (one file write);
// after that each closed bar is ONE short appended line; the file is rewritten (trimmed to "Max bars in file") only
// after "Trim every N bars" extra bars (1000 by default: every ~3.5 days on a 5-minute chart, every ~17 hours for the
// 1-minute file).
//
// Install: copy this file to Documents\NinjaTrader 8\bin\Custom\Indicators\, open the NinjaScript Editor, press F5.
// Use: ONE MNQ 5-minute chart, Trading hours "CME US Index Futures ETH", 30 days loaded: it writes MNQ_5m.csv and
// MNQ_1m.csv (the 1-minute series is added by the indicator itself). Do not also run it on a separate 1-minute chart of
// the same instrument (two writers on MNQ_1m.csv), or switch "Also write 1-minute bars" off there.
// A chart of ANOTHER instrument writes its own files: an NQ 12-26 chart writes NQ_5m.csv, NQ_1m.csv, NQ_1m_open.csv and
// NQ_instrument.txt (the root of the chart's instrument), never an MNQ_* file, so it needs no setting changed on either
// chart (the bot reads it only with signal_root "NQ": engine/ninjatrader.py, ninjatrader/SETUP.md 4c).
// Only standard NinjaScript: OnStateChange / OnBarUpdate / OnMarketData, Calculate.OnBarClose, File.AppendAllText; C# 5 syntax only
// (no $"..." strings, no ?. or =>), so it compiles on every NinjaTrader 8 version.
//
// ACCOUNTS (2026-10-25, "Write account balances", on by default; UNTESTED on a real NinjaTrader install when written):
// once a minute (a timer, so also outside market hours) and at most every 5 s on an account update it rewrites
//     Documents\NinjaTrader 8\le_feed\accounts.csv      (temp file + swap, like the bar files)
//     name,time,cash,realized,unrealized,netliq            time = unix seconds (UTC); a value NinjaTrader does not give = empty
// one line per account in Account.All (or only the Names in "Accounts to write", comma list), from
// account.Get(AccountItem.CashValue / RealizedProfitLoss / UnrealizedProfitLoss / NetLiquidation, Currency.UsDollar).
// The Python bot (engine/broker_balance.py) takes its eval balance from it. Read-only: it never places or changes an order.
// Every account call sits in its own try/catch: if any of it fails the bar export above works exactly as before.
//
// NO-CHART MODE (2026-11-02): the LE_Feed add-on (ninjatrader/LE_Feed.cs, Custom\AddOns) writes the same files with no
// chart. While it runs and covers this chart's root (LE_FeedHub, found by reflection, so this file compiles and works
// exactly as before without LE_Feed.cs), this indicator writes NOTHING for that root (bars, 1m open, instrument file) and
// no accounts.csv: never two writers on one file. If the add-on stops covering the root while the chart runs, the chart
// rewrites its files from its own bars and carries on as before.
//
// CHRONOS EVENT JOURNAL (night-1215-chronos): every live closed bar this chart appends is also announced, right after that
// append, in le_feed\chronos\bars-<UTC yyyyMMdd>-chart-<ROOT>-<run>.csv (one file per chart run, same format as LE_Feed.cs:
// seq,run,kind,root,tf,bar_open,o,h,l,c,v,tick_exch_ms,tick_recv_ms,detect_ms,write_ms,note; kinds bar / hist).
// A muted chart (the add-on covers its root) writes no journal line either. Off: le_feed\chronos_off.txt (read at chart start).
// (The journal code sits at the end of the class, away from HERMES stage 2's diff, docs/HERMES.md.)

#region Using declarations
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.ComponentModel.DataAnnotations;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Input;
using System.Windows.Media;
using System.Xml.Serialization;
using NinjaTrader.Cbi;
using NinjaTrader.Gui;
using NinjaTrader.Gui.Chart;
using NinjaTrader.Gui.SuperDom;
using NinjaTrader.Gui.Tools;
using NinjaTrader.Data;
using NinjaTrader.NinjaScript;
using NinjaTrader.Core.FloatingPoint;
using NinjaTrader.NinjaScript.DrawingTools;
#endregion

namespace NinjaTrader.NinjaScript.Indicators
{
    public class LE_BarFeed : Indicator
    {
        private const string Header = "time,open,high,low,close,volume";
        private static readonly object FileLock = new object();   // one writer at a time, across every LE_BarFeed in NinjaTrader
        private static readonly long EpochTicks = new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc).Ticks;

        // One output file per bar series: [0] = the chart's own bars, [1] = the added 1-minute series (when there is one).
        private class Feed
        {
            public string FilePath;
            public int Minutes;
            public int MaxBars;
            public long LastOpen = long.MinValue;
            public int LinesInFile;
            public Queue<string> History = new Queue<string>();   // bars seen while the chart loads; written at State.Realtime
        }

        private Feed[] feeds;
        private bool active;                  // a minute chart and the le_feed folder exists
        private bool addOneMinute;            // the chart is > 1 minute and the 1-minute file is wanted: series 1 is written
        private int problems;
        private string openPath;              // <ROOT>_1m_open.csv: "time,open" of the minute that has just started
        private long lastOpenMinute = long.MinValue;
        private bool realtime;

        // account balances (accounts.csv): one writer per NinjaTrader (the first LE_BarFeed that reaches Realtime)
        private static readonly object AcctLock = new object();
        private readonly object AcctWriteLock = new object();
        private static LE_BarFeed acctOwner;
        private string accountsPath;
        private System.Threading.Timer acctTimer;
        private DateTime lastAcctWrite = DateTime.MinValue;
        private readonly HashSet<Account> acctSubscribed = new HashSet<Account>();
        private int acctProblems;

        // no-chart mode: the LE_Feed add-on's hub (NinjaTrader.NinjaScript.AddOns.LE_FeedHub), looked up once by reflection
        private static readonly object HubLock = new object();
        private static bool hubLooked;
        private static System.Reflection.MethodInfo hubCovers;
        private static System.Reflection.MethodInfo hubAccounts;
        private string root;                  // the chart's instrument root ("MNQ"): the file names
        private bool muted;                   // the add-on wrote this root's files while this chart skipped them

        protected override void OnStateChange()
        {
            if (State == State.SetDefaults)
            {
                Description = "Liquidity Engine bar feed: writes each closed bar (and each closed 1-minute bar) to Documents\\NinjaTrader 8\\le_feed for the Python bot";
                Name = "LE_BarFeed";
                Calculate = Calculate.OnBarClose;
                IsOverlay = true;
                DisplayInDataBox = false;
                DrawOnPricePanel = false;
                PaintPriceMarkers = false;
                IsSuspendedWhileInactive = false;   // keep writing when the chart is minimized or sits in a hidden tab
                MaxBars = 8000;                     // 8000 five-minute bars = about 29 trading days
                MaxBars1m = 20000;                  // 20000 one-minute bars = about 14 trading days
                TrimEvery = 1000;
                WriteOneMinute = true;
                WriteAccounts = true;
                AccountNames = "";
            }
            else if (State == State.Configure)
            {
                // Always added, with fixed arguments: the Help Guide says AddDataSeries() must not depend on run-time values
                // (chart period, inputs). Whether series 1 is written is decided at State.DataLoaded.
                AddDataSeries(BarsPeriodType.Minute, 1);       // same instrument and trading hours as the chart
            }
            else if (State == State.DataLoaded)
            {
                active = BarsPeriod.BarsPeriodType == BarsPeriodType.Minute && BarsPeriod.Value >= 1;
                addOneMinute = active && WriteOneMinute && BarsPeriod.Value > 1 && BarsArray.Length > 1;
                if (!active)
                {
                    Print("LE_BarFeed: only minute charts are supported (this chart: " + BarsPeriod.ToString() + "). Nothing is written.");
                    return;
                }
                string folder = Path.Combine(NinjaTrader.Core.Globals.UserDataDir, "le_feed");
                root = Instrument.MasterInstrument.Name;
                feeds = new Feed[addOneMinute ? 2 : 1];
                feeds[0] = new Feed { Minutes = BarsPeriod.Value, MaxBars = BarsPeriod.Value == 1 ? Math.Max(MaxBars, MaxBars1m) : MaxBars };
                feeds[0].FilePath = Path.Combine(folder, root + "_" + feeds[0].Minutes.ToString(CultureInfo.InvariantCulture) + "m.csv");
                if (addOneMinute)
                {
                    feeds[1] = new Feed { Minutes = 1, MaxBars = MaxBars1m };
                    feeds[1].FilePath = Path.Combine(folder, root + "_1m.csv");
                }
                if (addOneMinute || BarsPeriod.Value == 1)
                    openPath = Path.Combine(folder, root + "_1m_open.csv");
                accountsPath = Path.Combine(folder, "accounts.csv");
                try
                {
                    journal = new ChronosJournal("chart-" + root, Guid.NewGuid().ToString("N").Substring(0, 8));
                    journal.SetDir(Path.Combine(folder, "chronos"));
                    journal.Off = File.Exists(Path.Combine(folder, "chronos_off.txt"));
                }
                catch (Exception)
                {
                    journal = null;
                }
                try
                {
                    Directory.CreateDirectory(folder);
                }
                catch (Exception e)
                {
                    active = false;
                    Report(null, "cannot create the folder " + folder + ": " + e.Message);
                }
                // <ROOT>_instrument.txt: the chart's contract ("MNQ 12-26"). The bot refuses an entry when its order contract
                // differs (the chart left on the old contract after the roll: December prices on a March order)
                if (active && !Headless())
                {
                    try
                    {
                        File.WriteAllText(Path.Combine(folder, root + "_instrument.txt"), Instrument.FullName);
                    }
                    catch (Exception e)
                    {
                        Report(null, "cannot write " + root + "_instrument.txt: " + e.Message);
                    }
                }
            }
            else if (State == State.Realtime)
            {
                realtime = true;
                if (active && feeds != null)
                    foreach (Feed f in feeds)
                        if (f.History != null)
                            WriteHistory(f);
                StartAccounts();
            }
            else if (State == State.Terminated)
            {
                StopAccounts();
            }
        }

        // ---- accounts.csv (never lets an exception out: the bar export must not depend on it)
        private void StartAccounts()
        {
            try
            {
                if (!active || !WriteAccounts || accountsPath == null)
                    return;
                lock (AcctLock)
                {
                    if (acctOwner != null && acctOwner != this)
                        return;                      // another LE_BarFeed already writes accounts.csv
                    acctOwner = this;
                }
                acctTimer = new System.Threading.Timer(AcctTimerTick, null, 2000, 60000);
            }
            catch (Exception e)
            {
                AcctReport("account export not started: " + e.Message);
            }
        }

        private void StopAccounts()
        {
            try
            {
                if (acctTimer != null)
                {
                    acctTimer.Dispose();
                    acctTimer = null;
                }
            }
            catch (Exception)
            {
            }
            try
            {
                lock (AcctLock)
                {
                    foreach (Account a in acctSubscribed)
                    {
                        try
                        {
                            a.AccountItemUpdate -= OnAccountItemUpdate;
                        }
                        catch (Exception)
                        {
                        }
                    }
                    acctSubscribed.Clear();
                    if (acctOwner == this)
                        acctOwner = null;
                }
            }
            catch (Exception)
            {
            }
        }

        private void AcctTimerTick(object state)
        {
            WriteAccountsFile();
        }

        private void OnAccountItemUpdate(object sender, AccountItemEventArgs e)
        {
            try
            {
                // never write on NinjaTrader's own event thread: wake the timer (a pool thread) instead, at most every 5 s
                if ((DateTime.UtcNow - lastAcctWrite).TotalSeconds >= 5)
                {
                    lastAcctWrite = DateTime.UtcNow;
                    System.Threading.Timer t = acctTimer;
                    if (t != null)
                        t.Change(0, 60000);
                }
            }
            catch (Exception)
            {
            }
        }

        private static string AcctValue(Account a, AccountItem item)
        {
            try
            {
                double v = a.Get(item, Currency.UsDollar);
                if (double.IsNaN(v) || double.IsInfinity(v))
                    return "";
                return v.ToString("0.00", CultureInfo.InvariantCulture);
            }
            catch (Exception)
            {
                return "";                           // this item is not available on this account / connection
            }
        }

        private void WriteAccountsFile()
        {
            if (!System.Threading.Monitor.TryEnter(AcctWriteLock))
                return;                              // a write is already running (timer + update at once)
            try
            {
                if (accountsPath == null || !WriteAccounts || HubWritesAccounts())
                    return;                          // (no-chart mode: the LE_Feed add-on writes accounts.csv)
                HashSet<string> only = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                if (!string.IsNullOrEmpty(AccountNames))
                    foreach (string n in AccountNames.Split(','))
                        if (n.Trim().Length > 0)
                            only.Add(n.Trim());
                long now = (DateTime.UtcNow.Ticks - EpochTicks) / TimeSpan.TicksPerSecond;
                StringBuilder sb = new StringBuilder(256);
                sb.Append("name,time,cash,realized,unrealized,netliq\n");
                List<Account> seen = new List<Account>();
                lock (Account.All)
                {
                    foreach (Account a in Account.All)
                        seen.Add(a);
                }
                lock (AcctLock)
                {
                    foreach (Account a in seen)
                    {
                        string name;
                        try
                        {
                            name = a.Name;
                        }
                        catch (Exception)
                        {
                            continue;
                        }
                        if (string.IsNullOrEmpty(name) || (only.Count > 0 && !only.Contains(name)))
                            continue;
                        if (!acctSubscribed.Contains(a))
                        {
                            try
                            {
                                a.AccountItemUpdate += OnAccountItemUpdate;
                                acctSubscribed.Add(a);
                            }
                            catch (Exception)
                            {
                            }
                        }
                        sb.Append(name.Replace(",", " ")).Append(',').Append(now.ToString(CultureInfo.InvariantCulture)).Append(',')
                          .Append(AcctValue(a, AccountItem.CashValue)).Append(',')
                          .Append(AcctValue(a, AccountItem.RealizedProfitLoss)).Append(',')
                          .Append(AcctValue(a, AccountItem.UnrealizedProfitLoss)).Append(',')
                          .Append(AcctValue(a, AccountItem.NetLiquidation)).Append('\n');
                    }
                    lastAcctWrite = DateTime.UtcNow;
                }
                string tmp = accountsPath + ".tmp";
                lock (FileLock)
                {
                    try
                    {
                        File.WriteAllText(tmp, sb.ToString());
                        if (File.Exists(accountsPath))
                            File.Replace(tmp, accountsPath, null);
                        else
                            File.Move(tmp, accountsPath);
                    }
                    catch (Exception)
                    {
                        File.Copy(tmp, accountsPath, true);   // the bot had the file open for reading: overwrite in place
                        try
                        {
                            File.Delete(tmp);
                        }
                        catch (Exception)
                        {
                        }
                    }
                }
            }
            catch (Exception e)
            {
                AcctReport("accounts.csv not written: " + e.Message);
            }
            finally
            {
                System.Threading.Monitor.Exit(AcctWriteLock);
            }
        }

        private void AcctReport(string text)
        {
            try
            {
                acctProblems++;
                if (acctProblems <= 3)
                    Log("LE_BarFeed accounts: " + text, LogLevel.Warning);
            }
            catch (Exception)
            {
            }
        }

        protected override void OnBarUpdate()
        {
            if (!active || feeds == null || BarsInProgress >= feeds.Length)
                return;
            long detectMs = ChronosJournal.NowMs();   // CHRONOS: when NinjaTrader ran this update (the tick that closed the bar)
            int s = BarsInProgress;
            if (CurrentBars[s] < 0)
                return;
            Feed f = feeds[s];
            long open;
            try
            {
                open = OpenUnix(s, f.Minutes);
            }
            catch (Exception e)
            {
                Report(f, "bar time conversion failed (" + e.Message + "); bar skipped");
                return;
            }
            if (open <= f.LastOpen)
                return;                             // the same bar again, or out of order
            f.LastOpen = open;
            string line = Line(s, open);
            if (f.History != null)                  // still loading (Historical / Transition): written in one go at Realtime
            {
                f.History.Enqueue(line);
                while (f.History.Count > f.MaxBars)
                    f.History.Dequeue();
                return;
            }
            if (Headless())                         // no-chart mode: the LE_Feed add-on writes this file
            {
                muted = true;
                return;
            }
            if (muted)                              // the add-on stopped covering this root: take the files back
            {
                muted = false;
                for (int k = 0; k < feeds.Length; k++)
                    RewriteFromSeries(feeds[k], k);
                return;                             // this bar is in the rewrite (series s is processed up to it)
            }
            lock (FileLock)
            {
                try
                {
                    File.AppendAllText(f.FilePath, line + "\n");
                    f.LinesInFile++;
                }
                catch (Exception e)
                {
                    Report(f, "append failed (" + e.Message + "); this bar is missing from the feed");
                    return;
                }
                if (f.LinesInFile > f.MaxBars + TrimEvery)
                    Trim(f);
                if (journal != null)                // CHRONOS: after the bar file has the line
                {
                    try
                    {
                        bool tk = lastOpenMinute == open + 60L * f.Minutes;
                        journal.Write("bar", root, f.Minutes, open, line.Substring(line.IndexOf(',') + 1), tk ? tickExchMs : 0,
                                      tk ? tickRecvMs : 0, detectMs, "");
                    }
                    catch (Exception)
                    {
                    }
                }
            }
        }

        // The first trade of every new minute = that 1-minute bar's open: one line "time,open" (time = the minute's start in
        // unix seconds, UTC) replaces <ROOT>_1m_open.csv. It arrives with the tick that closes the previous bar (OnBarClose),
        // so the bot reads the closed bar and the new bar's open in the same poll. Realtime only; one tiny write a minute.
        protected override void OnMarketData(MarketDataEventArgs marketDataUpdate)
        {
            if (!active || !realtime || openPath == null || BarsInProgress != 0 || marketDataUpdate.MarketDataType != MarketDataType.Last)
                return;
            if (Headless())
                return;
            long minute;
            try
            {
                DateTime local = DateTime.SpecifyKind(marketDataUpdate.Time, DateTimeKind.Unspecified);
                DateTime utc = TimeZoneInfo.ConvertTimeToUtc(local, NinjaTrader.Core.Globals.GeneralOptions.TimeZoneInfo);
                long secs = (utc.Ticks - EpochTicks) / TimeSpan.TicksPerSecond;
                minute = secs - secs % 60;
            }
            catch (Exception)
            {
                return;
            }
            if (minute <= lastOpenMinute)
                return;
            try
            {
                tickRecvMs = ChronosJournal.NowMs();   // CHRONOS: the first trade of the minute (when this chart got it)
                DateTime lx = DateTime.SpecifyKind(marketDataUpdate.Time, DateTimeKind.Unspecified);
                tickExchMs = (TimeZoneInfo.ConvertTimeToUtc(lx, NinjaTrader.Core.Globals.GeneralOptions.TimeZoneInfo).Ticks - EpochTicks)
                             / TimeSpan.TicksPerMillisecond;
            }
            catch (Exception)
            {
            }
            lastOpenMinute = minute;
            string line = minute.ToString(CultureInfo.InvariantCulture) + "," + marketDataUpdate.Price.ToString("0.########", CultureInfo.InvariantCulture) + "\n";
            string tmp = openPath + ".tmp";
            lock (FileLock)
            {
                try
                {
                    File.WriteAllText(tmp, line);
                    if (File.Exists(openPath))
                        File.Replace(tmp, openPath, null);   // one atomic swap: the bot never reads half a line
                    else
                        File.Move(tmp, openPath);
                }
                catch (Exception)
                {
                    try
                    {
                        File.Copy(tmp, openPath, true);
                    }
                    catch (Exception e2)
                    {
                        Report(null, "could not write " + openPath + ": " + e2.Message);
                    }
                }
            }
        }

        // NinjaTrader stamps minute bars with their CLOSE time in its display time zone (Tools > Options > General >
        // Preferences > Time zone; Help Guide "Application TimeZoneInfo"). Convert the close to UTC first (always a
        // valid local time), then step back one bar to the OPEN.
        private long OpenUnix(int s, int minutes)
        {
            DateTime closeLocal = DateTime.SpecifyKind(Times[s][0], DateTimeKind.Unspecified);
            DateTime closeUtc = TimeZoneInfo.ConvertTimeToUtc(closeLocal, NinjaTrader.Core.Globals.GeneralOptions.TimeZoneInfo);
            return (closeUtc.Ticks - EpochTicks) / TimeSpan.TicksPerSecond - 60L * minutes;
        }

        private string Line(int s, long open)
        {
            CultureInfo c = CultureInfo.InvariantCulture;
            return open.ToString(c) + "," + Opens[s][0].ToString("0.########", c) + "," + Highs[s][0].ToString("0.########", c) + ","
                 + Lows[s][0].ToString("0.########", c) + "," + Closes[s][0].ToString("0.########", c) + ","
                 + Volumes[s][0].ToString("0.########", c);
        }

        private void WriteHistory(Feed f)
        {
            if (Headless())
            {
                f.History.Clear();
                f.History = null;
                muted = true;
                Print("LE_BarFeed: the LE_Feed add-on writes the " + root + " files (no-chart mode): this chart writes nothing");
                return;
            }
            StringBuilder sb = new StringBuilder(f.History.Count * 48 + 64);
            sb.Append(Header).Append('\n');
            foreach (string l in f.History)
                sb.Append(l).Append('\n');
            int n = f.History.Count;
            f.History.Clear();
            f.History = null;
            bool ok;
            lock (FileLock)
                ok = Swap(f, sb.ToString());
            if (ok)
            {
                f.LinesInFile = n;
                Print("LE_BarFeed: " + n + " bars written to " + f.FilePath + "; appending each new bar");
                ChronosHist(f);
            }
        }

        // ---- no-chart mode (LE_Feed add-on): skip every write of a root the add-on covers. No add-on = always false.
        private bool Headless()
        {
            return HubCall(true, root);
        }

        private static bool HubWritesAccounts()
        {
            return HubCall(false, null);
        }

        private static bool HubCall(bool covers, string forRoot)
        {
            try
            {
                lock (HubLock)
                {
                    if (!hubLooked)
                    {
                        hubLooked = true;
                        Type t = typeof(LE_BarFeed).Assembly.GetType("NinjaTrader.NinjaScript.AddOns.LE_FeedHub", false);
                        if (t != null)
                        {
                            hubCovers = t.GetMethod("Covers", new Type[] { typeof(string) });
                            hubAccounts = t.GetMethod("WritesAccounts", Type.EmptyTypes);
                        }
                    }
                }
                System.Reflection.MethodInfo m = covers ? hubCovers : hubAccounts;
                if (m == null || (covers && string.IsNullOrEmpty(forRoot)))
                    return false;
                object r = m.Invoke(null, covers ? new object[] { forRoot } : new object[0]);
                return r is bool && (bool)r;
            }
            catch (Exception)
            {
                return false;
            }
        }

        // The add-on stopped covering this root while the chart runs: rewrite the file from the chart's own series (the bars
        // up to the one just closed), then append as before.
        private void RewriteFromSeries(Feed f, int s)
        {
            try
            {
                if (f == null || s >= BarsArray.Length || CurrentBars[s] < 0)
                    return;
                Bars b = BarsArray[s];
                int last = Math.Min(CurrentBars[s], b.Count - 1);
                int first = Math.Max(0, last - f.MaxBars + 1);
                CultureInfo c = CultureInfo.InvariantCulture;
                StringBuilder sb = new StringBuilder((last - first + 1) * 48 + 64);
                sb.Append(Header).Append('\n');
                long prev = long.MinValue;
                int n = 0;
                for (int i = first; i <= last; i++)
                {
                    DateTime closeLocal = DateTime.SpecifyKind(b.GetTime(i), DateTimeKind.Unspecified);
                    DateTime closeUtc = TimeZoneInfo.ConvertTimeToUtc(closeLocal, NinjaTrader.Core.Globals.GeneralOptions.TimeZoneInfo);
                    long open = (closeUtc.Ticks - EpochTicks) / TimeSpan.TicksPerSecond - 60L * f.Minutes;
                    if (open <= prev)
                        continue;
                    prev = open;
                    sb.Append(open.ToString(c)).Append(',').Append(b.GetOpen(i).ToString("0.########", c)).Append(',')
                      .Append(b.GetHigh(i).ToString("0.########", c)).Append(',').Append(b.GetLow(i).ToString("0.########", c)).Append(',')
                      .Append(b.GetClose(i).ToString("0.########", c)).Append(',').Append(((double)b.GetVolume(i)).ToString("0.########", c))
                      .Append('\n');
                    n++;
                }
                bool ok;
                lock (FileLock)
                    ok = Swap(f, sb.ToString());
                if (ok)
                {
                    f.LinesInFile = n;
                    if (prev > f.LastOpen)
                        f.LastOpen = prev;
                    Print("LE_BarFeed: the LE_Feed add-on stopped; this chart writes " + f.FilePath + " again (" + n + " bars)");
                    ChronosHist(f);
                }
            }
            catch (Exception e)
            {
                Report(f, "rewrite after the add-on stopped failed: " + e.Message);
            }
        }

        private void Trim(Feed f)
        {
            try
            {
                string[] lines = File.ReadAllLines(f.FilePath);
                int keep = Math.Min(f.MaxBars, lines.Length);
                StringBuilder sb = new StringBuilder(keep * 48 + 64);
                sb.Append(Header).Append('\n');
                for (int i = lines.Length - keep; i < lines.Length; i++)
                    if (lines[i].Length > 0 && lines[i] != Header)
                        sb.Append(lines[i]).Append('\n');
                if (Swap(f, sb.ToString()))
                    f.LinesInFile = keep;
                else
                    f.LinesInFile = f.MaxBars;      // try again after another TrimEvery bars
            }
            catch (Exception e)
            {
                Report(f, "trim failed (" + e.Message + "); will try again later");
                f.LinesInFile = f.MaxBars;
            }
        }

        // Write next to the feed file, then swap it in, so the bot never reads a half-written file.
        private bool Swap(Feed f, string text)
        {
            string tmp = f.FilePath + ".tmp";
            try
            {
                File.WriteAllText(tmp, text);
                if (File.Exists(f.FilePath))
                    File.Replace(tmp, f.FilePath, null);
                else
                    File.Move(tmp, f.FilePath);
                return true;
            }
            catch (Exception)
            {
                try
                {
                    File.Copy(tmp, f.FilePath, true);  // the bot had the file open for reading: overwrite in place instead
                    File.Delete(tmp);
                    return true;
                }
                catch (Exception e2)
                {
                    Report(f, "could not write the feed file: " + e2.Message);
                    return false;
                }
            }
        }

        private void Report(Feed f, string text)
        {
            problems++;
            if (problems <= 5)                      // never flood the log: the first five problems only
            {
                Print("LE_BarFeed " + (f != null ? f.FilePath : "") + ": " + text);
                Log("LE_BarFeed: " + text, LogLevel.Warning);
            }
        }

        #region Properties
        [Range(500, 100000)]
        [Display(Name = "Max bars in file", Description = "Bars of the chart kept in its CSV (8000 five-minute bars = about 29 trading days)", Order = 1, GroupName = "LE_BarFeed")]
        public int MaxBars { get; set; }

        [Range(500, 200000)]
        [Display(Name = "Max 1-minute bars in file", Description = "Bars kept in the 1-minute CSV (20000 = about 14 trading days)", Order = 2, GroupName = "LE_BarFeed")]
        public int MaxBars1m { get; set; }

        [Range(50, 20000)]
        [Display(Name = "Trim every N bars", Description = "A file is rewritten (trimmed) only after this many extra bars", Order = 3, GroupName = "LE_BarFeed")]
        public int TrimEvery { get; set; }

        [Display(Name = "Also write 1-minute bars", Description = "On a 5-minute chart, also write <ROOT>_1m.csv from an added 1-minute series (LIT needs it)", Order = 4, GroupName = "LE_BarFeed")]
        public bool WriteOneMinute { get; set; }

        [Display(Name = "Write account balances", Description = "Also write le_feed\\accounts.csv (cash, realized, unrealized, net liquidation of each account) once a minute for the Python bot", Order = 5, GroupName = "LE_BarFeed")]
        public bool WriteAccounts { get; set; }

        [Display(Name = "Accounts to write", Description = "Comma list of account Names to write; empty = every account", Order = 6, GroupName = "LE_BarFeed")]
        public string AccountNames { get; set; }
        #endregion

        // CHRONOS (night-1215): the append-only bar event journal (see the header). One writer per file: LE_Feed writes "-feed"
        // files, this chart writes "-chart-<ROOT>" files. Every call is inside try/catch: a journal problem
        // can never stop a bar file write.
        private class ChronosJournal
        {
            private readonly object sync = new object();
            private readonly string src;
            private string run;
            private string dir;
            private string day;
            private string path;
            private long seq;
            public volatile bool Off;
            public int Problems;

            public ChronosJournal(string src, string run)
            {
                this.src = src;
                this.run = run;
            }

            public static long NowMs()
            {
                return (DateTime.UtcNow.Ticks - EpochTicks) / TimeSpan.TicksPerMillisecond;
            }

            public void SetDir(string d)
            {
                lock (sync)
                {
                    if (d != dir)
                    {
                        if (dir != null)
                        {
                            run = Guid.NewGuid().ToString("N").Substring(0, 8);   // a new folder = a new run: seq 1 again
                            seq = 0;
                        }
                        dir = d;
                        day = null;                            // the next line opens the day file in the new folder
                    }
                }
            }

            private static string Ms(long v)
            {
                return v > 0 ? v.ToString(CultureInfo.InvariantCulture) : "";
            }

            private static string Clean(string t)
            {
                return t == null ? "" : t.Replace(",", ";").Replace("\n", " ").Replace("\r", " ");
            }

            // ohlcv = "o,h,l,c,v" (5 fields) for a bar, null otherwise
            public void Write(string kind, string root, int tf, long barOpen, string ohlcv, long tickExchMs, long tickRecvMs, long detectMs, string note)
            {
                if (Off || dir == null)
                    return;
                try
                {
                    lock (sync)
                    {
                        DateTime utc = DateTime.UtcNow;
                        string d = utc.ToString("yyyyMMdd", CultureInfo.InvariantCulture);
                        if (d != day)
                        {
                            Directory.CreateDirectory(dir);
                            path = Path.Combine(dir, "bars-" + d + "-" + src + "-" + run + ".csv");   // one writer per file
                            if (!File.Exists(path))
                                File.AppendAllText(path, "#chronos v1 seq,run,kind,root,tf,bar_open,o,h,l,c,v,tick_exch_ms,tick_recv_ms,detect_ms,write_ms,note\n");
                            day = d;
                            Prune(utc);
                        }
                        seq++;
                        CultureInfo c = CultureInfo.InvariantCulture;
                        string line = seq.ToString(c) + "," + run + "," + kind + "," + Clean(root) + "," + (tf > 0 ? tf.ToString(c) : "") + ","
                                    + (barOpen > 0 ? barOpen.ToString(c) : "") + "," + (ohlcv ?? ",,,,") + "," + Ms(tickExchMs) + ","
                                    + Ms(tickRecvMs) + "," + Ms(detectMs) + "," + NowMs().ToString(c) + "," + Clean(note) + "\n";
                        File.AppendAllText(path, line);    // one short line: a reader takes only complete lines (ending in \n)
                    }
                }
                catch (Exception)
                {
                    Problems++;                            // seq was already counted: the reader sees the missing number
                }
            }

            private void Prune(DateTime utc)
            {
                try
                {
                    string keep = utc.AddDays(-7).ToString("yyyyMMdd", CultureInfo.InvariantCulture);
                    foreach (string f in Directory.GetFiles(dir, "bars-*-" + src + "-*.csv"))
                    {
                        string n = Path.GetFileName(f);
                        if (n.Length > 13 && string.CompareOrdinal(n.Substring(5, 8), keep) < 0)
                            File.Delete(f);
                    }
                }
                catch (Exception)
                {
                }
            }
        }

        private ChronosJournal journal;       // CHRONOS: null until the chart's data is loaded
        private long tickExchMs;              // CHRONOS: the first trade of minute lastOpenMinute (exchange time, ms)
        private long tickRecvMs;              // ... and when this chart got it (wall clock, ms)

        private void ChronosHist(Feed f)
        {
            try
            {
                if (journal != null)
                    journal.Write("hist", root, f.Minutes, f.LastOpen > 0 ? f.LastOpen : 0, null, 0, 0, 0, "bars=" + f.LinesInFile);
            }
            catch (Exception)
            {
            }
        }
    }
}
