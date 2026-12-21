// LE_HistoryGuard - READ-ONLY history recovery for the CHRONOS archive (NinjaScript AddOn, night-chronos 2026-12-10). RED-TEAM FIRST.
//
// What it does: the Python archive (tools/chronos.py, docs/CHRONOS.md) finds CME trading dates whose 1-minute bars are missing
// (the PC was off, NinjaTrader was closed, the feed went stale) and lists them in
//     Documents\NinjaTrader 8\le_chronos\guard_requests.txt       first line "v1 <request id>", then one "<contract>,<YYYY-MM-DD>"
//                                                                  per line, e.g. "NQ 12-26,2026-12-08" (the CME trading date)
// This add-on asks NinjaTrader's own historical data server (BarsRequest, the same API LE_Feed.cs and LE_TickRec.cs already use)
// for the 1-minute bars of that session (18:00 ET the evening before -> 17:00 ET) and writes them to
//     Documents\NinjaTrader 8\le_chronos\guard\<ROOT>_<MM-YY>_<YYYY-MM-DD>_1m.csv   time,open,high,low,close,volume
// in the SAME format as le_feed\<ROOT>_1m.csv (time = bar OPEN, unix seconds UTC), through a .tmp file and a rename, so a
// half-written answer never looks finished. No bars from the server = <same name>.none (one line: why). Python ingests the
// answer with source "nt_barsrequest", merges it only into MISSING minutes and quarantines any bar that contradicts a recorded
// one. Market depth is NEVER requested or rebuilt (NinjaTrader keeps no depth history; bars cannot stand in for it).
//     Documents\NinjaTrader 8\le_chronos\le_historyguard_status.txt   one line every 15 s:
//         time,on=1,state=idle|running|waiting_window|low_disk,queue=N,done=N,none=N,errors=N,last=<file>,v=<LE_BUILD>
//
// When: requests go out only OUTSIDE 02:00-16:05 ET on weekdays (a NEW one only until 01:40 ET), any time on Saturday / Sunday:
// the bot trades in that window. One request at a time, 5 s apart; one that takes over 10 minutes is dropped and retried later.
// An answer that arrives inside the trading window is not written (asked again on a later pass). Only NQ / MNQ / ES / MES, only
// dates within 400 days, at most 60 requests per file. A date already answered in the last 3 days is not asked again.
// Disk guard: nothing is written while the le_chronos drive has under 10 GB free (status low_disk).
//
// BULK MODE (day-1221-exportall, tools/export_all.py, docs/EXPORT_ALL.md): a second request file for the one-click export of the
// 1-minute HISTORY (research/aegis/litbase/DATA_REQUEST.md: 18 NQ contracts 2021-26, + ES):
//     Documents\NinjaTrader 8\le_chronos\bulk_requests.txt   first line "v1bulk <id> <tag>", then "<contract>,<from>,<to>" lines
//                                                               (CME trading dates, yyyy-MM-dd), e.g. "NQ 12-21,2021-10-17,2021-10-30"
//     answer  le_chronos\bulk\<ROOT>_<MM-YY>_<from>_<to>_1m.csv   (same layout as a guard answer) or .none (one line: why)
// <tag> = the first 16 hex of SHA-256("LE_BULK_V1\n" + id + "\n" + the request lines joined by "\n"): a whole, untouched file
// written by tools/export_all.py (a TAG against torn / hand-edited files, not a secret). A wrong tag = the whole file is ignored.
// What the tag lifts: the 400-day age limit (bulk dates back to 2019-01-01) and the 60-a-file cap (up to 800 lines). What stays:
// ONE request at a time (guard requests first), the same time window, at most 31 days per line, NQ / MNQ / ES / MES quarterly
// contracts only, the 10-minute timeout, and its own disk guard: no bulk answer is written under 3 GB free or once le_chronos\bulk
// holds 600 MB. A bulk answer is kept (never asked again); Python deletes a .none to ask again.
//
// READ-ONLY: no Account, no Order, no ATI file: it never places, changes or cancels an order and never touches incoming\.
// Every NinjaTrader call sits in try/catch. C# 5 syntax only (no $"..." strings, no ?., no => members), same as LE_TickRec.cs.
//
// INSTALL (one time, the owner, on a quiet evening, never with a position or a working order open):
//   copy this file to Documents\NinjaTrader 8\bin\Custom\AddOns\, then NinjaTrader > New > NinjaScript Editor > F5, close the editor.
//   Proof of life: le_chronos\le_historyguard_status.txt appears within 15 s (and "LE_HistoryGuard: started" in the Output window).
//   IMPORTANT: a NinjaScript file that does not compile blocks F5 for ALL scripts. If F5 shows a red error in this file, delete it
//   from AddOns\ and press F5 again; nothing else changes. Off without uninstalling: create le_chronos\guard_off.txt.
//
// UNVERIFIED (written without NinjaTrader, against the stubs in tests/nt_stub; the same API surface LE_Feed.cs / LE_TickRec.cs use):
//  1. new BarsRequest(Instrument, DateTime fromLocal, DateTime toLocal) with BarsPeriod Minute 1, .TradingHours, .Request(callback),
//     Bars.GetTime(i) = the bar's CLOSE time in NinjaTrader's display time zone (as LE_Feed.cs item 3).
//  2. Instrument.GetInstrument("NQ 12-26") returns null for a contract NinjaTrader does not know (then .none "unknown contract").
//  3. How far back NinjaTrader's server serves 1-minute bars and whether it serves an expired contract is NinjaTrader's choice:
//     the add-on writes what comes back and .none when nothing does.
#region Using declarations
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using NinjaTrader.Cbi;
using NinjaTrader.Data;
using NinjaTrader.NinjaScript;
#endregion

