// Olympus Looks: the five looks on his PC (scripts/looks/win in the repository; go.ps1 installs it). One small program, built on the PC by Windows itself.
//   (nothing)            runs the desktop: film, clock and cards, dock. Starts at sign-in
//   --install <look>     dresses Windows (Desk.cs), then starts the desktop     --show  opens the switcher     --quit  ends it     --undo  the old desktop back
//   --look <id>, --set <widgets|moving|dock> <on|off>   tells the running copy to change
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.Versioning;
using System.Text;
using System.Threading;
using System.Windows;
using System.Windows.Interop;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Dict = System.Collections.Generic.Dictionary<string, object>;
[assembly: AssemblyTitle("Olympus Looks")]
[assembly: AssemblyProduct("Olympus Looks")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: TargetFramework(".NETFramework,Version=v4.8", FrameworkDisplayName = ".NET Framework 4.8")]

class Settings {
    readonly string file; public string Look = "blackout"; public bool Widgets = true, Moving = true, Dock = true; public List<Tile> Pins; public bool Fresh = true;
    public Settings(string dir) { file = Path.Combine(dir, "settings.json"); try { object j = Json.Read(File.ReadAllText(file, Encoding.UTF8)); Look = global::Look.Get(Json.S(j, "look")).Id; Widgets = !Equals(Json.Get(j, "widgets"), false); Moving = !Equals(Json.Get(j, "moving"), false); Dock = !Equals(Json.Get(j, "dock"), false); if (Json.Get(j, "pins") is List<object>) { Pins = new List<Tile>(); foreach (object o in Json.L(j, "pins")) Pins.Add(Tile.Load(o)); } Fresh = false; } catch { } }
    public void Save() { List<object> p = null; if (Pins != null) { p = new List<object>(); foreach (Tile t in Pins) p.Add(t.Save()); } try { File.WriteAllText(file, Json.Write(new Dict { { "look", Look }, { "widgets", Widgets }, { "moving", Moving }, { "dock", Dock }, { "pins", p } }), Encoding.UTF8); } catch { } }
}

static class App {
    static string dir, files; static uint Cmd;
    static void Log(string s) { try { string f = Path.Combine(dir, "log.txt"); FileInfo i = new FileInfo(f); if (i.Exists && i.Length > 400000) { string o = Path.Combine(dir, "log_old.txt"); File.Delete(o); File.Move(f, o); } File.AppendAllText(f, DateTime.Now.ToString("MM-dd HH:mm:ss.fff ") + s + "\r\n"); } catch { } }
    static void Tell(int what) { IntPtr h = N.FindWindow(null, "OlympusLooksMain"); if (h != IntPtr.Zero) N.PostMessage(h, Cmd, new IntPtr(what), IntPtr.Zero); }
    static bool Running { get { return N.FindWindow(null, "OlympusLooksMain") != IntPtr.Zero; } }
    static void WaitGone() { for (int i = 0; i < 60 && Running; i++) Thread.Sleep(100); }
    static string Exe { get { return Path.Combine(dir, "OlympusLooks.exe"); } }

    [STAThread] static int Main(string[] a) {
        dir = AppDomain.CurrentDomain.BaseDirectory; files = Path.Combine(dir, "files"); Ink.FontDir = Path.Combine(files, "fonts"); Icons.Dir = dir; Icons.DeskPx = Math.Max(48, Math.Min(200, (int)Math.Round(78 * N.Screen().H / 1080.0))); int px; if (int.TryParse(Environment.GetEnvironmentVariable("LOOKS_PX"), out px) && px >= 32 && px <= 200) Icons.DeskPx = px; Cmd = N.RegisterWindowMessage("OlympusLooksCmd"); string how = a.Length > 0 ? a[0] : ""; AppDomain.CurrentDomain.UnhandledException += delegate(object o, UnhandledExceptionEventArgs e) { Log("STOPPED: " + e.ExceptionObject); };
        try {
            if (how == "--quit") { Tell(2); WaitGone(); return 0; }
            if (how == "--undo") { if (Running) { Tell(3); return 0; } new Desk(dir, Log).Undo(); return 0; }
            if (how == "--look" && Running) { for (int i = 0; i < Look.All.Length; i++) if (Look.All[i].Id == a[1]) Tell(10 + i); return 0; }
            if (how == "--set" && Running) { int k = Array.IndexOf(new[] { "widgets", "moving", "dock" }, a[1]); Tell(20 + k * 2 + (a[2] == "on" ? 1 : 0)); return 0; }
            if (how == "--install") return Install(a.Length > 1 ? a[1] : "blackout");
            bool mine; using (Mutex m = new Mutex(true, "Local\\OlympusLooks", out mine)) { if (!mine) { if (how == "--show") Tell(1); return 0; } Desktop d = new Desktop(dir, Log); if (how == "--show") d.Later(d.ShowPicker); d.Run(); GC.KeepAlive(m); }
            if (Relaunch) Process.Start(Exe); return 0;
        } catch (Exception e) { Log("STOPPED: " + e); return 1; }
    }
    public static bool Relaunch;
    static int Install(string first) {
        StringBuilder said = new StringBuilder(); Action<string> say = delegate(string s) { said.Append(s).Append("\r\n"); Log(s); }; int r = 0;
        try { Tell(2); WaitGone(); Settings s = new Settings(dir); if (s.Fresh) { s.Look = Look.Get(first).Id; s.Save(); } Desk d = new Desk(dir, Log); d.Install(s.Look, s.Dock, say); if (s.Pins == null) { s.Pins = Found.Pins(d); s.Save(); } say("The dock has " + s.Pins.Count + " of your apps"); Process.Start(Exe); for (int i = 0; i < 100 && !Running; i++) Thread.Sleep(100); say(Running ? "Your new desktop is on: " + Look.Get(s.Look).Name : "The desktop did not start. Send Claude a photo of this."); } catch (Exception e) { Log("install: " + e); say("Something went wrong: " + e.Message); r = 1; }
        File.WriteAllText(Path.Combine(dir, "said.txt"), said.ToString(), Encoding.UTF8); return r;
    }
}

