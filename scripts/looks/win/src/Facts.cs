// What the widgets say. NQ hours and the two small files from the owner's public repository, read exactly like scripts/desk/widgets.ps1 did.
// Nothing found = the row is not shown. Never an account number, never a name.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Net;
using System.Text;

static class Json {        // the few lines of JSON we need: object = Dictionary, list = List, number = double
    public static object Read(string s) { int i = 0; if (s.Length > 0 && s[0] == '\uFEFF') i = 1; return Val(s, ref i); }
    static void Sp(string s, ref int i) { while (i < s.Length && char.IsWhiteSpace(s[i])) i++; }
    static object Val(string s, ref int i) {
        Sp(s, ref i); char c = s[i];
        if (c == '{') { var d = new Dictionary<string, object>(); i++; Sp(s, ref i); if (s[i] == '}') { i++; return d; } while (true) { Sp(s, ref i); string k = Str(s, ref i); Sp(s, ref i); if (s[i++] != ':') throw new FormatException(); d[k] = Val(s, ref i); Sp(s, ref i); if (s[i] == ',') { i++; continue; } if (s[i++] == '}') return d; throw new FormatException(); } }
        if (c == '[') { var l = new List<object>(); i++; Sp(s, ref i); if (s[i] == ']') { i++; return l; } while (true) { l.Add(Val(s, ref i)); Sp(s, ref i); if (s[i] == ',') { i++; continue; } if (s[i++] == ']') return l; throw new FormatException(); } }
        if (c == '"') return Str(s, ref i);
        int b = i; while (i < s.Length && ",]} \t\r\n".IndexOf(s[i]) < 0) i++; string t = s.Substring(b, i - b); if (t == "true") return true; if (t == "false") return false; if (t == "null") return null; return double.Parse(t, NumberStyles.Float, CultureInfo.InvariantCulture);
    }
    static string Str(string s, ref int i) {
        if (s[i] != '"') throw new FormatException(); i++; StringBuilder b = new StringBuilder();
        while (s[i] != '"') { char c = s[i++]; if (c != '\\') { b.Append(c); continue; } c = s[i++]; if (c == 'n') b.Append('\n'); else if (c == 't') b.Append('\t'); else if (c == 'r') b.Append('\r'); else if (c == 'b') b.Append('\b'); else if (c == 'f') b.Append('\f'); else if (c == 'u') { b.Append((char)int.Parse(s.Substring(i, 4), NumberStyles.HexNumber)); i += 4; } else b.Append(c); }
        i++; return b.ToString();
    }
    public static string Write(object o) {
        if (o == null) return "null"; if (o is bool) return (bool)o ? "true" : "false"; string s = o as string;
        if (s != null) { StringBuilder b = new StringBuilder("\""); foreach (char c in s) { if (c == '"' || c == '\\') b.Append('\\').Append(c); else if (c < 32) b.Append("\\u").Append(((int)c).ToString("x4")); else b.Append(c); } return b.Append('"').ToString(); }
        var d = o as Dictionary<string, object>; if (d != null) { List<string> l = new List<string>(); foreach (var p in d) l.Add(Write(p.Key) + ": " + Write(p.Value)); return "{" + string.Join(",\n ", l.ToArray()) + "}"; }
        var e = o as System.Collections.IEnumerable; if (e != null) { List<string> l = new List<string>(); foreach (object x in e) l.Add(Write(x)); return "[" + string.Join(",\n  ", l.ToArray()) + "]"; }
        return Convert.ToString(o, CultureInfo.InvariantCulture);
    }
    public static object Get(object o, string k) { var d = o as Dictionary<string, object>; object v; return d != null && d.TryGetValue(k, out v) ? v : null; }
    public static string S(object o, string k) { object v = Get(o, k); return v == null ? "" : Convert.ToString(v, CultureInfo.InvariantCulture); }
    public static List<object> L(object o, string k) { return Get(o, k) as List<object> ?? new List<object>(); }
}

class Facts {
    const string Raw = "https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/";
    static readonly TimeZoneInfo ET = TimeZoneInfo.FindSystemTimeZoneById("Eastern Standard Time");
    readonly string dir; public event Action Changed;
    List<object> next = new List<object>(); HashSet<string> closed = new HashSet<string> { "2026-12-25", "2027-01-01", "2027-03-26", "2027-12-24" }; double? profit; const double Goal = 1350, Pays = 250;
    public bool Open; public string NqA, NqB, NqC, PayB, PayC; public double NqF, PayF; public bool Pay; public readonly List<string[]> Next = new List<string[]>();
    public Facts(string dir) { this.dir = dir; foreach (string k in new[] { "next", "board" }) try { Take(k, File.ReadAllText(Path.Combine(dir, k + ".json"), Encoding.UTF8)); } catch { } Work(DateTime.UtcNow); }

