using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Runtime.Versioning;
using System.Threading;
using System.Windows;
using System.Windows.Interop;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
[assembly: AssemblyTitle("Olympus Looks")]
[assembly: AssemblyProduct("Olympus Looks")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: TargetFramework(".NETFramework,Version=v4.8", FrameworkDisplayName = ".NET Framework 4.8")]

static class App {
    [STAThread] static int Main(string[] a) {
        string dir = AppDomain.CurrentDomain.BaseDirectory; Ink.FontDir = Path.Combine(dir, "files\\fonts"); string look = a.Length > 1 ? a[1] : "horizon";
        Action<string> log = delegate(string s) { try { File.AppendAllText(Path.Combine(dir, "log.txt"), DateTime.Now.ToString("HH:mm:ss.fff ") + s + "\r\n"); } catch { } };
        try {
            Look l = Look.Get(look); Scene sc = new Scene(log); if (!sc.Open()) { log("no desktop"); return 1; } string fd = Path.Combine(dir, "files"); BitmapSource p = Ink.Pic(Path.Combine(fd, l.Id + ".jpg"), 0);
            Facts f = new Facts(dir); f.Online(); Film film = null; string mp4 = Path.Combine(fd, l.Id + ".mp4"); if (File.Exists(mp4)) { film = new Film(sc.FilmWin, sc.W, sc.H, mp4, log); film.Started += delegate { sc.ShowFilm(true); }; film.Start(); film.Play(true); }
            DispatcherTimer t = new DispatcherTimer(); t.Interval = TimeSpan.FromSeconds(1); EventHandler tick = delegate { f.Work(DateTime.UtcNow); sc.Draw(l, f, p, fd, true, DateTime.Now); }; t.Tick += tick; tick(null, null); t.Start(); Dispatcher.Run();
        } catch (Exception e) { log(e.ToString()); return 1; }
        return 0;
    }
}
