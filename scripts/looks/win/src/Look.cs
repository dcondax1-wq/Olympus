// The five looks (numbers taken from the design page, drawn for a screen 1080 high and scaled to the real one) and the drawing helpers.
using System;
using System.Collections.Generic;
using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;

class Look {
    public string Id, Name, Say; public Color A, B; public Color Card0, Card1;
    public string ClockFont, DateFont, TextFont, BoldFont, StrongFont; public double ClockSize, ClockGap, DateSize, DateGap, ClockBase, DateBase; public Color ClockColor = Colors.White, DateColor = Colors.White;
    public char Side; public double SideAt; public double CardTop = double.NaN, CardBottom = double.NaN, CardRight = 56;    // Side: r = right edge, l = left edge, c = centre (share of the width)
    static Color H(string s) { return (Color)ColorConverter.ConvertFromString(s); }
    public static readonly Look[] All = {
        new Look { Id = "blackout", Name = "Blackout", Say = "Black metal, red light. Silver logos.", A = H("#ff3040"), B = H("#ff2636"), Card0 = H("#8F282228"), Card1 = H("#9E0A080C"), ClockFont = "Inter 200", DateFont = "Inter 500", ClockSize = 190, ClockGap = -8.55, DateSize = 27, ClockBase = 214, DateBase = 272.4, Side = 'r', SideAt = 64, CardTop = 322 },
        new Look { Id = "horizon", Name = "Horizon", Say = "A black hole, turning. Violet logos.", A = H("#a76bff"), B = H("#8c46ff"), Card0 = H("#6B26144A"), Card1 = H("#99080412"), ClockFont = "Michroma 400", DateFont = "Michroma 400", ClockSize = 92, ClockGap = 5.52, DateSize = 17, DateGap = 2.38, ClockBase = 172, DateBase = 224, DateColor = H("#d9c9ff"), Side = 'c', SideAt = .5, CardBottom = 132 },
        new Look { Id = "reactor", Name = "Reactor", Say = "The arc reactor. Round blue logos.", A = H("#43aaff"), B = H("#2882ff"), Card0 = H("#750A244A"), Card1 = H("#94030A16"), ClockFont = "Rajdhani 400", DateFont = "Rajdhani 500", ClockSize = 190, ClockGap = -1.9, DateSize = 27, DateGap = .81, ClockBase = 229, DateBase = 299.4, ClockColor = H("#dff2ff"), DateColor = H("#8fceff"), Side = 'r', SideAt = 70, CardTop = 350, CardRight = 60 },
        new Look { Id = "summit", Name = "Summit", Say = "Your mountain above the clouds. Clear glass.", A = H("#8fc1ff"), B = H("#4682dc"), Card0 = H("#33BED7FF"), Card1 = H("#1F7896C8"), ClockFont = "Inter 600", DateFont = "Inter 500", ClockSize = 370, ClockGap = -18.5, DateSize = 27, ClockBase = 489, DateBase = 175, ClockColor = H("#f4f9ff"), DateColor = H("#e9f2ff"), Side = 'c', SideAt = .56, CardBottom = 132 },
        new Look { Id = "neon", Name = "Market", Say = "Candles climbing a peak of light. Each app in its own color.", A = H("#ff4f9a"), B = H("#be3cdc"), Card0 = H("#80281836"), Card1 = H("#990A0812"), ClockFont = "Grotesk 300", DateFont = "Grotesk 500", ClockSize = 190, ClockGap = -8.55, DateSize = 27, ClockBase = 217, DateBase = 278.4, Side = 'l', SideAt = 330, CardTop = 64 } };
    public static Look Get(string id) { foreach (Look l in All) if (l.Id == id) return l; return All[0]; }
    public bool Round { get { return Id == "reactor"; } }
}

