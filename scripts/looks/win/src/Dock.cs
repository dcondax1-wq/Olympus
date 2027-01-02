// The dock: every app in the same family of logos. What is pinned comes from his own bar (in that order) and from what is installed; running apps join by themselves.
// Click opens, brings to front, minimizes or goes to the next window. It grows under the mouse, steps aside for windows, and stands above the Windows bar when that one slides up.
// It only asks Windows which windows are open. It never closes NinjaTrader and never opens anything by itself.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Dict = System.Collections.Generic.Dictionary<string, object>;

class Tile {
    public string Key = "", Name = "", Open = "", Id = "", Exe = "", Png; public bool Pinned; public int Group;      // Group: 0 start, 1 apps, 2 running, 3 the end of the dock
    public List<IntPtr> Wins = new List<IntPtr>(); public ImageSource Pic; public double Size = 66, Want = 66;
    public Dict Save() { return new Dict { { "key", Key }, { "name", Name }, { "open", Open }, { "id", Id }, { "exe", Exe } }; }
    public static Tile Load(object o) { return new Tile { Key = Json.S(o, "key"), Name = Json.S(o, "name"), Open = Json.S(o, "open"), Id = Json.S(o, "id"), Exe = Json.S(o, "exe"), Pinned = true, Group = 1 }; }
}

// ---- what is installed and what was on his bar (slow questions: asked once, on a side thread)
static class Found {
    static object Do(object o, string m, BindingFlags f, params object[] a) { return o.GetType().InvokeMember(m, f, null, o, a); }
    public static List<Tile> Store() {       // everything in the Start menu: name + Windows' own id
        List<Tile> o = new List<Tile>(); try {
            object sh = Activator.CreateInstance(Type.GetTypeFromProgID("Shell.Application")), ns = Do(sh, "NameSpace", BindingFlags.InvokeMethod, "shell:AppsFolder"), it = Do(ns, "Items", BindingFlags.InvokeMethod); int n = (int)Do(it, "Count", BindingFlags.GetProperty);
            for (int i = 0; i < n; i++) { object x = Do(it, "Item", BindingFlags.InvokeMethod, i); string name = (string)Do(x, "Name", BindingFlags.GetProperty), id = (string)Do(x, "Path", BindingFlags.GetProperty); Marshal.ReleaseComObject(x); if (Regex.IsMatch(name, "uninstall|readme|website|help|documentation", RegexOptions.IgnoreCase)) continue; o.Add(new Tile { Name = name, Id = id, Key = Names.ByName(name), Open = "shell:AppsFolder\\" + id }); }
        } catch { } return o;
    }
    static Tile FromLink(string f) { Tile t = new Tile { Name = Path.GetFileNameWithoutExtension(f), Open = f, Pinned = true, Group = 1, Key = Desk.KeyOf(f) }; if (Names.Nice(t.Key) != "") t.Name = Names.Nice(t.Key); if (f.EndsWith(".lnk", StringComparison.OrdinalIgnoreCase)) try { Desk.Goal g = Desk.Read(f); t.Id = g.Id; if (g.Args == "" || g.Id == "") t.Exe = g.Path; if (t.Exe.EndsWith("explorer.exe", StringComparison.OrdinalIgnoreCase)) t.Key = "files"; if (Regex.IsMatch(t.Exe, "(wscript|cscript|cmd|powershell|pythonw?)\\.exe$", RegexOptions.IgnoreCase)) t.Exe = ""; } catch { } return t; }
    static List<Tile> Bar(List<Tile> store) {       // the order on his bar, as far as Windows writes it down
        List<Tile> o = new List<Tile>(); List<string> seen = new List<string>(); byte[] b = null; try { using (Microsoft.Win32.RegistryKey k = Microsoft.Win32.Registry.CurrentUser.OpenSubKey("Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Taskband")) b = k == null ? null : k.GetValue("Favorites") as byte[]; } catch { }
        if (b != null) {
            SortedList<int, string> hit = new SortedList<int, string>(); for (int odd = 0; odd < 2; odd++) { string s = Encoding.Unicode.GetString(b, odd, (b.Length - odd) / 2 * 2); foreach (Match m in Regex.Matches(s, "[^\\x00-\\x1f\\\\/:*?\"<>|]{1,80}\\.lnk|[A-Za-z0-9.\\-]{3,80}_[a-z0-9]{13}![A-Za-z0-9.\\-_]{1,60}")) hit[m.Index * 2 + odd] = m.Value; }
            foreach (string v in hit.Values) { if (seen.Contains(v.ToLowerInvariant())) continue; seen.Add(v.ToLowerInvariant()); if (v.EndsWith(".lnk")) { string f = Path.Combine(Desk.Pins, v); if (File.Exists(f)) o.Add(FromLink(f)); } else foreach (Tile t in store) if (string.Equals(t.Id, v, StringComparison.OrdinalIgnoreCase)) { t.Pinned = true; t.Group = 1; o.Add(t); } }
        }
        if (Directory.Exists(Desk.Pins)) foreach (string f in Directory.GetFiles(Desk.Pins, "*.lnk")) if (!seen.Contains(Path.GetFileName(f).ToLowerInvariant())) o.Add(FromLink(f)); return o;
    }
    public static List<Tile> Pins(Desk desk) {       // his bar first, then the main apps he has
        List<Tile> store = Store(), o = new List<Tile>(); List<string> have = new List<string>(); Action<Tile> add = delegate(Tile t) { string id = t.Key != "" ? t.Key : t.Name.ToLowerInvariant(); if (t.Key == "files" || t.Key == "settings" || t.Key == "bin" || t.Key == "start" || t.Key == "stop" || have.Contains(id)) return; have.Add(id); t.Pinned = true; t.Group = 1; o.Add(t); };
        foreach (Tile t in Bar(store)) add(t); List<Tile> links = new List<Tile>(); foreach (string d in new[] { desk.MyDesk, desk.AllDesk }) if (Directory.Exists(d)) foreach (string f in Directory.GetFiles(d)) if (Regex.IsMatch(f, "\\.(lnk|url)$", RegexOptions.IgnoreCase)) links.Add(FromLink(f));
        foreach (string k in Names.Dock) { Tile hit = null; foreach (Tile t in links) if (t.Key == k) { hit = t; break; } if (hit == null) foreach (Tile t in store) if (t.Key == k) { hit = t; break; } if (hit != null) add(hit); } return o;
    }
}

