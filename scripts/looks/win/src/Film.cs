// The moving wallpaper: one thread, one decoder (Windows' own Media Foundation), one window behind the icons.
// The next pictures are always ready before they are due, also across the end of the film, so the loop has no black and no frozen moment.
// Three ways to draw, best first: graphics card (decoder + copy on the card), the same without a card (WARP, tests only), plain memory.
// While paused the thread sleeps and costs nothing. If anything fails, the still picture (the Windows wallpaper) is what he sees.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Threading;

class Film {
    const CallingConvention S = CallingConvention.StdCall;
    [UnmanagedFunctionPointer(S)] delegate int SetU32(IntPtr t, ref Guid k, uint v);
    [UnmanagedFunctionPointer(S)] delegate int SetU64(IntPtr t, ref Guid k, ulong v);
    [UnmanagedFunctionPointer(S)] delegate int GetU64(IntPtr t, ref Guid k, out ulong v);
    [UnmanagedFunctionPointer(S)] delegate int GetU32(IntPtr t, ref Guid k, out uint v);
    [UnmanagedFunctionPointer(S)] delegate int SetGuid(IntPtr t, ref Guid k, ref Guid v);
    [UnmanagedFunctionPointer(S)] delegate int SetUnk(IntPtr t, ref Guid k, IntPtr v);
    [UnmanagedFunctionPointer(S)] delegate int SelStream(IntPtr t, uint i, int on);
    [UnmanagedFunctionPointer(S)] delegate int NativeType(IntPtr t, uint i, uint n, out IntPtr mt);
    [UnmanagedFunctionPointer(S)] delegate int CurType(IntPtr t, uint i, out IntPtr mt);
    [UnmanagedFunctionPointer(S)] delegate int PutType(IntPtr t, uint i, IntPtr r, IntPtr mt);
    [UnmanagedFunctionPointer(S)] delegate int Seek(IntPtr t, ref Guid f, ref PV v);
    [UnmanagedFunctionPointer(S)] delegate int Read(IntPtr t, uint i, uint f, out uint act, out uint fl, out long ts, out IntPtr s);
    [UnmanagedFunctionPointer(S)] delegate int PresAttr(IntPtr t, uint i, ref Guid k, out PV v);
    [UnmanagedFunctionPointer(S)] delegate int OutPtr(IntPtr t, out IntPtr b);
    [UnmanagedFunctionPointer(S)] delegate int IdxPtr(IntPtr t, uint i, out IntPtr b);
    [UnmanagedFunctionPointer(S)] delegate int Lock2D(IntPtr t, out IntPtr p, out int pitch);
    [UnmanagedFunctionPointer(S)] delegate int LockB(IntPtr t, out IntPtr p, out int max, out int cur);
    [UnmanagedFunctionPointer(S)] delegate int Plain(IntPtr t);
    [UnmanagedFunctionPointer(S)] delegate int GetRes(IntPtr t, ref Guid iid, out IntPtr r);
    [UnmanagedFunctionPointer(S)] delegate int OutU32(IntPtr t, out uint v);
    [UnmanagedFunctionPointer(S)] delegate int ResetDev(IntPtr t, IntPtr dev, uint token);
    [UnmanagedFunctionPointer(S)] delegate int Bool1(IntPtr t, int on);
    [UnmanagedFunctionPointer(S)] delegate int ForHwnd(IntPtr t, IntPtr dev, IntPtr h, ref SCD d, IntPtr fs, IntPtr o, out IntPtr sc);
    [UnmanagedFunctionPointer(S)] delegate int PresentD(IntPtr t, uint sync, uint f);
    [UnmanagedFunctionPointer(S)] delegate int GetBuf(IntPtr t, uint i, ref Guid iid, out IntPtr r);
    [UnmanagedFunctionPointer(S)] delegate void CopySub(IntPtr t, IntPtr dst, uint ds, uint x, uint y, uint z, IntPtr src, uint ss, ref BOX b);
    [UnmanagedFunctionPointer(S)] delegate void VoidCall(IntPtr t);
    [StructLayout(LayoutKind.Sequential)] struct PV { public ushort vt, a, b, c; public long v, w; }
    [StructLayout(LayoutKind.Sequential)] struct SCD { public uint w, h, fmt; public int stereo; public uint n, q, usage, bufs, scaling, effect, alpha, flags; }
    [StructLayout(LayoutKind.Sequential)] struct BOX { public uint l, t, f, r, b, k; }

