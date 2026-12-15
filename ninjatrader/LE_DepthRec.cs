// LE_DepthRec - READ-ONLY order-book (market depth) recorder for NinjaTrader 8 (NinjaScript AddOn, day-wsbrain 2026-12-07).
//
// What it adds: the book itself (who is resting where) is the one input the bot has never had. LE_TickRec (day-ofmax) already
// writes top-10 snapshots when tick recording is on; this add-on is the dedicated book recorder:
//   * its own switch (le_depth\enabled.txt), independent of the tick recorder;
//   * a row at most every 250 ms when the book moved, plus an IMMEDIATE row (>= 50 ms apart) on a big change: the best bid / ask
//     price moved, or one of the top 3 levels changed by >= BigLots contracts;
//   * FLOW between rows from the depth events themselves: contracts ADDED and REMOVED inside the top 10 on each side (pulled /
//     stacked liquidity that a 250 ms snapshot cannot see when it is put in and taken out between two snapshots), and the event count.
// Output (one file per instrument root and US Eastern calendar day):
//     Documents\NinjaTrader 8\le_depth\<ROOT>_<YYYY-MM-DD>.csv
//         t_ms,bp,bd1..bd10,bs1..bs10,ad1..ad10,as1..as10,ba,br,aa,ar,ne,k
//     bp = best bid price; bdN / adN = ticks below / above bp of bid / ask level N; bsN / asN = size at that level (0 = no level);
//     ba / br = bid contracts added / removed in the top 10 since the previous row, aa / ar the same on the ask side (a removal
//     can be a cancel OR a fill: engine/depthrec.py subtracts the traded volume where it has the ticks); ne = depth events since
//     the previous row; k = 0 a 250 ms row, 1 a big-change row, 2 the 1 s timer's catch-up row. (The first 42 columns are the
//     LE_TickRec depth format, so engine/tickrec.read_depth_csv reads them too.)
//     Documents\NinjaTrader 8\le_depth\le_depthrec_status.txt   one line every 15 s:
//         time,on=0|1,instruments=..,depth=on|off|unavailable,flow=ok|none,rows=N,events=N,low_disk=0|1,v=<LE_BUILD>
//
// OFF UNLESS ENABLED: records only while le_depth\enabled.txt exists (`python -m engine.depthrec enable` writes it, `disable`
// deletes it; checked every 15 s). Instruments: le_depth\instruments.txt, one NinjaTrader name per line (Python writes the NQ
// front contract and rewrites it at the roll); missing = the NQ front contract by the bot's roll rule.
// While this add-on runs, LE_TickRec does not subscribe the book itself (it checks le_depth\enabled.txt): no double recording.
//
// READ-ONLY: no Account, no Order, no ATI file: it never places, changes or cancels an order and never touches incoming\.
// Every NinjaTrader call sits in try/catch. Buffered: lines are appended once a second, so no disk write per event.
// Disk guard: nothing is written while the le_depth drive has under 10 GB free (status low_disk=1).
// Day budget (night-1215-ofdata): one <ROOT>_<day>.csv stops growing at DayCapMb (default 150 MB raw, ~3x a normal day;
// le_depth\daycap_mb.txt overrides it, 5..2000, read every 15 s); rows past it are dropped, status day_cap=1 for that day.
// C# 5 syntax only (no $"..." strings, no ?., no => members), same as LE_Feed.cs / LE_TickRec.cs.
// Every MarketDepth member goes through REFLECTION (type found by name, event bound with Delegate.CreateDelegate, event fields
// read by name): if this NinjaTrader build has other member names the status says depth=unavailable / flow=none and the add-on
// still COMPILES (a compile error would block F5 for every script). Install: copy to Documents\NinjaTrader 8\bin\Custom\AddOns\,
// NinjaScript Editor, F5 (or `python -m engine.depthrec install` outside trading hours). If F5 shows a red error in this file:
// delete the file from AddOns\ and press F5 again; nothing else changes.
//
// UNVERIFIED (written without NinjaTrader, same surface LE_TickRec day-ofmax already uses plus the event fields):
//  1. NinjaTrader.Data.MarketDepth<MarketDepthRow>(instrument) with an Update event and Bids / Asks lists of rows (.Price, .Volume).
//  2. The event args carry MarketDataType (Ask / Bid), Operation (Add / Update / Remove), Position, Price, Volume (NT8 Help:
//     OnMarketDepth); IsReset is used when it exists. The add-on keeps its own copy of the book from these events only to count
//     the flow; the snapshot itself is read from NinjaTrader's Bids / Asks lists.
#region Using declarations
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text;
using NinjaTrader.Cbi;
using NinjaTrader.Data;
using NinjaTrader.NinjaScript;
#endregion