class Dock : FrameworkElement {
    readonly Func<string> look; readonly string dir; readonly Action<string> log; public Action OpenLooks; public Action Changed; HwndSource src; public List<Tile> Pins = new List<Tile>(); List<Tile> tiles = new List<Tile>(); BitmapSource glass, shadow; double reach; Color accent;
    double S = 1, dpi = 1; int SW, SH, winW, winH, top; double slide = 1; bool want = true, shown; DispatcherTimer beat; int beats; int hover = -1; double mouse = double.NaN; bool anim; DateTime keep = DateTime.MinValue; int lift, liftWant; Popup menu; IntPtr under; BitmapSource poster;
    public Dock(string dir, Func<string> look, Action<string> log) { this.dir = dir; this.look = look; this.log = log; RenderOptions.SetBitmapScalingMode(this, BitmapScalingMode.HighQuality); }

    public void Open() {
        if (src != null) return; HwndSourceParameters p = new HwndSourceParameters("Olympus Looks dock"); p.UsesPerPixelOpacity = true; p.WindowStyle = unchecked((int)0x80000000); p.ExtendedWindowStyle = 0x08000000 | 0x80 | 0x8 | 0x80000; p.SetPosition(-4000, -4000); p.SetSize(600, 200); src = new HwndSource(p); src.RootVisual = this; src.AddHook(Hook);
        Measure(); Dress(); Refresh(); shown = true; slide = 1; want = true; N.ShowWindow(src.Handle, 8); beat = new DispatcherTimer(DispatcherPriority.Input); beat.Interval = TimeSpan.FromMilliseconds(100); beat.Tick += Beat; beat.Start(); Animate();
    }
    public void Close() { if (src == null) return; CloseMenu(); beat.Stop(); Stop(); src.RootVisual = null; src.Dispose(); src = null; }
    public bool On { get { return src != null; } }
    static IntPtr Hook(IntPtr h, int m, IntPtr w, IntPtr l, ref bool done) { if (m == 0x21) { done = true; return new IntPtr(3); } if (m == 0x2E0) done = true; return IntPtr.Zero; }          // a click never takes the keyboard away from his window