    [DllImport("mfplat.dll")] static extern int MFStartup(uint v, uint f);
    [DllImport("mfplat.dll")] static extern int MFShutdown();
    [DllImport("mfplat.dll")] static extern int MFCreateAttributes(out IntPtr a, uint n);
    [DllImport("mfplat.dll")] static extern int MFCreateMediaType(out IntPtr a);
    [DllImport("mfplat.dll")] static extern int MFCreateDXGIDeviceManager(out uint token, out IntPtr m);
    [DllImport("mfreadwrite.dll", CharSet = CharSet.Unicode)] static extern int MFCreateSourceReaderFromURL(string u, IntPtr a, out IntPtr r);
    [DllImport("d3d11.dll")] static extern int D3D11CreateDevice(IntPtr ad, int type, IntPtr sw, uint flags, IntPtr lv, uint n, uint sdk, out IntPtr dev, out int level, out IntPtr ctx);

    static Guid LOW = new Guid("9c27891a-ed7a-40e1-88e8-b22727a024ee"), MT_MAJOR = new Guid("48eba18e-f8c9-4687-bf11-0a74c9f96a8f"), MT_SUB = new Guid("f7e34c9a-42e8-4714-b74b-cb29d72c35e5"), MT_SIZE = new Guid("1652c33d-d6b2-4012-b834-72030849a37d"), MT_RATE = new Guid("c459a2e8-3d2c-4e44-b132-fee5156c7bb0"), MT_STRIDE = new Guid("644b4e48-1e02-4516-b0eb-c01ca9d49ac6"),
        VIDEO = new Guid("73646976-0000-0010-8000-00AA00389B71"), RGB32 = new Guid("00000016-0000-0010-8000-00AA00389B71"), ARGB32 = new Guid("00000015-0000-0010-8000-00AA00389B71"),
        SR_D3D = new Guid("ec822da2-e1e9-4b29-a0d8-563c719f5269"), SR_VP = new Guid("fb394f3d-ccf1-42ee-bbb3-f9b845d5681d"), SR_AVP = new Guid("0f81da2c-b537-4672-a8b2-a681b17307a3"), RW_HW = new Guid("a634a91c-822b-41b9-a494-4de4643612b0"), PD_DUR = new Guid("6c990d33-bb8e-477a-8598-0d5d96fcd88a");
    const uint VS = 0xFFFFFFFC, MEDIA = 0xFFFFFFFF;

    class Pic { public IntPtr s; public long due; public int loop; }
    readonly IntPtr win; readonly int W, H; readonly string file, mode; readonly Action<string> log;
    Thread th; volatile bool stop; readonly ManualResetEvent go = new ManualResetEvent(false); readonly ManualResetEvent first = new ManualResetEvent(false);
    IntPtr dev, ctx, mgr, chain, reader, timer; int cw, ch; bool card; long length; long loopAt; int loops;
    public volatile bool Playing; public string Way = ""; public int Shown, Loops, Late, Back; public double WorstLoopMs, WorstMs; public event Action Started;

    public Film(IntPtr win, int w, int h, string file, Action<string> log) { this.win = win; W = w; H = h; this.file = file; this.log = log; mode = Environment.GetEnvironmentVariable("LOOKS_FILM") ?? ""; }
    public void Start() { th = new Thread(Run); th.IsBackground = true; th.SetApartmentState(ApartmentState.MTA); th.Name = "film"; th.Priority = ThreadPriority.AboveNormal; th.Start(); }
    public void Play(bool on) { if (on) go.Set(); else go.Reset(); }
    public bool WaitFirst(int ms) { return first.WaitOne(ms); }
    public void Stop() { stop = true; go.Set(); if (th != null && !th.Join(4000)) log("film: the thread did not end"); th = null; }

    void Run() {
        int bad = 0; if (N0(MFStartup(0x20070, 1)) < 0) { log("film: no Media Foundation"); return; }
        timer = N.CreateWaitableTimerEx(IntPtr.Zero, null, 2, 0x1F0003); if (timer == IntPtr.Zero) timer = N.CreateWaitableTimerEx(IntPtr.Zero, null, 0, 0x1F0003);
        while (!stop) {
            go.WaitOne(); if (stop) break; string err = "";
            foreach (string way in mode != "" ? new[] { mode } : bad >= 2 ? new[] { "memory" } : new[] { "card", "memory" }) {          // the card failed twice: the plain way, which always works
                try { Open(way); Way = way; log("film: " + way + " " + Path.GetFileName(file) + " " + cw + "x" + ch + " for " + W + "x" + H + ", " + (length / 10000000.0).ToString("0.0") + " s"); err = ""; break; } catch (Exception e) { err += way + ": " + e.Message + " 0x" + e.HResult.ToString("x8") + "; "; Close(); }
            }
            if (err != "") { log("film: cannot play here (" + err + ")"); break; }
            int had = Shown; try { Loop(); } catch (Exception e) { if (Shown - had > 3000) bad = 0; log("film: " + e.Message + " 0x" + e.HResult.ToString("x8")); bad++; }
            Close(); Playing = false; if (stop) break; if (bad > 5) log("film: it stands still, the next try in ten minutes"); for (int i = 0; i < (bad > 5 ? 6000 : 20 * bad) && !stop; i++) Thread.Sleep(100);
        }
        Close(); MFShutdown(); if (timer != IntPtr.Zero) N.CloseHandle(timer);
    }
    static int N0(int hr) { return hr; }