class Desktop {
    readonly string dir, files; readonly Action<string> log; readonly Settings set; readonly Desk desk; readonly Facts facts; Scene scene; Film film; Dock dock; Picker picker; Look look; BitmapSource poster; HwndSource main; DispatcherTimer tick; int n; bool locked, screenOff, covered, rolling, busy; int calm; readonly Dispatcher ui = Dispatcher.CurrentDispatcher; uint cmd, bar; DateTime rebuild = DateTime.MaxValue; FileSystemWatcher w1, w2; DateTime fresh = DateTime.MaxValue, tidy = DateTime.MaxValue, again = DateTime.MaxValue; string wantIcons = "";
    public Desktop(string dir, Action<string> log) { this.dir = dir; this.log = log; files = Path.Combine(dir, "files"); set = new Settings(dir); desk = new Desk(dir, log); facts = new Facts(dir); facts.Changed += delegate { Draw(); }; look = Look.Get(set.Look); }
    public void Later(Action a) { ui.BeginInvoke(a, DispatcherPriority.Background); }
    [DllImport("wtsapi32.dll")] static extern bool WTSRegisterSessionNotification(IntPtr h, int f);

    public void Run() {
        cmd = N.RegisterWindowMessage("OlympusLooksCmd"); bar = N.RegisterWindowMessage("TaskbarCreated"); HwndSourceParameters p = new HwndSourceParameters("OlympusLooksMain"); p.WindowStyle = unchecked((int)0x80000000); p.ExtendedWindowStyle = 0x80; p.SetPosition(-5000, -5000); p.SetSize(1, 1); main = new HwndSource(p); main.AddHook(Hook); N.RegisterHotKey(main.Handle, 1, 0x4003, 0x4C); WTSRegisterSessionNotification(main.Handle, 0); Guid g = new Guid("6fe69556-704a-47a0-8f24-c28d936fda47"); N.RegisterPowerSettingNotification(main.Handle, ref g, 0);
        poster = Poster(); Build(); if (set.Pins == null) { set.Pins = Found.Pins(desk); set.Save(); } dock = new Dock(dir, delegate { return look.Id; }, log); dock.Pins = set.Pins; dock.OpenLooks = ShowPicker; dock.Changed = delegate { set.Pins = dock.Pins; set.Save(); }; dock.Dress(poster); if (set.Dock) dock.Open(); Watch();
        tick = new DispatcherTimer(DispatcherPriority.Background); tick.Interval = TimeSpan.FromSeconds(1); tick.Tick += delegate { try { Tick(); } catch (Exception e) { log("tick: " + e.Message); } }; tick.Start(); Side(desk.Notice); Dispatcher.Run();
    }
    void End() { tick.Stop(); if (picker != null) picker.Close(); dock.Close(); if (film != null) { film.Stop(); film = null; } scene.Close(); main.Dispose(); }
    BitmapSource Poster() { string f = Path.Combine(files, look.Id + ".jpg"); N.RECT s = N.Screen(); return Ink.Pic(f, Math.Min(s.W, 1920)); }
    void Build() {
        if (film != null) { film.Stop(); film = null; } if (scene == null) scene = new Scene(log); if (!scene.Open()) { log("the desktop is not ready yet"); rebuild = DateTime.UtcNow.AddSeconds(3); return; } rebuild = DateTime.MaxValue; Roll();
    }
    string FilmFile() { foreach (string z in scene.W > 2000 || scene.H > 1250 ? new[] { "-2880", "-1920", "" } : new[] { "-1920", "", "-2880" }) { string f = Path.Combine(files, look.Id + z + ".mp4"); if (File.Exists(f)) return f; } return null; }        // the film that fits the screen
    void Roll() {          // a film for this look, or the still picture when there is none
        tidy = DateTime.UtcNow.AddSeconds(9); again = DateTime.UtcNow.AddSeconds(4.5); if (film != null) { film.Stop(); film = null; } rolling = false; Draw(); scene.ShowFilm(false); string f = FilmFile(); if (!set.Moving || f == null || scene.FilmWin == IntPtr.Zero) return; Film me = film = new Film(scene.FilmWin, scene.W, scene.H, f, log); Scene sc = scene; me.Started += delegate { ui.BeginInvoke((Action)delegate { if (film == me) { sc.ShowFilm(true); rolling = true; Draw(); } }); }; me.Start(); me.Play(May());
    }
    void Draw() { if (scene == null || scene.LayerWin == IntPtr.Zero) return; facts.Work(DateTime.UtcNow); scene.Draw(look, facts, poster, files, set.Widgets, !rolling, desk.Edge, DateTime.Now); if (scene.Failed && Scene.How != "old") { log("the other way to draw"); Scene.How = "old"; scene.Failed = false; rebuild = DateTime.UtcNow; } }
    bool May() { N.POWER p; bool low = N.GetSystemPowerStatus(out p) && p.ac == 0 && (p.life <= 20 || p.saver == 1); return !covered && !locked && !screenOff && !low; }