    public void Measure() {         // the window: as wide as the dock can grow, at the bottom of the main screen
        if (src == null) return; N.RECT r = N.Screen(); SW = r.W; SH = r.H; S = SH / 1080.0; dpi = src.CompositionTarget.TransformToDevice.M11; int n = Math.Max(4, tiles.Count); double w = Math.Min(SW / S, n * 72 + 260); winW = (int)(w * S); winH = (int)(250 * S); top = SH - winH; N.SetWindowPos(src.Handle, new IntPtr(-1), (SW - winW) / 2, top, winW, winH - 4, 0x10); Width = winW / dpi; Height = (winH - 4) / dpi; InvalidateVisual();
    }
    public void Dress(BitmapSource p) { poster = p; if (src != null) { Dress(); InvalidateVisual(); } }
    void Dress() {
        Look l = Look.Get(look()); accent = l.A; if (poster != null) glass = Ink.Glass(poster, SW, SH, new Rect((SW - winW) / 2, top, winW, winH), 12 * S); shadow = Ink.Shadow(1204 * S, 91 * S, 26 * S, 50 * S, .5, out reach); foreach (Tile t in tiles) { t.Pic = null; t.Png = null; } foreach (Tile t in tiles) Picture(t);
    }
    void Picture(Tile t) {
        if (t.Pic != null) return; try {
            string f = t.Key != "" ? Icons.LogoPng(look(), t.Key) : null; if (f == null) { string s = t.Id != "" && t.Open.StartsWith("shell:") ? t.Open : t.Exe != "" && File.Exists(t.Exe) ? t.Exe : t.Id != "" ? "shell:AppsFolder\\" + t.Id : t.Open; f = Icons.OwnPng(look(), Icons.Id(s), s); } if (f == null) f = Icons.LogoPng(look(), "doc"); t.Png = f; if (f != null) t.Pic = Ink.Pic(f, (int)Math.Min(256, Math.Ceiling(112 * S)));
        } catch (Exception e) { log("dock logo " + t.Name + ": " + e.Message); }
    }