    void Open(string way) {
        card = way != "memory"; IntPtr at = IntPtr.Zero, mt = IntPtr.Zero, nt = IntPtr.Zero;
        try {
            N.Ok(MFCreateAttributes(out at, 4), "attributes"); if (Environment.GetEnvironmentVariable("LOOKS_LOW") != "0") N.Call<SetU32>(at, 21)(at, ref LOW, 1);
            if (card) {
                int lv; N.Ok(D3D11CreateDevice(IntPtr.Zero, way == "warp" ? 5 : 1, IntPtr.Zero, 0x20 | (way == "warp" ? 0u : 0x800u), IntPtr.Zero, 0, 7, out dev, out lv, out ctx), "device");
                if (way == "card" && IsBasic()) throw new Exception("no graphics card");
                IntPtr mtp = N.Ask(dev, "9B7E4E00-342C-4106-A19F-4F2704F689F0"); if (mtp != IntPtr.Zero) { N.Call<Bool1>(mtp, 5)(mtp, 1); N.Free(ref mtp); }
                uint tok; N.Ok(MFCreateDXGIDeviceManager(out tok, out mgr), "manager"); N.Ok(N.Call<ResetDev>(mgr, 7)(mgr, dev, tok), "manager device");
                N.Call<SetUnk>(at, 27)(at, ref SR_D3D, mgr); N.Call<SetU32>(at, 21)(at, ref RW_HW, 1); N.Call<SetU32>(at, 21)(at, ref SR_AVP, 1);
            } else N.Call<SetU32>(at, 21)(at, ref SR_AVP, 1);
            N.Ok(MFCreateSourceReaderFromURL(file, at, out reader), "open");
            N.Call<SelStream>(reader, 4)(reader, 0xFFFFFFFE, 0); N.Ok(N.Call<SelStream>(reader, 4)(reader, VS, 1), "stream");
            N.Ok(N.Call<NativeType>(reader, 5)(reader, VS, 0, out nt), "type"); ulong sz; N.Ok(N.Call<GetU64>(nt, 8)(nt, ref MT_SIZE, out sz), "size"); int vw = (int)(sz >> 32), vh = (int)(sz & 0xFFFFFFFF);
            double k = Math.Max((double)W / vw, (double)H / vh); cw = Math.Max(W, (int)Math.Round(vw * k / 2) * 2); ch = Math.Max(H, (int)Math.Round(vh * k / 2) * 2);     // cover the screen, cut the rest
            N.Ok(MFCreateMediaType(out mt), "media type"); N.Call<SetGuid>(mt, 24)(mt, ref MT_MAJOR, ref VIDEO); if (card) N.Call<SetGuid>(mt, 24)(mt, ref MT_SUB, ref ARGB32); else N.Call<SetGuid>(mt, 24)(mt, ref MT_SUB, ref RGB32);
            N.Call<SetU64>(mt, 22)(mt, ref MT_SIZE, ((ulong)cw << 32) | (uint)ch); N.Ok(N.Call<PutType>(reader, 7)(reader, VS, IntPtr.Zero, mt), "output");
            PV d; length = N.Call<PresAttr>(reader, 12)(reader, MEDIA, ref PD_DUR, out d) >= 0 ? d.v : 0;
            if (card) Chain();
        } finally { N.Free(ref at); N.Free(ref mt); N.Free(ref nt); }
    }
    bool IsBasic() {        // Windows' "basic" driver is the processor pretending: then plain memory is cheaper
        IntPtr x = N.Ask(dev, "54ec77fa-1377-44e6-8c32-88fd5f44c84c"), a = IntPtr.Zero; if (x == IntPtr.Zero) return true;
        try { if (N.Call<OutPtr>(x, 7)(x, out a) < 0) return true; IntPtr m = Marshal.AllocHGlobal(400); try { N.Call<DescD>(a, 8)(a, m); string s = Marshal.PtrToStringUni(m, 128); int z = s.IndexOf('\0'); s = z >= 0 ? s.Substring(0, z) : s; log("film: graphics = " + s); return Marshal.ReadInt32(m, 256) == 0x1414; } finally { Marshal.FreeHGlobal(m); } } finally { N.Free(ref a); N.Free(ref x); }
    }
    [UnmanagedFunctionPointer(S)] delegate int DescD(IntPtr t, IntPtr d);
    void Chain() {
        IntPtr x = N.Ask(dev, "54ec77fa-1377-44e6-8c32-88fd5f44c84c"), a = IntPtr.Zero, f = IntPtr.Zero;
        try {
            N.Ok(N.Call<OutPtr>(x, 7)(x, out a), "adapter"); Guid g = new Guid("50c83a1c-e072-4c48-87b0-3630fa36a6d0"); N.Ok(N.Call<GetRes>(a, 6)(a, ref g, out f), "factory"); int hr = -1;
            foreach (uint eff in new uint[] { 4, 1 }) {
                SCD d = new SCD(); d.w = (uint)W; d.h = (uint)H; d.fmt = 87; d.n = 1; d.usage = 0x20; d.bufs = 2; d.scaling = 0; d.effect = eff; d.alpha = eff == 4 ? 3u : 0u; hr = N.Call<ForHwnd>(f, 15)(f, dev, win, ref d, IntPtr.Zero, IntPtr.Zero, out chain);
                if (hr >= 0) break; log("film: swap " + eff + " 0x" + hr.ToString("x8"));
            }
            N.Ok(hr, "swap chain"); IntPtr d1 = N.Ask(dev, "77db970f-6276-48ba-ba28-070143b4392c"); if (d1 != IntPtr.Zero) { N.Call<Bool1>(d1, 12)(d1, 1); N.Free(ref d1); }
        } finally { N.Free(ref f); N.Free(ref a); N.Free(ref x); }
    }
    void Close() { N.Free(ref reader); N.Free(ref chain); N.Free(ref mgr); if (ctx != IntPtr.Zero) { N.Call<VoidCall>(ctx, 110)(ctx); N.Call<VoidCall>(ctx, 111)(ctx); } N.Free(ref ctx); N.Free(ref dev); }

