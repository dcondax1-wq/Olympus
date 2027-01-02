// What he sees behind his icons: the film window, and over it one still see-through picture with the clock, the cards and (Summit) the peak in front.
// Both are children of Windows' own desktop window. The still picture is drawn again only when a minute or a number changes.
// The two windows live on their own thread that always answers, because Windows ties it to Explorer.
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Effects;
using System.Windows.Media.Imaging;

class Scene {
    const string C = "OlympusLooksDesk"; readonly Action<string> log; static N.WndProc keep; static bool reg;
    public IntPtr FilmWin, LayerWin; IntPtr host, icons; public bool Raised; public int W, H, X, Y; Thread th; uint tid;
    [DllImport("user32.dll")] static extern bool PostThreadMessage(uint t, uint m, IntPtr w, IntPtr l);
    [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
    public Scene(Action<string> log) { this.log = log; }

    static IntPtr Proc(IntPtr h, uint m, IntPtr w, IntPtr l) { if (m == 0x14) return new IntPtr(1); if (m == 0x0F) { N.ValidateRect(h, IntPtr.Zero); return IntPtr.Zero; } if (m == 0x84) return new IntPtr(-1); return N.DefWindowProc(h, m, w, l); }
    bool FindHost() {
        IntPtr pm = N.FindWindow("Progman", null), r; if (pm == IntPtr.Zero) return false;
        N.SendMessageTimeout(pm, 0x052C, new IntPtr(0xD), new IntPtr(0), 0, 1000, out r); N.SendMessageTimeout(pm, 0x052C, new IntPtr(0xD), new IntPtr(1), 0, 1000, out r);
        Raised = (N.GetLong(pm, -20).ToInt64() & 0x200000) != 0; icons = N.FindWindowEx(pm, IntPtr.Zero, "SHELLDLL_DefView", null);
        if (Raised) { host = pm; return icons != IntPtr.Zero; }
        IntPtr found = IntPtr.Zero, view = IntPtr.Zero; N.EnumWindows(delegate(IntPtr h, IntPtr l) { IntPtr v = N.FindWindowEx(h, IntPtr.Zero, "SHELLDLL_DefView", null); if (v != IntPtr.Zero) { view = v; IntPtr n = N.FindWindowEx(IntPtr.Zero, h, "WorkerW", null); if (n != IntPtr.Zero) found = n; } return true; }, IntPtr.Zero);
        icons = view; host = found != IntPtr.Zero ? found : IntPtr.Zero; if (host == IntPtr.Zero && icons != IntPtr.Zero && N.GetParent(icons) == pm) { host = pm; Raised = true; }      // no extra layer: go under the icons inside Progman
        return host != IntPtr.Zero;
    }
    public bool Open() {
        Close(); ManualResetEvent up = new ManualResetEvent(false); bool ok = false;
        th = new Thread(delegate() {
            tid = GetCurrentThreadId(); try { ok = Make(); } catch (Exception e) { log("scene: " + e.Message); } up.Set(); if (!ok) return;
            N.MSG m; while (N.GetMessage(out m, IntPtr.Zero, 0, 0) > 0) { N.TranslateMessage(ref m); N.DispatchMessage(ref m); }
            N.DestroyWindow(LayerWin); N.DestroyWindow(FilmWin);
        }); th.IsBackground = true; th.Name = "desk"; th.SetApartmentState(ApartmentState.STA); th.Start(); up.WaitOne(8000); return ok;
    }
    bool Make() {
        if (!FindHost()) return false; IntPtr me = N.GetModuleHandle(null);
        if (!reg) { keep = Proc; N.WNDCLASSEX c = new N.WNDCLASSEX(); c.size = Marshal.SizeOf(typeof(N.WNDCLASSEX)); c.proc = Marshal.GetFunctionPointerForDelegate(keep); c.inst = me; c.name = C; N.RegisterClassEx(ref c); reg = true; }
        N.RECT s = N.Screen(); W = s.W; H = s.H; N.POINT o = new N.POINT(); N.MapWindowPoints(IntPtr.Zero, host, ref o, 1); X = o.X; Y = o.Y;
        const uint style = 0x40000000 | 0x08000000 | 0x04000000;                                                    // child, off for the mouse
        FilmWin = N.CreateWindowEx(Raised ? 0x08080000u : 0x08000000u, C, "Olympus Looks film", style, X, Y, W, H, host, IntPtr.Zero, me, IntPtr.Zero); int e1 = Marshal.GetLastWin32Error();
        LayerWin = N.CreateWindowEx(0x08080000, C, "Olympus Looks layer", style, X, Y, W, H, host, IntPtr.Zero, me, IntPtr.Zero); int e2 = Marshal.GetLastWin32Error();
        if (FilmWin == IntPtr.Zero || LayerWin == IntPtr.Zero) { log("scene: no window, " + e1 + " " + e2); return false; }
        if (Raised) N.SetLayeredWindowAttributes(FilmWin, 0, 255, 2); Order(); log("scene: " + (Raised ? "inside the desktop window" : "behind the icon window") + " " + W + "x" + H); return true;
    }
    public void Order() { N.SetWindowPos(LayerWin, Raised ? icons : IntPtr.Zero, 0, 0, 0, 0, 0x13); N.SetWindowPos(FilmWin, LayerWin, 0, 0, 0, 0, 0x13); }
    public void ShowFilm(bool on) { N.ShowWindow(FilmWin, on ? 8 : 0); if (on) Order(); }
    public bool Alive { get { return N.IsWindow(FilmWin) && N.IsWindow(LayerWin) && N.IsWindow(host); } }
    public void Close() { if (th != null) { PostThreadMessage(tid, 0x12, IntPtr.Zero, IntPtr.Zero); th.Join(3000); th = null; } FilmWin = LayerWin = IntPtr.Zero; Drop(); }

    // ---- the still picture
    IntPtr dc, dib, bits; RenderTargetBitmap rt; BitmapSource glass, shadow, peak; double reach; Look look; string key = "", gkey = ""; double S; double VW;
    void Drop() { if (dc != IntPtr.Zero) { N.DeleteDC(dc); N.DeleteObject(dib); dc = IntPtr.Zero; } rt = null; key = ""; gkey = ""; glass = shadow = peak = null; }
    const double CW = 392;
    static Rect CardBox(Look l, double vw, double h) { double x = vw - l.CardRight - CW; return new Rect(x, double.IsNaN(l.CardTop) ? 1080 - l.CardBottom - h : l.CardTop, CW, h); }
    static double CardHeight(Look l, Facts f) { double row = l.Round ? 93.69 : 78.97, h = 52 + row; if (f.Pay) h += 22 + row; int n = f.Next.Count; if (n > 0) h += 22 + n * 22.09 + (n - 1) * 6; return h; }

    public void Draw(Look l, Facts f, BitmapSource poster, string dir, bool widgets, DateTime now) {
        string k = l.Id + widgets + W + "x" + H + now.ToString("yyyyMMddHHmm") + f.NqB + f.PayB + (f.Next.Count > 0 ? f.Next[0][1] : "") + f.Next.Count; if (k == key || LayerWin == IntPtr.Zero) return;
        S = H / 1080.0; VW = W / S; look = l; double ch = CardHeight(l, f); Rect box = CardBox(l, VW, ch);
        if (gkey != l.Id + ch) { gkey = l.Id + ch; glass = Ink.Glass(poster, W, H, new Rect(box.X * S, box.Y * S, box.Width * S, box.Height * S), 13 * S); shadow = Ink.Shadow(box.Width * S, box.Height * S, 28 * S, 60 * S, .4, out reach); peak = null; if (l.Id == "summit") { string p = Path.Combine(dir, "peak.png"); if (File.Exists(p)) peak = Front(p); } }
        if (rt == null) rt = new RenderTargetBitmap(W, H, 96, 96, PixelFormats.Pbgra32); else rt.Clear();
        DrawingVisual v = new DrawingVisual(); RenderOptions.SetBitmapScalingMode(v, BitmapScalingMode.HighQuality);
        using (DrawingContext d = v.RenderOpen()) {
            d.PushTransform(new ScaleTransform(S, S)); Rect all = new Rect(0, 0, VW, 1080);
            d.DrawRectangle(new LinearGradientBrush(Color.FromArgb(77, 0, 0, 0), Color.FromArgb(0, 0, 0, 0), new Point(0, 0), new Point(.22, 0)), null, all); d.DrawRectangle(new LinearGradientBrush(Color.FromArgb(87, 0, 0, 0), Color.FromArgb(0, 0, 0, 0), new Point(0, 1), new Point(0, .8)), null, all);
        }
        rt.Render(v); if (widgets) { Clock(now); DrawingVisual c = new DrawingVisual(); RenderOptions.SetBitmapScalingMode(c, BitmapScalingMode.HighQuality); using (DrawingContext d = c.RenderOpen()) { if (peak != null) d.DrawImage(peak, peakAt); d.PushTransform(new ScaleTransform(S, S)); Card(d, l, f, box); } rt.Render(c); }
        if (Push()) key = k;
    }
    Rect peakAt;
    BitmapSource Front(string p) {         // only the part of the peak that the clock can touch
        BitmapSource a = Ink.Pic(p, 0); double z = Math.Max((double)W / a.PixelWidth, (double)H / a.PixelHeight), ox = (W - a.PixelWidth * z) / 2, oy = (H - a.PixelHeight * z) / 2;
        Rect t = new Rect((VW * .56 - 430) * S, 150 * S, 860 * S, 400 * S); int x = (int)Math.Max(0, (t.X - ox) / z), y = (int)Math.Max(0, (t.Y - oy) / z), w = Math.Min(a.PixelWidth - x, (int)(t.Width / z)), h = Math.Min(a.PixelHeight - y, (int)(t.Height / z)); CroppedBitmap c = new CroppedBitmap(a, new Int32Rect(x, y, w, h)); WriteableBitmap o = new WriteableBitmap(c); o.Freeze(); peakAt = new Rect(ox + x * z, oy + y * z, w * z, h * z); return o;
    }
    void Clock(DateTime now) {
        Look l = look; System.Globalization.CultureInfo en = System.Globalization.CultureInfo.GetCultureInfo("en-US"); string t = now.ToString("h:mm", en), day = now.ToString("dddd, MMMM d", en); double a = Ink.Width(l.ClockFont, t, l.ClockSize, l.ClockGap), b = l.DateGap != 0 ? Ink.Width(l.DateFont, day, l.DateSize, l.DateGap) : Ink.Wide(l.DateFont, day, l.DateSize), w = Math.Max(a, b), x, xd;
        if (l.Side == 'r') { x = VW - l.SideAt - w; xd = x; } else if (l.Side == 'l') { x = l.SideAt; xd = x; } else { double c = VW * l.SideAt; x = c - a / 2; xd = c - b / 2; }
        DrawingVisual v = new DrawingVisual(); v.Transform = new ScaleTransform(S, S); using (DrawingContext d = v.RenderOpen()) Ink.Spaced(d, l.ClockFont, t, x, l.ClockBase, l.ClockSize, l.ClockGap, Ink.Br(l.ClockColor));
        if (l.Round) { DrawingVisual g = new DrawingVisual(); g.Transform = v.Transform; g.Effect = new BlurEffect { Radius = 60 * S, RenderingBias = RenderingBias.Performance }; using (DrawingContext d = g.RenderOpen()) Ink.Spaced(d, l.ClockFont, t, x, l.ClockBase, l.ClockSize, l.ClockGap, Ink.Br(Color.FromArgb(191, 40, 140, 255))); rt.Render(g); }
        rt.Render(v); DrawingVisual e = new DrawingVisual(); e.Transform = v.Transform; using (DrawingContext d = e.RenderOpen()) { if (l.DateGap != 0) Ink.Spaced(d, l.DateFont, day, xd, l.DateBase, l.DateSize, l.DateGap, Ink.Br(l.DateColor)); else Ink.Text(d, l.DateFont, day, xd, l.DateBase, l.DateSize, Ink.Br(l.DateColor)); } rt.Render(e);
    }
    static Geometry Shape(Look l, Rect r, double inset) {
        r = new Rect(r.X + inset, r.Y + inset, r.Width - 2 * inset, r.Height - 2 * inset); if (!l.Round) return new RectangleGeometry(r, 28 - inset, 28 - inset);
        double c = 22 - inset * .41; StreamGeometry g = new StreamGeometry(); using (StreamGeometryContext s = g.Open()) { s.BeginFigure(new Point(r.X + c, r.Y), true, true); s.LineTo(new Point(r.Right, r.Y), true, false); s.LineTo(new Point(r.Right, r.Bottom - c), true, false); s.LineTo(new Point(r.Right - c, r.Bottom), true, false); s.LineTo(new Point(r.X, r.Bottom), true, false); s.LineTo(new Point(r.X, r.Y + c), true, false); } g.Freeze(); return g;
    }
    void Card(DrawingContext d, Look l, Facts f, Rect r) {
        Geometry shape = Shape(l, r, 0); double o = reach / S;
        if (!l.Round) { d.PushClip(new CombinedGeometry(GeometryCombineMode.Exclude, new RectangleGeometry(new Rect(0, 0, VW, 1080)), shape)); d.DrawImage(shadow, new Rect(r.X - o, r.Y - o + 24, r.Width + 2 * o, r.Height + 2 * o)); d.Pop(); }
        d.PushClip(shape); d.DrawImage(glass, r); d.PushTransform(new TranslateTransform(r.X, r.Y)); d.DrawRectangle(Ink.Slant(160, r.Width, r.Height, l.Card0, l.Card1), null, new Rect(0, 0, r.Width, r.Height)); d.Pop(); d.Pop();
        if (l.Round) { d.PushClip(shape); d.DrawRectangle(null, new Pen(Ink.Br(Color.FromArgb(87, 90, 180, 255)), 1), new Rect(r.X + .5, r.Y + .5, r.Width - 1, r.Height - 1)); d.Pop(); }
        else {
            bool sm = l.Id == "summit"; d.DrawGeometry(null, new Pen(Ink.White(sm ? .26 : .13), 1), Shape(l, r, .5)); d.PushClip(new CombinedGeometry(GeometryCombineMode.Exclude, shape, new RectangleGeometry(new Rect(r.X, r.Y + 1, r.Width, r.Height), 28, 28))); d.DrawRectangle(Ink.White(sm ? .5 : .2), null, r); d.Pop();      // the light on the upper edge
        }
        string t4 = l.Round ? "Rajdhani 400" : "Inter 400", t6 = l.Round ? "Rajdhani 500" : "Inter 600", b6 = l.Round ? "Rajdhani 600" : "Inter 600"; double s1 = l.Round ? 34 : 28, x = r.X + 28, tx = x + 92, pitch = l.Round ? 115.69 : 100.97; double[] y = l.Round ? new[] { 46, 82.3, 112.4, 72.84 } : new[] { 44, 75.4, 99.6, 65.48 }; Brush soft = Ink.White(.72);
        for (int i = 0; i < (f.Pay ? 2 : 1); i++) {
            double t = r.Y + i * pitch; Ring(d, l, x + 37, t + y[3], i == 0 ? f.NqF : f.PayF);
            Ink.Text(d, t4, i == 0 ? f.NqA : "ATLAS first payout", tx, t + y[0], 16, soft); Ink.Spaced(d, t6, i == 0 ? f.NqB : f.PayB, tx, t + y[1], s1, -.02 * s1, Brushes.White); Ink.Text(d, t4, i == 0 ? f.NqC : f.PayC, tx, t + y[2], 16, soft);
        }
        double n0 = r.Y + (l.Round ? 157.7 : 143.9) + (f.Pay ? pitch : 0), nw = 0; foreach (string[] p in f.Next) nw = Math.Max(nw, Ink.Wide(t4, p[0], 17));
        for (int i = 0; i < f.Next.Count; i++) { Ink.Text(d, t4, f.Next[i][0], x, n0 + i * 28.09, 17, soft); d.PushClip(new RectangleGeometry(new Rect(x, r.Y, r.Width - 40, r.Height))); Ink.Text(d, b6, f.Next[i][1], x + nw + 14, n0 + i * 28.09, 17, Brushes.White); d.Pop(); }
    }
    static void Ring(DrawingContext d, Look l, double cx, double cy, double f) {
        double r = 32.375, w = 6.475; d.DrawEllipse(null, new Pen(Ink.White(.14), w), new Point(cx, cy), r, r); double a = Math.Min(.9999, f) * 2 * Math.PI; StreamGeometry g = new StreamGeometry();
        using (StreamGeometryContext s = g.Open()) { s.BeginFigure(new Point(cx, cy - r), false, false); s.ArcTo(new Point(cx + r * Math.Sin(a), cy - r * Math.Cos(a)), new Size(r, r), 0, a > Math.PI, SweepDirection.Clockwise, true, false); } g.Freeze();
        foreach (double[] p in new[] { new[] { w + 7, .07 }, new[] { w + 4.6, .10 }, new[] { w + 2.4, .16 } }) d.DrawGeometry(null, Round(Color.FromArgb((byte)(p[1] * 255), l.A.R, l.A.G, l.A.B), p[0]), g); d.DrawGeometry(null, Round(l.A, w), g);
    }
    static Pen Round(Color c, double w) { Pen p = new Pen(Ink.Br(c), w); p.StartLineCap = p.EndLineCap = PenLineCap.Round; return p; }

    bool Push() {
        if (dc == IntPtr.Zero) { N.BMI b = new N.BMI(); b.size = 40; b.w = W; b.h = -H; b.planes = 1; b.bits = 32; dc = N.CreateCompatibleDC(IntPtr.Zero); dib = N.CreateDIBSection(dc, ref b, 0, out bits, IntPtr.Zero, 0); if (dib == IntPtr.Zero) { log("scene: no memory for the picture"); return false; } N.SelectObject(dc, dib); }
        rt.CopyPixels(new Int32Rect(0, 0, W, H), bits, W * H * 4, W * 4); N.SIZE s = new N.SIZE(); s.W = W; s.H = H; N.POINT p = new N.POINT(); N.BLEND bl = new N.BLEND(); bl.alpha = 255; bl.format = 1;
        if (!N.UpdateLayeredWindow(LayerWin, IntPtr.Zero, IntPtr.Zero, ref s, dc, ref p, 0, ref bl, 2)) { log("scene: layer " + Marshal.GetLastWin32Error()); return false; } N.ShowWindow(LayerWin, 8); Order(); return true;
    }
}