    // ---- which windows are open, and to which logo they belong
    class Who { public string Id, Exe, Key, Name; public bool Web; } readonly Dictionary<IntPtr, Who> who = new Dictionary<IntPtr, Who>();
    static readonly int me = Process.GetCurrentProcess().Id;
    public static bool Real(IntPtr h) {        // a window he would see on the Windows bar
        if (!N.IsWindowVisible(h)) return false; long ex = N.GetLong(h, -20).ToInt64(); if ((ex & 0x80) != 0 || (ex & 0x08000000) != 0 && (ex & 0x40000) == 0) return false; if (N.GetWindow(h, 4) != IntPtr.Zero && (ex & 0x40000) == 0) return false; if (N.Cloaked(h)) return false; string c = N.Cls(h);
        if (c == "Progman" || c == "WorkerW" || c == "Shell_TrayWnd" || c == "Shell_SecondaryTrayWnd" || c == "Windows.UI.Core.CoreWindow" || c == "XamlExplorerHostIslandWindow" || c == "ForegroundStaging") return false; N.RECT r; N.GetWindowRect(h, out r); return N.IsIconic(h) || r.W > 20 && r.H > 20;
    }
    Who Ask(IntPtr h) {
        Who w; if (!who.TryGetValue(h, out w)) { uint pid = N.Pid(h); w = new Who(); w.Exe = N.Exe(pid); w.Id = Desk.WindowId(h); if (w.Id == "") w.Id = N.Aumid(pid); string e = Path.GetFileName(w.Exe).ToLowerInvariant(); bool br = e == "chrome.exe" || e == "msedge.exe" || e == "brave.exe"; w.Web = br && w.Id != "" && w.Id != "Chrome" && w.Id != "MSEdge" && w.Id != "Microsoft.MicrosoftEdge.Stable_8wekyb3d8bbwe!App" && !Regex.IsMatch(w.Id, "^(Chrome|MSEdge|Brave|Google\\.Chrome)(\\.[A-Za-z0-9]+)?$") || (e == "wscript.exe"); w.Key = e == "applicationframehost.exe" ? "" : Names.ByExe(w.Exe); who[h] = w; }
        if (w.Web || w.Key == "" && w.Name == null) { string t = N.Title(h), k = Names.ByName(t); if (w.Web) w.Key = k; else if (w.Exe.EndsWith("ApplicationFrameHost.exe", StringComparison.OrdinalIgnoreCase)) { w.Key = k; w.Name = t; } } return w;
    }
    static bool Same(Tile t, Who w) { if (t.Id != "" && string.Equals(t.Id, w.Id, StringComparison.OrdinalIgnoreCase)) return true; if (t.Key != "" && t.Key == w.Key) return true; return !w.Web && t.Key == "" && t.Exe != "" && string.Equals(t.Exe, w.Exe, StringComparison.OrdinalIgnoreCase); }
    bool over, full;
    public void Refresh() {
        List<Tile> was = tiles, now = new List<Tile>(); Func<string, int, Tile> fix = delegate(string k, int g) { foreach (Tile t in was) if (t.Group == g && t.Key == k) return t; return new Tile { Key = k, Name = Names.Nice(k), Group = g, Pinned = true }; };
        now.Add(fix("win", 0)); foreach (Tile t in Pins) now.Add(t); Tile fi = fix("files", 3), se = fix("settings", 3), bi = fix("bin", 3); se.Id = "windows.immersivecontrolpanel_cw5n1h2txyewy!microsoft.windows.immersivecontrolpanel"; foreach (Tile t in now) t.Wins = new List<IntPtr>(); fi.Wins = new List<IntPtr>(); se.Wins = new List<IntPtr>(); bi.Wins = new List<IntPtr>(); List<Tile> run = new List<Tile>(); List<Tile> end = new List<Tile> { fi, se, bi };
        over = false; full = false; N.RECT box = Bar(); List<IntPtr> live = new List<IntPtr>(); IntPtr front = N.GetForegroundWindow();
        N.EnumWindows(delegate(IntPtr h, IntPtr l) {
            try {
                if (!Real(h)) return true; uint pid = N.Pid(h); if (!N.IsIconic(h) && N.OnPrimary(h)) { N.RECT r = N.Frame(h); if (r.L < box.R && r.R > box.L && r.T < box.B && r.B > box.T) over = true; if (h == front && r.L <= 0 && r.T <= 0 && r.R >= SW && r.B >= SH && !N.IsZoomed(h)) full = true; } if (pid == me) return true;
                live.Add(h); Who w = Ask(h); Tile hit = null; foreach (Tile t in now) if (t.Group == 1 && Same(t, w)) { hit = t; break; } if (hit == null) foreach (Tile t in end) if (Same(t, w)) { hit = t; break; }
                if (hit == null) { string id = w.Web && w.Key != "" ? w.Key : w.Id != "" ? w.Id : w.Exe; if (id == "") return true; foreach (Tile t in run) if (t.Open == id) hit = t; if (hit == null) { foreach (Tile t in was) if (t.Group == 2 && t.Open == id) { hit = t; hit.Wins = new List<IntPtr>(); } if (hit == null) hit = new Tile { Group = 2, Open = id, Key = w.Key, Exe = w.Exe, Id = w.Id, Name = NiceName(h, w) }; run.Add(hit); } }
                hit.Wins.Add(h);
            } catch { } return true;
        }, IntPtr.Zero);
        foreach (IntPtr h in new List<IntPtr>(who.Keys)) if (!live.Contains(h)) who.Remove(h); List<Tile> first = new List<Tile>(); foreach (Tile t in was) if (run.Remove(t)) first.Add(t); now.AddRange(first); now.AddRange(run); now.AddRange(end); bool same = now.Count == was.Count; for (int i = 0; same && i < now.Count; i++) same = now[i] == was[i]; tiles = now; foreach (Tile t in tiles) Picture(t); if (!same) { Measure(); if (glass != null && poster != null) glass = Ink.Glass(poster, SW, SH, new Rect((SW - winW) / 2, top, winW, winH), 12 * S); } string d = ""; foreach (Tile t in tiles) d += t.Wins.Count > 0 ? "1" : "0"; if (!same || d != dots) { dots = d; InvalidateVisual(); if (Environment.GetEnvironmentVariable("LOOKS_LOG") == "1") Where(); }
    }
    void Where() { double w, x0; double[] p = Places(out w, out x0); string o = "dock:"; for (int i = 0; i < tiles.Count; i++) o += " " + tiles[i].Name + "@" + (int)((SW - winW) / 2 + (p[i] + tiles[i].Size / 2) * S) + (tiles[i].Wins.Count > 0 ? "*" + tiles[i].Wins.Count : ""); log(o + " | over " + over); }
    string dots = "";
    static string NiceName(IntPtr h, Who w) { string n = Names.Nice(w.Key); if (n != "") return n; if (w.Name != null && w.Name != "") return w.Name; try { string d = FileVersionInfo.GetVersionInfo(w.Exe).FileDescription; if (!string.IsNullOrEmpty(d) && d.Length < 40) return d.Trim(); } catch { } string t = N.Title(h); return t.Length > 0 && t.Length < 40 ? t : Path.GetFileNameWithoutExtension(w.Exe); }
    N.RECT Bar() { N.RECT r = new N.RECT(); double w = Full(66); r.L = (int)(SW / 2 - w * S / 2); r.R = (int)(SW / 2 + w * S / 2); r.T = (int)(SH - 107 * S); r.B = (int)(SH - 16 * S); return r; }