    // the next picture, with the time it is due counted from the very first start; at the end of the film the clock runs on
    Pic Next() {
        for (int empty = 0; empty < 200; empty++) {
            uint act, fl; long ts; IntPtr s; N.Ok(N.Call<Read>(reader, 9)(reader, VS, 0, out act, out fl, out ts, out s), "read");
            if ((fl & 1) != 0) { N.Free(ref s); throw new Exception("the decoder stopped"); }
            if (s != IntPtr.Zero) { if (ts < lastTs) Back++; lastTs = ts; return new Pic { s = s, due = loopAt + ts, loop = loops }; }
            if ((fl & 2) != 0) { loopAt += Math.Max(length > 0 && Math.Abs(length - lastTs) < 2000000 ? length : 0, lastTs + 333333); loops++; lastTs = 0; PV v = new PV(); v.vt = 20; v.v = 0; Guid z = Guid.Empty; N.Ok(N.Call<Seek>(reader, 8)(reader, ref z, ref v), "back to the start"); }
        }
        throw new Exception("no pictures");
    }
    long lastTs;

    // ---- reading ahead on its own thread: one picture as a rule, a few more just before the end, because going back to the start takes the decoder a moment
    readonly Queue<Pic> ready = new Queue<Pic>(); Thread feeder; bool feed; Exception broke;
    void Feed() {
        try {
            while (true) {
                lock (ready) { while (feed && ready.Count >= (length > 0 && lastTs > length - 3000000 || lastTs < 340000 && loops > 0 ? 3 : 1)) Monitor.Wait(ready); if (!feed) return; }
                Pic p = Next(); lock (ready) { if (!feed) { N.Free(ref p.s); return; } ready.Enqueue(p); Monitor.PulseAll(ready); }
            }
        } catch (Exception e) { lock (ready) { broke = e; Monitor.PulseAll(ready); } }
    }
    Pic Take() { lock (ready) { while (ready.Count == 0) { if (broke != null) throw broke; if (stop) return null; if (!Monitor.Wait(ready, 5000) && ready.Count == 0) throw new Exception("no picture for 5 seconds"); } Pic p = ready.Dequeue(); Monitor.PulseAll(ready); return p; } }