namespace NinjaTrader.NinjaScript.AddOns
{
    public class LE_HistoryGuard : AddOnBase
    {
        public const string LE_BUILD = "115f6d4dfa";
        private const string TradingHoursName = "CME US Index Futures ETH";
        private const int MaxRequests = 60;
        private const int MaxAgeDays = 400;
        private const int TimeoutMinutes = 10;
        private const double AnsweredFreshDays = 3;
        private static readonly string[] Roots = new string[] { "NQ", "MNQ", "ES", "MES" };
        private static readonly object RunLock = new object();
        private static LE_HistoryGuard running;
        private static readonly long EpochTicks = new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc).Ticks;
        private static long MinFreeBytes = 10L * 1024 * 1024 * 1024;
        private const int MaxBulkLines = 800;
        private const int MaxBulkSpanDays = 31;
        private static readonly DateTime BulkOldest = new DateTime(2019, 1, 1);
        private static long BulkMinFree = 3L * 1024 * 1024 * 1024;
        private static long BulkMaxBytes = 600L * 1024 * 1024;
        private static Func<DateTime> UtcNow = delegate { return DateTime.UtcNow; };   // the clock (a test driver swaps it)

        private class Req
        {
            public string Name;        // "NQ 12-26"
            public string Root;        // "NQ"
            public string MmYy;        // "12-26"
            public DateTime Day;       // the CME trading date (bulk: the first one)
            public DateTime To;        // the last CME trading date (a guard request: = Day)
            public bool Bulk;          // from bulk_requests.txt
            public int Tries;          // bulk: a timed-out / failed piece goes back to the end of the queue, at most 3 tries
        }

        private readonly object Lock = new object();
        private readonly List<Req> queue = new List<Req>();
        private readonly List<Req> bulkQueue = new List<Req>();
        private string bulkPath;
        private string bulkDir;
        private DateTime bulkFileTime = DateTime.MinValue;
        private string bulkNote = "";
        private long bulkBytes;
        private int bulkDone;
        private int bulkNone;
        private string folder;
        private string guardDir;
        private string reqPath;
        private string statusPath;
        private string offPath;
        private System.Threading.Timer timer;
        private TimeZoneInfo eastern;
        private bool started;
        private volatile bool terminated;
        private DateTime reqFileTime = DateTime.MinValue;
        private BarsRequest inFlight;
        private Req inFlightReq;
        private DateTime inFlightStarted;
        private DateTime lastSent = DateTime.MinValue;
        private bool writing;
        private string state = "idle";
        private int done;
        private int none;
        private int errors;
        private string last = "";