namespace NinjaTrader.NinjaScript.AddOns
{
    public class LE_DepthRec : AddOnBase
    {
        public const string LE_BUILD = "9a4db02cb2";
        public const int Levels = 10;
        public const int SampleMs = 250;                                        // at most 4 regular rows a second per instrument
        public const int BigGapMs = 50;                                         // a big-change row at most every 50 ms
        public const long BigLots = 30;                                         // a top-3 level changing by this many contracts = big
        private const int MirrorMax = 40;
        private static readonly object RunLock = new object();
        private static LE_DepthRec running;
        private static readonly long EpochTicks = new DateTime(1970, 1, 1, 0, 0, 0, DateTimeKind.Utc).Ticks;
        private static long MinFreeBytes = 10L * 1024 * 1024 * 1024;
        public const int DayCapMbDefault = 150;                                 // night-1215-ofdata: per-file (instrument, ET day) budget
        private static long DayCapBytes = (long)DayCapMbDefault * 1024 * 1024;
        private volatile bool dayCapped;
        private static Func<DateTime> UtcNow = delegate { return DateTime.UtcNow; };   // the clock (a test driver swaps it)

        public class Inst
        {
            public LE_DepthRec Rec;
            public string Name;
            public string Root;
            public object DepthObj;
            public EventInfo DepthEvent;
            public Delegate DepthHandler;
            public double TickSize = 0.25;
            public readonly object Lock = new object();
            public DateTime LastRow = DateTime.MinValue;
            public string LastBook = "";
            public double RowBid;                                               // best bid / ask (mirror) when the last row was written
            public double RowAsk;
            public long[] RowTop = new long[6];                                 // top 3 bid + top 3 ask sizes (mirror) at the last row
            public long BidAdd, BidRem, AskAdd, AskRem;
            public int Events;
            public bool Dirty;
            public readonly List<double> BidP = new List<double>();
            public readonly List<long> BidV = new List<long>();
            public readonly List<double> AskP = new List<double>();
            public readonly List<long> AskV = new List<long>();
            // NinjaTrader's depth event (bound by reflection: the event's EventHandler<MarketDepthEventArgs> takes this method)
            public void OnMarketDepth(object sender, EventArgs e)
            {
                Rec.SafeEvent(this, e);
            }
        }

        private readonly object BufLock = new object();
        private readonly object InstLock = new object();
        private readonly Dictionary<string, StringBuilder> buf = new Dictionary<string, StringBuilder>();
        private readonly List<Inst> insts = new List<Inst>();
        private string folder;
        private string flagPath;
        private string listPath;
        private string statusPath;
        private System.Threading.Timer flushTimer;
        private System.Threading.Timer checkTimer;
        private bool started;
        private volatile bool terminated;
        private volatile bool on;
        private volatile bool lowDisk;
        private long rows;
        private long events;
        private string depthState = "off";
        private string listText = "";
        private TimeZoneInfo eastern;
        private static Type depthType;
        private static bool depthLooked;
        private static Type argsType;
        private static PropertyInfo pType, pOp, pPos, pPrice, pVol, pReset;
        private static bool flowOk;

