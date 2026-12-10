// Behaviour driver for tools/ninjascript/LE_HistoryGuard.cs (night-chronos 2026-12-10), compiled with NtStubsTick.cs (its fake
// history server) by tests/test_chronos.py. Drives the private 15 s Check() by reflection with a fake clock; prints PASS / FAIL lines.
using System;
using System.IO;
using System.Reflection;
using NinjaTrader.NinjaScript;
using NinjaTrader.NinjaScript.AddOns;

public static class HistoryGuardDriver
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

    public static int Main()
    {
        string dir = Environment.GetEnvironmentVariable("LE_NTSTUB_DIR");
        string lc = Path.Combine(dir, "le_chronos");
        string gd = Path.Combine(lc, "guard");
        Directory.CreateDirectory(lc);
        SetStatic("UtcNow", new Func<DateTime>(delegate { return clock; }));
        SetStatic("MinFreeBytes", 0L);
        DateTime today = new DateTime(2026, 12, 8);
        Ok(LE_HistoryGuard.ParseLine("NQ 12-26,2026-12-07", today) != null, "parse 'NQ 12-26,2026-12-07'");
        Ok(LE_HistoryGuard.ParseLine("ZZ 12-26,2026-12-07", today) == null && LE_HistoryGuard.ParseLine("NQ 11-26,2026-12-07", today) == null
           && LE_HistoryGuard.ParseLine("NQ 12-26,2026-12-09", today) == null && LE_HistoryGuard.ParseLine("NQ 12-26,2024-01-02", today) == null
           && LE_HistoryGuard.ParseLine("garbage", today) == null, "refused: other roots, non-quarterly month, future date, > 400 days, garbage");
        Ok(!LE_HistoryGuard.SendWindow(new DateTime(2026, 12, 8, 10, 0, 0)) && LE_HistoryGuard.SendWindow(new DateTime(2026, 12, 8, 17, 30, 0))
           && !LE_HistoryGuard.SendWindow(new DateTime(2026, 12, 9, 1, 45, 0)) && LE_HistoryGuard.SendWindow(new DateTime(2026, 12, 12, 10, 0, 0)),
           "requests only outside 02:00-16:05 ET weekdays (new ones until 01:40), any time on Saturday");

        File.WriteAllText(Path.Combine(lc, "guard_requests.txt"), "v1 1\nNQ 12-26,2026-12-07\nES 12-26,2026-12-07\nZZ 12-26,2026-12-07\n");
        NinjaTrader.Cbi.Instrument.Missing.Add("ES 12-26");                 // a contract this NinjaTrader does not know
        // 1. inside the trading window (Tue 10:00 ET): nothing is asked
        clock = new DateTime(2026, 12, 8, 15, 0, 0, DateTimeKind.Utc);
        LE_HistoryGuard g = new LE_HistoryGuard();
        g.Drive(State.SetDefaults); g.Drive(State.Active);
        Run(g, 4);
        string st = File.ReadAllText(Path.Combine(lc, "le_historyguard_status.txt"));
        Ok(NinjaTrader.Data.BarsRequest.Log.Count == 0 && st.Contains("state=waiting_window"), "10:00 ET: no request (waiting_window): " + st.Trim());
        // 2. evening (17:30 ET): one request at a time, newest first; Minute 1 over Sun 18:00 -> Mon 17:00 ET
        clock = new DateTime(2026, 12, 8, 22, 30, 0, DateTimeKind.Utc);
        Run(g, 1);
        Ok(NinjaTrader.Data.BarsRequest.Log.Count == 1 && NinjaTrader.Data.BarsRequest.Log[0] == "NQ 12-26|2026-12-06 23:00|2026-12-07 22:00|Minute1",
           "first request = NQ 12-26, Sun 18:00 -> Mon 17:00 ET in UTC, Minute 1: " + (NinjaTrader.Data.BarsRequest.Log.Count > 0 ? NinjaTrader.Data.BarsRequest.Log[0] : "none"));
        string f = Path.Combine(gd, "NQ_12-26_2026-12-07_1m.csv");
        string[] lines = File.Exists(f) ? File.ReadAllLines(f) : new string[0];
        Ok(lines.Length > 1 && lines[0] == "time,open,high,low,close,volume", "answer written with le_feed's header");
        bool inside = lines.Length > 1;
        long lo = 1796598000, hi = 1796680800;                               // 2026-12-06 23:00 UTC .. 2026-12-07 22:00 UTC
        for (int i = 1; i < lines.Length; i++)
        {
            long t = long.Parse(lines[i].Split(',')[0]);
            if (t < lo || t >= hi || t % 60 != 0) inside = false;
        }
        Ok(inside && long.Parse(lines[1].Split(',')[0]) - lo < 600, "bar OPEN times (close - 60 s), inside the session only (the fake server has a bar every 10 min): " + (lines.Length > 1 ? lines[1] : ""));
        Ok(!File.Exists(f + ".tmp"), "no .tmp left behind");
        Run(g, 1);
        Ok(File.Exists(Path.Combine(gd, "ES_12-26_2026-12-07_1m.none")) && NinjaTrader.Data.BarsRequest.Log.Count == 1,
           "unknown contract -> .none, no request sent");
        Run(g, 4);
        Ok(NinjaTrader.Data.BarsRequest.Log.Count == 1, "ZZ never asked (root not allowed); nothing asked twice");
        st = File.ReadAllText(Path.Combine(lc, "le_historyguard_status.txt"));
        Ok(st.Contains("done=1") && st.Contains("none=1") && st.Contains("state=idle") && st.Contains(",v="), "status line: " + st.Trim());
        // 3. the same request file touched again: an answer newer than 3 days is not asked again
        File.WriteAllText(Path.Combine(lc, "guard_requests.txt"), "v1 2\nNQ 12-26,2026-12-07\n");
        File.SetLastWriteTimeUtc(Path.Combine(lc, "guard_requests.txt"), clock);
        File.SetLastWriteTimeUtc(f, clock.AddMinutes(-5));
        Run(g, 4);
        Ok(NinjaTrader.Data.BarsRequest.Log.Count == 1, "answered in the last 3 days -> not asked again");
        // 4. the off switch
        File.WriteAllText(Path.Combine(lc, "guard_off.txt"), "off\n");
        Run(g, 1);
        Ok(File.ReadAllText(Path.Combine(lc, "le_historyguard_status.txt")).Contains("state=off"), "guard_off.txt -> off");
        g.Drive(State.Terminated);
        Console.WriteLine(fails == 0 ? "ALL PASS" : fails + " FAILED");
        return fails == 0 ? 0 : 1;
    }
}