static class Ink {
    static readonly Dictionary<string, GlyphTypeface> Faces = new Dictionary<string, GlyphTypeface>(); static readonly Dictionary<string, Typeface> Types = new Dictionary<string, Typeface>();
    public static string FontDir;
    public static GlyphTypeface Face(string n) { GlyphTypeface g; if (Faces.TryGetValue(n, out g)) return g; g = new GlyphTypeface(new Uri(Path.Combine(FontDir, "Desk" + n.Replace(" ", "") + ".ttf"))); Faces[n] = g; return g; }
    public static FontFamily Family(string n) { return new FontFamily(new Uri(FontDir.TrimEnd('\\') + "\\"), "./#Desk " + n); }
    static Typeface Type(string n) { Typeface t; if (Types.TryGetValue(n, out t)) return t; t = new Typeface(Family(n), FontStyles.Normal, FontWeights.Normal, FontStretches.Normal); Types[n] = t; return t; }
    public static Brush Br(Color c) { SolidColorBrush b = new SolidColorBrush(c); b.Freeze(); return b; }
    public static Brush White(double a) { return Br(Color.FromArgb((byte)Math.Round(a * 255), 255, 255, 255)); }
    // letter by letter, for the lines with their own letter spacing
    public static double Width(string f, string s, double size, double gap) { GlyphTypeface g = Face(f); double w = 0; foreach (char c in s) { ushort i; if (!g.CharacterToGlyphMap.TryGetValue(c, out i)) i = 0; w += g.AdvanceWidths[i] * size + gap; } return w; }
    public static GlyphRun Run(string f, string s, double x, double y, double size, double gap) {
        GlyphTypeface g = Face(f); ushort[] id = new ushort[s.Length]; double[] adv = new double[s.Length]; for (int k = 0; k < s.Length; k++) { ushort i; if (!g.CharacterToGlyphMap.TryGetValue(s[k], out i)) i = 0; id[k] = i; adv[k] = g.AdvanceWidths[i] * size + gap; }
#pragma warning disable 618
        return new GlyphRun(g, 0, false, size, id, new Point(x, y), adv, null, null, null, null, null, null);
#pragma warning restore 618
    }
    public static void Spaced(DrawingContext d, string f, string s, double x, double y, double size, double gap, Brush b) { if (s.Length > 0) d.DrawGlyphRun(b, Run(f, s, x, y, size, gap)); }
#pragma warning disable 618
    static FormattedText Ft(string f, string s, double size, Brush b) { return new FormattedText(s, System.Globalization.CultureInfo.InvariantCulture, FlowDirection.LeftToRight, Type(f), size, b); }
#pragma warning restore 618
    public static double Wide(string f, string s, double size) { return Ft(f, s, size, Brushes.White).WidthIncludingTrailingWhitespace; }
    public static void Text(DrawingContext d, string f, string s, double x, double y, double size, Brush b) { FormattedText t = Ft(f, s, size, b); d.DrawText(t, new Point(x, y - t.Baseline)); }
    public static BitmapSource Pic(string f, int width) {
        BitmapImage i = new BitmapImage(); i.BeginInit(); i.CacheOption = BitmapCacheOption.OnLoad; i.CreateOptions = BitmapCreateOptions.IgnoreColorProfile | BitmapCreateOptions.IgnoreImageCache; if (width > 0) i.DecodePixelWidth = width; i.UriSource = new Uri(f); i.EndInit(); i.Freeze(); return i;
    }
    public static Rect Fit(BitmapSource p, double w, double h) { double z = Math.Max(w / p.PixelWidth, h / p.PixelHeight); return new Rect((w - p.PixelWidth * z) / 2, (h - p.PixelHeight * z) / 2, p.PixelWidth * z, p.PixelHeight * z); }      // covers the box, the same cut on both sides
    public static void Cover(string from, int w, int h, string to) { BitmapSource p = Pic(from, 0); DrawingVisual v = new DrawingVisual(); RenderOptions.SetBitmapScalingMode(v, BitmapScalingMode.HighQuality); using (DrawingContext d = v.RenderOpen()) d.DrawImage(p, Fit(p, w, h)); RenderTargetBitmap r = new RenderTargetBitmap(w, h, 96, 96, PixelFormats.Pbgra32); r.Render(v); JpegBitmapEncoder e = new JpegBitmapEncoder { QualityLevel = 96 }; e.Frames.Add(BitmapFrame.Create(r)); using (System.IO.FileStream f = System.IO.File.Create(to)) e.Save(f); }
    // a CSS angle (160deg) as a WPF brush over a box of w x h
    public static Brush Slant(double deg, double w, double h, Color a, Color b) {
        double r = deg * Math.PI / 180, dx = Math.Sin(r), dy = -Math.Cos(r), l = (Math.Abs(w * dx) + Math.Abs(h * dy)) / 2; LinearGradientBrush g = new LinearGradientBrush(a, b, new Point(w / 2 - dx * l, h / 2 - dy * l), new Point(w / 2 + dx * l, h / 2 + dy * l)); g.MappingMode = BrushMappingMode.Absolute; g.Freeze(); return g;
    }
    public static BitmapSource Snap(Visual v, int w, int h) { RenderTargetBitmap r = new RenderTargetBitmap(w, h, 96, 96, PixelFormats.Pbgra32); r.Render(v); r.Freeze(); return r; }