        protected override void OnStateChange()
        {
            try
            {
                if (State == State.SetDefaults)
                {
                    Name = "LE_DepthRec";
                    Description = "Liquidity Engine order-book recorder: writes the NQ top 10 bid / ask levels to Documents\\NinjaTrader 8\\le_depth while le_depth\\enabled.txt exists. Read-only.";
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
            try
            {
                folder = Path.Combine(NinjaTrader.Core.Globals.UserDataDir, "le_depth");
                Directory.CreateDirectory(folder);
            }
            catch (Exception)
            {
                return;
            }
            flagPath = Path.Combine(folder, "enabled.txt");
            listPath = Path.Combine(folder, "instruments.txt");
            statusPath = Path.Combine(folder, "le_depthrec_status.txt");
            checkTimer = new System.Threading.Timer(Check, null, 2000, 15000);
            flushTimer = new System.Threading.Timer(Flush, null, 1000, 1000);
        }

        private void Stop()
        {
            terminated = true;
            try { if (checkTimer != null) checkTimer.Dispose(); } catch (Exception) { }
            try { if (flushTimer != null) flushTimer.Dispose(); } catch (Exception) { }
            Unsubscribe();
            Flush(null);
            lock (RunLock)
            {
                if (running == this)
                    running = null;
            }
        }

        // NinjaTrader name of the NQ front quarterly contract on an ET date (= engine/tickrec.front_names; self-contained so this file
        // compiles without LE_TickRec)
        public static string FrontName(string root, DateTime d)
        {
            int y = d.Year, m = d.Month;
            for (int k = 0; k < 5; k++)
            {
                if (m % 3 == 0)
                {
                    DateTime first = new DateTime(y, m, 1);
                    DateTime fri3 = first.AddDays(((int)DayOfWeek.Friday - (int)first.DayOfWeek + 7) % 7 + 14);
                    if (d.Date < fri3.AddDays(-8))
                        break;
                }
                if (m == 12) { m = 1; y++; } else m++;
            }
            return root + " " + m.ToString("00", CultureInfo.InvariantCulture) + "-" + (y % 100).ToString("00", CultureInfo.InvariantCulture);
        }

        // every 15 s: on / off from the flag file, (re)subscribe when the list changes, disk guard, status line
        private void Check(object state)
        {
            try
            {
                if (terminated)
                    return;
                bool want = File.Exists(flagPath);
                string lt = "";
                if (want && File.Exists(listPath))
                    lt = File.ReadAllText(listPath).Trim();
                if (want && lt.Length == 0)
                    lt = FrontName("NQ", TimeZoneInfo.ConvertTimeFromUtc(UtcNow(), eastern));
                if (!want && on)
                {
                    Unsubscribe();
                    on = false;
                    depthState = "off";
                }
                else if (want && (!on || lt != listText) && !terminated)
                {
                    Unsubscribe();
                    listText = lt;
                    Subscribe(lt);
                    on = true;
                }
                lowDisk = FreeBytes() < MinFreeBytes;
                DayCapBytes = (long)ReadCapMb(Path.Combine(folder, "daycap_mb.txt")) * 1024 * 1024;
                string names = "";
                lock (InstLock)
                {
                    foreach (Inst i in insts)
                        names += (names.Length > 0 ? ";" : "") + i.Name;
                }
                File.WriteAllText(statusPath, UtcNow().ToString("yyyy-MM-ddTHH:mm:ssZ", CultureInfo.InvariantCulture)
                    + ",on=" + (on ? "1" : "0") + ",instruments=" + names + ",depth=" + depthState + ",flow=" + (flowOk ? "ok" : "none")
                    + ",rows=" + System.Threading.Interlocked.Read(ref rows).ToString(CultureInfo.InvariantCulture)
                    + ",events=" + System.Threading.Interlocked.Read(ref events).ToString(CultureInfo.InvariantCulture)
                    + ",low_disk=" + (lowDisk ? "1" : "0")
                    + ",day_cap=" + (dayCapped ? "1" : "0") + ",cap_mb=" + (DayCapBytes / (1024 * 1024)).ToString(CultureInfo.InvariantCulture)
                    + ",v=" + LE_BUILD + "\n");
            }
            catch (Exception)
            {
            }
        }

        // night-1215-ofdata: the per-day budget in MB (le_depth\daycap_mb.txt, 5..2000), else DayCapMbDefault
        public static int ReadCapMb(string path)
        {
            try
            {
                if (File.Exists(path))
                {
                    int mb;
                    if (int.TryParse(File.ReadAllText(path).Trim(), NumberStyles.Integer, CultureInfo.InvariantCulture, out mb))
                        return Math.Max(5, Math.Min(2000, mb));
                }
            }
            catch (Exception)
            {
            }
            return DayCapMbDefault;
        }

        private long FreeBytes()
        {
            try
            {
                return new DriveInfo(Path.GetPathRoot(Path.GetFullPath(folder))).AvailableFreeSpace;
            }
            catch (Exception)
            {
                return long.MaxValue;
            }
        }

        private static Type FindType(string fullName)
        {
            foreach (Assembly a in AppDomain.CurrentDomain.GetAssemblies())
            {
                try
                {
                    Type t = a.GetType(fullName, false);
                    if (t != null)
                        return t;
                }
                catch (Exception)
                {
                }
            }
            return null;
        }

        private static Type DepthType()
        {
            if (depthLooked)
                return depthType;
            depthLooked = true;
            try
            {
                Type gen = FindType("NinjaTrader.Data.MarketDepth`1");
                Type row = FindType("NinjaTrader.Data.MarketDepthRow");
                if (gen != null && row != null)
                    depthType = gen.MakeGenericType(row);
            }
            catch (Exception)
            {
                depthType = null;
            }
            return depthType;
        }

        private static object Member(object o, string name)
        {
            if (o == null)
                return null;
            PropertyInfo p = o.GetType().GetProperty(name);
            if (p != null)
                return p.GetValue(o, null);
            FieldInfo f = o.GetType().GetField(name);
            return f == null ? null : f.GetValue(o);
        }

        private void Subscribe(string lt)
        {
            lock (InstLock)
            {
                foreach (string raw in lt.Split('\n'))
                {
                    string n = raw.Trim();
                    if (n.Length == 0)
                        continue;
                    try
                    {
                        NinjaTrader.Cbi.Instrument ins = NinjaTrader.Cbi.Instrument.GetInstrument(n);
                        if (ins == null)
                            continue;
                        Type t = DepthType();
                        if (t == null) { depthState = "unavailable"; continue; }
                        Inst i = new Inst();
                        i.Rec = this;
                        i.Name = n;
                        i.Root = n.Split(' ')[0].ToUpperInvariant();
                        try
                        {
                            object ts = Member(Member(ins, "MasterInstrument"), "TickSize");
                            if (ts != null)
                                i.TickSize = Convert.ToDouble(ts, CultureInfo.InvariantCulture);
                        }
                        catch (Exception)
                        {
                        }
                        if (!(i.TickSize > 0))
                            i.TickSize = 0.25;
                        object md = Activator.CreateInstance(t, new object[] { ins });
                        EventInfo ev = t.GetEvent("Update");
                        if (md == null || ev == null) { depthState = "unavailable"; continue; }
                        Delegate h = Delegate.CreateDelegate(ev.EventHandlerType, i, typeof(Inst).GetMethod("OnMarketDepth"));
                        ev.AddEventHandler(md, h);
                        i.DepthObj = md;
                        i.DepthEvent = ev;
                        i.DepthHandler = h;
                        insts.Add(i);
                        depthState = "on";
                    }
                    catch (Exception)
                    {
                        depthState = "unavailable";
                    }
                }
            }
        }

        private void Unsubscribe()
        {
            lock (InstLock)
            {
                foreach (Inst i in insts)
                {
                    try
                    {
                        if (i.DepthObj != null && i.DepthEvent != null && i.DepthHandler != null)
                            i.DepthEvent.RemoveEventHandler(i.DepthObj, i.DepthHandler);
                        IDisposable d = i.DepthObj as IDisposable;
                        if (d != null)
                            d.Dispose();
                    }
                    catch (Exception)
                    {
                    }
                    i.DepthObj = null;
                }
                insts.Clear();
            }
        }

        // ------------------------------------------------------------------------------------------------ the event fields (cached)
        private static void LookArgs(Type t)
        {
            if (t == argsType)
                return;
            argsType = t;
            pType = t.GetProperty("MarketDataType");
            pOp = t.GetProperty("Operation");
            pPos = t.GetProperty("Position");
            pPrice = t.GetProperty("Price");
            pVol = t.GetProperty("Volume");
            pReset = t.GetProperty("IsReset");
            flowOk = pType != null && pOp != null && pPos != null && pPrice != null && pVol != null;
        }

        // the own copy of the book, only for the flow counts: Add inserts at Position, Remove deletes it, Update replaces it
        public static void Apply(Inst i, bool bid, string op, int pos, double price, long vol)
        {
            List<double> P = bid ? i.BidP : i.AskP;
            List<long> V = bid ? i.BidV : i.AskV;
            if (pos < 0 || pos > MirrorMax)
                return;
            long add = 0, rem = 0;
            if (op == "Add")
            {
                if (pos > P.Count)
                    pos = P.Count;
                P.Insert(pos, price);
                V.Insert(pos, vol);
                if (pos < Levels)
                    add = vol;
                if (P.Count > MirrorMax) { P.RemoveAt(P.Count - 1); V.RemoveAt(V.Count - 1); }
            }
            else if (op == "Remove")
            {
                if (pos < P.Count)
                {
                    if (pos < Levels)
                        rem = V[pos];
                    P.RemoveAt(pos);
                    V.RemoveAt(pos);
                }
            }
            else if (op == "Update")
            {
                if (pos < P.Count)
                {
                    if (pos < Levels)
                    {
                        if (P[pos] == price)
                        {
                            long d = vol - V[pos];
                            if (d > 0) add = d; else rem = -d;
                        }
                        else
                        {
                            rem = V[pos];
                            add = vol;
                        }
                    }
                    P[pos] = price;
                    V[pos] = vol;
                }
                else if (pos == P.Count)
                {
                    P.Add(price);
                    V.Add(vol);
                    if (pos < Levels)
                        add = vol;
                }
            }
            if (bid) { i.BidAdd += add; i.BidRem += rem; }
            else { i.AskAdd += add; i.AskRem += rem; }
        }

        // big change: the best bid / ask moved, or a top-3 level moved by BigLots or more since the last row (from the own copy)
        public static bool Big(Inst i)
        {
            if (i.BidP.Count == 0 || i.AskP.Count == 0)
                return false;
            if (i.BidP[0] != i.RowBid || i.AskP[0] != i.RowAsk)
                return true;
            for (int k = 0; k < 3; k++)
            {
                long b = k < i.BidV.Count ? i.BidV[k] : 0, a = k < i.AskV.Count ? i.AskV[k] : 0;
                if (Math.Abs(b - i.RowTop[k]) >= BigLots || Math.Abs(a - i.RowTop[3 + k]) >= BigLots)
                    return true;
            }
            return false;
        }

        // one depth event: count the flow, then a row when 250 ms passed (or a big change, >= 50 ms after the last row)
        public void SafeEvent(Inst i, EventArgs e)
        {
            try
            {
                if (!on || terminated || i.DepthObj == null)
                    return;
                System.Threading.Interlocked.Increment(ref events);
                DateTime now = UtcNow();
                lock (i.Lock)
                {
                    i.Events++;
                    i.Dirty = true;
                    if (e != null)
                    {
                        LookArgs(e.GetType());
                        if (flowOk)
                        {
                            bool reset = false;
                            try { reset = pReset != null && Convert.ToBoolean(pReset.GetValue(e, null), CultureInfo.InvariantCulture); } catch (Exception) { }
                            if (reset)
                            {
                                i.BidP.Clear(); i.BidV.Clear(); i.AskP.Clear(); i.AskV.Clear();
                            }
                            else
                            {
                                string side = Convert.ToString(pType.GetValue(e, null), CultureInfo.InvariantCulture);
                                string op = Convert.ToString(pOp.GetValue(e, null), CultureInfo.InvariantCulture);
                                int pos = Convert.ToInt32(pPos.GetValue(e, null), CultureInfo.InvariantCulture);
                                double px = Convert.ToDouble(pPrice.GetValue(e, null), CultureInfo.InvariantCulture);
                                long vol = Convert.ToInt64(pVol.GetValue(e, null), CultureInfo.InvariantCulture);
                                if (side == "Bid" || side == "Ask")
                                    Apply(i, side == "Bid", op, pos, px, vol);
                            }
                        }
                    }
                    double gap = (now - i.LastRow).TotalMilliseconds;
                    if (gap >= SampleMs)
                        Row(i, now, 0);
                    else if (flowOk && gap >= BigGapMs && Big(i))
                        Row(i, now, 1);
                }
            }
            catch (Exception)
            {
            }
        }

        public static string Header()
        {
            StringBuilder h = new StringBuilder("t_ms,bp");
            string[] grp = new string[] { "bd", "bs", "ad", "as" };
            foreach (string g in grp)
                for (int k = 1; k <= Levels; k++)
                    h.Append("," + g + k.ToString(CultureInfo.InvariantCulture));
            return h.Append(",ba,br,aa,ar,ne,k\n").ToString();
        }

        // the first Levels rows of NinjaTrader's MarketDepth.Bids / .Asks (each row: .Price, .Volume) through reflection
        private static List<double[]> Side(object md, string name)
        {
            List<double[]> res = new List<double[]>();
            System.Collections.IEnumerable en = Member(md, name) as System.Collections.IEnumerable;
            if (en == null)
                return res;
            foreach (object r in en)
            {
                if (r == null)
                    continue;
                object op = Member(r, "Price"), ov = Member(r, "Volume");
                if (op == null || ov == null)
                    continue;
                double px = Convert.ToDouble(op, CultureInfo.InvariantCulture);
                double v = Convert.ToDouble(ov, CultureInfo.InvariantCulture);
                if (px > 0 && v > 0)
                    res.Add(new double[] { px, v });
                if (res.Count >= Levels)
                    break;
            }
            return res;
        }

        public static string BookLine(List<double[]> b, List<double[]> a, double tick)
        {
            if (b.Count == 0 || a.Count == 0 || !(tick > 0))
                return "";
            double bp = b[0][0];
            StringBuilder sb = new StringBuilder();
            sb.Append(bp.ToString("0.########", CultureInfo.InvariantCulture));
            for (int s2 = 0; s2 < 2; s2++)
            {
                List<double[]> lv = s2 == 0 ? b : a;
                for (int k = 0; k < Levels; k++)
                    sb.Append(",").Append(k < lv.Count ? Math.Round((s2 == 0 ? bp - lv[k][0] : lv[k][0] - bp) / tick).ToString("0", CultureInfo.InvariantCulture) : "");
                for (int k = 0; k < Levels; k++)
                    sb.Append(",").Append(k < lv.Count ? lv[k][1].ToString("0", CultureInfo.InvariantCulture) : "0");
            }
            return sb.ToString();
        }

        // one row (caller holds i.Lock): the snapshot from NinjaTrader's lists + the flow since the last row
        private void Row(Inst i, DateTime now, int kind)
        {
            if (lowDisk || !i.Dirty)
                return;
            string book = BookLine(Side(i.DepthObj, "Bids"), Side(i.DepthObj, "Asks"), i.TickSize);
            if (book.Length == 0)
                return;
            bool flow = i.BidAdd + i.BidRem + i.AskAdd + i.AskRem > 0;
            i.Dirty = false;
            if (book == i.LastBook && !flow)
                return;                                                         // nothing new in the top 10 and no flow
            i.LastBook = book;
            i.LastRow = now;
            long ms = (now.Ticks - EpochTicks) / TimeSpan.TicksPerMillisecond;
            string day = TimeZoneInfo.ConvertTimeFromUtc(now, eastern).ToString("yyyy-MM-dd", CultureInfo.InvariantCulture);
            string path = Path.Combine(folder, i.Root + "_" + day + ".csv");
            string line = ms.ToString(CultureInfo.InvariantCulture) + "," + book + ","
                + i.BidAdd.ToString(CultureInfo.InvariantCulture) + "," + i.BidRem.ToString(CultureInfo.InvariantCulture) + ","
                + i.AskAdd.ToString(CultureInfo.InvariantCulture) + "," + i.AskRem.ToString(CultureInfo.InvariantCulture) + ","
                + i.Events.ToString(CultureInfo.InvariantCulture) + "," + kind.ToString(CultureInfo.InvariantCulture) + "\n";
            i.BidAdd = i.BidRem = i.AskAdd = i.AskRem = 0;
            i.Events = 0;
            if (i.BidP.Count > 0 && i.AskP.Count > 0)
            {
                i.RowBid = i.BidP[0];
                i.RowAsk = i.AskP[0];
                for (int k = 0; k < 3; k++)
                {
                    i.RowTop[k] = k < i.BidV.Count ? i.BidV[k] : 0;
                    i.RowTop[3 + k] = k < i.AskV.Count ? i.AskV[k] : 0;
                }
            }
            lock (BufLock)
            {
                StringBuilder w;
                if (!buf.TryGetValue(path, out w))
                {
                    w = new StringBuilder();
                    buf[path] = w;
                }
                w.Append(line);
                System.Threading.Interlocked.Increment(ref rows);
            }
        }

        // every second: a change that came inside the 250 ms gap gets its row, then the buffer goes to disk (append)
        private void Flush(object state)
        {
            try
            {
                List<Inst> snap = new List<Inst>();
                lock (InstLock)
                {
                    foreach (Inst i in insts)
                        if (i.DepthObj != null && i.Dirty)
                            snap.Add(i);
                }
                DateTime now = UtcNow();
                foreach (Inst i in snap)
                {
                    try
                    {
                        lock (i.Lock)
                        {
                            if (on && !terminated && i.Dirty && (now - i.LastRow).TotalMilliseconds >= SampleMs)
                                Row(i, now, 2);
                        }
                    }
                    catch (Exception)
                    {
                    }
                }
                Dictionary<string, string> todo = new Dictionary<string, string>();
                lock (BufLock)
                {
                    foreach (KeyValuePair<string, StringBuilder> kv in buf)
                        if (kv.Value.Length > 0)
                            todo[kv.Key] = kv.Value.ToString();
                    buf.Clear();
                }
                if (lowDisk)
                    return;                                                     // under 10 GB free: drop, never fill the disk
                foreach (KeyValuePair<string, string> kv in todo)
                {
                    try
                    {
                        bool fresh = !File.Exists(kv.Key);
                        long len = fresh ? 0L : new FileInfo(kv.Key).Length;
                        if (fresh && dayCapped)
                            dayCapped = false;                                  // a new day file: the budget starts again
                        if (len + kv.Value.Length > DayCapBytes)
                        {
                            dayCapped = true;                                   // night-1215-ofdata: this day's file is full: drop
                            continue;
                        }
                        File.AppendAllText(kv.Key, (fresh ? Header() : "") + kv.Value);
                    }
                    catch (Exception)
                    {
                    }
                }
            }
            catch (Exception)
            {
            }
        }
    }
}