    bool IsOpen(DateTime u) {         // Sunday 6 PM to Friday 5 PM New York time, an hour off each day at 5 PM; after 6 PM it is the next day's session
        DateTime e = TimeZoneInfo.ConvertTimeFromUtc(u, ET); int m = e.Hour * 60 + e.Minute; DateTime s = m >= 1080 ? e.Date.AddDays(1) : e.Date; if (closed.Contains(s.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture))) return false;
        if (e.DayOfWeek == DayOfWeek.Saturday) return false; if (e.DayOfWeek == DayOfWeek.Sunday) return m >= 1080; if (e.DayOfWeek == DayOfWeek.Friday) return m < 1020; return m < 1020 || m >= 1080;
    }
    public void Work(DateTime u) {
        CultureInfo en = CultureInfo.GetCultureInfo("en-US"); Open = IsOpen(u); long q = TimeSpan.FromMinutes(15).Ticks; DateTime t = new DateTime((u.Ticks / q + 1) * q, DateTimeKind.Utc); for (int i = 0; i < 700 && IsOpen(t) == Open; i++) t = t.AddMinutes(15);
        int m = (int)Math.Max(0, Math.Ceiling((t - u).TotalMinutes)), a = m / 1440, b = m / 60 % 24, c = m % 60; NqA = Open ? "NQ closes in" : "NQ opens in"; NqB = (a > 0 ? a + "d " : "") + (a > 0 || b > 0 ? b + "h " : "") + c + "m"; NqC = TimeZoneInfo.ConvertTimeFromUtc(t, ET).ToString("dddd h:mm tt", en) + " ET"; NqF = Math.Max(.03, Math.Min(1, 1 - m / (Open ? 1380.0 : 2940.0)));
        Pay = profit.HasValue; if (Pay) { double left = Math.Max(0, Goal - profit.Value); PayB = left > 0 ? "$" + left.ToString("N0", en) + " to go" : "Ready"; PayC = left > 0 ? "It pays $" + Pays + " at $" + Goal.ToString("N0", en) : "Ask Claude for the next click"; PayF = Math.Max(.01, Math.Min(1, profit.Value / Goal)); }
        Next.Clear(); foreach (object o in next) { DateTime w; if (Next.Count < 2 && DateTime.TryParse(Json.S(o, "t"), CultureInfo.InvariantCulture, DateTimeStyles.AdjustToUniversal, out w) && w > u) Next.Add(new[] { Json.S(o, "d"), Json.S(o, "x") }); }
    }
    void Take(string k, string s) {
        object j = Json.Read(s);
        if (k == "next") { List<object> n = Json.L(j, "next"), c = Json.L(j, "closed"); if (n.Count > 0) next = n; if (c.Count > 0) { closed = new HashSet<string>(); foreach (object o in c) closed.Add(Convert.ToString(o)); } }
        else foreach (object a in Json.L(j, "accounts")) if (Json.S(a, "key") == "atlas" && Json.S(a, "stage") == "funded" && Json.Get(a, "balance") is double) { double b = (double)Json.Get(a, "balance"); profit = b > 10000 ? b - 25000 : b; }
    }
    public void Online() {            // never waits; the last good answer stays on disk, so no internet changes nothing
        foreach (string[] f in new[] { new[] { "next", "scripts/desk/next.json" }, new[] { "board", "tools/web_public/board/board.json" } }) {
            try {
                WebClient c = new WebClient(); c.Encoding = Encoding.UTF8; string key = f[0];
                c.DownloadStringCompleted += delegate(object s, DownloadStringCompletedEventArgs e) { try { if (e.Error == null && !e.Cancelled) { Take(key, e.Result); File.WriteAllText(Path.Combine(dir, key + ".json"), e.Result, Encoding.UTF8); Work(DateTime.UtcNow); if (Changed != null) Changed(); } } catch { } c.Dispose(); };
                c.DownloadStringAsync(new Uri(Raw + f[1]));
            } catch { }
        }
    }
}
