"""day-wsbrain 2026-12-07: Wall Street pack (engine/xmkt.py), order-book recorder (ninjatrader/LE_DepthRec.cs + engine/depthrec.py),
Market Brain brief (engine/wsbrain.py + tools/pc_report "wb" block + nq/wsbrief.js). All DATA / DISPLAY only.

    python -X utf8 -m tests.test_wsbrain        (~20 s; the C# part needs mono mcs, else SKIP)

a. pack: front names + rolls per root, `tickrec instruments --add-pack wallstreet` writes the pack into instruments.txt (NQ / ES kept),
   the pack choice survives enable / disable, the disk cap leaves the pack out (NQ stays), remove-pack takes it out.
b. ingest: pack raw files -> data/xmkt 1-minute bars with buy / sell (never data/ticks), raw deleted after RAW_KEEP_DAYS, a pack
   backfill file is dropped, NinjaTrader minute export import.
c. LE_DepthRec.cs: no Account / order / ATI code, C# 5; compiles against NtStubs.cs AND together with LE_TickRec.cs (NinjaTrader
   builds every script into one assembly); behaviour driver (tests/nt_stub/DepthRecDriver.cs) ALL PASS; LE_TickRec backfills
   NQ / ES only and skips its own depth while LE_DepthRec is on; ns_sync knows the file and its build id is stamped.
d. depthrec: enable writes the flag + the NQ front contract, low disk pauses / resumes, ingest keeps the flow columns, tickrec's
   own depth ingest leaves a day LE_DepthRec owns alone, the summary reads a pulled level and a thin book.
e. wsbrain: labels from fixture data (range multipliers = the proven ones), headline, tiny <= 200 bytes, slots, the log line;
   pc_report: "wb" in the CORE, dropped FIRST when the post is too big, kick once per slot; nq/wsbrief.js view.
f. safety: none of the three modules imports a trading module, and no bot module imports them.
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
STUB = os.path.join(ROOT, "tests", "nt_stub")
P = F = 0


def ok(c, what):
    global P, F
    print(("PASS " if c else "FAIL ") + what, flush=True)
    if c:
        P += 1
    else:
        F += 1


class Sandbox:
    """Temp NinjaTrader folder + temp data paths for tickrec / xmkt / depthrec / wsbrain; restored on exit."""

    def __enter__(self):
        from engine import tickrec as T, xmkt as X, depthrec as D, wsbrain as W
        self.T, self.X, self.D, self.W = T, X, D, W
        self.tmp = tempfile.mkdtemp(prefix="le_wsbrain_")
        self.nd = os.path.join(self.tmp, "NinjaTrader 8")
        os.makedirs(os.path.join(self.nd, "le_ticks"))
        data = os.path.join(self.tmp, "data")
        os.makedirs(data)
        self.keep = {(T, "TICK_DIR"): T.TICK_DIR, (T, "CFG_PATH"): T.CFG_PATH, (T, "DEPTH_DIR"): T.DEPTH_DIR, (X, "XDIR"): X.XDIR,
                     (D, "CFG_PATH"): D.CFG_PATH, (D, "SUM_DIR"): D.SUM_DIR, (D, "SUM_LATEST"): D.SUM_LATEST,
                     (W, "DATA"): W.DATA, (W, "OUT"): W.OUT, (W, "TINY"): W.TINY, (W, "LOG"): W.LOG, (W, "LOCK"): W.LOCK,
                     (T, "_et_today"): T._et_today}
        T.TICK_DIR, T.CFG_PATH, T.DEPTH_DIR = os.path.join(data, "ticks"), os.path.join(data, "tickrec.json"), os.path.join(data, "depth")
        X.XDIR = os.path.join(data, "xmkt")
        D.CFG_PATH, D.SUM_DIR, D.SUM_LATEST = os.path.join(data, "depthrec.json"), os.path.join(data, "depth_summary"), os.path.join(data, "depth_summary.json")
        W.DATA, W.OUT, W.TINY, W.LOG, W.LOCK = data, os.path.join(data, "wsbrain.json"), os.path.join(data, "wsbrain_tiny.json"), \
            os.path.join(data, "wsbrain_log.jsonl"), os.path.join(data, "wsbrain.lock")
        self.data = data
        self.env = {k: os.environ.get(k) for k in ("OLYMPUS_NT_DIR", "OLYMPUS_XMKT_FREE_GB", "OLYMPUS_DEPTH_FREE_GB", T.ENV)}
        os.environ["OLYMPUS_NT_DIR"] = self.nd
        os.environ["OLYMPUS_XMKT_FREE_GB"] = "100"
        os.environ["OLYMPUS_DEPTH_FREE_GB"] = "100"
        os.environ.pop(T.ENV, None)
        return self

    def __exit__(self, *a):
        for (mod, name), v in self.keep.items():
            setattr(mod, name, v)
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ a. pack
def part_a():
    from engine import xmkt as X
    d = dt.date(2026, 12, 7)
    names = {r: X.front_name(r, d) for r in ("NQ", "ES", "ZN", "6E", "CL", "GC", "RTY", "YM", "VX")}
    ok(names == {"NQ": "NQ 12-26", "ES": "ES 12-26", "ZN": "ZN 03-27", "6E": "6E 03-27", "CL": "CL 01-27", "GC": "GC 02-27",
                 "RTY": "RTY 12-26", "YM": "YM 12-26", "VX": "VX 12-26"}, "front names Dec 7 2026: %s" % names)
    ok(X.front_name("RTY", dt.date(2026, 12, 10)) == "RTY 03-27" and X.front_name("YM", dt.date(2026, 12, 9)) == "YM 12-26",
       "RTY / YM roll with NQ (Dec 10)")
    ok(X.front_name("CL", dt.date(2026, 12, 15)) == "CL 01-27" and X.front_name("CL", dt.date(2026, 12, 16)) == "CL 02-27",
       "CL rolls Dec 16 (6 days before the Jan contract's last trade Dec 22)")
    ok(X.front_name("GC", dt.date(2027, 1, 24)) == "GC 02-27" and X.front_name("GC", dt.date(2027, 1, 25)) == "GC 04-27",
       "GC Feb -> Apr on Jan 25 (6 days before the month-end first notice)")
    ok(X.front_name("ZN", dt.date(2027, 2, 20)) == "ZN 03-27" and X.front_name("ZN", dt.date(2027, 2, 21)) == "ZN 06-27",
       "ZN Mar -> Jun on Feb 21 (a week before first notice)")
    ok(X.front_name("VX", dt.date(2026, 12, 8)) == "VX 12-26" and X.front_name("VX", dt.date(2026, 12, 9)) == "VX 01-27",
       "VX Dec -> Jan on Dec 9 (a week before the Dec 16 settlement)")
    # every root, every day of 2 years: a front name exists, and it changes at most once a month (no flip-flop)
    flips, d0, last = 0, dt.date(2026, 1, 1), {}
    for k in range(730):
        day = d0 + dt.timedelta(days=k)
        for r in X.PACKS["wallstreet"]:
            n = X.front_name(r, day)
            if r in last and last[r][0] != n:
                flips += last[r][1] is not None and (day - last[r][1]).days < 25
                last[r] = (n, day)
            last.setdefault(r, (n, None))                       # the first change after the start is not a flip
    ok(flips == 0, "2 years of days: no root changes contract twice within 25 days")

    with Sandbox() as S:
        rd = os.path.join(S.nd, "le_ticks")
        S.T.set_enabled(True, ["NQ", "ES"])
        res = S.X.set_pack("wallstreet", True)
        lst = open(os.path.join(rd, "instruments.txt")).read().split("\n")
        ok(lst[:2] == S.T.front_names(["NQ", "ES"]) and set(S.X.front_name(r) for r in S.X.PACKS["wallstreet"]) <= set(lst),
           "add-pack: NQ / ES first, then the 7 pack front contracts: %s" % [x for x in lst if x])
        ok(res["instruments_rewritten"] and res["recorder_on"], "add-pack rewrites the live list at once")
        S.T.set_enabled(False)
        ok(S.T._cfg().get("pack") == ["wallstreet"], "the pack choice survives disable")
        S.T.set_enabled(True, ["NQ", "ES"])
        ok("ZN " in open(os.path.join(rd, "instruments.txt")).read(), "... and enable writes the pack again")
        os.environ["OLYMPUS_XMKT_FREE_GB"] = "5"
        S.T.refresh_instruments()
        lst = [x for x in open(os.path.join(rd, "instruments.txt")).read().split("\n") if x]
        ok(lst == S.T.front_names(["NQ", "ES"]), "disk under %g GB: the pack leaves the list, NQ / ES stay: %s" % (S.X.PACK_MIN_FREE_GB, lst))
        os.environ["OLYMPUS_XMKT_FREE_GB"] = "100"
        S.T.refresh_instruments()
        ok("CL " in open(os.path.join(rd, "instruments.txt")).read(), "room again: the pack comes back")
        S.X.set_pack("wallstreet", False)
        lst = [x for x in open(os.path.join(rd, "instruments.txt")).read().split("\n") if x]
        ok(lst == S.T.front_names(["NQ", "ES"]), "remove-pack: back to NQ / ES")
        e = S.X.disk_estimate()
        ok(20 < e["raw_mb_day"] < 120 and e["bars_mb_day"] < 1 and e["per_root"]["CL"]["src"] == "est",
           "disk estimate before real files: raw %.0f MB/day (kept %d days), bars %.2f MB/day" % (e["raw_mb_day"], S.X.RAW_KEEP_DAYS, e["bars_mb_day"]))
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = S.T.main(["instruments", "--add-pack", "wallstreet"])
        ok(rc == 0 and '"recording_now"' in buf.getvalue() and "ZN 03-27" in buf.getvalue() or "ZN " in buf.getvalue(),
           "CLI `python -m engine.tickrec instruments --add-pack wallstreet` prints the live list + the pack")


# ------------------------------------------------------------------------------------------------ b. ingest
def part_b():
    with Sandbox() as S:
        rd = os.path.join(S.nd, "le_ticks")
        t0 = 1796742000000                                      # 2026-12-08 15:00 UTC (10:00 ET)
        with open(os.path.join(rd, "ZN_2026-12-08.csv"), "w") as f:
            f.write("t_ms,price,size,bid,ask\n")
            for i in range(120):                                # 2 minutes, 1 trade a second, alternating lifts / hits
                px = 112.5 + (0.015625 if i % 2 else 0)
                f.write("%d,%s,%d,112.5,112.515625\n" % (t0 + 1000 * i, px, 1 + i % 3))
        with open(os.path.join(rd, "NQ_2026-12-08.csv"), "w") as f:
            f.write("t_ms,price,size,bid,ask\n%d,21000.25,1,21000,21000.25\n" % t0)
        open(os.path.join(rd, "bf_CL_2026-12-01.csv"), "w").write("t_ms,price,size,bid,ask\n")
        S.T._et_today = lambda: "2026-12-08"
        r = S.T.ingest()
        b = S.X.read_bars("ZN", "2026-12-08")
        ok(b is not None and len(b) == 2 and int(b.v.sum()) == sum(1 + i % 3 for i in range(120)), "ZN raw -> 2 one-minute bars, all volume")
        ok(int(b.buy.sum()) + int(b.sell.sum()) == int(b.v.sum()) and int(b.buy.iloc[0]) > 0 and int(b.sell.iloc[0]) > 0,
           "bars split buy / sell by the quote rule")
        day = S.T.read_day("2026-12-08")
        ok(day is not None and set(day.root) == {"NQ"}, "the pack never enters data/ticks (NQ only there)")
        ok(r["pack"]["ok"] and not os.path.exists(os.path.join(rd, "bf_CL_2026-12-01.csv")), "a pack backfill file is dropped, not stored")
        r2 = S.T.ingest()
        ok(r2["pack"]["files"] == 0, "unchanged raw pack file is not re-read")
        S.T._et_today = lambda: "2026-12-11"
        S.T.ingest()
        ok(not os.path.exists(os.path.join(rd, "ZN_2026-12-08.csv")) and S.X.read_bars("ZN", "2026-12-08") is not None,
           "raw pack file deleted %d days after its day, bars kept" % S.X.RAW_KEEP_DAYS)
        exp = os.path.join(S.tmp, "ZN 03-27.Last.txt")
        open(exp, "w").write("20261208 150100;112.5;112.53125;112.484375;112.515625;812\n20261208 150200;112.515625;112.53125;112.5;112.53125;640\nbad\n")
        bb = S.X.parse_nt_bars(exp)
        ok(len(bb) == 2 and int(bb.t.iloc[0]) == 1796742000 and (bb.buy == -1).all(), "NT minute export: time = bar end -> bar open, UTC")
        lp = S.X.last_price("NQ", S.nd, "2026-12-08")
        ok(lp == (t0, 21000.25), "last_price reads the raw file's tail")


# ------------------------------------------------------------------------------------------------ c. C#
def part_c():
    src = open(os.path.join(ROOT, "ninjatrader", "LE_DepthRec.cs"), encoding="utf-8").read()
    code = "\n".join(l for l in src.splitlines() if not l.strip().startswith("//"))
    ok(not re.search(r"\bAccount\b|\bOrders?\b|Submit|CreateOrder|PlaceOrder|Cancel|Flatten|incoming|ChangeOrder|\bAtm|\bATI\b|\bOIF\b|PLACE;|\$\"|\?\.|=>", code),
       "LE_DepthRec.cs: no Account / order / ATI / OIF code, C# 5 only")
    ok("try" in code and code.count("catch (Exception)") >= 15, "every NinjaTrader call inside try / catch (%d catches)" % code.count("catch (Exception)"))
    from engine import ns_sync
    ok("LE_DepthRec.cs" in ns_sync.SPEC, "ns_sync knows LE_DepthRec.cs (updated once installed, build proved by its status line)")
    m = ns_sync.BUILD_RX.search(src)
    ok(m and m.group(2) == ns_sync.build_id(src), "LE_BUILD stamped (python -m engine.ns_sync --stamp)")
    tr = open(os.path.join(ROOT, "ninjatrader", "LE_TickRec.cs"), encoding="utf-8").read()
    ok('BackfillRoots = new string[] { "NQ", "ES", "MNQ", "MES" }' in tr and "Array.IndexOf(BackfillRoots, root) < 0" in tr,
       "LE_TickRec: history backfill NQ / ES only (the pack is live only)")
    ok('"le_depth"), "enabled.txt")' in tr, "LE_TickRec: no own depth while LE_DepthRec runs")
    if not (shutil.which("mcs") and shutil.which("mono")):
        print("SKIP: mono (mcs) not installed (apt-get install -y mono-mcs mono-runtime)")
        return
    tmp = tempfile.mkdtemp(prefix="le_depthrec_cs_")
    try:
        cs = os.path.join(ROOT, "ninjatrader", "LE_DepthRec.cs")
        r = subprocess.run(["mcs", "-langversion:5", "-target:library", "-out:" + os.path.join(tmp, "a.dll"), os.path.join(STUB, "NtStubs.cs"), cs],
                           capture_output=True, text=True, timeout=180)
        ok(r.returncode == 0 and "error" not in (r.stdout + r.stderr).lower(), "compiles as C# 5 against NtStubs.cs " + (r.stdout + r.stderr)[-300:])
        r = subprocess.run(["mcs", "-langversion:5", "-target:library", "-out:" + os.path.join(tmp, "b.dll"), os.path.join(STUB, "NtStubsTick.cs"),
                            cs, os.path.join(ROOT, "ninjatrader", "LE_TickRec.cs")], capture_output=True, text=True, timeout=180)
        ok(r.returncode == 0, "compiles in ONE assembly with LE_TickRec.cs (as NinjaTrader builds them) " + (r.stdout + r.stderr)[-300:])
        exe = os.path.join(tmp, "d.exe")
        r = subprocess.run(["mcs", "-langversion:5", "-out:" + exe, os.path.join(STUB, "NtStubsTick.cs"), os.path.join(STUB, "DepthRecDriver.cs"), cs],
                           capture_output=True, text=True, timeout=180)
        ok(r.returncode == 0, "driver compiles " + (r.stdout + r.stderr)[-300:])
        if r.returncode == 0:
            os.makedirs(os.path.join(tmp, "nt"))
            r = subprocess.run(["mono", exe], capture_output=True, text=True, timeout=180, env={**os.environ, "LE_NTSTUB_DIR": os.path.join(tmp, "nt")})
            fails = [l for l in r.stdout.splitlines() if l.startswith("FAIL")]
            ok(r.returncode == 0 and "ALL PASS" in r.stdout, "LE_DepthRec behaviour driver: %d checks, %s" % (r.stdout.count("PASS "), fails or "all pass"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ d. depthrec
DEPTH_HDR = "t_ms,bp," + ",".join(f"{g}{k}" for g in ("bd", "bs", "ad", "as") for k in range(1, 11)) + ",ba,br,aa,ar,ne,k\n"


def _drow(t, bp, bsz, asz, ar=0, ba=0):
    """bp, bid sizes / ask sizes (10 each, offsets 0..9 below / 1..10 above)."""
    return "%d,%s,%s,%s,%s,%s,%d,0,0,%d,1,0\n" % (t, bp, ",".join(str(k) for k in range(10)), ",".join(str(x) for x in bsz),
                                                    ",".join(str(k) for k in range(1, 11)), ",".join(str(x) for x in asz), ba, ar)


def part_d():
    with Sandbox() as S:
        r = S.D.set_enabled(True)
        ld = os.path.join(S.nd, "le_depth")
        ok(r["flag"] and open(os.path.join(ld, "instruments.txt")).read().strip() == S.T.front_names(["NQ"])[0],
           "enable: le_depth/enabled.txt + the NQ front contract")
        ok(open(os.path.join(ld, "daycap_mb.txt")).read().strip() == str(S.D.DAY_CAP_MB) and r.get("day_cap_mb") == S.D.DAY_CAP_MB,
           "night-1215-ofdata: enable writes the day budget le_depth/daycap_mb.txt (%d MB)" % S.D.DAY_CAP_MB)
        os.environ["OLYMPUS_DEPTH_FREE_GB"] = "8"
        r = S.D.apply_switch()
        ok(r["paused"] and not os.path.exists(os.path.join(ld, "enabled.txt")), "under %g GB free: paused, flag removed" % S.D.MIN_FREE_GB)
        os.environ["OLYMPUS_DEPTH_FREE_GB"] = "13"
        ok(S.D.apply_switch()["paused"], "13 GB: still paused (resumes only above %g GB)" % S.D.RESUME_FREE_GB)
        os.environ["OLYMPUS_DEPTH_FREE_GB"] = "100"
        ok(not S.D.apply_switch()["paused"] and os.path.exists(os.path.join(ld, "enabled.txt")), "room again: resumed")
        # a synthetic day: Dec 8 2026. prior day (Dec 7) gives the prior-NY high 21010; on Dec 8 10:00 ET price runs up to it;
        # 21010 sits on the ask with 40 lots 60 s before, 5 lots 2 s before = PULLED
        day0, day = "2026-12-07", "2026-12-08"
        import pandas as pd
        mid0 = int(pd.Timestamp(day0, tz="America/New_York").value // 1_000_000)
        mid = int(pd.Timestamp(day, tz="America/New_York").value // 1_000_000)
        with open(os.path.join(ld, "NQ_%s.csv" % day0), "w") as f:
            f.write(DEPTH_HDR)
            for i in range(60):                                       # 09:30-16:00 ET prior day: 21000 .. 21009.75 (ask high 21010)
                t = mid0 + (9 * 60 + 30) * 60_000 + i * 6 * 60_000
                f.write(_drow(t, 21000 + (i % 40) * 0.25, [20] * 10, [20] * 10))
            for i in range(60):                                       # 18:00-24:00 ET: thick book (depth5 200)
                t = mid0 + 18 * 3600_000 + i * 6 * 60_000
                f.write(_drow(t, 21000.0, [20] * 10, [20] * 10))
        with open(os.path.join(ld, "NQ_%s.csv" % day), "w") as f:
            f.write(DEPTH_HDR)
            for i in range(60):                                       # 00:00-09:30 ET: thin book (top-5 depth 60)
                t = mid + i * 9 * 60_000
                f.write(_drow(t, 21000.0, [6] * 10, [6] * 10))
            t_touch = mid + 10 * 3600_000
            for k, (bp, size_at_lvl, ar) in enumerate([(21007.5, 40, 0), (21008.0, 30, 0), (21008.5, 20, 10), (21009.0, 5, 30)]):
                t = t_touch - 60_000 + k * 19_000                     # -60 s, -41 s, -22 s, -3 s
                asz = [10] * 10
                off = int(round((21010 - bp) / 0.25))                 # 21010 is level `off` above bp
                if 1 <= off <= 10:
                    asz[off - 1] = size_at_lvl
                f.write(_drow(t, bp, [10] * 10, asz, ar=ar))
            f.write(_drow(t_touch, 21010.0, [10] * 10, [10] * 10))  # bid at 21010: swept
            for i in range(30):
                f.write(_drow(t_touch + 60_000 * (i + 1), 21010.0, [10] * 10, [10] * 10))
        # LE_TickRec's own depth file for the same day must be left alone (LE_DepthRec owns it)
        os.makedirs(os.path.join(S.nd, "le_ticks", "depth"))
        open(os.path.join(S.nd, "le_ticks", "depth", "NQ_%s.csv" % day), "w").write(DEPTH_HDR[: DEPTH_HDR.index(",ba")] + "\n")
        S.T._et_today = lambda: "2026-12-09"
        r = S.D.ingest()
        x = S.T.read_depth(day)
        ok(r["ok"] and r["files"] == 2 and x is not None and {"ba", "br", "aa", "ar", "ne", "k"} <= set(x.columns),
           "ingest: le_depth -> data/depth with the flow columns (%s rows)" % (None if x is None else len(x)))
        S.T.ingest_depth(S.nd)
        x2 = S.T.read_depth(day)
        ok(x2 is not None and "ar" in x2.columns and len(x2) == len(x), "tickrec.ingest_depth leaves the LE_DepthRec day alone")
        for d in range(20):                                           # 20 earlier summaries: overnight depth5 ~200 = normal
            json.dump({"day": "2026-11-%02d" % (d + 1), "overnight_depth5": 200.0}, open(os.path.join(S.D.SUM_DIR if os.path.isdir(S.D.SUM_DIR) else (os.makedirs(S.D.SUM_DIR) or S.D.SUM_DIR), "2026-11-%02d.json" % (d + 1)), "w"))
        s = S.D.write_summary(day)
        lv = {l["name"]: l for l in s["levels"]}
        ph = lv.get("prior NY high") or {}
        ok(ph.get("touched") and ph.get("read") == "pulled" and ph.get("max") == 40 and ph.get("last") == 5,
           "prior NY high 21010: touched at 10:00, 40 lots -> 5 = PULLED: %s" % ph)
        ok(ph.get("removed_30s") == 40, "ask removed in the 30 s before the touch: %s" % ph.get("removed_30s"))
        ok(s["thin"] == "thin" and s["thin_ratio"] < 0.75, "overnight top-5 depth vs the last 20 days: thin (%.2fx)" % s["thin_ratio"])
        ok(set(s["sessions"]) >= {"asia", "london", "ny"} and -1 <= s["sessions"]["ny"]["imb"] <= 1, "per-session book stats")
        ok(json.load(open(S.D.SUM_LATEST))["day"] == day, "data/depth_summary.json = the newest day")
        n = S.D.nightly(S.nd)
        ok(n["ok"] and n["summarized"] == [day0], "nightly: ingest + every unsummarized stored day (%s)" % n["summarized"])
        ok(json.load(open(S.D.SUM_LATEST))["day"] == day, "an older day summarized later never replaces the newest")


# ------------------------------------------------------------------------------------------------ e. wsbrain + pc_report + card
def _fixture_data(S):
    d = S.data
    vix = "date,open,high,low,close\n" + "".join("2026-11-%02d,15,16,14,%s\n" % (k, 15.0) for k in range(1, 30)) + "2026-12-04,15,19,15,17.5\n"
    open(os.path.join(d, "VIX_1d.csv"), "w").write(vix)                         # +16.7 % on the last day
    open(os.path.join(d, "VXN_1d.csv"), "w").write("date,open,high,low,close\n2026-12-04,20,21,19,21.2\n")
    open(os.path.join(d, "CBOE_vol_1d.csv"), "w").write("date,vix9d,vix3m,vix1d,vvix,skew\n2026-12-04,18,17.0,,90,140\n")   # inverted
    open(os.path.join(d, "GEX_1d.csv"), "w").write("date,price,dix,gex\n" + "".join(
        "2026-%02d-%02d,7000,0.4,%d\n" % (9 + k // 28, 1 + k % 28, 3_000_000_000) for k in range(84)) + "2026-12-04,7000,0.4,-500000000\n")
    json.dump({"v": 1, "events": [{"date": "2026-12-08", "time": "08:30", "title": "CPI", "kind": "cpi", "impact": "high"},
                                  {"date": "2026-12-09", "time": "10:00", "title": "Other", "kind": "x", "impact": "high"}]},
              open(os.path.join(d, "econ_calendar.json"), "w"))
    os.makedirs(os.path.join(d, "cot"))
    json.dump({"rows": [{"date": "2026-11-24", "lev_l": 50000, "lev_s": 60000}, {"date": "2026-12-01", "lev_l": 52000, "lev_s": 55000}]},
              open(os.path.join(d, "cot", "nq_tff.json"), "w"))
    import numpy as np
    import pandas as pd
    rows = []                                                       # 25 sessions of 5m bars: range 400 pts, the last one 700 (1.75x: shock)
    days = [x for x in pd.bdate_range("2026-11-02", "2026-12-07")][-25:] + [pd.Timestamp("2026-12-08")]
    for i, day in enumerate(days):
        start = pd.Timestamp(day.strftime("%Y-%m-%d") + " 18:00", tz="America/New_York") - pd.Timedelta(days=1)
        rng = 700 if i == len(days) - 2 else 400                  # Dec 7 (the last full session) = 1.75x: a shock day
        n = 276 if i < len(days) - 1 else 12                      # Dec 8: one hour of overnight so far
        for k in range(n):
            t = int((start + pd.Timedelta(minutes=5 * k)).timestamp())
            base = 21000 + rng * k / 275.0
            rows.append((t, base, base + 0.25, base - 0.25, base))
    df = pd.DataFrame(rows, columns=["time", "open", "high", "low", "close"])
    df["volume"] = 100
    df.to_csv(os.path.join(d, "NQ_5m.csv"), index=False)
    os.makedirs(os.path.join(d, "pc_live"))
    for root, ref, last in (("ZN", 112.0, 112.6), ("6E", 1.10, 1.09), ("GC", 2000.0, 2030.0)):
        S.X.write_bars(root, pd.DataFrame({"t": [int(pd.Timestamp("2026-12-07 16:59", tz="America/New_York").timestamp())],
                                           "o": [ref], "h": [ref], "l": [ref], "c": [ref], "v": [1], "buy": [0], "sell": [0]}))
        S.X.write_bars(root, pd.DataFrame({"t": [int(pd.Timestamp("2026-12-08 08:00", tz="America/New_York").timestamp())],
                                           "o": [last], "h": [last], "l": [last], "c": [last], "v": [1], "buy": [0], "sell": [0]}))
    return days


def part_e():
    import pandas as pd
    with Sandbox() as S:
        days = _fixture_data(S)
        now = pd.Timestamp("2026-12-08 08:15", tz="America/New_York").timestamp()
        ok(S.W.slot_for(now) == "pre" and S.W.session_for(now, "pre") == "2026-12-08", "08:15 ET Tuesday = the pre-open slot for today")
        fri = pd.Timestamp("2026-12-11 18:00", tz="America/New_York").timestamp()
        ok(S.W.slot_for(fri) == "night" and S.W.session_for(fri, "night") == "2026-12-14", "Friday night -> Monday's session")
        ok(S.W.slot_for(pd.Timestamp("2026-12-08 11:00", tz="America/New_York").timestamp()) is None, "11:00 ET: no slot")
        b = S.W.build("pre", now, heavy=False, nd=S.nd)
        lb = b["labels"]
        ok(set(b["have"]) >= {"nq", "vol", "gex", "news", "cot", "pack"}, "every fixture input used: %s" % b["have"])
        x = 1.23 * 1.32 * 1.25 * 0.95
        ok(lb["range"] == "wide" and abs(lb["range_x"] - round(x, 2)) < 0.011,
           "range = the proven multipliers only (VIX +17%%, VIX>VIX3M, shock day, Tuesday) = x%.2f: %s" % (x, lb["range_why"]))
        ok(lb["range_pts"] == round(b["inputs"]["nq"]["mean20"] * lb["range_x"]) or abs(lb["range_pts"] - b["inputs"]["nq"]["mean20"] * x) < 15,
           "expected range = 20-day mean x multiplier (%s pts)" % lb["range_pts"])
        ok(lb["rates"] == "bonds bid" and lb["dollar"] == "dollar up" and lb["gold"] == "gold up" and lb["risk"] == "risk-off",
           "pack: ZN +0.5%% bonds bid, 6E -0.9%% dollar up, gold +1.5%% -> risk-off: %s" % {k: lb[k] for k in ("rates", "dollar", "gold", "risk")})
        ok(lb["news"] == ["CPI 08:30"] and lb["gamma"] == "negative" and lb["term"] == "inverted" and lb["cot"] == "funds adding longs",
           "news CPI 08:30 (today only), gamma negative, curve inverted, COT")
        ok("CPI" in b["headline"] and "wide day" in b["headline"] and "bonds bid" in b["headline"], "headline: " + b["headline"])
        ok(lb["proof"]["rest"].startswith("context") and any("bot does not read" in l for l in b["lines"]), "honest tags: range proven, rest context")
        t = S.W.tiny(b)
        ok(len(json.dumps(t, separators=(",", ":")).encode()) <= S.W.TINY_MAX and t["r"] == "wide" and t["s"] == "pre", "tiny <= 200 bytes: %s" % t)
        long = dict(b, headline="x" * 400)
        ok(len(json.dumps(S.W.tiny(long), separators=(",", ":")).encode()) <= S.W.TINY_MAX, "a long headline is cut to fit")
        S.W.write(b)
        ok(json.load(open(S.W.OUT))["slot_key"] == "2026-12-08:pre" and len(open(S.W.LOG).read().splitlines()) == 1,
           "wsbrain.json + one log line (the forward record for PREREG)")
        empty = S.W.build("night", now, heavy=False, nd=S.nd)
        ok(empty["headline"] and empty["labels"]["range"] in ("wide", "normal", "quiet"), "never fails on partial data")
        # pc_report: core block, dropped first, the kick
        from tools import pc_report as R
        ok("wb" in R.CORE_KEYS, "wb rides the CORE post")
        out = {"v": 1, "kind": "le-live", "t": 1, "wb": t, "ods": {"x": 1}, "board": {"lines": ["y" * 50]}, "pc": {}}
        lean = R._fit_core(json.loads(json.dumps(out)), R._size(out) - 5)
        ok("wb" not in lean and "ods" in lean, "too big: wb goes FIRST (before ods, before any money line)")
        calls = []
        root = os.path.join(S.tmp, "kickroot")
        os.makedirs(os.path.join(root, "data"), exist_ok=True)
        pre = pd.Timestamp("2026-12-08 08:00", tz="America/New_York").timestamp()
        ok(R.wsbrain_kick(root, pre, popen=lambda a, **k: calls.append(a)) and calls[-1][-2:] == ["--slot", "pre"], "08:00 ET: starts the pre build")
        json.dump({"slot_key": "2026-12-08:pre"}, open(os.path.join(root, "data", "wsbrain.json"), "w"))
        ok(not R.wsbrain_kick(root, pre + 900, popen=lambda a, **k: calls.append(a)), "slot already built: no second start")
        ok(R.wsbrain_kick(root, pd.Timestamp("2026-12-08 17:30", tz="America/New_York").timestamp(), popen=lambda a, **k: calls.append(a))
           and calls[-1][-1] == "night", "17:30 ET: the night build")
        ok(not R.wsbrain_kick(root, pd.Timestamp("2026-12-08 12:00", tz="America/New_York").timestamp(), popen=lambda a, **k: calls.append(a)),
           "midday: nothing")
        os.environ["LE_WSBRAIN"] = "0"
        ok(not R.wsbrain_kick(root, pd.Timestamp("2026-12-09 08:00", tz="America/New_York").timestamp(), popen=lambda a, **k: calls.append(a)), "LE_WSBRAIN=0: off")
        os.environ.pop("LE_WSBRAIN", None)
        su = S.W.setup()
        ok(su["book_on"]["flag"] and su["pack"]["pack"] == ["wallstreet"] and ("F5" in su["next"] or "again" in su["next"]),
           "setup (the owner's one line): book on, pack on, next step named: " + su["next"])
    if shutil.which("node"):
        js = os.path.join(ROOT, "tools", "web_public", "nq", "wsbrief.js")
        r = subprocess.run(["node", "-e", "const m=require(process.argv[1]);const v=m.view({s:'pre',d:'12-08',r:'wide',x:1100,k:'risk-off',h:'CPI 08:30 -> wide',t:1000},1000+3600*21);"
                            "console.log(JSON.stringify([v.title,v.range,v.risk,v.stale,m.view(null,1)]))", js], capture_output=True, text=True, timeout=60)
        ok(r.returncode == 0 and json.loads(r.stdout) == ["Pre-open brief for 12-08", "Wide day · ~1,100 pts", "Desks: risk-off", True, None],
           "nq/wsbrief.js view: title, range chip, risk chip, 'old' after 20 h, nothing without a block: " + r.stdout.strip())
    html = open(os.path.join(ROOT, "tools", "web_public", "nq", "market.html"), encoding="utf-8").read()
    jsrc = open(os.path.join(ROOT, "tools", "web_public", "nq", "wsbrief.js"), encoding="utf-8").read()
    ok('id="wsBrief"' in html and "wsbrief.js?v=1" in html and "innerHTML" not in jsrc and "fetch(" not in jsrc,
       "Market Brain page holds the card; textContent only, no own fetch (the shared NQ_FEED)")


# ------------------------------------------------------------------------------------------------ f. safety
TRADING = re.compile(r"^\s*(?:from|import)\s+(?:engine\.)?(?:live|lit_live|ninjatrader|tradovate|second|account_b|nt_socket|model)\b|"
                     r"from engine import [^\n]*\b(?:live|lit_live|ninjatrader|tradovate|second|account_b|nt_socket)\b", re.M)


def part_f():
    for f in ("engine/xmkt.py", "engine/depthrec.py", "engine/wsbrain.py"):
        src = open(os.path.join(ROOT, f), encoding="utf-8").read()
        ok(not TRADING.search(src) and "incoming" not in src.replace("incoming\\\\ folder", ""), f + ": imports nothing that trades, never writes incoming\\")
    # 12-11: ASCEND 3.4 (12-09) added two display-only readers of the pack / the book (the Markets page snapshot and the PC book
    # stream): allowed, but held to the same rule: they import nothing that trades
    for f in ("engine/marketsnap.py", "engine/depthstream.py"):
        src = open(os.path.join(ROOT, f), encoding="utf-8").read()
        ok(not TRADING.search(src) and "incoming" not in src, f + ": a display-only reader of the pack / book that imports nothing that trades, never writes incoming\\")
    bot = [p for p in glob.glob(os.path.join(ROOT, "engine", "*.py")) + [os.path.join(ROOT, "server.py")]
           if os.path.basename(p) not in ("xmkt.py", "depthrec.py", "wsbrain.py", "tickrec.py", "ns_sync.py", "marketsnap.py", "depthstream.py")]
    hits = [os.path.basename(p) for p in bot if re.search(r"\b(?:xmkt|depthrec|wsbrain)\b", open(p, encoding="utf-8", errors="replace").read())]
    ok(not hits, "no bot / engine module reads the brief, the book or the pack (only tickrec routes the pack's raw files): %s" % hits)
    pr = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    ok("import wsbrain" not in pr and "from engine import wsbrain" not in pr and "engine.wsbrain" in pr,
       "pc_report starts the brief as its own process (never imports it)")


def main():
    for part in (part_a, part_b, part_c, part_d, part_e, part_f):
        try:
            part()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            ok(False, "%s crashed: %s" % (part.__name__, e))
    print("test_wsbrain: %d passed, %d failed" % (P, F))
    return 0 if F == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
