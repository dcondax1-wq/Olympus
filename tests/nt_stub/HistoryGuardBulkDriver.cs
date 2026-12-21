// Bulk-mode driver for tools/ninjascript/LE_HistoryGuard.cs (day-1221-exportall), compiled with NtStubsTick.cs (its fake history
// server) by tests/test_export_all.py. Drives the private 15 s Check() by reflection with a fake clock; prints PASS / FAIL lines and
// "TAG <hex>" for the tag cross-check with tools/export_all.bulk_tag.
using System;
using System.IO;
using System.Reflection;
using NinjaTrader.NinjaScript;
using NinjaTrader.NinjaScript.AddOns;

public static class HistoryGuardBulkDriver
{
    static int fails = 0;
    static void Ok(bool c, string what) { Console.WriteLine((c ? "PASS " : "FAIL ") + what); if (!c) fails++; }
    static DateTime clock;
    static void SetStatic(string name, object v)
    {
        FieldInfo f = typeof(LE_HistoryGuard).GetField(name, BindingFlags.NonPublic | BindingFlags.Static);
        f.SetValue(null, v);
    }
    static void Check(LE_HistoryGuard g) { typeof(LE_HistoryGuard).GetMethod("Check", BindingFlags.NonPublic | BindingFlags.Instance).Invoke(g, new object[] { null }); }
    static void Run(LE_HistoryGuard g, int steps) { for (int i = 0; i < steps; i++) { clock = clock.AddSeconds(15); Check(g); } }
    static void WriteBulk(string path, string id, string[] lines, string tag)
    {
        string body = string.Join("\n", lines);
        if (tag == null) tag = LE_HistoryGuard.BulkTag(id, body);
        File.WriteAllText(path, "v1bulk " + id + " " + tag + "\n" + body + "\n");
        File.SetLastWriteTimeUtc(path, clock);
    }

