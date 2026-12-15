// Minimal NinjaScript Indicator stubs (night-1215-chronos): enough for ninjatrader/LE_BarFeed.cs to compile as C# 5 under mono
// (tests/test_chronos_feed.py). Syntax + names only, not NinjaTrader behaviour.
using System;
using System.Collections.Generic;
namespace System.ComponentModel.DataAnnotations { public class DisplayAttribute : Attribute { public string Name{get;set;} public int Order{get;set;} public string GroupName{get;set;} public string Description{get;set;} } public class RangeAttribute : Attribute { public RangeAttribute(int a, int b){} } }
namespace System.Windows.Media { public class Brush {} }
namespace System.Windows.Input { public class Key {} }
namespace NinjaTrader.Gui { public class Stroke {} }
namespace NinjaTrader.Gui.Chart { public class ChartControl {} }
namespace NinjaTrader.Gui.SuperDom { public class X {} }
namespace NinjaTrader.Gui.Tools { public class Y {} }
namespace NinjaTrader.Core.FloatingPoint { public class Z {} }
namespace NinjaTrader.NinjaScript.DrawingTools { public class W {} }
namespace NinjaTrader.NinjaScript
{
    public class NinjaScriptPropertyAttribute : Attribute {}
    public enum Calculate { OnBarClose, OnEachTick }
    public class PriceSeries { public double this[int i] { get { return 0; } } }
    public class TimeSeries { public DateTime this[int i] { get { return DateTime.Now; } } }
}
namespace NinjaTrader.NinjaScript.Indicators
{
    public class Indicator : NinjaTrader.NinjaScript.NinjaScriptBase
    {
        public string Description, Name;
        public NinjaTrader.NinjaScript.Calculate Calculate;
        public bool IsOverlay, DisplayInDataBox, DrawOnPricePanel, IsSuspendedWhileInactive, PaintPriceMarkers;
        public NinjaTrader.Data.BarsPeriod BarsPeriod;
        public NinjaTrader.Cbi.Instrument Instrument;
        public int BarsInProgress;
        public int[] CurrentBars;
        public NinjaTrader.Data.Bars[] BarsArray;
        public NinjaTrader.NinjaScript.TimeSeries[] Times;
        public NinjaTrader.NinjaScript.PriceSeries[] Opens, Highs, Lows, Closes, Volumes;
        public void AddDataSeries(NinjaTrader.Data.BarsPeriodType t, int v) {}
        public void Print(string s) {} public void Log(string s, NinjaTrader.Cbi.LogLevel l) {}
        protected virtual void OnStateChange() {}
        protected virtual void OnBarUpdate() {}
        protected virtual void OnMarketData(NinjaTrader.Data.MarketDataEventArgs e) {}
    }
}