    // ---- the beat, ten times a second: where the mouse is, whether a window stands in the way, whether the Windows bar is up
    void Beat(object s, EventArgs e) {
        try {
            beats++; if (beats % 8 == 0) Refresh(); N.POINT p; N.GetCursorPos(out p); bool edge = p.Y >= SH - 2 && p.X >= 0 && p.X < SW, near = shown && p.Y > SH - (lift + 135) * 1 - 24 * S && p.X > (SW - winW) / 2 && p.X < (SW + winW) / 2; if (edge && !full || near && slide < .5) keep = DateTime.UtcNow.AddMilliseconds(near ? 500 : 1200); if (menu != null) { keep = DateTime.UtcNow.AddMilliseconds(600); if (N.GetForegroundWindow() != under || (GetAsyncKeyState(1) & 0x8001) != 0 && !menu.Inside(p)) CloseMenu(); }
            N.RECT b; IntPtr t = N.FindWindow("Shell_TrayWnd", null); liftWant = 0; bool start = false; if (t != IntPtr.Zero && N.IsWindowVisible(t) && N.GetWindowRect(t, out b) && b.T < SH - 6 && b.B > SH - 8 && b.W > SW / 2) liftWant = SH - b.T; if (lift != liftWant) Animate();
            IntPtr f = N.GetForegroundWindow(); if (N.Cls(f) == "Windows.UI.Core.CoreWindow") { string x = Path.GetFileName(N.Exe(N.Pid(f))).ToLowerInvariant(); start = x == "startmenuexperiencehost.exe" || x == "searchhost.exe" || x == "searchapp.exe" || x == "shellexperiencehost.exe"; }
            bool w = !start && (!over || DateTime.UtcNow < keep); if (w != want) { want = w; Animate(); } if (!double.IsNaN(mouse) && !near && menu == null) { mouse = double.NaN; hover = -1; Animate(); }
        } catch (Exception x) { log("dock: " + x.Message); }
    }
    [DllImport("user32.dll")] static extern short GetAsyncKeyState(int k);
    void Animate() { if (anim) return; anim = true; last = DateTime.UtcNow; CompositionTarget.Rendering += Step; } void Stop() { if (!anim) return; anim = false; CompositionTarget.Rendering -= Step; } DateTime last;
    void Step(object o, EventArgs e) {        // moves everything a little closer to where it should be; stops as soon as it is there
        DateTime n = DateTime.UtcNow; double dt = Math.Min(.05, (n - last).TotalSeconds), q = 1 - Math.Exp(-dt / .045); last = n; bool busy = false; Waves(); foreach (Tile t in tiles) { if (Math.Abs(t.Size - t.Want) > .15) { t.Size += (t.Want - t.Size) * q; busy = true; } else t.Size = t.Want; }
        double g = want ? 0 : 1; if (Math.Abs(slide - g) > .004) { slide += (g - slide) * (1 - Math.Exp(-dt / .07)); busy = true; } else slide = g; if (lift != liftWant) { int d = liftWant - lift, m = (int)(d * q); lift += m == 0 ? Math.Sign(d) : m; busy = true; }
        bool s = slide < 1; if (s != shown) { shown = s; N.ShowWindow(src.Handle, s ? 8 : 0); if (s) N.SetWindowPos(src.Handle, new IntPtr(-1), 0, 0, 0, 0, 0x13); } InvalidateVisual(); if (!busy) Stop();
    }