    void Tick() {
        n++; if (DateTime.UtcNow >= rebuild) { Build(); return; } N.RECT s = N.Screen();
        if (scene.FilmWin != IntPtr.Zero && (!scene.Alive || s.W != scene.W || s.H != scene.H) && rebuild == DateTime.MaxValue) { log(scene.Alive ? "the screen changed to " + s.W + "x" + s.H : "the desktop started again"); poster = Poster(); rebuild = DateTime.UtcNow.AddSeconds(scene.Alive ? 1 : 2); if (film != null) { film.Stop(); film = null; } dock.Measure(); dock.Dress(poster); calm = 0; if (scene.Alive) { Icons.DeskPx = Math.Max(48, Math.Min(200, (int)Math.Round(78 * s.H / 1080.0))); busy = true; Side(delegate { try { Thread.Sleep(2500); lock (one) { desk.Wall(Path.Combine(files, look.Id + ".jpg")); desk.Return(); desk.Notice(); } } finally { busy = false; } }); } return; }
        covered = Covered(s); if (film != null) film.Play(May()); scene.KeepOrder(); Draw(); if (n % 900 == 3) facts.Online(); calm++; if (calm % 60 == 20 && !busy && !covered && !locked && !screenOff) Side(delegate { lock (one) if (!busy && calm >= 20) desk.Notice(); }); if (set.Dock && n % 20 == 0 && dock.On && !Desk.BarHides && n < 200) desk.Bar(true);
        if (DateTime.UtcNow >= fresh) { fresh = DateTime.MaxValue; Side(delegate { int l; lock (one) desk.Logos(look.Id, out l); }); } if (DateTime.UtcNow >= again) { again = DateTime.MaxValue; Side(delegate { lock (one) desk.Again(); }); } if (DateTime.UtcNow >= tidy || n % 1800 == 0) { tidy = DateTime.MaxValue; GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect(); N.EmptyWorkingSet(Process.GetCurrentProcess().Handle); if (film != null) log("film: " + film.Shown + " pictures, longest wait " + film.WorstMs.ToString("0") + " ms, late " + film.Late + ", out of order " + film.Back + ", at the loop " + film.WorstLoopMs.ToString("0") + " ms"); }
    }
    bool Covered(N.RECT s) {       // one window over the whole main screen: nobody sees the film, so it stops
        bool c = false; N.POINT o = new N.POINT(); N.MONINFO m = new N.MONINFO(); m.size = Marshal.SizeOf(typeof(N.MONINFO)); N.GetMonitorInfo(N.MonitorFromPoint(o, 1), ref m); N.RECT w = m.work;
        N.EnumWindows(delegate(IntPtr h, IntPtr l) { if (!N.IsWindowVisible(h) || N.IsIconic(h)) return true; long ex = N.GetLong(h, -20).ToInt64(); if ((ex & 0x20) != 0 || (ex & 0x08000080) != 0) return true; string k = N.Cls(h); if (k == "Progman" || k == "WorkerW" || k == "Shell_TrayWnd" || k == "Windows.UI.Core.CoreWindow" || k == "ForegroundStaging") return true; N.RECT r = N.Frame(h); if (r.L <= w.L + 2 && r.T <= w.T + 2 && r.R >= w.R - 2 && r.B >= w.B - 2 && !N.Cloaked(h)) { c = true; return false; } return true; }, IntPtr.Zero); return c;
    }

