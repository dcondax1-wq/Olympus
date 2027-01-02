// "Olympus Looks": five pictures, three switches, and the way back. Opens with Ctrl + Alt + L, from the dock and from the Start menu.
using System;
using System.Collections.Generic;
using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Interop;
using System.Windows.Media;
using System.Windows.Media.Imaging;

class Picker : Window {
    readonly string files; readonly Settings set; readonly Action<string> pick; readonly Action<string, bool> flip; readonly Action undo; readonly List<Action> paint = new List<Action>(); TextBlock say; bool gone;
    public Picker(string files, Settings set, Action<string> pick, Action<string, bool> flip, Action undo) {
        this.files = files; this.set = set; this.pick = pick; this.flip = flip; this.undo = undo; Title = "Olympus Looks"; Background = Ink.Br(Color.FromRgb(9, 9, 12)); Foreground = Brushes.White; FontFamily = Ink.Family("Inter 400"); FontSize = 15; ResizeMode = ResizeMode.CanMinimize; SizeToContent = SizeToContent.WidthAndHeight; WindowStartupLocation = WindowStartupLocation.CenterScreen; UseLayoutRounding = true; RenderOptions.SetBitmapScalingMode(this, BitmapScalingMode.HighQuality);
        try { string i = Icons.LogoPng(set.Look, "windows"); if (i != null) Icon = Ink.Pic(i, 64); } catch { }
        StackPanel all = new StackPanel { Margin = new Thickness(34, 26, 34, 28) }; all.Children.Add(Text("Pick a look", "Inter 600", 26, 1)); say = Text("", "Inter 400", 15, .66); say.Margin = new Thickness(0, 4, 0, 20); all.Children.Add(say);
        StackPanel row = new StackPanel { Orientation = Orientation.Horizontal }; foreach (Look l in Look.All) row.Children.Add(Card(l)); all.Children.Add(row);
        StackPanel sw = new StackPanel { Orientation = Orientation.Horizontal, Margin = new Thickness(0, 26, 0, 0) }; sw.Children.Add(Switch("Clock and widgets", "widgets", delegate { return set.Widgets; })); sw.Children.Add(Switch("Moving", "moving", delegate { return set.Moving; })); sw.Children.Add(Switch("Dock", "dock", delegate { return set.Dock; })); all.Children.Add(sw);
        Border back = new Border { CornerRadius = new CornerRadius(11), Padding = new Thickness(18, 10, 18, 11), Margin = new Thickness(0, 26, 0, 0), HorizontalAlignment = HorizontalAlignment.Left, Background = Ink.White(.07), BorderBrush = Ink.White(.16), BorderThickness = new Thickness(1), Cursor = Cursors.Hand, Focusable = true, Child = Text("Put my old desktop back", "Inter 500", 15, 1) }; Press(back, delegate { if (gone) return; gone = true; say.Text = "Putting your old desktop back. The screen blinks once."; back.Opacity = .4; Dispatcher.BeginInvoke(undo, System.Windows.Threading.DispatcherPriority.Background); }); all.Children.Add(back);
        Content = all; Paint(); SourceInitialized += delegate { int on = 1; IntPtr h = new WindowInteropHelper(this).Handle; N.DwmSetWindowAttribute(h, 20, ref on, 4); int dark = 0x000C0909; N.DwmSetWindowAttribute(h, 35, ref dark, 4); }; PreviewKeyDown += delegate(object o, KeyEventArgs e) { if (e.Key == Key.Escape) Close(); };
    }
    static TextBlock Text(string s, string f, double size, double a) { return new TextBlock { Text = s, FontFamily = Ink.Family(f), FontSize = size, Foreground = Ink.White(a), TextWrapping = TextWrapping.Wrap }; }
    static void Press(Border b, Action a) { b.Cursor = Cursors.Hand; b.Focusable = true; b.FocusVisualStyle = null; b.MouseLeftButtonUp += delegate { a(); }; b.KeyDown += delegate(object o, KeyEventArgs e) { if (e.Key == Key.Enter || e.Key == Key.Space) { a(); e.Handled = true; } }; }
    UIElement Card(Look l) {
        BitmapSource p = null; try { p = Ink.Pic(Path.Combine(files, l.Id + ".jpg"), 420); } catch { } Border pic = new Border { Width = 210, Height = 131, CornerRadius = new CornerRadius(12), Background = p == null ? (Brush)Ink.White(.1) : new ImageBrush(p) { Stretch = Stretch.UniformToFill } }, ring = new Border { CornerRadius = new CornerRadius(15), BorderThickness = new Thickness(2.5), Padding = new Thickness(2.5), Child = pic, HorizontalAlignment = HorizontalAlignment.Left };
        TextBlock n = Text(l.Name, "Inter 600", 15, 1), t = Text(l.Say, "Inter 400", 13.5, .66); n.Margin = new Thickness(5, 9, 0, 2); t.Margin = new Thickness(5, 0, 0, 0); t.Width = 205; t.HorizontalAlignment = HorizontalAlignment.Left; StackPanel s = new StackPanel(); s.Children.Add(ring); s.Children.Add(n); s.Children.Add(t); Border b = new Border { Child = s, Margin = new Thickness(0, 0, l.Id == "neon" ? 0 : 14, 0), Background = Brushes.Transparent, ToolTip = null };
        Press(b, delegate { if (gone || set.Look == l.Id) return; pick(l.Id); Paint(); }); b.MouseEnter += delegate { if (set.Look != l.Id) ring.BorderBrush = Ink.White(.35); }; b.MouseLeave += delegate { Paint(); }; b.GotKeyboardFocus += delegate { if (set.Look != l.Id) ring.BorderBrush = Ink.White(.35); }; b.LostKeyboardFocus += delegate { Paint(); };
        paint.Add(delegate { ring.BorderBrush = set.Look == l.Id ? Ink.Br(l.A) : Ink.White(.0); }); return b;
    }
    UIElement Switch(string name, string id, Func<bool> on) {
        Border knob = new Border { Width = 20, Height = 20, CornerRadius = new CornerRadius(10), Background = Brushes.White, Margin = new Thickness(3) }, track = new Border { Width = 46, Height = 26, CornerRadius = new CornerRadius(13), Child = knob }; TextBlock t = Text(name, "Inter 500", 15, 1); t.VerticalAlignment = VerticalAlignment.Center; t.Margin = new Thickness(11, 0, 0, 1); StackPanel s = new StackPanel { Orientation = Orientation.Horizontal }; s.Children.Add(track); s.Children.Add(t); Border b = new Border { Child = s, Background = Brushes.Transparent, Margin = new Thickness(0, 0, 38, 0), Padding = new Thickness(0, 4, 0, 4) };
        Press(b, delegate { if (gone) return; flip(id, !on()); Paint(); }); paint.Add(delegate { bool v = on(); knob.HorizontalAlignment = v ? HorizontalAlignment.Right : HorizontalAlignment.Left; track.Background = v ? Ink.Br(Look.Get(set.Look).A) : Ink.White(.18); }); return b;
    }
    public void Paint() { say.Text = gone ? say.Text : "Your desktop, logos, clock and dock change together."; foreach (Action a in paint) a(); }
}