    // ---- the picture, in design units (a screen 1080 high)
    double Full(double size) { double w = 24, prev = -1; foreach (Tile t in tiles) { w += (size > 0 ? size : t.Size); if (prev >= 0) w += Gap((int)prev, t.Group); prev = t.Group; } return w; }
    static double Gap(int a, int b) { return a == 0 && b != 0 || a != 3 && b == 3 ? 23 : 6; }
    double[] Places(out double width, out double x0) { width = Full(0); double x = x0 = winW / S / 2 - width / 2; x += 12; double[] o = new double[tiles.Count]; for (int i = 0; i < tiles.Count; i++) { if (i > 0) x += Gap(tiles[i - 1].Group, tiles[i].Group); o[i] = x; x += tiles[i].Size; } return o; }
    void Waves() { double w, x0; double[] p = Places(out w, out x0); for (int i = 0; i < tiles.Count; i++) { double q = double.IsNaN(mouse) ? 9 : Math.Abs(p[i] + tiles[i].Size / 2 - mouse) / 66, c = Math.Cos(q / 2.6 * Math.PI / 2); tiles[i].Want = q < 2.6 ? 66 * (1 + .62 * c * c) : 66; } }
    protected override void OnRender(DrawingContext d) {
        if (tiles.Count == 0 || src == null) return; double k = S / dpi, H = winH / S, W = winW / S, width, x0; double[] at = Places(out width, out x0); double tall = 66; foreach (Tile t in tiles) tall = Math.Max(tall, t.Size); double off = lift / S + (lift > 0 ? -4 : 0), bot = H - 16 - off + slide * (130 + off), h = tall + 25, y0 = bot - h; Rect r = new Rect(x0, y0, width, h); Look l = Look.Get(look());
        d.PushTransform(new ScaleTransform(k, k)); d.PushOpacity(1 - slide * .6); Geometry shape = new RectangleGeometry(r, 26, 26);
        if (shadow != null) { double e = reach / S; d.PushClip(new CombinedGeometry(GeometryCombineMode.Exclude, new RectangleGeometry(new Rect(0, 0, W, H)), shape)); d.DrawImage(shadow, new Rect(r.X - e, r.Y - e + 18, r.Width + 2 * e, r.Height + 2 * e)); d.Pop(); }
        d.PushClip(shape); if (glass != null) d.DrawImage(glass, new Rect(0, 0, W, H)); d.DrawRectangle(Ink.Br(Color.FromArgb((byte)(glass != null ? 117 : 225), 20, 20, 26)), null, r); d.Pop();
        d.DrawRoundedRectangle(null, new Pen(Ink.White(.14), 1), new Rect(r.X + .5, r.Y + .5, r.Width - 1, r.Height - 1), 25.5, 25.5); d.PushClip(new CombinedGeometry(GeometryCombineMode.Exclude, shape, new RectangleGeometry(new Rect(r.X, r.Y + 1, r.Width, r.Height), 26, 26))); d.DrawRectangle(Ink.White(.22), null, r); d.Pop();
        for (int i = 0; i < tiles.Count; i++) {
            Tile t = tiles[i]; if (i > 0 && Gap(tiles[i - 1].Group, t.Group) > 6) d.DrawRectangle(Ink.White(.2), null, new Rect(at[i] - 12, y0 + h / 2 - 24, 1, 48)); double y = bot - 16 - t.Size; if (t.Pic != null) d.DrawImage(t.Pic, new Rect(at[i], y, t.Size, t.Size));
            if (t.Wins.Count > 0) { Point c = new Point(at[i] + t.Size / 2, bot - 16 + 5.5); foreach (double[] g in new[] { new[] { 8, .06 }, new[] { 6, .10 }, new[] { 4.2, .18 } }) d.DrawEllipse(Ink.Br(Color.FromArgb((byte)(g[1] * 255), accent.R, accent.G, accent.B)), null, c, g[0], g[0]); d.DrawEllipse(Ink.Br(accent), null, c, 2.5, 2.5); }
        }
        if (hover >= 0 && hover < tiles.Count && menu == null && slide < .3) { Tile t = tiles[hover]; double w = Ink.Wide("Inter 500", t.Name, 15) + 28, cx = Math.Max(w / 2 + 4, Math.Min(W - w / 2 - 4, at[hover] + t.Size / 2)), y = bot - 16 - t.Size - 9 - 44; Rect b = new Rect(cx - w / 2, y, w, 34); d.DrawRoundedRectangle(Ink.Br(Color.FromArgb(235, 22, 22, 28)), new Pen(Ink.White(.16), 1), b, 11, 11); Ink.Text(d, "Inter 500", t.Name, b.X + 14, b.Y + 22.3, 15, Brushes.White); }
        d.Pop(); d.Pop();
    }
    protected override HitTestResult HitTestCore(PointHitTestParameters p) { return new PointHitTestResult(this, p.HitPoint); }