    IntPtr Hook(IntPtr h, int m, IntPtr w, IntPtr l, ref bool done) {
        if (m == cmd) { int c = w.ToInt32(); if (c == 1) Later(ShowPicker); else if (c == 2) Later(delegate { End(); ui.InvokeShutdown(); }); else if (c == 3) Later(Undo); else if (c >= 10 && c < 15) Later(delegate { Pick(Look.All[c - 10].Id); }); else if (c >= 20 && c < 26) Later(delegate { Flip(new[] { "widgets", "moving", "dock" }[(c - 20) / 2], (c & 1) == 1); }); done = true; }
        else if (m == bar) { log("Explorer started again"); rebuild = DateTime.UtcNow.AddSeconds(2); calm = 0; busy = true; Side(delegate { try { Thread.Sleep(5000); lock (one) desk.Return(); } finally { busy = false; } }); } else if (m == 0x312) ShowPicker(); else if (m == 0x2B1) { if (w.ToInt32() == 7) locked = true; else if (w.ToInt32() == 8) locked = false; if (film != null) film.Play(May()); }
        else if (m == 0x218) { if (w.ToInt32() == 0x8013 && l != IntPtr.Zero) { screenOff = Marshal.ReadInt32(l, 20) == 0; if (film != null) film.Play(May()); } else if (w.ToInt32() == 4) { if (film != null) film.Play(false); } else if (w.ToInt32() == 0x12 || w.ToInt32() == 7) { screenOff = false; log("awake"); rebuild = DateTime.UtcNow.AddSeconds(2); } } return IntPtr.Zero;
    }
    public void ShowPicker() { if (picker != null) { if (picker.WindowState == WindowState.Minimized) picker.WindowState = WindowState.Normal; picker.Activate(); return; } picker = new Picker(files, set, Pick, Flip, Undo); picker.Closed += delegate { picker = null; GC.Collect(); }; picker.Show(); picker.Activate(); N.SetForegroundWindow(new WindowInteropHelper(picker).Handle); }
    void Side(Action a) { Thread t = new Thread(delegate() { try { a(); } catch (Exception e) { log("side: " + e.Message); } }); t.SetApartmentState(ApartmentState.STA); t.IsBackground = true; t.Name = "side"; t.Start(); }
    readonly object one = new object();
    public void Pick(string id) {
        if (id == look.Id) return; Stopwatch w = Stopwatch.StartNew(); set.Look = id; set.Save(); look = Look.Get(id); poster = Poster(); if (film != null) { film.Stop(); film = null; } Roll(); dock.Dress(poster); if (picker != null) picker.Paint(); log("look " + id + ": desktop and dock after " + w.ElapsedMilliseconds + " ms"); wantIcons = id;
        Side(delegate { lock (one) { if (wantIcons != id) return; desk.Change(id); log("look " + id + ": logos after " + w.ElapsedMilliseconds + " ms"); } });
    }
    void Flip(string what, bool on) { if (what == "widgets") { set.Widgets = on; Draw(); } else if (what == "moving") { set.Moving = on; Roll(); } else { set.Dock = on; if (on) dock.Open(); else dock.Close(); desk.Bar(on); if (on) dock.Dress(poster); } set.Save(); if (picker != null) picker.Paint(); }
    void Undo() {
        log("the old desktop comes back"); if (w1 != null) w1.Dispose(); if (w2 != null) w2.Dispose(); tick.Stop(); dock.Close(); if (film != null) { film.Stop(); film = null; } scene.Close(); ManualResetEvent ok = new ManualResetEvent(false); Side(delegate { try { lock (one) desk.Undo(); } finally { ok.Set(); ui.BeginInvoke((Action)delegate { if (picker != null) picker.Close(); ui.InvokeShutdown(); }); } });
    }
    void Watch() { Func<string, FileSystemWatcher> go = delegate(string d) { try { FileSystemWatcher w = new FileSystemWatcher(d); w.NotifyFilter = NotifyFilters.FileName; FileSystemEventHandler f = delegate(object o, FileSystemEventArgs e) { string x = Path.GetExtension(e.Name).ToLowerInvariant(); if (x == ".lnk" || x == ".url") fresh = DateTime.UtcNow.AddSeconds(4); }; w.Created += f; w.Renamed += delegate(object o, RenamedEventArgs e) { f(o, e); }; w.EnableRaisingEvents = true; return w; } catch { return null; } }; w1 = go(desk.MyDesk); w2 = go(desk.AllDesk); }
}