        protected override void OnStateChange()
        {
            try
            {
                if (State == State.SetDefaults)
                {
                    Name = "LE_HistoryGuard";
                    Description = "Liquidity Engine history guard: fetches missing 1-minute bars the archive asks for (le_chronos\\guard_requests.txt) from NinjaTrader's history server. Read-only.";
                }
                else if (State == State.Active)
                {
                    Start();
                }
                else if (State == State.Terminated)
                {
                    Stop();
                }
            }
            catch (Exception)
            {
            }
        }

        protected override void OnWindowCreated(System.Windows.Window window)
        {
            try
            {
                if (!terminated)
                    Start();
            }
            catch (Exception)
            {
            }
        }

        private void Start()
        {
            lock (RunLock)
            {
                if (started || terminated)
                    return;
                if (running != null && running != this)
                    return;
                running = this;
                started = true;
            }
            try
            {
                eastern = TimeZoneInfo.FindSystemTimeZoneById("Eastern Standard Time");
            }
            catch (Exception)
            {
                try { eastern = TimeZoneInfo.FindSystemTimeZoneById("America/New_York"); } catch (Exception) { eastern = TimeZoneInfo.Utc; }
            }
            folder = Path.Combine(NinjaTrader.Core.Globals.UserDataDir, "le_chronos");
            guardDir = Path.Combine(folder, "guard");
            bulkDir = Path.Combine(folder, "bulk");
            try
            {
                Directory.CreateDirectory(guardDir);
                Directory.CreateDirectory(bulkDir);
            }
            catch (Exception)
            {
                return;
            }
            reqPath = Path.Combine(folder, "guard_requests.txt");
            statusPath = Path.Combine(folder, "le_historyguard_status.txt");
            offPath = Path.Combine(folder, "guard_off.txt");
            bulkPath = Path.Combine(folder, "bulk_requests.txt");
            Say("LE_HistoryGuard: started (le_chronos\\guard_requests.txt -> le_chronos\\guard\\)");
            timer = new System.Threading.Timer(Check, null, 3000, 15000);
        }

        private void Stop()
        {
            terminated = true;
            try { if (timer != null) timer.Dispose(); } catch (Exception) { }
            lock (Lock)
            {
                Drop();
            }
            lock (RunLock)
            {
                if (running == this)
                    running = null;
            }
        }

        private static void Say(string text)
        {
            try { NinjaTrader.Code.Output.Process(text, PrintTo.OutputTab1); } catch (Exception) { }
        }

        private DateTime EtNow()
        {
            return TimeZoneInfo.ConvertTimeFromUtc(UtcNow(), eastern);
        }

        // requests may be answered: weekdays outside 02:00-16:05 ET, any time on Saturday / Sunday (= LE_TickRec.InWindow)
        public static bool InWindow(DateTime et)
        {
            if (et.DayOfWeek == DayOfWeek.Saturday || et.DayOfWeek == DayOfWeek.Sunday)
                return true;
            int m = et.Hour * 60 + et.Minute;
            return m < 120 || m >= 16 * 60 + 5;
        }

        // a NEW request only until 01:40 ET on a weekday: a request may take up to 10 minutes (= LE_TickRec.SendWindow)
        public static bool SendWindow(DateTime et)
        {
            if (!InWindow(et))
                return false;
            if (et.DayOfWeek == DayOfWeek.Saturday || et.DayOfWeek == DayOfWeek.Sunday)
                return true;
            int m = et.Hour * 60 + et.Minute;
            return !(m >= 100 && m < 120);
        }

        // one request line "NQ 12-26,2026-12-08" -> a request, or null (wrong format, root not allowed, too old, in the future)
        public static object ParseLine(string line, DateTime todayEt)
        {
            try
            {
                string[] p = line.Trim().Split(',');
                if (p.Length != 2)
                    return null;
                string name = p[0].Trim();
                string[] np = name.Split(' ');
                if (np.Length != 2 || np[1].Length != 5 || np[1][2] != '-')
                    return null;
                if (Array.IndexOf(Roots, np[0]) < 0)
                    return null;
                int mm = int.Parse(np[1].Substring(0, 2), CultureInfo.InvariantCulture);
                int.Parse(np[1].Substring(3, 2), CultureInfo.InvariantCulture);
                if (mm != 3 && mm != 6 && mm != 9 && mm != 12)
                    return null;
                DateTime day = DateTime.ParseExact(p[1].Trim(), "yyyy-MM-dd", CultureInfo.InvariantCulture);
                if (day.Date > todayEt.Date || (todayEt.Date - day.Date).TotalDays > MaxAgeDays)
                    return null;
                Req r = new Req();
                r.Name = name;
                r.Root = np[0];
                r.MmYy = np[1];
                r.Day = day.Date;
                r.To = day.Date;
                return r;
            }
            catch (Exception)
            {
                return null;
            }
        }

