// Behaviour driver for ninjatrader/LE_DepthRec.cs (day-wsbrain 2026-12-07), compiled with NtStubsTick.cs by tests/test_depthrec.py.
// Drives the private 15 s Check() and 1 s Flush() by reflection with a fake clock; prints PASS / FAIL lines, then ALL PASS.
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using NinjaTrader.Data;
using NinjaTrader.NinjaScript;
using NinjaTrader.NinjaScript.AddOns;

public static class DepthRecDriver
{
    static int fails = 0;
    static void Ok(bool c, string what) { Console.WriteLine((c ? "PASS " : "FAIL ") + what); if (!c) fails++; }
    static DateTime clock;
    static void SetStatic(string name, object v)
    {
        FieldInfo f = typeof(LE_DepthRec).GetField(name, BindingFlags.NonPublic | BindingFlags.Static);
        f.SetValue(null, v);
    }
    static void Call(LE_DepthRec r, string m) { typeof(LE_DepthRec).GetMethod(m, BindingFlags.NonPublic | BindingFlags.Instance).Invoke(r, new object[] { null }); }
    static string Status(string dir) { return File.ReadAllText(Path.Combine(dir, "le_depth", "le_depthrec_status.txt")); }
    static MarketDepthEventArgs Ev(MarketDataType t, Operation op, int pos, double px, long vol)
    {
        MarketDepthEventArgs e = new MarketDepthEventArgs(); e.MarketDataType = t; e.Operation = op; e.Position = pos; e.Price = px; e.Volume = vol; return e;
    }
    static string[] Lines(string f) { return File.Exists(f) ? File.ReadAllLines(f) : new string[0]; }