    public static int Main()
    {
        string dir = Environment.GetEnvironmentVariable("LE_NTSTUB_DIR");
        string lc = Path.Combine(dir, "le_chronos");
        string bd = Path.Combine(lc, "bulk");
        Directory.CreateDirectory(lc);
        SetStatic("UtcNow", new Func<DateTime>(delegate { return clock; }));
        SetStatic("MinFreeBytes", 0L);
        SetStatic("BulkMinFree", 0L);
        Console.WriteLine("TAG " + LE_HistoryGuard.BulkTag("x1", "NQ 12-21,2021-10-17,2021-10-30\nNQ 03-22,2021-12-09,2021-12-20"));
        DateTime today = new DateTime(2026, 12, 19);
        Ok(LE_HistoryGuard.ParseBulkLine("NQ 12-21,2021-10-17,2021-10-30", today) != null, "bulk parse: 2021 line accepted (no 400-day limit)");
        Ok(LE_HistoryGuard.ParseBulkLine("NQ 12-21,2021-10-17,2021-12-17", today) == null, "bulk refused: span over 31 days");
        Ok(LE_HistoryGuard.ParseBulkLine("NQ 12-18,2018-10-17,2018-10-20", today) == null, "bulk refused: before 2019");
        Ok(LE_HistoryGuard.ParseBulkLine("ZZ 12-21,2021-10-17,2021-10-20", today) == null && LE_HistoryGuard.ParseBulkLine("NQ 11-21,2021-10-17,2021-10-20", today) == null
           && LE_HistoryGuard.ParseBulkLine("NQ 03-27,2026-12-20,2026-12-22", today) == null && LE_HistoryGuard.ParseBulkLine("NQ 12-21,2021-10-20,2021-10-17", today) == null
           && LE_HistoryGuard.ParseBulkLine("NQ 12-21,2021-10-17", today) == null, "bulk refused: other root, non-quarterly, future, reversed, 2 fields");

        // 1. a bad tag: nothing is asked
        clock = new DateTime(2026, 12, 19, 15, 0, 0, DateTimeKind.Utc);       // Saturday: any time
        string bp = Path.Combine(lc, "bulk_requests.txt");
        WriteBulk(bp, "b1", new string[] { "NQ 12-21,2021-10-17,2021-10-30" }, "0000000000000000");
        LE_HistoryGuard g = new LE_HistoryGuard();
        g.Drive(State.SetDefaults); g.Drive(State.Active);
        Run(g, 3);
        string st = File.ReadAllText(Path.Combine(lc, "le_historyguard_status.txt"));
        Ok(NinjaTrader.Data.BarsRequest.Log.Count == 0 && st.Contains("bulk=bulk_bad_tag"), "wrong tag -> whole file ignored: " + st.Trim());

        // 2. a good file, plus one guard request: the guard request goes first, then bulk lines in file order, one at a time
        File.WriteAllText(Path.Combine(lc, "guard_requests.txt"), "v1 1\nNQ 12-26,2026-12-18\n");
        NinjaTrader.Cbi.Instrument.Missing.Add("ES 12-21");
        WriteBulk(bp, "b2", new string[] { "NQ 03-22,2021-12-09,2021-12-20", "NQ 12-21,2021-10-17,2021-10-30", "ES 12-21,2021-10-17,2021-10-30", "NQ 12-21,2021-10-17,2021-12-17" }, null);
        Run(g, 1);
        Ok(NinjaTrader.Data.BarsRequest.Log.Count == 1 && NinjaTrader.Data.BarsRequest.Log[0].StartsWith("NQ 12-26|"), "the guard's own request first: " + (NinjaTrader.Data.BarsRequest.Log.Count > 0 ? NinjaTrader.Data.BarsRequest.Log[0] : "none"));
        Run(g, 1);
        Ok(NinjaTrader.Data.BarsRequest.Log.Count == 2 && NinjaTrader.Data.BarsRequest.Log[1] == "NQ 03-22|2021-12-08 23:00|2021-12-20 22:00|Minute1",
           "then bulk line 1: Wed 18:00 ET before 12-09 -> 12-20 17:00 ET (UTC), Minute 1: " + (NinjaTrader.Data.BarsRequest.Log.Count > 1 ? NinjaTrader.Data.BarsRequest.Log[1] : "none"));
        string f = Path.Combine(bd, "NQ_03-22_2021-12-09_2021-12-20_1m.csv");
        string[] lines = File.Exists(f) ? File.ReadAllLines(f) : new string[0];
        Ok(lines.Length > 100 && lines[0] == "time,open,high,low,close,volume", "bulk answer written: " + lines.Length + " lines");
        long lo = 1639004400, hi = 1640037600;                                   // 2021-12-08 23:00 UTC .. 2021-12-20 22:00 UTC
        bool inside = lines.Length > 1;
        for (int i = 1; i < lines.Length; i++)
        {
            long t = long.Parse(lines[i].Split(',')[0]);
            if (t < lo || t >= hi || t % 60 != 0) inside = false;
        }
        Ok(inside, "bulk bars inside the requested sessions only, bar OPEN stamps");
        Run(g, 1);
        Ok(NinjaTrader.Data.BarsRequest.Log.Count == 3 && File.Exists(Path.Combine(bd, "NQ_12-21_2021-10-17_2021-10-30_1m.csv")), "bulk line 2 answered");
        Run(g, 1);
        Ok(File.Exists(Path.Combine(bd, "ES_12-21_2021-10-17_2021-10-30_1m.none")) && NinjaTrader.Data.BarsRequest.Log.Count == 3, "unknown contract -> .none, nothing sent");
        Run(g, 4);
        Ok(NinjaTrader.Data.BarsRequest.Log.Count == 3, "the 62-day line was refused (never asked); nothing asked twice");
        st = File.ReadAllText(Path.Combine(lc, "le_historyguard_status.txt"));
        Ok(st.Contains("bd=2") && st.Contains("bn=1") && st.Contains("bq=0") && st.Contains("state=idle") && st.Contains(",v="), "status: " + st.Trim());

        // 3. the file touched again: bulk answers are kept, never asked again (any age)
        clock = clock.AddDays(10);
        WriteBulk(bp, "b3", new string[] { "NQ 03-22,2021-12-09,2021-12-20" }, null);
        Run(g, 3);
        Ok(NinjaTrader.Data.BarsRequest.Log.Count == 3, "an answered bulk line is never asked again");

        // 4. inside the trading window (Mon 10:00 ET): nothing asked; disk guard: under BulkMinFree -> low_disk
        File.Delete(Path.Combine(bd, "ES_12-21_2021-10-17_2021-10-30_1m.none"));
        WriteBulk(bp, "b4", new string[] { "ES 12-21,2021-10-17,2021-10-30" }, null);
        clock = new DateTime(2026, 12, 21, 15, 0, 0, DateTimeKind.Utc);
        File.SetLastWriteTimeUtc(bp, clock);
        Run(g, 2);
        st = File.ReadAllText(Path.Combine(lc, "le_historyguard_status.txt"));
        Ok(NinjaTrader.Data.BarsRequest.Log.Count == 3 && st.Contains("state=waiting_window"), "10:00 ET Monday: waiting_window");
        SetStatic("BulkMinFree", long.MaxValue);
        clock = new DateTime(2026, 12, 21, 22, 0, 0, DateTimeKind.Utc);
        Run(g, 2);
        st = File.ReadAllText(Path.Combine(lc, "le_historyguard_status.txt"));
        Ok(NinjaTrader.Data.BarsRequest.Log.Count == 3 && st.Contains("state=low_disk"), "bulk disk guard: low_disk, nothing asked: " + st.Trim());
        SetStatic("BulkMinFree", 0L);
        SetStatic("BulkMaxBytes", 1L);
        Run(g, 2);
        st = File.ReadAllText(Path.Combine(lc, "le_historyguard_status.txt"));
        Ok(NinjaTrader.Data.BarsRequest.Log.Count == 3 && st.Contains("state=bulk_full"), "bulk folder cap: bulk_full, nothing asked");
        // 5. the guard's 10 GB rule does not block bulk (only BulkMinFree does); a piece that times out is asked again
        SetStatic("BulkMaxBytes", 600L * 1024 * 1024);
        SetStatic("MinFreeBytes", long.MaxValue);
        NinjaTrader.Data.BarsRequest.Hang = true;
        clock = new DateTime(2026, 12, 26, 15, 0, 0, DateTimeKind.Utc);       // Saturday
        WriteBulk(bp, "b5", new string[] { "MES 12-21,2021-10-17,2021-10-30" }, null);
        Run(g, 2);
        int n0 = NinjaTrader.Data.BarsRequest.Log.Count;
        Ok(n0 == 4, "bulk runs under the guard's 10 GB rule (only its own 3 GB rule applies): " + n0);
        Run(g, 44);                                                          // > 10 minutes: dropped, back in the queue
        NinjaTrader.Data.BarsRequest.Hang = false;                            // the re-asked piece hangs too, times out, third try answers
        Run(g, 46);
        Ok(NinjaTrader.Data.BarsRequest.Log.Count >= 5 && File.Exists(Path.Combine(bd, "MES_12-21_2021-10-17_2021-10-30_1m.csv")),
           "a timed-out piece is asked again and answered: " + NinjaTrader.Data.BarsRequest.Log.Count);
        g.Drive(State.Terminated);
        Console.WriteLine(fails == 0 ? "ALL PASS" : fails + " FAILED");
        return fails == 0 ? 0 : 1;
    }
}