    // ---- mouse
    int Under(Point m, out double x) { x = m.X * dpi / S; double y = m.Y * dpi / S, w, x0; double[] p = Places(out w, out x0); double bot = winH / S - 16 - lift / S; if (y < bot - 125) return -1; for (int i = 0; i < tiles.Count; i++) if (x >= p[i] - 3 && x < p[i] + tiles[i].Size + 3) return i; return -1; }
    protected override void OnMouseMove(MouseEventArgs e) { double x; int h = Under(e.GetPosition(this), out x); mouse = x; if (h != hover) hover = h; Animate(); }
    protected override void OnMouseLeave(MouseEventArgs e) { if (menu != null) return; mouse = double.NaN; hover = -1; Animate(); }
    protected override void OnMouseLeftButtonUp(MouseButtonEventArgs e) { double x; int h = Under(e.GetPosition(this), out x); if (menu != null) { CloseMenu(); return; } if (h >= 0) Click(tiles[h]); }
    protected override void OnMouseRightButtonUp(MouseButtonEventArgs e) { double x; int h = Under(e.GetPosition(this), out x); Menu(h >= 0 ? tiles[h] : null, h); }
    public static void Run(string what) { try { if (what.StartsWith("shell:", StringComparison.OrdinalIgnoreCase)) Process.Start("explorer.exe", what); else Process.Start(new ProcessStartInfo(what) { UseShellExecute = true }); } catch { } }
    void Click(Tile t) {
        try {
            if (t.Key == "win" && t.Group == 0) { N.keybd_event(0x5B, 0, 0, IntPtr.Zero); N.keybd_event(0x5B, 0, 2, IntPtr.Zero); return; } Refresh(); List<IntPtr> w = t.Wins;
            if (w.Count == 0) { if (t.Group == 3) Run(t.Key == "files" ? "explorer.exe" : t.Key == "settings" ? "ms-settings:" : "shell:RecycleBinFolder"); else Run(t.Open); return; }
            IntPtr f = N.GetAncestor(N.GetForegroundWindow(), 3); int i = w.IndexOf(f); if (i < 0) i = w.IndexOf(N.GetForegroundWindow()); if (i >= 0 && N.IsIconic(w[i])) i = -1; if (i >= 0 && w.Count == 1) { N.ShowWindowAsync(w[0], 6); return; } IntPtr h = i >= 0 ? w[w.Count - 1] : w[0]; if (N.IsIconic(h)) N.ShowWindowAsync(h, 9); if (!N.SetForegroundWindow(h)) N.SwitchToThisWindow(h, true); if (Environment.GetEnvironmentVariable("LOOKS_LOG") == "1") log("dock click " + t.Name + " " + w.Count + " windows");
        } catch (Exception e) { log("dock click: " + e.Message); }
    }