    public static int Main()
    {
        string dir = Environment.GetEnvironmentVariable("LE_NTSTUB_DIR");
        string ld = Path.Combine(dir, "le_depth");
        clock = new DateTime(2026, 12, 8, 15, 0, 0, DateTimeKind.Utc);                 // Tue 10:00 ET
        SetStatic("UtcNow", new Func<DateTime>(delegate { return clock; }));
        SetStatic("MinFreeBytes", 0L);
        Ok(LE_DepthRec.FrontName("NQ", new DateTime(2026, 12, 9)) == "NQ 12-26" && LE_DepthRec.FrontName("NQ", new DateTime(2026, 12, 10)) == "NQ 03-27", "NQ front = the bot's roll (Dec 10)");
        Ok(LE_DepthRec.Header().Trim().Split(',').Length == 48 && LE_DepthRec.Header().StartsWith("t_ms,bp,bd1,"), "header: 42 LE_TickRec depth columns + ba,br,aa,ar,ne,k");

        LE_DepthRec r = new LE_DepthRec();
        r.Drive(State.SetDefaults);
        r.Drive(State.Active);
        Call(r, "Check");
        Ok(Status(dir).Contains("on=0") && MarketDepth<MarketDepthRow>.Made.Count == 0, "OFF without le_depth/enabled.txt: nothing subscribed: " + Status(dir).Trim());

        File.WriteAllText(Path.Combine(ld, "instruments.txt"), "NQ 12-26\nZZ 12-26\n");
        NinjaTrader.Cbi.Instrument.Missing.Add("ZZ 12-26");
        File.WriteAllText(Path.Combine(ld, "enabled.txt"), "on\n");
        Call(r, "Check");
        List<MarketDepth<MarketDepthRow>> made = MarketDepth<MarketDepthRow>.Made;
        Ok(made.Count == 1 && made[0].Instrument.FullName == "NQ 12-26" && made[0].HasHandler, "enabled: NQ book subscribed by reflection; unknown instrument skipped");
        Ok(Status(dir).Contains("depth=on") && Status(dir).Contains("instruments=NQ 12-26,"), "status depth=on: " + Status(dir).Trim());
        MarketDepth<MarketDepthRow> md = made[0];

        // the book: 12 levels a side in NinjaTrader's lists, and the same as Add events (the own copy for the flow)
        for (int k = 0; k < 12; k++)
        {
            MarketDepthRow b = new MarketDepthRow(); b.Price = 21000 - 0.25 * k; b.Volume = 5 + k; md.Bids.Add(b);
            MarketDepthRow a = new MarketDepthRow(); a.Price = 21000.25 + 0.25 * k; a.Volume = 7 + k; md.Asks.Add(a);
        }
        for (int k = 0; k < 12; k++)
        {
            md.Fire(Ev(MarketDataType.Bid, Operation.Add, k, 21000 - 0.25 * k, 5 + k));
            md.Fire(Ev(MarketDataType.Ask, Operation.Add, k, 21000.25 + 0.25 * k, 7 + k));
        }
        Call(r, "Flush");
        string f = Path.Combine(ld, "NQ_2026-12-08.csv");
        string[] L = Lines(f);
        Ok(L.Length == 2 && L[0] == LE_DepthRec.Header().Trim(), "file le_depth/NQ_<ET day>.csv: header + 1 row (later events inside 250 ms wait): " + L.Length);
        string[] c = L.Length > 1 ? L[1].Split(',') : new string[48];
        Ok(c[1] == "21000" && c[2] == "0" && c[3] == "1" && c[12] == "5" && c[22] == "1" && c[32] == "7", "bp, offsets in ticks, sizes like LE_TickRec: " + (L.Length > 1 ? L[1] : ""));
        Ok(c[42] == "5" && c[43] == "0" && c[44] == "0" && c[46] == "1" && c[47] == "0", "first row at the first event: its flow (bid +5), ne 1, k 0");

        // inside 250 ms more Adds arrive: the 1 s timer writes the catch-up row with the rest of the build-up (top 10 only)
        clock = clock.AddMilliseconds(300);
        Call(r, "Flush");
        L = Lines(f);
        c = L[L.Length - 1].Split(',');
        long expB = 0, expA = 0;
        for (int k = 1; k < 10; k++) expB += 5 + k;
        for (int k = 0; k < 10; k++) expA += 7 + k;
        Ok(L.Length == 3 && c[47] == "2" && c[42] == expB.ToString() && c[44] == expA.ToString() && c[46] == "23",
           "timer catch-up row k=2: adds counted inside the top 10 only (bid " + expB + ", ask " + expA + "): " + L[L.Length - 1]);

        // small change inside 250 ms: no row yet; big change (top level +40) >= 50 ms after the last row: a row at once (k=1)
        clock = clock.AddMilliseconds(20);
        md.Bids[0].Volume = 10; md.Fire(Ev(MarketDataType.Bid, Operation.Update, 0, 21000, 10));
        Call(r, "Flush");
        Ok(Lines(f).Length == 3, "a small change inside 250 ms waits");
        clock = clock.AddMilliseconds(60);
        md.Bids[0].Volume = 50; md.Fire(Ev(MarketDataType.Bid, Operation.Update, 0, 21000, 50));
        Call(r, "Flush");
        L = Lines(f);
        c = L[L.Length - 1].Split(',');
        Ok(L.Length == 4 && c[47] == "1" && c[12] == "50" && c[42] == "45" && c[43] == "0", "big change (+40 at the best bid) -> row k=1 now, bid added 5 + 40: " + L[L.Length - 1]);

        // pulled liquidity: the 2nd ask level (8 lots) removed, then the best ask price moves (big) -> removed counted
        clock = clock.AddMilliseconds(60);
        md.Asks.RemoveAt(0); md.Fire(Ev(MarketDataType.Ask, Operation.Remove, 0, 21000.25, 7));
        Call(r, "Flush");
        L = Lines(f);
        c = L[L.Length - 1].Split(',');
        Ok(L.Length == 5 && c[47] == "1" && c[45] == "7" && c[22] == "2", "best ask pulled -> big row: ask removed 7, best ask now 2 ticks over bp: " + L[L.Length - 1]);

        // same book, no flow: nothing written
        clock = clock.AddSeconds(2);
        md.Fire(new MarketDepthEventArgs());   // an empty event (Ask Add pos 0 vol 0) changes nothing in the lists
        Call(r, "Flush");
        Ok(Lines(f).Length == 5 || Lines(f)[Lines(f).Length - 1].Split(',')[44] == "0", "an event that adds 0 lots and leaves the lists alone writes no new information");

        // reset clears the own copy
        clock = clock.AddSeconds(1);
        MarketDepthEventArgs rs = new MarketDepthEventArgs(); rs.IsReset = true; md.Fire(rs);
        Ok(Status(dir).Contains("v="), "status carries the build id");
        Call(r, "Check");
        Ok(Status(dir).Contains("flow=ok") && Status(dir).Contains("low_disk=0"), "status flow=ok (event fields found by name), low_disk=0: " + Status(dir).Trim());

        // disk guard: under the free-space floor nothing is written
        SetStatic("MinFreeBytes", long.MaxValue);
        Call(r, "Check");
        int before = Lines(f).Length;
        clock = clock.AddSeconds(1);
        md.Bids[0].Volume = 500; md.Fire(Ev(MarketDataType.Bid, Operation.Update, 0, 21000, 500));
        Call(r, "Flush");
        Ok(Lines(f).Length == before && Status(dir).Contains("low_disk=1"), "low disk: no row written, status low_disk=1");
        SetStatic("MinFreeBytes", 0L);

        // night-1215-ofdata: the day budget. daycap_mb.txt is read by Check (clamped 5..2000); a file at the cap gets no more rows
        Ok(LE_DepthRec.ReadCapMb(Path.Combine(ld, "none.txt")) == 150, "day cap: 150 MB by default");
        File.WriteAllText(Path.Combine(ld, "daycap_mb.txt"), "1\n");
        Ok(LE_DepthRec.ReadCapMb(Path.Combine(ld, "daycap_mb.txt")) == 5, "day cap: under 5 MB is clamped to 5");
        File.WriteAllText(Path.Combine(ld, "daycap_mb.txt"), "abc");
        Ok(LE_DepthRec.ReadCapMb(Path.Combine(ld, "daycap_mb.txt")) == 150, "day cap: junk = the default");
        File.WriteAllText(Path.Combine(ld, "daycap_mb.txt"), "7\n");
        Call(r, "Check");
        Ok(Status(dir).Contains("cap_mb=7") && Status(dir).Contains("day_cap=0"), "status: cap_mb=7, day_cap=0: " + Status(dir).Trim());
        using (FileStream fs = new FileStream(f, FileMode.Append)) { fs.SetLength(7L * 1024 * 1024); }   // the day's file is full
        int full = Lines(f).Length;
        clock = clock.AddSeconds(1);
        md.Bids[0].Volume = 600; md.Fire(Ev(MarketDataType.Bid, Operation.Update, 0, 21000, 600));
        Call(r, "Flush");
        Call(r, "Check");
        Ok(new FileInfo(f).Length == 7L * 1024 * 1024 && Lines(f).Length == full && Status(dir).Contains("day_cap=1"), "day cap reached: no row appended, status day_cap=1");
        clock = clock.AddDays(1);                                                        // the next ET day: a new file, the budget starts again
        md.Bids[0].Volume = 700; md.Fire(Ev(MarketDataType.Bid, Operation.Update, 0, 21000, 700));
        Call(r, "Flush");
        string f2 = Path.Combine(ld, "NQ_2026-12-09.csv");
        Call(r, "Check");
        Ok(Lines(f2).Length == 2 && Status(dir).Contains("day_cap=0"), "next day: a new file with its own budget, day_cap=0");
        File.Delete(Path.Combine(ld, "daycap_mb.txt"));

        // disable: unsubscribed + disposed
        File.Delete(Path.Combine(ld, "enabled.txt"));
        Call(r, "Check");
        Ok(!md.HasHandler && md.Disposed && Status(dir).Contains("on=0"), "disable: event unbound, book disposed, on=0");
        r.Drive(State.Terminated);
        Ok(true, "terminate without error");

        // pure helper: Update at a new price at a level = old size removed + new size added
        LE_DepthRec.Inst i = new LE_DepthRec.Inst();
        LE_DepthRec.Apply(i, true, "Add", 0, 100, 10);
        LE_DepthRec.Apply(i, true, "Update", 0, 100.25, 4);
        Ok(i.BidAdd == 14 && i.BidRem == 10 && i.BidP[0] == 100.25, "Update with a new price: removed 10, added 4 (+10 first)");
        LE_DepthRec.Apply(i, false, "Remove", 3, 0, 0);
        Ok(i.AskRem == 0, "Remove past the end: ignored");

        Console.WriteLine(fails == 0 ? "ALL PASS" : "FAILS " + fails);
        return fails == 0 ? 0 : 1;
    }
}