        // one bulk line "NQ 12-21,2021-10-17,2021-10-30" -> a request, or null (format, root, month, span > 31 days, before 2019, future)
        public static object ParseBulkLine(string line, DateTime todayEt)
        {
            try
            {
                string[] p = line.Trim().Split(',');
                if (p.Length != 3)
                    return null;
                string name = p[0].Trim();
                string[] np = name.Split(' ');
                if (np.Length != 2 || np[1].Length != 5 || np[1][2] != '-' || Array.IndexOf(Roots, np[0]) < 0)
                    return null;
                int mm = int.Parse(np[1].Substring(0, 2), CultureInfo.InvariantCulture);
                int.Parse(np[1].Substring(3, 2), CultureInfo.InvariantCulture);
                if (mm != 3 && mm != 6 && mm != 9 && mm != 12)
                    return null;
                Req r = new Req();
                r.Name = name;
                r.Root = np[0];
                r.MmYy = np[1];
                DateTime from = DateTime.ParseExact(p[1].Trim(), "yyyy-MM-dd", CultureInfo.InvariantCulture).Date;
                DateTime to = DateTime.ParseExact(p[2].Trim(), "yyyy-MM-dd", CultureInfo.InvariantCulture).Date;
                if (from > to || to > todayEt.Date || from < BulkOldest || (to - from).TotalDays > MaxBulkSpanDays)
                    return null;
                r.Day = from;
                r.To = to;
                r.Bulk = true;
                return r;
            }
            catch (Exception)
            {
                return null;
            }
        }

        // the bulk file's tag: first 16 hex of SHA-256("LE_BULK_V1\n" + id + "\n" + lines joined by "\n") (tools/export_all.bulk_tag)
        public static string BulkTag(string id, string body)
        {
            using (System.Security.Cryptography.SHA256 h = System.Security.Cryptography.SHA256.Create())
            {
                byte[] d = h.ComputeHash(new UTF8Encoding(false).GetBytes("LE_BULK_V1\n" + id + "\n" + body));
                StringBuilder sb = new StringBuilder();
                for (int i = 0; i < 8; i++)
                    sb.Append(d[i].ToString("x2", CultureInfo.InvariantCulture));
                return sb.ToString();
            }
        }