    // ---- right click
    class Popup { public HwndSource S; public N.RECT R; public bool Inside(N.POINT p) { N.GetWindowRect(S.Handle, out R); return p.X >= R.L && p.X < R.R && p.Y >= R.T && p.Y < R.B; } }
    void CloseMenu() { if (menu == null) return; Popup m = menu; menu = null; m.S.RootVisual = null; m.S.Dispose(); mouse = double.NaN; hover = -1; Animate(); }
    void Menu(Tile t, int at) {
        CloseMenu(); List<KeyValuePair<string, Action>> o = new List<KeyValuePair<string, Action>>(); Action<string, Action> add = delegate(string s, Action a) { o.Add(new KeyValuePair<string, Action>(s, a)); };
        if (t != null && t.Group == 1) { int i = Pins.IndexOf(t); if (i > 0) add("Move left", delegate { Pins.RemoveAt(i); Pins.Insert(i - 1, t); Kept(); }); if (i >= 0 && i < Pins.Count - 1) add("Move right", delegate { Pins.RemoveAt(i); Pins.Insert(i + 1, t); Kept(); }); add("Unpin", delegate { Pins.Remove(t); t.Pinned = false; Kept(); }); }
        if (t != null && t.Group == 2) add("Pin", delegate { Tile p = new Tile { Key = t.Key, Name = t.Name, Exe = t.Exe, Id = t.Id, Group = 1, Pinned = true, Open = t.Id.IndexOf('!') > 0 ? "shell:AppsFolder\\" + t.Id : t.Exe }; Pins.Add(p); Kept(); });
        if (t != null && t.Group > 0 && t.Wins.Count > 0 && t.Key != "ninja" && t.Key != "start" && t.Key != "stop") add(t.Wins.Count > 1 ? "Close all " + t.Wins.Count + " windows" : "Close", delegate { foreach (IntPtr h in t.Wins) N.PostMessage(h, 0x10, IntPtr.Zero, IntPtr.Zero); });
        add("Change the look", delegate { if (OpenLooks != null) OpenLooks(); });
        StackPanel p2 = new StackPanel { Margin = new Thickness(6) }; if (t != null) p2.Children.Add(new TextBlock { Text = t.Name, Foreground = Ink.White(.6), FontFamily = Ink.Family("Inter 500"), FontSize = 13, Margin = new Thickness(14, 7, 14, 5) });
        foreach (KeyValuePair<string, Action> a in o) { Action run = a.Value; Border b = new Border { CornerRadius = new CornerRadius(8), Padding = new Thickness(14, 8, 14, 9), Background = Brushes.Transparent, Child = new TextBlock { Text = a.Key, Foreground = Brushes.White, FontFamily = Ink.Family("Inter 400"), FontSize = 15 } }; b.MouseEnter += delegate { b.Background = Ink.White(.12); }; b.MouseLeave += delegate { b.Background = Brushes.Transparent; }; b.MouseLeftButtonUp += delegate { Dispatcher.BeginInvoke((Action)delegate { CloseMenu(); run(); Refresh(); InvalidateVisual(); }); }; p2.Children.Add(b); }
        Border box = new Border { CornerRadius = new CornerRadius(14), Background = Ink.Br(Color.FromArgb(248, 22, 22, 28)), BorderBrush = Ink.White(.16), BorderThickness = new Thickness(1), Child = p2, MinWidth = 190 }; double k = S / dpi; box.LayoutTransform = new ScaleTransform(k, k); box.Measure(new Size(2000, 2000)); int w = (int)Math.Ceiling(box.DesiredSize.Width * dpi), h0 = (int)Math.Ceiling(box.DesiredSize.Height * dpi);
        double wd, x0; double[] pl = Places(out wd, out x0); double cx = at >= 0 ? pl[at] + tiles[at].Size / 2 : winW / S / 2; int x = (int)((SW - winW) / 2 + cx * S - w / 2), y = (int)(SH - lift - (16 + 16 + (at >= 0 ? tiles[at].Size : 66) + 18) * S - h0);
        HwndSourceParameters q = new HwndSourceParameters("Olympus Looks menu"); q.UsesPerPixelOpacity = true; q.WindowStyle = unchecked((int)0x80000000); q.ExtendedWindowStyle = 0x08000000 | 0x80 | 0x8 | 0x80000; q.SetPosition(Math.Max(4, Math.Min(SW - w - 4, x)), Math.Max(4, y)); q.SetSize(w, h0); Popup m = new Popup { S = new HwndSource(q) }; m.S.RootVisual = box; m.S.AddHook(Hook); menu = m; under = N.GetForegroundWindow(); GetAsyncKeyState(1); N.ShowWindow(m.S.Handle, 8); hover = -1; InvalidateVisual();
    }
    void Kept() { if (Changed != null) Changed(); Refresh(); }
}
