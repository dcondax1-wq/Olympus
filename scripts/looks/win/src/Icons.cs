// Logos: the ready ones (files\icons\<look>\<key>.png) packed as real Windows icons, and for every other app its own icon redrawn in the look:
// same tile, the picture in the look's two colors (the same sums as the design's drawing engine). Each look has its own file names, so Windows never shows an old one.
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

static class Icons {
    public static string Dir;            // ...\Olympus\looks
    public static int DeskPx = 78;       // the size on the desktop, so Windows never has to scale it
    static readonly float[] Lin = MakeLin(); static float[] MakeLin() { float[] l = new float[256]; for (int i = 0; i < 256; i++) l[i] = (float)Math.Pow(i / 255.0, 2.2); return l; }
    static byte Gam(double v) { return (byte)Math.Round(Math.Pow(v < 0 ? 0 : v > 1 ? 1 : v, 1 / 2.2) * 255); }
    class Img { public int n; public float[] p; public Img(int n) { this.n = n; p = new float[n * n * 4]; } }          // linear light, premultiplied, r g b a

    static byte[] Bytes(BitmapSource s, out int w, out int h) { FormatConvertedBitmap c = new FormatConvertedBitmap(s, PixelFormats.Bgra32, null, 0); w = c.PixelWidth; h = c.PixelHeight; byte[] b = new byte[w * h * 4]; c.CopyPixels(b, w * 4, 0); return b; }
    static Img Load(string f) { int w, h; byte[] b = Bytes(Ink.Pic(f, 0), out w, out h); Img o = new Img(w); for (int i = 0; i < w * Math.Min(w, h); i++) { float a = b[i * 4 + 3] / 255f; o.p[i * 4] = Lin[b[i * 4 + 2]] * a; o.p[i * 4 + 1] = Lin[b[i * 4 + 1]] * a; o.p[i * 4 + 2] = Lin[b[i * 4]] * a; o.p[i * 4 + 3] = a; } return o; }
    static Img Size(Img s, int n) {       // the exact average of what each new dot covers
        if (n == s.n) return s; double k = (double)s.n / n; float[] t = new float[n * s.n * 4]; Img o = new Img(n);
        for (int pass = 0; pass < 2; pass++) for (int x = 0; x < n; x++) {
            double a = x * k, b = (x + 1) * k; int i0 = (int)a, i1 = Math.Min(s.n - 1, (int)Math.Ceiling(b) - 1); if (k < 1) { i0 = i1 = Math.Min(s.n - 1, (int)((x + .5) * k)); }
            int lines = pass == 0 ? s.n : n; for (int y = 0; y < lines; y++) for (int c = 0; c < 4; c++) { double v = 0, w = 0; for (int i = i0; i <= i1; i++) { double q = k < 1 ? 1 : Math.Min(b, i + 1) - Math.Max(a, i); v += q * (pass == 0 ? s.p[(y * s.n + i) * 4 + c] : t[(i * n + y) * 4 + c]); w += q; } if (pass == 0) t[(y * n + x) * 4 + c] = (float)(v / w); else o.p[(x * n + y) * 4 + c] = (float)(v / w); }
        }
        return o;
    }
    static byte[] Bgra(Img s, bool crisp) {          // straight colors for a file; an empty dot is really empty (no white specks)
        int n = s.n; double[] c = new double[n * n * 3]; for (int i = 0; i < n * n; i++) { float a = s.p[i * 4 + 3]; for (int k = 0; k < 3; k++) c[i * 3 + k] = a > 1e-4 ? Math.Pow(Math.Min(1, Math.Max(0, s.p[i * 4 + k] / a)), 1 / 2.2) : 0; }
        if (crisp) { double[] g = new double[5]; double z = 0; for (int i = -2; i <= 2; i++) z += g[i + 2] = Math.Exp(-i * i / 1.28); double[] t = new double[c.Length], u = new double[c.Length]; for (int pass = 0; pass < 2; pass++) { double[] a = pass == 0 ? c : t, b = pass == 0 ? t : u; for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) for (int k = 0; k < 3; k++) { double v = 0; for (int i = -2; i <= 2; i++) { int xx = pass == 0 ? Math.Min(n - 1, Math.Max(0, x + i)) : x, yy = pass == 1 ? Math.Min(n - 1, Math.Max(0, y + i)) : y; v += g[i + 2] * a[(yy * n + xx) * 3 + k]; } b[(y * n + x) * 3 + k] = v / z; } } for (int i = 0; i < c.Length; i++) c[i] += (c[i] - u[i]) * .55; }
        byte[] o = new byte[n * n * 4]; for (int i = 0; i < n * n; i++) { byte a = (byte)Math.Round(Math.Min(1, Math.Max(0, s.p[i * 4 + 3])) * 255); if (a == 0) continue; for (int k = 0; k < 3; k++) o[i * 4 + 2 - k] = (byte)Math.Round(Math.Min(1, Math.Max(0, c[i * 3 + k])) * 255); o[i * 4 + 3] = a; } return o;
    }
    static byte[] Png(byte[] bgra, int n) { BitmapSource b = BitmapSource.Create(n, n, 96, 96, PixelFormats.Bgra32, null, bgra, n * 4); PngBitmapEncoder e = new PngBitmapEncoder(); e.Frames.Add(BitmapFrame.Create(b)); using (MemoryStream m = new MemoryStream()) { e.Save(m); return m.ToArray(); } }

    public static byte[] Empty(int n) { byte[] b = new byte[n * n * 4]; for (int i = 0; i < 4; i++) b[((n / 2 + i % 2) * n + n / 2 + i / 2) * 4 + 3] = 1; return Png(b, n); }        // four dots of 1/255: with none at all Windows takes it for a picture without see-through
    static void WriteIco(string to, string png256, string png48) {
        Img big = Load(png256); List<int> sizes = new List<int> { 16, 20, 24, 32, 40, 48, 64, 96 }; if (!sizes.Contains(DeskPx) && DeskPx < 200) sizes.Add(DeskPx); sizes.Sort(); List<byte[]> data = new List<byte[]>();
        foreach (int n in sizes) {
            byte[] p; int w, h; if (n == 48 && png48 != null && File.Exists(png48)) { p = Bytes(Ink.Pic(png48, 0), out w, out h); for (int i = 0; i < p.Length; i += 4) if (p[i + 3] == 0) p[i] = p[i + 1] = p[i + 2] = 0; } else p = Bgra(Size(big, n), n <= 64);
            int mr = ((n + 31) / 32) * 4; MemoryStream m = new MemoryStream(); BinaryWriter b = new BinaryWriter(m); b.Write(40); b.Write(n); b.Write(n * 2); b.Write((short)1); b.Write((short)32); b.Write(0); b.Write(n * n * 4 + mr * n); b.Write(0); b.Write(0); b.Write(0); b.Write(0);
            for (int y = n - 1; y >= 0; y--) b.Write(p, y * n * 4, n * 4); for (int y = n - 1; y >= 0; y--) { byte[] r = new byte[mr]; for (int x = 0; x < n; x++) if (p[(y * n + x) * 4 + 3] == 0) r[x / 8] |= (byte)(0x80 >> (x % 8)); b.Write(r); } data.Add(m.ToArray());
        }
        sizes.Add(256); data.Add(File.ReadAllBytes(png256)); string tmp = to + ".new";
        using (BinaryWriter f = new BinaryWriter(File.Create(tmp))) { f.Write((short)0); f.Write((short)1); f.Write((short)sizes.Count); int at = 6 + 16 * sizes.Count; for (int i = 0; i < sizes.Count; i++) { byte s = (byte)(sizes[i] >= 256 ? 0 : sizes[i]); f.Write(s); f.Write(s); f.Write((short)0); f.Write((short)1); f.Write((short)32); f.Write(data[i].Length); f.Write(at); at += data[i].Length; } foreach (byte[] d in data) f.Write(d); }
        if (File.Exists(to)) File.Delete(to); File.Move(tmp, to);
    }
    public static string LogoPng(string look, string key) { string p = Path.Combine(Dir, "files\\icons\\" + look + "\\" + key + ".png"); return File.Exists(p) ? p : null; }
    public static string LogoIco(string look, string key) {
        string p = LogoPng(look, key); if (p == null) return null; string to = Path.Combine(Dir, "ico\\" + look + "\\" + key + "_" + DeskPx + ".ico"); if (File.Exists(to) && File.GetLastWriteTimeUtc(to) >= File.GetLastWriteTimeUtc(p)) return to;
        Directory.CreateDirectory(Path.GetDirectoryName(to)); WriteIco(to, p, Path.Combine(Path.GetDirectoryName(p), key + "@48.png")); return to;
    }
    // ---- an app without a ready logo
    public static string Id(string s) { using (MD5 m = MD5.Create()) { StringBuilder b = new StringBuilder(); foreach (byte x in m.ComputeHash(Encoding.UTF8.GetBytes(s.ToLowerInvariant()))) b.Append(x.ToString("x2")); return b.ToString().Substring(0, 12); } }
    public static string OwnPng(string look, string id, string source) {           // source: a file, a shortcut or shell:AppsFolder\... ; its picture is taken once and kept
        string raw = Path.Combine(Dir, "photos\\" + id + ".png"), to = Path.Combine(Dir, "ico\\" + look + "\\own_" + id + ".png"); if (File.Exists(to)) return to;
        if (!File.Exists(raw)) { BitmapSource b = Take(source, 256); if (b == null) return null; int w, h; byte[] d = Bytes(b, out w, out h); if (w != h) return null; Directory.CreateDirectory(Path.GetDirectoryName(raw)); File.WriteAllBytes(raw, Png(d, w)); }
        Directory.CreateDirectory(Path.GetDirectoryName(to)); byte[] o = Redraw(look, raw); if (o == null) return null; File.WriteAllBytes(to, o); return to;
    }
    public static string OwnIco(string look, string id, string source) { string p = OwnPng(look, id, source); if (p == null) return null; string to = p.Substring(0, p.Length - 4) + "_" + DeskPx + ".ico"; if (!File.Exists(to)) WriteIco(to, p, null); return to; }

    [ComImport, Guid("bcc18b79-ba16-442f-80c4-8a59c30c463b"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)] interface IImg { [PreserveSig] int GetImage(N.SIZE s, int flags, out IntPtr bmp); }
    [DllImport("shell32.dll", CharSet = CharSet.Unicode)] static extern int SHCreateItemFromParsingName(string n, IntPtr b, ref Guid g, [MarshalAs(UnmanagedType.Interface)] out object o);
    [DllImport("gdi32.dll")] static extern int GetDIBits(IntPtr dc, IntPtr bmp, uint a, uint n, byte[] bits, ref N.BMI i, uint u);
    public static BitmapSource Take(string source, int px) {
        object o = null; IntPtr h = IntPtr.Zero; try {
            Guid g = typeof(IImg).GUID; if (SHCreateItemFromParsingName(source, IntPtr.Zero, ref g, out o) < 0) return null; N.SIZE s = new N.SIZE(); s.W = s.H = px; if (((IImg)o).GetImage(s, 4, out h) < 0 || h == IntPtr.Zero) return null;
            N.BMI i = new N.BMI(); i.size = 40; i.w = px; i.h = -px; i.planes = 1; i.bits = 32; byte[] b = new byte[px * px * 4]; IntPtr dc = N.GetDC(IntPtr.Zero); int got = GetDIBits(dc, h, 0, (uint)px, b, ref i, 0); N.ReleaseDC(IntPtr.Zero, dc); if (got == 0) return null;
            bool any = false; for (int k = 3; k < b.Length; k += 4) if (b[k] != 0) { any = true; break; } if (!any) for (int k = 3; k < b.Length; k += 4) b[k] = 255; return BitmapSource.Create(px, px, 96, 96, PixelFormats.Pbgra32, null, b, px * 4);
        } catch { return null; } finally { if (h != IntPtr.Zero) N.DeleteObject(h); if (o != null) Marshal.ReleaseComObject(o); }
    }
    static float[] Hex(string h) { return new[] { Lin[Convert.ToInt32(h.Substring(0, 2), 16)], Lin[Convert.ToInt32(h.Substring(2, 2), 16)], Lin[Convert.ToInt32(h.Substring(4, 2), 16)] }; }
    static byte[] Redraw(string look, string raw) {
        string tile = Path.Combine(Dir, "files\\icons\\" + look + "\\_tile.png"); if (!File.Exists(tile)) return null; Img t = Load(tile); int S = t.n; bool rnd = look == "reactor"; double half = rnd ? .50 : .58; int k = (int)(S * half);
        int w, h; byte[] b = Bytes(Ink.Pic(raw, 0), out w, out h); int x0 = w, x1 = -1, y0 = h, y1 = -1; for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) if (b[(y * w + x) * 4 + 3] > 10) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; } if (x1 < 0) return null;
        int sq = Math.Max(x1 - x0, y1 - y0) + 1, ox = (x0 + x1 + 1 - sq) / 2, oy = (y0 + y1 + 1 - sq) / 2; Img cut = new Img(sq);          // small old icons sit in a corner: cut to what is really drawn
        for (int y = 0; y < sq; y++) for (int x = 0; x < sq; x++) { int sx = x + ox, sy = y + oy; if (sx < 0 || sy < 0 || sx >= w || sy >= h) continue; int i = (sy * w + sx) * 4, j = (y * sq + x) * 4; float a = b[i + 3] / 255f; cut.p[j] = Lin[b[i + 2]] * a; cut.p[j + 1] = Lin[b[i + 1]] * a; cut.p[j + 2] = Lin[b[i]] * a; cut.p[j + 3] = a; }
        Img a0; if (sq >= k) a0 = Size(cut, k); else { DrawingVisual v = new DrawingVisual(); RenderOptions.SetBitmapScalingMode(v, BitmapScalingMode.HighQuality); using (DrawingContext d = v.RenderOpen()) d.DrawImage(BitmapSource.Create(sq, sq, 96, 96, PixelFormats.Bgra32, null, Bgra(cut, false), sq * 4), new Rect(0, 0, k, k)); int q, r; byte[] e = Bytes(Ink.Snap(v, k, k), out q, out r); a0 = new Img(k); for (int i = 0; i < k * k; i++) { float a = e[i * 4 + 3] / 255f; a0.p[i * 4] = Lin[e[i * 4 + 2]] * a; a0.p[i * 4 + 1] = Lin[e[i * 4 + 1]] * a; a0.p[i * 4 + 2] = Lin[e[i * 4]] * a; a0.p[i * 4 + 3] = a; } }
        float[] L = new float[k * k], A = new float[k * k]; List<float> on = new List<float>(); float[,] C = new float[k * k, 3];
        for (int i = 0; i < k * k; i++) { float a = A[i] = a0.p[i * 4 + 3]; if (a > 1e-4) for (int c = 0; c < 3; c++) C[i, c] = a0.p[i * 4 + c] / a; L[i] = C[i, 0] * .25f + C[i, 1] * .62f + C[i, 2] * .13f; if (a > .6f) on.Add(L[i]); }
        if (on.Count > 0) { on.Sort(); float lo = on[(int)(on.Count * .02)], hi = on[Math.Min(on.Count - 1, (int)(on.Count * .98))], z = Math.Max(hi - lo, .05f); double mean = 0; int mn = 0; for (int i = 0; i < L.Length; i++) { L[i] = (float)Math.Pow(Math.Min(1, Math.Max(0, (L[i] - lo) / z)), .62); if (A[i] > .6f) { mean += L[i]; mn++; } } if (mean / mn <= .22) for (int i = 0; i < L.Length; i++) L[i] = (float)Math.Pow(L[i], .6); }
        string[] tint = look == "blackout" ? new[] { "1B1B1E", "F4F4F8" } : look == "horizon" ? new[] { "2A1060", "F3E9FF" } : look == "reactor" ? new[] { "06225E", "DDF1FF" } : look == "summit" ? new[] { "3C5C8C", "FFFFFF" } : null;
        if (tint != null) { float[] p = Hex(tint[0]), q = Hex(tint[1]); for (int i = 0; i < k * k; i++) for (int c = 0; c < 3; c++) C[i, c] = p[c] + (q[c] - p[c]) * L[i]; }
        double full = 0; int m = k / 12, fn = 0; for (int y = m; y < k - m; y++) for (int x = m; x < k - m; x++) { full += A[y * k + x]; fn++; }
        if (full / fn > .93) for (int y = 0; y < k; y++) for (int x = 0; x < k; x++) { double u = Math.Abs((x + .5) / k * 2 - 1), v = Math.Abs((y + .5) / k * 2 - 1), q = Math.Pow(Math.Pow(u, 5) + Math.Pow(v, 5), .2); A[y * k + x] *= (float)Math.Min(1, Math.Max(0, (1 - q) * k / 2 + .5)); }      // a full square gets the family's round corners
        float[] sh = new float[S * S]; int o = (S - k) / 2, dn = Math.Max(1, S / 100); for (int y = 0; y < k; y++) for (int x = 0; x < k; x++) sh[(y + o + dn) * S + x + o] = A[y * k + x]; sh = Soft(sh, S, 10.0 * S / 1024);
        for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) {
            int j = (y * S + x) * 4; float s = sh[y * S + x] * .5f; for (int c = 0; c < 3; c++) t.p[j + c] *= 1 - s; t.p[j + 3] = s + t.p[j + 3] * (1 - s); int xx = x - o, yy = y - o; if (xx < 0 || yy < 0 || xx >= k || yy >= k) continue;
            int i = yy * k + xx; float a = A[i]; for (int c = 0; c < 3; c++) t.p[j + c] = C[i, c] * a + t.p[j + c] * (1 - a); t.p[j + 3] = a + t.p[j + 3] * (1 - a);
        }
        return Png(Bgra(t, false), S);
    }
    static float[] Soft(float[] a, int n, double sg) { int r = (int)Math.Ceiling(sg * 3); double[] g = new double[2 * r + 1]; double z = 0; for (int i = -r; i <= r; i++) z += g[i + r] = Math.Exp(-i * i / (2 * sg * sg)); float[] t = new float[a.Length], o = new float[a.Length]; for (int p = 0; p < 2; p++) for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) { double v = 0; for (int i = -r; i <= r; i++) { int q = (p == 0 ? x : y) + i; if (q < 0 || q >= n) continue; v += g[i + r] * (p == 0 ? a[y * n + q] : t[q * n + x]); } if (p == 0) t[y * n + x] = (float)(v / z); else o[y * n + x] = (float)(v / z); } return o; }
}
