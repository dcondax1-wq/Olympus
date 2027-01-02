// Everything that changes his Windows: logos on his shortcuts, folders and the Recycle Bin, wallpaper, dark mode, the size and place of the icons, the bar that hides itself.
// Rule: first save how it was (state.json + backup folder), then change. Undo() puts all of it back, to the day before the December set when that one was there.
// Never touched: the bot's folder, NinjaTrader's files, any shortcut's goal. Shared shortcuts and the little arrows need one Windows Yes (yes.ps1).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using Microsoft.Win32;
using Dict = System.Collections.Generic.Dictionary<string, object>;

class Desk {
    readonly string dir, bak, file; readonly Action<string> log; Dict S; readonly string old;
    public readonly string MyDesk = Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), AllDesk = Environment.GetFolderPath(Environment.SpecialFolder.CommonDesktopDirectory);
    public static readonly string Pins = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Microsoft\\Internet Explorer\\Quick Launch\\User Pinned\\TaskBar");
    string StartUp { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Startup), "Olympus Looks.lnk"); } }
    string Menu { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Olympus Looks.lnk"); } }
    public Desk(string dir, Action<string> log) {
        this.dir = dir; this.log = log; bak = Path.Combine(dir, "backup"); file = Path.Combine(dir, "state.json"); old = Path.Combine(Path.GetDirectoryName(dir.TrimEnd('\\')), "desk");
        try { S = Json.Read(File.ReadAllText(file, Encoding.UTF8)) as Dict; } catch { } if (S == null) S = new Dict(); foreach (string k in new[] { "links", "regs", "moves", "folders", "granted" }) if (!(Json.Get(S, k) is List<object>)) S[k] = new List<object>();
    }
    public bool Installed { get { return Json.Get(S, "on") is bool; } }
    List<object> L(string k) { return (List<object>)S[k]; }
    void Save() { string t = file + ".new"; File.WriteAllText(t, Json.Write(S), Encoding.UTF8); if (File.Exists(file)) File.Delete(file); File.Move(t, file); }

    // ---- the December set: take over what it saved, so "the old desktop" is the one from before it
    void TakeOver() {
        if (Json.Get(S, "december") != null) return; S["december"] = false; string f = Path.Combine(old, "state.json"); if (!File.Exists(f)) { Save(); return; }
        try {
            object j = Json.Read(File.ReadAllText(f, Encoding.UTF8)); foreach (object l in Json.L(j, "links")) { string b = Json.S(l, "bak"), n = Json.S(l, "file"); if (!File.Exists(b)) continue; Directory.CreateDirectory(bak); string to = Path.Combine(bak, Path.GetFileName(b)); File.Copy(b, to, true); L("links").Add(new Dict { { "file", n }, { "bak", to } }); }
            foreach (object r in Json.L(j, "regs")) L("regs").Add(r); foreach (object m in Json.L(j, "moves")) L("moves").Add(m); string fo = Json.S(j, "folder"); if (fo != "") L("folders").Add(new Dict { { "path", fo }, { "made", true }, { "was", "" } }); S["arrow"] = Json.S(j, "arrow"); S["december"] = true; log("the December set: " + L("links").Count + " shortcuts taken over");
        } catch (Exception e) { log("the December set could not be read: " + e.Message); } Save();
    }
    void StopDecember() {
        foreach (Process p in Process.GetProcessesByName("powershell")) try { string c = CmdLine(p.Id); if (c.IndexOf("\\Olympus\\desk\\widgets.ps1", StringComparison.OrdinalIgnoreCase) >= 0 && c.IndexOf("-File", StringComparison.OrdinalIgnoreCase) >= 0) { p.Kill(); log("the old widgets are off"); } } catch { } finally { p.Dispose(); }
        foreach (string l in new[] { Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Startup), "Olympus widgets.lnk"), Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Old desktop back.lnk") }) try { if (File.Exists(l)) File.Delete(l); } catch { }
    }
    [DllImport("ntdll.dll")] static extern int NtQueryInformationProcess(IntPtr h, int c, IntPtr b, int n, out int got);
    static string CmdLine(int pid) { IntPtr h = N.OpenProcess(0x1000, false, (uint)pid); if (h == IntPtr.Zero) return ""; IntPtr b = Marshal.AllocHGlobal(66000); try { int n; if (NtQueryInformationProcess(h, 60, b, 66000, out n) != 0) return ""; int len = Marshal.ReadInt16(b) & 0xFFFF; return Marshal.PtrToStringUni(Marshal.ReadIntPtr(b, 8), len / 2); } finally { Marshal.FreeHGlobal(b); N.CloseHandle(h); } }

    // ---- registry, saved first
    static RegistryKey Root(string p, out string sub) { int i = p.IndexOf(":\\"); sub = p.Substring(i + 2); return p.StartsWith("HKLM") ? Registry.LocalMachine : Registry.CurrentUser; }
    void Set(string path, string name, object v, RegistryValueKind kind) {
        string sub; RegistryKey root = Root(path, out sub); bool saved = false; foreach (object r in L("regs")) if (Json.S(r, "path") == path && Json.S(r, "name") == name) saved = true;
        using (RegistryKey k = root.CreateSubKey(sub)) { if (!saved) { object o = k.GetValue(name, null, RegistryValueOptions.DoNotExpandEnvironmentNames); string kd = o == null ? kind.ToString() : k.GetValueKind(name).ToString(); L("regs").Add(new Dict { { "path", path }, { "name", name }, { "had", o != null }, { "old", o }, { "kind", kd } }); Save(); } k.SetValue(name, v, kind); }
    }
    void Back(object r) {
        try {
            string sub, name = Json.S(r, "name"); RegistryKey root = Root(Json.S(r, "path"), out sub); object o = Json.Get(r, "old"); RegistryValueKind kd; if (!Enum.TryParse(Json.S(r, "kind"), true, out kd)) kd = RegistryValueKind.String;
            using (RegistryKey k = root.CreateSubKey(sub)) { if (Equals(Json.Get(r, "had"), true)) k.SetValue(name, kd == RegistryValueKind.DWord ? (object)unchecked((int)(long)Convert.ToDouble(o)) : Convert.ToString(o), kd); else k.DeleteValue(name, false); }
        } catch (Exception e) { log("registry: " + e.Message); }
    }

    // ---- shortcuts
    [ComImport, Guid("00021401-0000-0000-C000-000000000046")] class CLink { }
    [ComImport, Guid("000214F9-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface ILink {
        void GetPath([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n, IntPtr f, uint fl); void GetIDList(out IntPtr p); void SetIDList(IntPtr p); void GetDescription([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n); void SetDescription([MarshalAs(UnmanagedType.LPWStr)] string s); void GetWorkingDirectory([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n); void SetWorkingDirectory([MarshalAs(UnmanagedType.LPWStr)] string s);
        void GetArguments([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n); void SetArguments([MarshalAs(UnmanagedType.LPWStr)] string s); void GetHotkey(out short k); void SetHotkey(short k); void GetShowCmd(out int c); void SetShowCmd(int c); void GetIconLocation([Out, MarshalAs(UnmanagedType.LPWStr)] StringBuilder s, int n, out int i); void SetIconLocation([MarshalAs(UnmanagedType.LPWStr)] string s, int i); void SetRelativePath([MarshalAs(UnmanagedType.LPWStr)] string s, uint r); void Resolve(IntPtr h, uint f); void SetPath([MarshalAs(UnmanagedType.LPWStr)] string s);
    }
    [ComImport, Guid("0000010b-0000-0000-C000-000000000046"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IFile { void GetClassID(out Guid g); [PreserveSig] int IsDirty(); void Load([MarshalAs(UnmanagedType.LPWStr)] string f, uint m); void Save([MarshalAs(UnmanagedType.LPWStr)] string f, bool r); void SaveCompleted([MarshalAs(UnmanagedType.LPWStr)] string f); void GetCurFile([MarshalAs(UnmanagedType.LPWStr)] out string f); }
    [ComImport, Guid("886d8eeb-8cf2-4446-8d02-cdba1dbdcf99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IStore { void GetCount(out uint n); void GetAt(uint i, out PKEY k); [PreserveSig] int GetValue(ref PKEY k, out PV v); void SetValue(ref PKEY k, ref PV v); void Commit(); }
    [StructLayout(LayoutKind.Sequential, Pack = 4)] public struct PKEY { public Guid g; public uint id; } [StructLayout(LayoutKind.Sequential)] public struct PV { public ushort vt, a, b, c; public IntPtr p, q; }
    [DllImport("shell32.dll")] static extern int SHGetPropertyStoreForWindow(IntPtr h, ref Guid g, [MarshalAs(UnmanagedType.Interface)] out object o); [DllImport("ole32.dll")] static extern int PropVariantClear(ref PV v); [DllImport("shell32.dll")] static extern uint ILGetSize(IntPtr p);
    static string IdOf(IStore s) { PKEY k = new PKEY(); k.g = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"); k.id = 5; PV v; if (s.GetValue(ref k, out v) < 0) return ""; try { return v.vt == 31 ? Marshal.PtrToStringUni(v.p) ?? "" : ""; } finally { PropVariantClear(ref v); } }
    public static string WindowId(IntPtr h) { object o = null; try { Guid g = typeof(IStore).GUID; if (SHGetPropertyStoreForWindow(h, ref g, out o) < 0) return ""; return IdOf((IStore)o); } catch { return ""; } finally { if (o != null) Marshal.ReleaseComObject(o); } }
    public class Goal { public string Path = "", Args = "", Dir = "", Icon = "", Id = "", Raw = ""; public string All { get { return Path + "|" + Args + "|" + Dir + "|" + Raw + "|" + Id; } } }
    public static Goal Read(string f) {
        object o = new CLink(); try {
            ((IFile)o).Load(f, 0); ILink l = (ILink)o; Goal g = new Goal(); StringBuilder s = new StringBuilder(2048); l.GetPath(s, 2048, IntPtr.Zero, 4); g.Path = Environment.ExpandEnvironmentVariables(s.ToString()); s = new StringBuilder(4096); l.GetArguments(s, 4096); g.Args = s.ToString(); s = new StringBuilder(2048); l.GetWorkingDirectory(s, 2048); g.Dir = s.ToString(); int i; s = new StringBuilder(2048); l.GetIconLocation(s, 2048, out i); g.Icon = s.ToString();
            IntPtr p; l.GetIDList(out p); if (p != IntPtr.Zero) { byte[] b = new byte[ILGetSize(p)]; Marshal.Copy(p, b, 0, b.Length); g.Raw = Convert.ToBase64String(b); Marshal.FreeCoTaskMem(p); } try { g.Id = IdOf((IStore)o); } catch { } return g;
        } finally { Marshal.ReleaseComObject(o); }
    }
    static void PutIcon(string f, string ico) { object o = new CLink(); try { ((IFile)o).Load(f, 2); ((ILink)o).SetIconLocation(ico, 0); ((IFile)o).Save(f, true); } finally { Marshal.ReleaseComObject(o); } }
    public static void MakeLink(string f, string exe, string args, string ico) { object o = new CLink(); try { ILink l = (ILink)o; l.SetPath(exe); l.SetArguments(args); l.SetWorkingDirectory(Path.GetDirectoryName(exe)); if (ico != null) l.SetIconLocation(ico, 0); ((IFile)o).Save(f, true); } finally { Marshal.ReleaseComObject(o); } }
    // a web shortcut: only through Windows' own object does Explorer see the new picture at once (writing the file by hand is not enough)
    [ComImport, Guid("FBF23B40-E3F0-101B-8488-00AA003E56F8")] class CUrl { }
    static void PutUrl(string f, string ico) { object o = new CUrl(); try { ((IFile)o).Load(f, 2); ((ILink)o).SetIconLocation(ico, 0); ((IFile)o).Save(f, true); ((IFile)o).SaveCompleted(f); } finally { Marshal.ReleaseComObject(o); } }
    public void Again() {          // after a full refresh Explorer sometimes draws a web shortcut small, in a frame: the same logo under a second name makes it look once more
        foreach (object l in L("links")) { string f = Json.S(l, "file"); try { if (!f.EndsWith(".url", StringComparison.OrdinalIgnoreCase) || !File.Exists(f)) continue; string a = Line(f, "IconFile="); if (!a.StartsWith(Path.Combine(dir, "ico"), StringComparison.OrdinalIgnoreCase) || !File.Exists(a)) continue; string b = a.EndsWith("~.ico") ? a.Replace("~.ico", ".ico") : a.Replace(".ico", "~.ico"); File.Copy(a, b, true); PutUrl(f, b); } catch (Exception e) { log("web shortcut " + Path.GetFileName(f) + ": " + e.Message); } }
    }
    static string Line(string f, string what) { foreach (string t in File.ReadAllLines(f, Encoding.Default)) if (t.StartsWith(what, StringComparison.OrdinalIgnoreCase)) return t.Substring(what.Length).Trim(); return ""; }
    object Saved(string f) { foreach (object l in L("links")) if (string.Equals(Json.S(l, "file"), f, StringComparison.OrdinalIgnoreCase)) return l; return null; }
    static bool IsLink(string f) { string e = Path.GetExtension(f).ToLowerInvariant(); return e == ".lnk" || e == ".url"; }
    // his own picture for it: the key of a ready logo, or "" when its own icon is redrawn
    public static string KeyOf(string f) { string k = Names.ByName(Path.GetFileNameWithoutExtension(f)); if (k == "" && f.EndsWith(".lnk", StringComparison.OrdinalIgnoreCase)) try { k = Names.ByExe(Read(f).Path); if (k == "files" || k == "terminal" || k == "powershell" || k == "python") k = ""; } catch { } return k; }
    // Explorer keeps the picture of a folder or a web shortcut; this names the old picture, so it looks again
    [DllImport("shell32.dll", CharSet = CharSet.Unicode)] static extern IntPtr SHGetFileInfo(string p, uint a, ref SHFI i, int n, uint f); [DllImport("shell32.dll", CharSet = CharSet.Unicode)] static extern void SHUpdateImage(string item, int index, uint flags, int image);
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] struct SHFI { public IntPtr icon; public int index; public uint attr; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string name; [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 80)] public string type; }
    class Shown { SHFI a = new SHFI(), b = new SHFI(); public Shown(string f) { int n = Marshal.SizeOf(typeof(SHFI)); SHGetFileInfo(f, 0, ref a, n, 0x1000); SHGetFileInfo(f, 0, ref b, n, 0x4000); } public void Gone() { if (!string.IsNullOrEmpty(a.name)) SHUpdateImage(a.name, a.index, 0, b.index); } }
    [StructLayout(LayoutKind.Sequential)] struct FCS { public int size; public uint mask; public IntPtr vid, web; public uint nweb; public IntPtr ver, tip; public uint ntip; public IntPtr cls; public uint flags; public IntPtr icon; public uint nicon; public int index; public IntPtr logo; public uint nlogo; }
    [DllImport("shell32.dll", CharSet = CharSet.Unicode)] static extern int SHGetSetFolderCustomSettings(ref FCS f, string path, uint how);
    static bool Wear(string d, string ico) { FCS f = new FCS(); f.size = Marshal.SizeOf(typeof(FCS)); f.mask = 0x10; f.icon = Marshal.StringToHGlobalUni(ico); try { return SHGetSetFolderCustomSettings(ref f, d, 2) >= 0; } finally { Marshal.FreeHGlobal(f.icon); } }
    int Logo(string f, string look) {            // 1 = done, 0 = left alone, -1 = Windows wants a Yes
        try {
            object s = Saved(f); if (s == null) { Directory.CreateDirectory(bak); string b = Path.Combine(bak, Guid.NewGuid().ToString("N") + Path.GetExtension(f)); File.Copy(f, b, true); s = new Dict { { "file", f }, { "bak", b } }; L("links").Add(s); Save(); }
            string orig = Json.S(s, "bak"), key = KeyOf(f), ico = key != "" ? Icons.LogoIco(look, key) : null; if (ico == null) ico = Icons.OwnIco(look, Icons.Id(f), File.Exists(orig) ? orig : f); if (ico == null) return 0;
            if (f.EndsWith(".url", StringComparison.OrdinalIgnoreCase)) {
                string goal = Line(f, "URL="); if (string.Equals(Line(f, "IconFile=").Replace("~.ico", ".ico"), ico, StringComparison.OrdinalIgnoreCase)) return 1;
                try { PutUrl(f, ico); } catch (Exception e) { log("web shortcut " + Path.GetFileName(f) + ": " + e.Message); } if (Line(f, "URL=") != goal || Line(f, "IconFile=") == "") { File.Copy(orig, f, true); log("left alone, its goal would change: " + Path.GetFileName(f)); return 0; }
            } else { string was = Read(f).All; PutIcon(f, ico); if (Read(f).All != was) { File.Copy(orig, f, true); log("left alone, its goal would change: " + Path.GetFileName(f)); return 0; } }
            N.SHChangeNotify(0x2000, 5, f, IntPtr.Zero); return 1;
        } catch (UnauthorizedAccessException) { return -1; } catch (Exception e) { log("logo " + Path.GetFileName(f) + ": " + e.Message); return 0; }
    }
    public int Logos(string look, out int locked) {
        int n = 0; locked = 0; foreach (string d in new[] { MyDesk, AllDesk, Pins }) { if (!Directory.Exists(d)) continue; foreach (string f in Directory.GetFiles(d)) if (IsLink(f)) { int r = Logo(f, look); if (r > 0) n++; else if (r < 0) locked++; } }
        foreach (string d in SafeDirs()) Folder(d, look); string bin = Icons.LogoIco(look, "bin"); if (bin != null) { const string k = "HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\CLSID\\{645FF040-5081-101B-9F08-00AA002F954E}\\DefaultIcon"; foreach (string v in new[] { "", "empty", "full" }) Set(k, v, bin + ",0", RegistryValueKind.ExpandString); N.SHUpdateRecycleBinIcon(); }
        N.SHChangeNotify(0x08000000, 0x1000, IntPtr.Zero, IntPtr.Zero); return n;
    }
    // ---- folders on the desktop (never one that holds the bot, code or NinjaTrader)
    IEnumerable<string> SafeDirs() { List<string> o = new List<string>(); foreach (string d in Directory.GetDirectories(MyDesk)) try { string n = Path.GetFileName(d); if ((File.GetAttributes(d) & FileAttributes.ReparsePoint) != 0 || n.IndexOf("ninja", StringComparison.OrdinalIgnoreCase) >= 0 || Directory.Exists(Path.Combine(d, ".git")) || File.Exists(Path.Combine(d, ".git")) || File.Exists(Path.Combine(d, "server.py")) || Directory.Exists(Path.Combine(d, "engine"))) continue; o.Add(d); } catch { } return o; }
    void Folder(string d, string look) {
        try {
            string ico = Icons.LogoIco(look, "files"), ini = Path.Combine(d, "desktop.ini"); if (ico == null) return; object s = null; foreach (object x in L("folders")) if (string.Equals(Json.S(x, "path"), d, StringComparison.OrdinalIgnoreCase)) s = x; if (s == null) { if (File.Exists(ini)) return; L("folders").Add(new Dict { { "path", d }, { "made", false }, { "was", ((int)File.GetAttributes(d)).ToString() } }); Save(); }
            Shown was0 = new Shown(d); if (File.Exists(ini)) { File.SetAttributes(ini, FileAttributes.Normal); File.Delete(ini); } if (!Wear(d, ico)) File.WriteAllText(ini, "[.ShellClassInfo]\r\nIconResource=" + ico + ",0\r\n", Encoding.Unicode); if (File.Exists(ini)) File.SetAttributes(ini, FileAttributes.Hidden | FileAttributes.System); File.SetAttributes(d, File.GetAttributes(d) | FileAttributes.ReadOnly); was0.Gone(); N.SHChangeNotify(0x0800, 5, d, IntPtr.Zero); N.SHChangeNotify(0x2000, 5, d, IntPtr.Zero);
        } catch (Exception e) { log("folder: " + e.Message); }
    }

    // ---- the one Windows Yes: no little arrows on the logos, and the right to change the shared shortcuts from now on
    const string ArrowKey = "SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Shell Icons";
    bool ArrowGone { get { using (RegistryKey k = Registry.LocalMachine.OpenSubKey(ArrowKey)) { string v = k == null ? null : k.GetValue("29") as string; return v != null && v.IndexOf("Olympus\\looks", StringComparison.OrdinalIgnoreCase) >= 0; } } }
    List<string> Shared() { List<string> o = new List<string>(); foreach (string f in Directory.GetFiles(AllDesk)) if (IsLink(f)) try { using (File.Open(f, FileMode.Open, FileAccess.ReadWrite, FileShare.ReadWrite)) { } } catch { o.Add(f); } return o; }
    public bool AskYes() {
        List<string> sh = Shared(); if (ArrowGone && sh.Count == 0) return true; if (Json.S(S, "arrow") == "") { using (RegistryKey k = Registry.LocalMachine.OpenSubKey(ArrowKey)) S["arrow"] = k == null ? "none" : k.GetValue("29") as string ?? "none"; } foreach (string f in sh) if (!L("granted").Contains(f)) L("granted").Add(f); Save(); return Elevated("-On");
    }
    bool Elevated(string how) {
        string me = System.Security.Principal.WindowsIdentity.GetCurrent().User.Value, ps = Path.Combine(Environment.SystemDirectory, "WindowsPowerShell\\v1.0\\powershell.exe"); File.WriteAllText(Path.Combine(dir, "yes.json"), Json.Write(new Dict { { "sid", me }, { "files", L("granted") }, { "blank", Path.Combine(dir, "ico\\blank.ico") }, { "arrow", Json.S(S, "arrow") }, { "back", hard } }), Encoding.UTF8);
        try { ProcessStartInfo i = new ProcessStartInfo(ps, "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File \"" + Path.Combine(dir, "src\\yes.ps1") + "\" " + how + " -Dir \"" + dir.TrimEnd('\\') + "\""); i.Verb = "runas"; i.UseShellExecute = true; i.WindowStyle = ProcessWindowStyle.Hidden; using (Process p = Process.Start(i)) { if (p == null) return false; p.WaitForExit(120000); return p.HasExited && p.ExitCode == 0; } } catch (Exception e) { log("no Yes from Windows: " + e.Message); return false; }
    }

    // ---- wallpaper: the still picture of the look, so the screen is right even when the program is not running
    string Cut(string jpg) {          // Windows cuts a tall picture higher than the design does, so it gets one that fits exactly
        try { N.RECT r = N.Screen(); string to = Path.Combine(dir, "wall\\" + Path.GetFileNameWithoutExtension(jpg) + "_" + r.W + "x" + r.H + ".jpg"); if (File.Exists(to) && File.GetLastWriteTimeUtc(to) >= File.GetLastWriteTimeUtc(jpg)) return to; Directory.CreateDirectory(Path.GetDirectoryName(to)); Ink.Cover(jpg, r.W, r.H, to); return to; } catch (Exception e) { log("wallpaper cut: " + e.Message); return jpg; }
    }
    public void Wall(string jpg) { jpg = Cut(jpg);
        const string k = "HKCU:\\Control Panel\\Desktop", b = "HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Wallpapers";
        if (Json.Get(S, "wall") == null) { string was = Convert.ToString(Registry.GetValue("HKEY_CURRENT_USER\\Control Panel\\Desktop", "WallPaper", "")), copy = ""; try { string tr = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "Microsoft\\Windows\\Themes\\TranscodedWallpaper"), src = was != "" && File.Exists(was) ? was : File.Exists(tr) && was != "" ? tr : ""; if (src != "") { Directory.CreateDirectory(bak); copy = Path.Combine(bak, "wallpaper" + (src == tr ? ".jpg" : Path.GetExtension(src))); File.Copy(src, copy, true); } } catch (Exception e) { log("old wallpaper: " + e.Message); } S["wall"] = new Dict { { "was", was }, { "copy", copy } }; Save(); }
        Set(k, "WallpaperStyle", "10", RegistryValueKind.String); Set(k, "TileWallpaper", "0", RegistryValueKind.String); Set(b, "BackgroundType", 0, RegistryValueKind.DWord); if (!N.SystemParametersInfo(20, 0, jpg, 3)) log("wallpaper: " + Marshal.GetLastWin32Error());
    }
    public void Dark() { const string p = "HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize"; Set(p, "AppsUseLightTheme", 0, RegistryValueKind.DWord); Set(p, "SystemUsesLightTheme", 0, RegistryValueKind.DWord); IntPtr r; N.SendMessageTimeout(new IntPtr(0xFFFF), 0x1A, IntPtr.Zero, "ImmersiveColorSet", 2, 500, out r); }

    // ---- the Windows bar
    public static bool BarHides { get { N.APPBAR a = new N.APPBAR(); a.size = Marshal.SizeOf(typeof(N.APPBAR)); return (N.SHAppBarMessage(4, ref a).ToInt64() & 1) != 0; } }
    static void BarState(bool hide) { N.APPBAR a = new N.APPBAR(); a.size = Marshal.SizeOf(typeof(N.APPBAR)); a.h = N.FindWindow("Shell_TrayWnd", null); a.l = new IntPtr(hide ? 1 : 0); N.SHAppBarMessage(10, ref a); }
    public void Bar(bool dock) { if (Json.Get(S, "bar") == null) { S["bar"] = BarHides ? "hides" : "stays"; Save(); } bool want = dock || Json.S(S, "bar") == "hides"; if (BarHides != want) BarState(want); }

    // ---- size and place of the icons on the desktop
    [DllImport("ole32.dll")] static extern int CoCreateInstance(ref Guid c, IntPtr o, uint x, ref Guid i, out IntPtr p); [DllImport("ole32.dll")] static extern void CoTaskMemFree(IntPtr p);
    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int FindSW(IntPtr t, IntPtr loc, IntPtr root, int cls, out int h, int opt, out IntPtr d);
    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int Query(IntPtr t, ref Guid s, ref Guid i, out IntPtr p);
    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int OutP(IntPtr t, out IntPtr p); [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int OutI(IntPtr t, out int a); [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int OutII(IntPtr t, out int a, out int b); [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int InII(IntPtr t, int a, int b);
    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int IdxP(IntPtr t, int i, out IntPtr p); [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int IdxG(IntPtr t, int i, ref Guid g, out IntPtr p); [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int Count(IntPtr t, uint f, out int n); [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int PosOf(IntPtr t, IntPtr pidl, out N.POINT p);
    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int Place(IntPtr t, uint n, IntPtr[] p, N.POINT[] at, uint f); [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int NameOf(IntPtr t, uint how, out IntPtr s);
    static IntPtr View() {
        Guid c = new Guid("9BA05972-F6A8-11CF-A442-00A0C90A8F39"), g = new Guid("85CB6900-4D95-11CF-960C-0080C7F4EE85"), top = new Guid("4C96BE40-915C-11CF-99D3-00AA004AE837"), ib = new Guid("000214E2-0000-0000-C000-000000000046"); IntPtr w = IntPtr.Zero, d = IntPtr.Zero, sp = IntPtr.Zero, br = IntPtr.Zero, sv = IntPtr.Zero, loc = Marshal.AllocHGlobal(48);
        try { for (int i = 0; i < 48; i += 8) Marshal.WriteInt64(loc, i, 0); Marshal.WriteInt16(loc, 3); int h; if (CoCreateInstance(ref c, IntPtr.Zero, 0x17, ref g, out w) < 0) return IntPtr.Zero; if (N.Call<FindSW>(w, 15)(w, loc, new IntPtr(loc.ToInt64() + 24), 8, out h, 1, out d) != 0 || d == IntPtr.Zero) return IntPtr.Zero; sp = N.Ask(d, "6d5140c1-7436-11ce-8034-00aa006009fa"); if (sp == IntPtr.Zero || N.Call<Query>(sp, 3)(sp, ref top, ref ib, out br) < 0 || N.Call<OutP>(br, 15)(br, out sv) < 0) return IntPtr.Zero; return N.Ask(sv, "1af3a467-214f-4298-908e-06b03e0b39f9"); }
        finally { Marshal.FreeHGlobal(loc); N.Free(ref sv); N.Free(ref br); N.Free(ref sp); N.Free(ref d); N.Free(ref w); }
    }
    class Item { public string name, path; public IntPtr id; public N.POINT at; }
    static List<Item> Items(IntPtr v) {
        List<Item> o = new List<Item>(); int n; if (N.Call<Count>(v, 7)(v, 2, out n) < 0) return o; Guid si = new Guid("43826d1e-e718-42ee-bc55-a1e261c37bfe");
        for (int i = 0; i < n; i++) { Item t = new Item(); if (N.Call<IdxP>(v, 6)(v, i, out t.id) < 0) continue; N.Call<PosOf>(v, 11)(v, t.id, out t.at); IntPtr s, q; if (N.Call<IdxG>(v, 29)(v, i, ref si, out s) >= 0) { if (N.Call<NameOf>(s, 5)(s, 0, out q) >= 0) { t.name = Marshal.PtrToStringUni(q); CoTaskMemFree(q); } if (N.Call<NameOf>(s, 5)(s, 0x80028000, out q) >= 0) { t.path = Marshal.PtrToStringUni(q); CoTaskMemFree(q); } N.Free(ref s); } o.Add(t); } return o;
    }
    public void Arrange(bool place) {        // like the picture: 78 pixels, in columns from the top left. His own order comes back with Undo
        IntPtr v = IntPtr.Zero; for (int i = 0; i < 20 && (v = View()) == IntPtr.Zero; i++) Thread.Sleep(500); if (v == IntPtr.Zero) { log("icons: the desktop did not answer"); return; } List<Item> it = null;
        try {
            double k = N.Screen().H / 1080.0; int mode, size, fl; N.Call<OutII>(v, 36)(v, out mode, out size); N.Call<OutI>(v, 25)(v, out fl); it = Items(v);
            if (Json.Get(S, "icons") == null) { List<object> p = new List<object>(); foreach (Item t in it) p.Add(new Dict { { "n", t.path ?? t.name }, { "x", t.at.X }, { "y", t.at.Y } }); S["icons"] = new Dict { { "mode", mode }, { "size", size }, { "flags", fl & 5 }, { "at", p } }; Save(); }
            int want = (int)Math.Round(Icons.DeskPx * 96.0 / Math.Max(96, GetDpiForSystem())), real; N.Call<InII>(v, 24)(v, 5, 0); if (size != want || mode != 1) { N.Call<InII>(v, 35)(v, 1, want); Thread.Sleep(700); } N.Call<OutII>(v, 36)(v, out mode, out real); N.POINT sp; N.Call<OutPt>(v, 12)(v, out sp); log("icons: " + it.Count + ", size " + size + " -> " + real + ", room " + sp.X + "x" + sp.Y); if (!place) return;
            List<KeyValuePair<int, Item>> o = new List<KeyValuePair<int, Item>>(); int rest = 100; it.Sort(delegate(Item a, Item b) { int c = a.at.X.CompareTo(b.at.X); return c != 0 ? c : a.at.Y.CompareTo(b.at.Y); });
            foreach (Item t in it) { string key = t.path != null && t.path.IndexOf("645FF040", StringComparison.OrdinalIgnoreCase) >= 0 ? "bin" : Names.ByName(t.name); if (key == "" && t.path != null && Directory.Exists(t.path) && t.name.Equals("My files", StringComparison.OrdinalIgnoreCase)) key = "files"; int q = Array.IndexOf(Names.Desk, key); o.Add(new KeyValuePair<int, Item>(q >= 0 ? q : rest++, t)); } o.Sort(delegate(KeyValuePair<int, Item> a, KeyValuePair<int, Item> b) { return a.Key.CompareTo(b.Key); });
            int rows = o.Count > 35 ? 8 : 7; IntPtr[] id = new IntPtr[o.Count]; N.POINT[] at = new N.POINT[o.Count]; for (int i = 0; i < o.Count; i++) { id[i] = o[i].Value.id; at[i].X = (int)Math.Round((34 + OffX + 122 * (i / rows)) * k); at[i].Y = (int)Math.Round((30 + OffY + 122 * (i % rows)) * k); } Put(v, id, at);
            if (Environment.GetEnvironmentVariable("LOOKS_LOG") == "1") foreach (Item t in Items(v)) { log("  " + t.name + " at " + t.at.X + "," + t.at.Y); CoTaskMemFree(t.id); }
        } catch (Exception e) { log("icons: " + e.Message); } finally { if (it != null) foreach (Item t in it) CoTaskMemFree(t.id); N.Free(ref v); }
    }
    [DllImport("user32.dll")] static extern uint GetDpiForSystem();
    void Put(IntPtr v, IntPtr[] id, N.POINT[] at) {           // Windows moves them a little while it measures; say it again until they stay
        for (int go = 0; go < 5; go++) { N.Call<Place>(v, 16)(v, (uint)id.Length, id, at, 0x80); Thread.Sleep(go == 0 ? 700 : 400); int off = 0; for (int i = 0; i < id.Length; i++) { N.POINT p; if (N.Call<PosOf>(v, 11)(v, id[i], out p) >= 0) off = Math.Max(off, Math.Max(Math.Abs(p.X - at[i].X), Math.Abs(p.Y - at[i].Y))); } if (off <= 1) { Keep(v); return; } log("icons: off by " + off + ", again"); }
    }
    static void Keep(IntPtr v) { IntPtr q = N.Ask(v, "000214E3-0000-0000-C000-000000000046"); if (q != IntPtr.Zero) { N.Call<Zero>(q, 13)(q); N.Free(ref q); } }        // Explorer writes the places down now, not only when it ends well
    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int Zero(IntPtr t);
    readonly Dictionary<string, Dictionary<string, N.POINT>> spots = new Dictionary<string, Dictionary<string, N.POINT>>(); public volatile int Edge;       // Edge: where his icons on the left end (pixels), so the clock keeps clear
    public void Notice() {
        IntPtr v = View(); if (v == IntPtr.Zero) return; try { N.RECT r = N.Screen(); double k = r.H / 1080.0; Dictionary<string, N.POINT> m = new Dictionary<string, N.POINT>(); List<int> x = new List<int>(); foreach (Item t in Items(v)) { m[t.path ?? t.name] = t.at; if (t.at.Y < r.H * .4) x.Add(t.at.X); CoTaskMemFree(t.id); } spots[r.W + "x" + r.H] = m; x.Sort(); int e = 0; foreach (int a in x) if (a <= Math.Max(e, 60 * k) + 70 * k) e = (int)(a + 78 * k); Edge = e; } catch (Exception e) { log("icons seen: " + e.Message); } finally { N.Free(ref v); }
    }
    public void Return() {           // after a change of the screen: the places he had there before, else the design's
        N.RECT r = N.Screen(); Dictionary<string, N.POINT> m; if (!spots.TryGetValue(r.W + "x" + r.H, out m)) { Arrange(true); return; } Arrange(false); IntPtr v = View(); if (v == IntPtr.Zero) return; try { List<Item> it = Items(v); List<IntPtr> id = new List<IntPtr>(); List<N.POINT> at = new List<N.POINT>(); foreach (Item t in it) { N.POINT p; if (m.TryGetValue(t.path ?? t.name, out p)) { id.Add(t.id); at.Add(p); } } if (id.Count > 0) Put(v, id.ToArray(), at.ToArray()); foreach (Item t in it) CoTaskMemFree(t.id); } finally { N.Free(ref v); }
    }
    public static int OffX = 17, OffY = -5;
    [UnmanagedFunctionPointer(CallingConvention.StdCall)] delegate int OutPt(IntPtr t, out N.POINT p);
    void IconsBack() {
        object s = Json.Get(S, "icons"); if (s == null) return; IntPtr v = IntPtr.Zero; for (int i = 0; i < 20 && (v = View()) == IntPtr.Zero; i++) Thread.Sleep(500); if (v == IntPtr.Zero) return;
        try { N.Call<InII>(v, 35)(v, (int)(double)Json.Get(s, "mode"), (int)(double)Json.Get(s, "size")); List<Item> it = Items(v); List<IntPtr> id = new List<IntPtr>(); List<N.POINT> at = new List<N.POINT>(); foreach (object p in Json.L(s, "at")) foreach (Item t in it) if (string.Equals(t.path ?? t.name, Json.S(p, "n"), StringComparison.OrdinalIgnoreCase)) { N.POINT q = new N.POINT(); q.X = (int)(double)Json.Get(p, "x"); q.Y = (int)(double)Json.Get(p, "y"); id.Add(t.id); at.Add(q); } if (id.Count > 0) N.Call<Place>(v, 16)(v, (uint)id.Count, id.ToArray(), at.ToArray(), 0x80); N.Call<InII>(v, 24)(v, 5, (int)(double)Json.Get(s, "flags")); foreach (Item t in it) CoTaskMemFree(t.id); } catch (Exception e) { log("icons back: " + e.Message); } finally { N.Free(ref v); }
    }

    // ---- Explorer draws the arrows and the pinned logos only once: it is restarted for that, never with NinjaTrader open in market hours
    public static bool MarketHours { get { if (Process.GetProcessesByName("NinjaTrader").Length == 0) return false; DateTime e = TimeZoneInfo.ConvertTimeFromUtc(DateTime.UtcNow, TimeZoneInfo.FindSystemTimeZoneById("Eastern Standard Time")); int m = e.Hour * 60 + e.Minute; return e.DayOfWeek != DayOfWeek.Saturday && e.DayOfWeek != DayOfWeek.Sunday && m >= 75 && m < 965; } }
    public bool RestartBar() {
        if (MarketHours) { log("the bar was not restarted: NinjaTrader is open in market hours"); return false; }
        try { using (Process p = Process.Start(new ProcessStartInfo("ie4uinit.exe", "-show") { CreateNoWindow = true, UseShellExecute = false })) p.WaitForExit(5000); } catch { }
        foreach (Process p in Process.GetProcessesByName("explorer")) try { p.Kill(); } catch { } finally { p.Dispose(); } for (int i = 0; i < 14 && N.FindWindow("Shell_TrayWnd", null) == IntPtr.Zero; i++) Thread.Sleep(500);
        if (Process.GetProcessesByName("explorer").Length == 0) Process.Start("explorer.exe"); for (int i = 0; i < 40 && (N.FindWindow("Shell_TrayWnd", null) == IntPtr.Zero || N.FindWindow("Progman", null) == IntPtr.Zero); i++) Thread.Sleep(500); Thread.Sleep(2500); return true;
    }

    public void Install(string look, bool dock, Action<string> say) {
        Directory.CreateDirectory(bak); TakeOver(); StopDecember(); bool first = !Installed, arrow = ArrowGone, yes = true; string blank = Path.Combine(dir, "ico\\blank.ico"); Directory.CreateDirectory(Path.GetDirectoryName(blank)); Blank(blank);
        if (!arrow || Shared().Count > 0) { say("Windows asks one question now: click Yes. It takes the little arrows off your logos."); yes = AskYes(); if (!yes) say("You clicked No, or Windows did not ask. Everything else still works, the little arrows stay."); }
        int locked, n = Logos(look, out locked); say(n + " logos on your desktop and your bar" + (locked > 0 ? ", " + locked + " shared ones stay as they were" : "")); Dark(); if (first) RestartBar();
        Wall(Path.Combine(dir, "files\\" + look + ".jpg")); Arrange(first); Bar(dock);
        string exe = Path.Combine(dir, "OlympusLooks.exe"), own = Icons.LogoIco(look, "windows"); MakeLink(StartUp, exe, "", own); MakeLink(Menu, exe, "--show", own); S["on"] = true; Save();
    }
    public void Change(string look) { int l; Wall(Path.Combine(dir, "files\\" + look + ".jpg")); Logos(look, out l); string exe = Path.Combine(dir, "OlympusLooks.exe"), own = Icons.LogoIco(look, "windows"); MakeLink(StartUp, exe, "", own); MakeLink(Menu, exe, "--show", own); }
    static void Blank(string f) {        // a picture with nothing in it, as PNG at every size: an all-empty old-style bitmap would cut a hole into big logos
        int[] z = { 16, 20, 24, 32, 48, 64, 96, 256 }; List<byte[]> d = new List<byte[]>(); foreach (int n in z) d.Add(Icons.Empty(n)); using (BinaryWriter b = new BinaryWriter(File.Create(f))) { b.Write((short)0); b.Write((short)1); b.Write((short)z.Length); int at = 6 + 16 * z.Length; for (int i = 0; i < z.Length; i++) { byte s = (byte)(z[i] == 256 ? 0 : z[i]); b.Write(s); b.Write(s); b.Write((short)0); b.Write((short)1); b.Write((short)32); b.Write(d[i].Length); b.Write(at); at += d[i].Length; } foreach (byte[] x in d) b.Write(x); }
    }

    // ---- the way back
    List<object> hard = new List<object>();          // shared shortcuts Windows did not let us put back without a Yes
    public void Undo() {
        foreach (string l in new[] { StartUp, Menu }) try { File.Delete(l); } catch { }
        foreach (object l in L("links")) { string f = Json.S(l, "file"), b = Json.S(l, "bak"); try { if (File.Exists(f) && File.Exists(b)) { if (f.EndsWith(".url", StringComparison.OrdinalIgnoreCase)) try { PutUrl(f, Line(b, "IconFile=")); } catch { } File.Copy(b, f, true); N.SHChangeNotify(0x2000, 5, f, IntPtr.Zero); } } catch (Exception e) { log("back " + Path.GetFileName(f) + ": " + e.Message); hard.Add(l); } }
        foreach (object s in L("folders")) { string d = Json.S(s, "path"); try { if (!Directory.Exists(d)) continue; string ini = Path.Combine(d, "desktop.ini"); if (File.Exists(ini)) { File.SetAttributes(ini, FileAttributes.Normal); File.Delete(ini); } int a; if (int.TryParse(Json.S(s, "was"), out a)) File.SetAttributes(d, (FileAttributes)a & (FileAttributes.ReadOnly | FileAttributes.Hidden | FileAttributes.System | FileAttributes.Archive | FileAttributes.NotContentIndexed)); } catch (Exception e) { log("folder back: " + e.Message); } }
        foreach (object m in L("moves")) { string from = Json.S(m, "from"), to = Json.S(m, "to"); try { if (File.Exists(to) && !File.Exists(from)) File.Move(to, from); } catch { } }
        foreach (object s in L("folders")) { string d = Json.S(s, "path"); try { if (Equals(Json.Get(s, "made"), true) && Directory.Exists(d)) { if (Directory.GetFileSystemEntries(d).Length == 0) { File.SetAttributes(d, FileAttributes.Directory); Directory.Delete(d); } } N.SHChangeNotify(0x2000, 5, d, IntPtr.Zero); } catch { } }
        string a0 = Json.S(S, "arrow"); if (a0 != "" || L("granted").Count > 0 || hard.Count > 0) Elevated("-Off"); foreach (object r in L("regs")) Back(r); N.SHUpdateRecycleBinIcon();
        object w = Json.Get(S, "wall"); if (w != null) { string was = Json.S(w, "was"), copy = Json.S(w, "copy"); string use = was != "" && File.Exists(was) && was.IndexOf("TranscodedWallpaper", StringComparison.OrdinalIgnoreCase) < 0 ? was : copy; N.SystemParametersInfo(20, 0, use, 3); }
        IntPtr x; N.SendMessageTimeout(new IntPtr(0xFFFF), 0x1A, IntPtr.Zero, "ImmersiveColorSet", 2, 500, out x); bool again = RestartBar(); string bar = Json.S(S, "bar"); if (bar == "stays") BarState(false); else if (bar == "hides") BarState(true); IconsBack(); N.SHChangeNotify(0x08000000, 0x1000, IntPtr.Zero, IntPtr.Zero);
        string f0 = Path.Combine(old, "state.json"); try { if (File.Exists(f0)) { string t = Path.Combine(old, "state_done.json"); if (File.Exists(t)) File.Delete(t); File.Move(f0, t); } } catch { }
        try { string t = Path.Combine(dir, "state_done.json"); if (File.Exists(t)) File.Delete(t); File.Move(file, t); string b = Path.Combine(dir, "backup_done"); if (Directory.Exists(b)) Directory.Delete(b, true); if (Directory.Exists(bak)) Directory.Move(bak, b); } catch (Exception e) { log("state: " + e.Message); } log("the old desktop is back" + (again ? "" : ", the bar follows at the next sign-in"));
    }
}