    void Loop() {
        Stopwatch w = Stopwatch.StartNew(); long shift = 0; loopAt = 0; loops = 0; lastTs = 0; double prev = -1; int prevLoop = 0; WorstMs = 0; broke = null; feed = true; feeder = new Thread(Feed); feeder.IsBackground = true; feeder.SetApartmentState(ApartmentState.MTA); feeder.Name = "film ahead"; feeder.Start(); Pic p = null;
        try {
            p = Take(); if (p == null) return; shift = w.Elapsed.Ticks - p.due;
            while (!stop) {
                if (!go.WaitOne(0)) { Playing = false; go.WaitOne(); if (stop) return; shift = w.Elapsed.Ticks - p.due; prev = -1; }
                long wait = p.due + shift - w.Elapsed.Ticks; if (wait > 5000000) { shift -= wait; wait = 0; }
                if (wait > 2000) { long d = -wait; N.SetWaitableTimer(timer, ref d, 0, IntPtr.Zero, IntPtr.Zero, false); N.WaitForSingleObject(timer, 600); } else if (wait < -1500000) { shift -= wait; Late++; }        // the PC was busy: go on from here, never race
                Draw(p.s); double now = w.Elapsed.TotalMilliseconds; if (prev >= 0) { double gap = now - prev; if (p.loop != prevLoop) { Loops++; if (gap > WorstLoopMs) WorstLoopMs = gap; log("film: loop " + Loops + ", " + gap.ToString("0") + " ms between the last and the first picture"); } else if (gap > WorstMs) WorstMs = gap; }
                prev = now; prevLoop = p.loop; Shown++; if (!Playing) { Playing = true; first.Set(); Action a = Started; if (a != null) a(); }
                N.Free(ref p.s); p = null; p = Take(); if (p == null) return;
            }
        } finally { if (p != null) N.Free(ref p.s); lock (ready) { feed = false; Monitor.PulseAll(ready); } if (!feeder.Join(4000)) log("film: reading ahead did not end"); while (ready.Count > 0) { Pic q = ready.Dequeue(); N.Free(ref q.s); } }
    }
    void Draw(IntPtr s) {
        IntPtr b = IntPtr.Zero;
        try {
            N.Ok(card ? N.Call<IdxPtr>(s, 40)(s, 0, out b) : N.Call<OutPtr>(s, 41)(s, out b), "buffer");
            if (card) {
                IntPtr x = N.Ask(b, "e7174cfa-1c9e-48b1-8866-626226bfc258"), tex = IntPtr.Zero, back = IntPtr.Zero; if (x == IntPtr.Zero) throw new Exception("the picture is not on the card");
                try {
                    Guid t2 = new Guid("6f15aaf2-d208-4e89-9ab4-489535d34f9c"); N.Ok(N.Call<GetRes>(x, 3)(x, ref t2, out tex), "texture"); uint sub; N.Call<OutU32>(x, 4)(x, out sub); N.Ok(N.Call<GetBuf>(chain, 9)(chain, 0, ref t2, out back), "back");
                    BOX c = new BOX(); c.l = (uint)((cw - W) / 2); c.t = (uint)((ch - H) / 2); c.r = c.l + (uint)W; c.b = c.t + (uint)H; c.k = 1; N.Call<CopySub>(ctx, 46)(ctx, back, 0, 0, 0, 0, tex, sub, ref c);
                } finally { N.Free(ref back); N.Free(ref tex); N.Free(ref x); }
                N.Ok(N.Call<PresentD>(chain, 8)(chain, 0, 0), "show");
            } else {
                IntPtr b2 = N.Ask(b, "7DC9D5F9-9ED9-44ec-9BBF-0600BB589FBB"), p; int pitch, mx, cu; if (b2 != IntPtr.Zero) N.Ok(N.Call<Lock2D>(b2, 3)(b2, out p, out pitch), "lock"); else { N.Ok(N.Call<LockB>(b, 3)(b, out p, out mx, out cu), "lock"); pitch = cw * 4; }
                try {
                    int ox = (cw - W) / 2, oy = (ch - H) / 2, st = Math.Abs(pitch); N.BMI i = new N.BMI(); i.size = 40; i.w = st / 4; i.planes = 1; i.bits = 32; i.h = pitch > 0 ? -H : H; long top = p.ToInt64() + (long)pitch * (pitch > 0 ? oy : oy + H - 1);
                    IntPtr dc = N.GetDC(win); try { N.StretchDIBits(dc, 0, 0, W, H, ox, 0, W, H, new IntPtr(top), ref i, 0, 0xCC0020); } finally { N.ReleaseDC(win, dc); }
                } finally { if (b2 != IntPtr.Zero) { N.Call<Plain>(b2, 4)(b2); N.Free(ref b2); } else N.Call<Plain>(b, 4)(b); }
            }
        } finally { N.Free(ref b); }
    }
}