    // three box blurs = a soft Gaussian; premultiplied pixels
    public static BitmapSource Blur(BitmapSource s, double sigma) {
        FormatConvertedBitmap c = new FormatConvertedBitmap(s, PixelFormats.Pbgra32, null, 0); int w = c.PixelWidth, h = c.PixelHeight; byte[] a = new byte[w * h * 4], b = new byte[a.Length]; c.CopyPixels(a, w * 4, 0);
        double id = Math.Sqrt(12 * sigma * sigma / 3 + 1); int wl = (int)Math.Floor(id); if (wl % 2 == 0) wl--; int m = (int)Math.Round((12 * sigma * sigma - 3 * wl * wl - 12 * wl - 9) / (-4.0 * wl - 4));
        for (int k = 0; k < 3; k++) { int r = ((k < m ? wl : wl + 2) - 1) / 2; if (r < 1) r = 1; Box(a, b, w, h, r, 4, w * 4); Box(b, a, h, w, r, w * 4, 4); }
        BitmapSource o = BitmapSource.Create(w, h, 96, 96, PixelFormats.Pbgra32, null, a, w * 4); o.Freeze(); return o;
    }
    static void Box(byte[] s, byte[] d, int n, int rows, int r, int step, int row) {
        double q = 1.0 / (2 * r + 1); for (int y = 0; y < rows; y++) for (int ch = 0; ch < 4; ch++) {
            int o = y * row + ch, sum = 0; for (int i = -r; i <= r; i++) sum += s[o + Math.Min(n - 1, Math.Max(0, i)) * step];
            for (int x = 0; x < n; x++) { d[o + x * step] = (byte)(sum * q + .5); sum += s[o + Math.Min(n - 1, x + r + 1) * step] - s[o + Math.Max(0, x - r) * step]; }
        }
    }
    // the piece of the wallpaper behind a card, as seen through frosted glass (screen pixels; k = blur in pixels)
    public static BitmapSource Glass(BitmapSource poster, int sw, int sh, Rect at, double k) {
        double f = 1.0 / Math.Max(1, Math.Round(k / 4)); int w = Math.Max(4, (int)Math.Ceiling(at.Width * f)), h = Math.Max(4, (int)Math.Ceiling(at.Height * f)), m = (int)Math.Ceiling(k * f * 3);
        double z = Math.Max((double)sw / poster.PixelWidth, (double)sh / poster.PixelHeight), ox = (sw - poster.PixelWidth * z) / 2, oy = (sh - poster.PixelHeight * z) / 2; DrawingVisual v = new DrawingVisual(); RenderOptions.SetBitmapScalingMode(v, BitmapScalingMode.HighQuality);
        using (DrawingContext d = v.RenderOpen()) { d.PushTransform(new TranslateTransform(m, m)); d.PushTransform(new ScaleTransform(f, f)); d.PushTransform(new TranslateTransform(-at.X, -at.Y)); d.DrawRectangle(Brushes.Black, null, new Rect(-9999, -9999, 29999, 29999)); d.DrawImage(poster, new Rect(ox, oy, poster.PixelWidth * z, poster.PixelHeight * z)); }
        CroppedBitmap c = new CroppedBitmap(Blur(Snap(v, w + 2 * m, h + 2 * m), k * f), new Int32Rect(m, m, w, h)); BitmapSource o = BitmapFrame.Create(c); o.Freeze(); return o;
    }
    // a soft shadow for a rounded box of w x h: returns the picture and how far it reaches beyond the box
    public static BitmapSource Shadow(double w, double h, double r, double blur, double alpha, out double reach) {
        double s = blur / 2, f = 1.0 / Math.Max(1, Math.Round(s / 5)); reach = Math.Ceiling(s * 3); DrawingVisual v = new DrawingVisual();
        using (DrawingContext d = v.RenderOpen()) { d.PushTransform(new ScaleTransform(f, f)); d.DrawRoundedRectangle(Br(Color.FromArgb((byte)(alpha * 255), 0, 0, 0)), null, new Rect(reach, reach, w, h), r, r); }
        return Blur(Snap(v, (int)Math.Ceiling((w + 2 * reach) * f), (int)Math.Ceiling((h + 2 * reach) * f)), s * f);
    }
}