        private string AnswerBase(Req r)
        {
            string d = r.Day.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture);
            if (r.Bulk)
                return Path.Combine(bulkDir, r.Root + "_" + r.MmYy + "_" + d + "_" + r.To.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture) + "_1m");
            return Path.Combine(guardDir, r.Root + "_" + r.MmYy + "_" + d + "_1m");
        }

        private bool Answered(Req r)
        {
            string b = AnswerBase(r);
            foreach (string p in new string[] { b + ".csv", b + ".none" })
            {
                try
                {
                    if (File.Exists(p) && (r.Bulk || (UtcNow() - File.GetLastWriteTimeUtc(p)).TotalDays < AnsweredFreshDays))
                        return true;
                }
                catch (Exception)
                {
                }
            }
            return false;
        }

        // the request file again when it changed: the queue is rebuilt from it (newest dates first)
        private void ReadRequests()
        {
            DateTime mt;
            try
            {
                if (!File.Exists(reqPath))
                {
                    queue.Clear();
                    return;
                }
                mt = File.GetLastWriteTimeUtc(reqPath);
            }
            catch (Exception)
            {
                return;
            }
            if (mt == reqFileTime)
                return;
            reqFileTime = mt;
            queue.Clear();
            string[] lines;
            try
            {
                lines = File.ReadAllLines(reqPath);
            }
            catch (Exception)
            {
                return;
            }
            if (lines.Length == 0 || !lines[0].StartsWith("v1"))
                return;                                                         // an unknown format: nothing asked
            DateTime today = EtNow();
            for (int i = 1; i < lines.Length && queue.Count < MaxRequests; i++)
            {
                Req r = ParseLine(lines[i], today) as Req;
                if (r != null)
                    queue.Add(r);
            }
            queue.Sort(delegate(Req a, Req b) { return b.Day.CompareTo(a.Day); });
        }

        // the bulk file again when it changed: the bulk queue is rebuilt from it (in file order); a wrong tag = nothing asked
        private void ReadBulk()
        {
            DateTime mt;
            try
            {
                if (!File.Exists(bulkPath))
                {
                    bulkQueue.Clear();
                    bulkNote = "";
                    return;
                }
                mt = File.GetLastWriteTimeUtc(bulkPath);
            }
            catch (Exception)
            {
                return;
            }
            if (mt == bulkFileTime)
                return;
            bulkFileTime = mt;
            bulkQueue.Clear();
            bulkNote = "";
            string[] lines;
            try
            {
                lines = File.ReadAllLines(bulkPath);
            }
            catch (Exception)
            {
                return;
            }
            string[] head = lines.Length > 0 ? lines[0].Trim().Split(' ') : new string[0];
            if (head.Length != 3 || head[0] != "v1bulk")
            {
                bulkNote = "bulk_bad_format";
                return;
            }
            List<string> body = new List<string>();
            for (int i = 1; i < lines.Length; i++)
                if (lines[i].Trim().Length > 0)
                    body.Add(lines[i].Trim());
            if (body.Count > MaxBulkLines)
            {
                bulkNote = "bulk_too_many";
                return;
            }
            if (BulkTag(head[1], string.Join("\n", body.ToArray())) != head[2])
            {
                bulkNote = "bulk_bad_tag";
                return;
            }
            DateTime today = EtNow();
            foreach (string ln in body)
            {
                Req r = ParseBulkLine(ln, today) as Req;
                if (r != null)
                    bulkQueue.Add(r);
            }
            bulkBytes = DirBytes(bulkDir);
        }

        private static long DirBytes(string dir)
        {
            long n = 0;
            try
            {
                foreach (string f in Directory.GetFiles(dir))
                {
                    try { n += new FileInfo(f).Length; } catch (Exception) { }
                }
            }
            catch (Exception)
            {
            }
            return n;
        }

        private static long FreeBytes(string path)
        {
            try
            {
                return new DriveInfo(Path.GetPathRoot(Path.GetFullPath(path))).AvailableFreeSpace;
            }
            catch (Exception)
            {
                return long.MaxValue;
            }
        }

        // every 15 s: the off switch, the request file, at most one request in flight, the status line
        private void Check(object unused)
        {
            try
            {
                if (terminated)
                    return;
                lock (Lock)
                {
                    Step();
                }
                File.WriteAllText(statusPath, UtcNow().ToString("yyyy-MM-ddTHH:mm:ssZ", CultureInfo.InvariantCulture) + ",on=1,state=" + state
                    + ",queue=" + queue.Count.ToString(CultureInfo.InvariantCulture) + ",done=" + done.ToString(CultureInfo.InvariantCulture)
                    + ",none=" + none.ToString(CultureInfo.InvariantCulture) + ",errors=" + errors.ToString(CultureInfo.InvariantCulture)
                    + ",last=" + last + ",bq=" + bulkQueue.Count.ToString(CultureInfo.InvariantCulture) + ",bd=" + bulkDone.ToString(CultureInfo.InvariantCulture)
                    + ",bn=" + bulkNone.ToString(CultureInfo.InvariantCulture) + (bulkNote.Length > 0 ? ",bulk=" + bulkNote : "") + ",v=" + LE_BUILD + "\n");
            }
            catch (Exception)
            {
            }
        }

        // called under Lock
        private void Step()
        {
            if (File.Exists(offPath))
            {
                Drop();
                state = "off";
                return;
            }
            if (inFlight != null)
            {
                if (!writing && (UtcNow() - inFlightStarted).TotalMinutes > TimeoutMinutes)
                {
                    Req stuck = inFlightReq;
                    Drop();                                                     // stuck: forgotten, asked again on a later pass
                    errors++;
                    Requeue(stuck);
                }
                return;
            }
            ReadRequests();
            ReadBulk();
            DateTime et = EtNow();
            if (!SendWindow(et))
            {
                state = "waiting_window";
                return;
            }
            if ((UtcNow() - lastSent).TotalSeconds < 5)
                return;
            if (queue.Count > 0 && FreeBytes(folder) < MinFreeBytes)          // the guard's own requests: its 10 GB rule
            {
                state = "low_disk";
                return;
            }
            while (queue.Count > 0)
            {
                Req r = queue[0];
                queue.RemoveAt(0);
                if (Answered(r))
                    continue;
                Send(r);
                return;
            }
            while (bulkQueue.Count > 0)                                        // bulk only once the guard's own queue is empty
            {
                if (FreeBytes(folder) < BulkMinFree)
                {
                    state = "low_disk";
                    return;
                }
                if (bulkBytes > BulkMaxBytes)
                {
                    state = "bulk_full";
                    return;
                }
                Req r = bulkQueue[0];
                bulkQueue.RemoveAt(0);
                if (Answered(r))
                    continue;
                Send(r);
                return;
            }
            state = "idle";
        }

        // called under Lock
        private void Send(Req r)
        {
            lastSent = UtcNow();
            NinjaTrader.Cbi.Instrument ins = null;
            try { ins = NinjaTrader.Cbi.Instrument.GetInstrument(r.Name); } catch (Exception) { }
            if (ins == null)
            {
                Mark(r, "v1 unknown contract " + r.Name);
                return;
            }
            TimeZoneInfo disp = NinjaTrader.Core.Globals.GeneralOptions.TimeZoneInfo;
            DateTime prev = r.Day.AddDays(-1);
            DateTime fromUtc = TimeZoneInfo.ConvertTimeToUtc(DateTime.SpecifyKind(new DateTime(prev.Year, prev.Month, prev.Day, 18, 0, 0), DateTimeKind.Unspecified), eastern);
            DateTime toUtc = TimeZoneInfo.ConvertTimeToUtc(DateTime.SpecifyKind(new DateTime(r.To.Year, r.To.Month, r.To.Day, 17, 0, 0), DateTimeKind.Unspecified), eastern);
            BarsRequest req;
            try
            {
                req = new BarsRequest(ins, TimeZoneInfo.ConvertTimeFromUtc(fromUtc, disp), TimeZoneInfo.ConvertTimeFromUtc(toUtc, disp));
                BarsPeriod bp = new BarsPeriod();
                bp.BarsPeriodType = BarsPeriodType.Minute;
                bp.Value = 1;
                req.BarsPeriod = bp;
                NinjaTrader.Data.TradingHours th = null;
                try { th = NinjaTrader.Data.TradingHours.Get(TradingHoursName); } catch (Exception) { }
                if (th == null)
                {
                    try { th = ins.MasterInstrument.TradingHours; } catch (Exception) { }
                }
                if (th != null)
                    req.TradingHours = th;
            }
            catch (Exception)
            {
                errors++;
                Requeue(r);
                return;
            }
            inFlight = req;
            inFlightReq = r;
            inFlightStarted = UtcNow();
            state = "running";
            long lo = (fromUtc.Ticks - EpochTicks) / TimeSpan.TicksPerSecond;
            long hi = (toUtc.Ticks - EpochTicks) / TimeSpan.TicksPerSecond;
            try
            {
                req.Request(new Action<BarsRequest, ErrorCode, string>(delegate(BarsRequest b, ErrorCode code, string msg)
                {
                    SafeAnswered(req, r, b, code, lo, hi);
                }));
            }
            catch (Exception)
            {
                inFlight = null;
                inFlightReq = null;
                errors++;
                Requeue(r);
            }
        }

        // the request's callback (NinjaTrader's thread, or at once inside Request)
        private void SafeAnswered(BarsRequest req, Req r, BarsRequest b, ErrorCode code, long lo, long hi)
        {
            bool late;
            lock (Lock)
            {
                if (req != inFlight)
                    return;                                                     // dropped meanwhile (timeout / stop)
                late = !InWindow(EtNow());
                writing = !late;
            }
            int n = -1;
            try
            {
                if (!late && !terminated && code == ErrorCode.NoError && b != null && b.Bars != null)
                    n = Write(b.Bars, r, lo, hi);
            }
            catch (Exception)
            {
                n = -1;
            }
            lock (Lock)
            {
                writing = false;
                if (req != inFlight)
                    return;
                Drop();
                if (late || terminated)
                {
                    if (!terminated)
                        Requeue(r);
                    return;                                                     // no answer written: asked again later
                }
                if (n < 0)
                {
                    errors++;
                    Requeue(r);
                }
                else if (n == 0)
                    Mark(r, "v1 no 1-minute bars from the server for this session");
                else
                {
                    if (r.Bulk)
                    {
                        bulkDone++;
                        try { bulkBytes += new FileInfo(AnswerBase(r) + ".csv").Length; } catch (Exception) { }
                    }
                    else
                        done++;
                    last = Path.GetFileName(AnswerBase(r) + ".csv");
                }
            }
        }

        // the session's closed 1-minute bars -> <base>.csv via .tmp + rename; returns the bars written
        private int Write(Bars bars, Req r, long lo, long hi)
        {
            TimeZoneInfo disp = NinjaTrader.Core.Globals.GeneralOptions.TimeZoneInfo;
            string file = AnswerBase(r) + ".csv";
            string tmp = file + ".tmp";
            CultureInfo c = CultureInfo.InvariantCulture;
            int n = 0;
            long lastOpen = long.MinValue;
            using (StreamWriter w = new StreamWriter(tmp, false, new UTF8Encoding(false)))
            {
                w.Write("time,open,high,low,close,volume\n");
                int count = bars.Count;
                for (int i = 0; i < count; i++)
                {
                    long open;
                    try
                    {
                        DateTime closeUtc = TimeZoneInfo.ConvertTimeToUtc(DateTime.SpecifyKind(bars.GetTime(i), DateTimeKind.Unspecified), disp);
                        open = (closeUtc.Ticks - EpochTicks) / TimeSpan.TicksPerSecond - 60;   // NinjaTrader stamps a bar at its CLOSE
                    }
                    catch (Exception)
                    {
                        continue;                                               // a time the display zone cannot convert (DST gap)
                    }
                    if (open < lo || open >= hi || open <= lastOpen)
                        continue;
                    if (open > (UtcNow().Ticks - EpochTicks) / TimeSpan.TicksPerSecond - 60)
                        continue;                                               // not closed yet: never written
                    lastOpen = open;
                    w.Write(open.ToString(c) + "," + bars.GetOpen(i).ToString("0.########", c) + "," + bars.GetHigh(i).ToString("0.########", c) + ","
                        + bars.GetLow(i).ToString("0.########", c) + "," + bars.GetClose(i).ToString("0.########", c) + ","
                        + ((double)bars.GetVolume(i)).ToString("0.########", c) + "\n");
                    n++;
                }
            }
            if (n == 0)
            {
                try { File.Delete(tmp); } catch (Exception) { }
                return 0;
            }
            if (File.Exists(file))
                File.Delete(file);
            File.Move(tmp, file);
            return n;
        }

        // called under Lock: a date with no answer possible (unknown contract, no bars): <base>.none, asked again after 3 days
        private void Mark(Req r, string why)
        {
            if (r.Bulk)
                bulkNone++;
            else
                none++;
            try { File.WriteAllText(AnswerBase(r) + ".none", why + " " + UtcNow().ToString("u", CultureInfo.InvariantCulture) + "\n"); } catch (Exception) { }
        }

        // called under Lock: a bulk piece that got no answer (timeout, error, answered inside the trading window) is asked again later
        private void Requeue(Req r)
        {
            if (r == null || !r.Bulk)
                return;
            r.Tries++;
            if (r.Tries < 3)
                bulkQueue.Add(r);
        }

        // called under Lock
        private void Drop()
        {
            BarsRequest old = inFlight;
            inFlight = null;
            inFlightReq = null;
            if (old == null || writing)
                return;
            try
            {
                IDisposable d = old as IDisposable;
                if (d != null)
                    d.Dispose();
            }
            catch (Exception)
            {
            }
        }
    }
}
