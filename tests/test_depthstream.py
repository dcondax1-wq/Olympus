"""engine/depthstream.py + engine/marketsnap.py (day-ascend-mkt 2026-12-09, PROJECT ASCEND 3.4 / 3.5), red-teamed.

  a. rows       parse_row: the LE_DepthRec line (offsets in ticks, -1 / 0 = no level, flow columns), header / junk / crossed / off-grid /
                far-future rows dropped, LE_TickRec's 42-column rows read too
  b. tail       a fake NinjaTrader folder: a big file is ENTERED near its end (never read from the start), the half row at the entry
                point dropped, appends read in bounded chunks, a partial line held, a rewritten file / a new day / the other recorder =
                a new epoch; LE_DepthRec preferred over LE_TickRec's depth; since(): rows after seq, reset on another epoch / ahead / too far
  c. day        day_window from the PC's stores (data/ticks + data/depth parquet) and from the raw recorder files: the window only,
                trades' sides kept (raw: quote rule then tick rule), depth sampled to <= DAY_DEPTH_MAX with the flow SUMMED, a bad day /
                start refused, minutes capped, one load at a time ("busy"), answers cached
  d. markets    marketsnap: the last trade from the file tail, the prior close by BINARY SEARCH (= the brute-force answer on a 6 MB file,
                <= SEEK_MAX reads), the change; a root the recorder does not subscribe = "not connected" + the line that adds it; across
                the Dec 10 roll no change; the data/xmkt bar fallback; the book's spread / top-5 / imbalance; VIX + NQ ATR(14) from daily files
  e. safety     both: read-only (no write mode, no trading import), off switches (env + data/*.json), never raise (no folder, broken
                tailer, junk args), bounded (chunk per poll, ring, answer size, CPU per poll), the thread stops when idle, server.py mounts
                both inside a try, GET only
    python -X utf8 -m tests.test_depthstream
"""
from __future__ import annotations

import ast
import datetime as dt
import gzip
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import depthstream as DS  # noqa: E402
from engine import marketsnap as MS  # noqa: E402

ET = ZoneInfo("America/New_York")
PASS, FAIL = [], []


def check(name, ok, info=""):
    (PASS if ok else FAIL).append(name)
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))


class Clock:
    def __init__(self, t):
        self.t = float(t)

    def __call__(self):
        return self.t


HEAD = "t_ms," + "bp," + ",".join([f"bd{k}" for k in range(1, 11)] + [f"bs{k}" for k in range(1, 11)] + [f"ad{k}" for k in range(1, 11)] + [f"as{k}" for k in range(1, 11)]) + ",ba,br,aa,ar,ne,k"


def drow(t_ms, bp, bsz=None, asz=None, flow=(1, 2, 3, 4, 5, 0), gap=0):
    bsz = bsz or [10 + k for k in range(10)]
    asz = asz or [20 + k for k in range(10)]
    bd = [k for k in range(10)]
    ad = [k + 1 + gap for k in range(10)]
    vals = [t_ms, bp] + bd + bsz + ad + asz + (list(flow) if flow is not None else [])
    return ",".join(str(v) for v in vals)


def et_ms(y, m, d, h, mi, s=0):
    return int(dt.datetime(y, m, d, h, mi, s, tzinfo=ET).timestamp() * 1000)


def imports(path):
    tree = ast.parse(open(path, encoding="utf-8").read())
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out.add((n.module or "") + ":" + ",".join(a.name for a in n.names))
    return out


def main() -> int:
    nd = tempfile.mkdtemp(prefix="depthstream-")
    try:
        # ---------------------------------------------------------------- a. rows
        t0 = et_ms(2026, 12, 9, 10, 0)
        r = DS.parse_row(drow(t0, 26430.0), t0 / 1000)
        check("a1 a LE_DepthRec row: bid N = bp - offset ticks, ask N = bp + offset ticks, sizes, the flow columns",
              r is not None and r[2][0] == [26430.0, 10] and r[2][3] == [26429.25, 13] and r[3][0] == [26430.25, 20] and r[4] == [1, 2, 3, 4, 5, 0], str(r)[:200])
        r42 = DS.parse_row(drow(t0, 26430.0, flow=None), t0 / 1000)
        check("a2 LE_TickRec's 42-column depth row (no flow) is read too", r42 is not None and r42[4] is None)
        miss = drow(t0, 26430.0, bsz=[10, 0, 0, 0, 0, 0, 0, 0, 0, 0])
        check("a3 a level with size 0 is no level", len(DS.parse_row(miss)[2]) == 1)
        bad = [HEAD, "junk,1,2", drow(t0, 26430.1), drow(t0 + 3600_000 * 5, 26430.0), drow(t0, -5), drow(t0, 26430.0, gap=-2), "", drow("x", 26430.0)]
        check("a4 header / junk / off-grid / far-future / negative / crossed / blank rows dropped", all(DS.parse_row(b, t0 / 1000) is None for b in bad),
              [b[:30] for b in bad if DS.parse_row(b, t0 / 1000) is not None])

        # ---------------------------------------------------------------- b. tail
        clk = Clock(t0 / 1000 + 60)
        ld = os.path.join(nd, "le_depth")
        os.makedirs(ld)
        p = os.path.join(ld, "NQ_2026-12-09.csv")
        big = [HEAD] + [drow(t0 - 3600_000 + i * 250, 26400.0 + (i % 40) * 0.25) for i in range(4000)]
        open(p, "w").write("\n".join(big) + "\n")
        size = os.path.getsize(p)
        T = DS.DepthTailer(folder=nd, clock=clk)
        T.poll_once()
        check("b1 a big file is entered near its END (<= START_BYTES), never read from the start", T.off == size and T.seq > 0 and T.seq < 4000 and T.reads == 1,
              f"off={T.off} size={size} seq={T.seq}")
        check("b2 the half row at the entry point is dropped, not counted as junk; the newest row is there", T.bad == 0 and T.ring[-1][1] == t0 - 3600_000 + 3999 * 250, f"bad={T.bad}")
        e1, s1 = T.epoch, T.seq
        with open(p, "a") as f:
            f.write(drow(t0, 26431.0) + "\n" + drow(t0 + 250, 26431.25)[:40])      # one full row + a partial one
        T.poll_once()
        check("b3 an append is read; a partial line is held until its newline", T.seq == s1 + 1 and T.partial != b"")
        with open(p, "a") as f:
            f.write(drow(t0 + 250, 26431.25)[40:] + "\n")
        T.poll_once()
        check("b4 the held partial line completes into one row", T.seq == s1 + 2 and T.ring[-1][2] == 26431.25 and T.bad == 0, f"seq={T.seq} bad={T.bad}")
        h = T.history(50)
        check("b5 history: the last n rows [seq, t_ms, bp, bids, asks, flow] + epoch + seq + contract by the roll rule",
              h["ok"] and len(h["rows"]) == 50 and h["rows"][-1][0] == T.seq and h["sym"] == "NQ 12-26" and h["src"] == "LE_DepthRec")
        check("b6 history n is capped at ANSWER_MAX", len(T.history(10 ** 6)["rows"]) <= DS.ANSWER_MAX)
        sn = T.since(e1, T.seq - 2)
        check("b7 since(): the rows after seq; another epoch / ahead / too far behind = reset",
              len(sn["rows"]) == 2 and "reset" in T.since("other", 1) and "reset" in T.since(e1, T.seq + 5) and "reset" in T.since(e1, 0), str(sn)[:120])
        open(p, "w").write(HEAD + "\n" + drow(t0 + 1000, 26432.0) + "\n")           # rewritten (shrunk)
        T.poll_once(); T.poll_once()
        check("b8 a rewritten (shrunk) file = a new epoch, the phone starts again", T.epoch != e1 and T.seq >= 1 and "rewritten" in T.since(e1, 1).get("reset", ""), T.reset_why)
        # LE_TickRec depth only, then LE_DepthRec appears for a new day
        nd2 = tempfile.mkdtemp(prefix="depthstream2-")
        try:
            os.makedirs(os.path.join(nd2, "le_ticks", "depth"))
            open(os.path.join(nd2, "le_ticks", "depth", "NQ_2026-12-09.csv"), "w").write(HEAD[:-18] + "\n" + drow(t0, 26430.0, flow=None) + "\n")
            T2 = DS.DepthTailer(folder=nd2, clock=clk)
            T2.poll_once()
            ok1 = T2.src == "LE_TickRec depth" and T2.seq == 1
            os.makedirs(os.path.join(nd2, "le_depth"))
            open(os.path.join(nd2, "le_depth", "NQ_2026-12-09.csv"), "w").write(HEAD + "\n" + drow(t0 + 500, 26430.5) + "\n")
            ep = T2.epoch
            T2.poll_once()
            check("b9 LE_TickRec's depth file when it is the only one; LE_DepthRec preferred once it exists (a new epoch)", ok1 and T2.src == "LE_DepthRec" and T2.epoch != ep)
            ep = T2.epoch
            clk2 = Clock(et_ms(2026, 12, 10, 0, 1) / 1000)
            T2.clock = clk2
            open(os.path.join(nd2, "le_depth", "NQ_2026-12-10.csv"), "w").write(HEAD + "\n" + drow(et_ms(2026, 12, 10, 0, 0, 30), 26730.0) + "\n")
            T2.poll_once()
            check("b10 a new ET day = a new file and a new epoch; the contract follows the roll rule (Dec 10: NQ 03-27)",
                  T2.epoch != ep and T2.path.endswith("NQ_2026-12-10.csv") and T2.history(5)["sym"] == "NQ 03-27")
        finally:
            shutil.rmtree(nd2, ignore_errors=True)

        # ---------------------------------------------------------------- c. day windows
        import pandas as pd
        ts_dir, dp_dir = os.path.join(nd, "store_ticks"), os.path.join(nd, "store_depth")
        os.makedirs(ts_dir); os.makedirs(dp_dir)
        old = (DS.TICK_STORE, DS.DEPTH_STORE)
        DS.TICK_STORE, DS.DEPTH_STORE = ts_dir, dp_dir
        try:
            a = et_ms(2026, 12, 8, 9, 30)
            ticks = pd.DataFrame({"t_ns": [(a + i * 1000 - 120_000) * 1_000_000 for i in range(600)], "root": ["NQ"] * 600, "price": [26400.0 + (i % 8) * 0.25 for i in range(600)],
                                  "size": [1 + i % 30 for i in range(600)], "bid": [26400.0] * 600, "ask": [26400.25] * 600, "side": [1 if i % 2 else -1 for i in range(600)]})
            ticks = pd.concat([ticks, ticks.assign(root="ES")])
            ticks.to_parquet(os.path.join(ts_dir, "2026-12-08.parquet"), index=False)
            rows = []
            for i in range(12000):
                d = {"t_ms": a + i * 250, "bp": 26400.0}
                for k in range(1, 11):
                    d[f"bd{k}"], d[f"bs{k}"], d[f"ad{k}"], d[f"as{k}"] = k - 1, 10 + k, k, 20 + k
                d.update({"ba": 1, "br": 2, "aa": 3, "ar": 4, "ne": 5, "k": 0})
                rows.append(d)
            pd.DataFrame(rows).to_parquet(os.path.join(dp_dir, "NQ_2026-12-08.parquet"), index=False)
            Td = DS.DepthTailer(folder=nd, clock=clk)
            w = DS.day_window("2026-12-08", "09:30", 5, T=Td)
            check("c1 a stored day window: the NQ prints inside it only (ES and the 2 minutes before dropped), sides kept",
                  w["ok"] and len(w["ticks"]) == 300 and all(a <= x[0] < a + 300_000 for x in w["ticks"]) and {x[5] for x in w["ticks"]} == {1, -1} and "stored" in w["ticks_src"], str(w.get("why"))[:120])
            check("c2 the book window: 1,200 snapshots (5 min at 250 ms) kept whole, levels rebuilt to prices, flow kept",
                  len(w["depth"]) == 1200 and w["depth"][0][2][0] == [26400.0, 11] and w["depth"][0][3][0] == [26400.25, 21] and w["depth"][0][4][:4] == [1, 2, 3, 4] and w["depth_step"] == 1)
            w2 = DS.day_window("2026-12-08", "09:30", 120, T=Td)
            fl = sum(x[4][0] for x in w2["depth"])
            check("c3 a long window is SAMPLED to <= DAY_DEPTH_MAX rows and the skipped rows' flow is SUMMED into the kept ones",
                  len(w2["depth"]) <= DS.DAY_DEPTH_MAX and w2["depth_step"] == 3 and fl == 12000 and "summed" in w2["note"], f"{len(w2['depth'])} {w2['depth_step']} {fl}")
            w3 = DS.day_window("2026-12-08", "09:30", 5, T=Td)
            check("c4 answers are cached (the same object again, no second read)", w3 is w)
            check("c5 a bad day / start is refused; minutes are capped at 120",
                  not DS.day_window("2026-13-99x", "09:30", 5, T=Td)["ok"] and not DS.day_window("2026-12-08", "9:30", 5, T=Td)["ok"]
                  and not DS.day_window("../../etc", "09:30", 5, T=Td)["ok"] and DS.day_window("2026-12-08", "10:00", 9999, T=Td)["mins"] == 120)
            DS._DAY_LOCK.acquire()
            try:
                busy = DS.day_window("2026-12-08", "11:00", 5, T=Td)
            finally:
                DS._DAY_LOCK.release()
            check("c6 one load at a time: a second ask while one loads answers 'busy' (no pile-up on the PC)", not busy["ok"] and "busy" in busy["why"])
            # raw recorder files only (not ingested yet)
            os.makedirs(os.path.join(nd, "le_ticks"), exist_ok=True)
            b = et_ms(2026, 12, 7, 10, 0)
            raw = "t_ms,price,size,bid,ask\n" + "\n".join(f"{b + i * 1000},{26400.0 + (i % 3) * 0.25},{1 + i % 5},{'26400.0' if i < 5 else ''},{'26400.25' if i < 5 else ''}" for i in range(20)) + "\n"
            open(os.path.join(nd, "le_ticks", "NQ_2026-12-07.csv"), "w").write(raw)
            open(os.path.join(ld, "NQ_2026-12-07.csv"), "w").write(HEAD + "\n" + "\n".join(drow(b + i * 250, 26400.0) for i in range(40)) + "\n")
            wr = DS.day_window("2026-12-07", "10:00", 1, T=Td)
            sides = [x[5] for x in wr["ticks"]]
            check("c7 the raw files when nothing is stored: the quote rule while there is a quote, then the tick rule",
                  wr["ok"] and len(wr["ticks"]) == 20 and sides[:5] == [-1, 1, 1, -1, 1] and sides[5:8] == [1, -1, 1] and "raw" in wr["ticks_src"] and "raw" in wr["depth_src"] and len(wr["depth"]) == 40,
                  f"{sides[:9]} {wr.get('why')}")
            dd = Td.days()
            check("c8 days(): stored + raw days, newest first, with what each has", dd["ok"] and [x["day"] for x in dd["days"]][:2] == ["2026-12-09", "2026-12-08"]
                  and any(x["day"] == "2026-12-07" and x["ticks"] and x["depth"] for x in dd["days"]), str(dd)[:200])
            check("c9 an empty window answers ok with nothing (never invents)", DS.day_window("2026-12-08", "03:00", 5, T=Td)["ticks"] == [])
        finally:
            DS.TICK_STORE, DS.DEPTH_STORE = old

        # ---------------------------------------------------------------- d. markets snapshot
        mt = tempfile.mkdtemp(prefix="marketsnap-")
        try:
            lt = os.path.join(mt, "le_ticks")
            os.makedirs(lt)
            open(os.path.join(lt, "instruments.txt"), "w").write("NQ 12-26\nES 12-26\n")
            now = et_ms(2026, 12, 9, 10, 0) / 1000
            y0 = et_ms(2026, 12, 8, 0, 0)
            lines = ["t_ms,price,size,bid,ask"]
            for i in range(140000):                      # Dec 8 00:00 .. ~23:20 ET, one print every 0.6 s
                t = y0 + i * 600
                px = 26000.0 + (i % 400) * 0.25
                lines.append(f"{t},{px},1,{px - 0.25},{px}")
            open(os.path.join(lt, "NQ_2026-12-08.csv"), "w").write("\n".join(lines) + "\n")
            cut = et_ms(2026, 12, 8, 17, 0)
            brute = None
            for ln in lines[1:]:
                t, px = int(ln.split(",")[0]), float(ln.split(",")[1])
                if t < cut:
                    brute = (t, px)
            reads = {"n": 0}
            real_open = open

            class Counting:
                def __init__(self, f):
                    self.f = f

                def __enter__(self):
                    return self

                def __exit__(self, *a):
                    self.f.close()

                def read(self, n=-1):
                    reads["n"] += 1
                    return self.f.read(n)

                def __getattr__(self, k):
                    return getattr(self.f, k)
            MS.open = lambda p, m="r", *a, **k: Counting(real_open(p, m, *a, **k))   # noqa: E731
            try:
                lb = MS.last_before(os.path.join(lt, "NQ_2026-12-08.csv"), cut)
            finally:
                del MS.open
            check("d1 the prior close by binary search = the brute-force answer on a 6 MB file, in <= SEEK_MAX + 1 reads",
                  lb is not None and (lb[0], lb[1]) == brute and reads["n"] <= MS.SEEK_MAX + 1, f"{lb} {brute} reads={reads['n']}")
            open(os.path.join(lt, "NQ_2026-12-09.csv"), "w").write("t_ms,price,size,bid,ask\n" + f"{int(now * 1000) - 4000},26500.25,2,26500.0,26500.25\n" + f"{int(now * 1000) - 3000},26500.5,1,26500.25,26500.5\n" + "1797,junk")
            row = MS.root_row("NQ", lt, ["NQ 12-26", "ES 12-26"], now)
            check("d2 NQ: the newest trade (a torn last line skipped), its age, the spread at the print, the contract from the recorder",
                  row["px"] == 26500.5 and abs(row["age_s"] - 3.0) < 0.01 and row["spread_ticks"] == 1.0 and row["sym"] == "NQ 12-26" and row["sym_src"] == "recorder", str(row))
            check("d3 the change vs the last trade before 17:00 ET Mon (labelled: not the official settlement)",
                  abs(row["chg"] - (26500.5 - brute[1])) < 1e-9 and "not the official settlement" in row["prior_kind"] and row["prior_src"].endswith("NQ_2026-12-08.csv"), str(row))
            cl = MS.root_row("CL", lt, ["NQ 12-26", "ES 12-26"], now)
            check("d4 a root the recorder does not subscribe: not connected + the one line that adds it, no price",
                  not cl["recorded"] and "px" not in cl and "wsbrain setup" in cl["why"] and cl["sym_src"] == "roll rule", str(cl))
            es = MS.root_row("ES", lt, ["NQ 12-26", "ES 12-26"], now)
            check("d5 a subscribed root with no file today: 'recorded, but no trade' (never a made-up price)", es["recorded"] and "px" not in es and "no trade" in es["why"])
            # across the roll: a Dec 10 trade vs the Dec 9 17:00 cut (Dec 9 = NQ 12-26, Dec 10 = NQ 03-27)
            n2 = et_ms(2026, 12, 10, 9, 0) / 1000
            open(os.path.join(lt, "NQ_2026-12-10.csv"), "w").write("t_ms,price,size,bid,ask\n" + f"{int(n2 * 1000) - 1000},26800.0,1,26799.75,26800.0\n")
            rr = MS.root_row("NQ", lt, ["NQ 03-27"], n2)
            check("d6 across the Dec 10 roll: both contracts named, no change computed", "chg" not in rr and "different contracts" in rr.get("change_why", ""), str(rr))
            # xmkt bar fallback for a pack root whose raw day is gone
            old_data = MS.DATA
            MS.DATA = os.path.join(mt, "data")
            try:
                os.makedirs(os.path.join(MS.DATA, "xmkt", "GC"))
                c0 = et_ms(2026, 12, 8, 16, 58) // 1000
                with gzip.open(os.path.join(MS.DATA, "xmkt", "GC", "2026-12-08.csv.gz"), "wt") as f:
                    f.write("t,o,h,l,c,v,buy,sell\n" + f"{c0},4200,4201,4199,4200.5,10,5,5\n{c0 + 60},4200.5,4202,4200,4201.0,10,5,5\n{c0 + 180},4201,4203,4200,4207.0,10,5,5\n")
                open(os.path.join(lt, "GC_2026-12-09.csv"), "w").write("t_ms,price,size,bid,ask\n" + f"{int(now * 1000) - 60000},4210.0,1,4209.9,4210.0\n")
                gc = MS.root_row("GC", lt, ["NQ 12-26", "GC 02-27"], now)
                check("d7 the data/xmkt 1-minute bar fallback for the prior close (the bar that ENDS by 17:00 ET)",
                      gc.get("prior") == 4201.0 and gc["prior_src"].startswith("data/xmkt/GC") and abs(gc["chg"] - 9.0) < 1e-9, str(gc))
                open(os.path.join(MS.DATA, "VIX_1d.csv"), "w").write("date,open,high,low,close\n2026-12-02,1,1,1,18.38\n2026-12-03,1,1,1,18.46\n")
                open(os.path.join(MS.DATA, "CBOE_vol_1d.csv"), "w").write("date,vix9d,vix3m\n2026-12-03,17,20.31\n")
                nq = "time,open,high,low,close,volume\n" + "\n".join(f"{1795000000 + i * 86400},100,{110 + i % 3},{100 - i % 2},{105 + i % 4},1" for i in range(20)) + "\n"
                open(os.path.join(MS.DATA, "NQ_1d.csv"), "w").write(nq)
                vb = MS.vol_block()
                check("d8 VIX (with the prior close), VIX3M and NQ ATR(14) from the daily files, each with its date and source",
                      vb["vix"]["v"] == 18.46 and vb["vix"]["prev"] == 18.38 and vb["vix3m"]["v"] == 20.31 and 9 < vb["nq_atr14"]["v"] < 20 and "NQ_1d" in vb["nq_atr14"]["src"], str(vb))
            finally:
                MS.DATA = old_data
            # the book from the depth tail
            os.makedirs(os.path.join(mt, "le_depth"))
            open(os.path.join(mt, "le_depth", "NQ_2026-12-09.csv"), "w").write(HEAD + "\n" + drow(int(now * 1000) - 2000, 26500.0) + "\n")
            keep = DS.TAILER
            DS.TAILER = DS.DepthTailer(folder=mt, clock=Clock(now))
            try:
                bk = MS.book_now(mt, now)
                b5, a5 = sum(10 + k for k in range(5)), sum(20 + k for k in range(5))
                check("d9 the book: spread in ticks, top-5 sizes, imbalance, age, from the depth file's tail",
                      bk["ok"] and bk["spread_ticks"] == 1.0 and bk["bid5"] == b5 and bk["ask5"] == a5 and abs(bk["imb5"] - round((b5 - a5) / (b5 + a5), 3)) < 1e-9 and abs(bk["age_s"] - 2) < 0.01, str(bk))
                full = MS.build(now, mt)
                check("d10 build(): 9 roots in order, the recorders block, the private-link note", [x["root"] for x in full["roots"]] == list(MS.ROOTS)
                      and full["recorders"]["instruments"] == ["NQ 12-26", "ES 12-26"] and "private link" in full["note"])
            finally:
                DS.TAILER = keep
            emp = MS.build(now, None)
            check("d11 no NinjaTrader folder: every root says so, nothing invented, ok", emp["ok"] and all("px" not in x for x in emp["roots"]) and not emp["book"]["ok"])
            MS._CACHE.update(t=0.0, v=None)
            s1 = MS.snapshot(); s2 = MS.snapshot()
            check("d12 snapshot() is cached for 3 s (the same answer object)", s1 is s2)
        finally:
            shutil.rmtree(mt, ignore_errors=True)

        # ---------------------------------------------------------------- e. safety
        for mod, env, cfg_attr in ((DS, "LE_DEPTHSTREAM", "CFG_PATH"), (MS, "LE_MARKETSNAP", "CFG_PATH")):
            src = open(mod.__file__, encoding="utf-8").read()
            imps = imports(mod.__file__)
            bad_imp = [i for i in imps if re.search(r"engine\.(live|lit|lit_live|ninjatrader|second|account_\w+|tradovate|botctl|go|golive)\b|:(live|lit|ninjatrader|second|tradovate)\b", i)]
            check(f"e1 {mod.__name__}: imports nothing that trades", not bad_imp, str(bad_imp))
            writes = re.findall(r"open\([^)]*[\"'](?:w|a|r\+|wb|ab|x)[\"']", src)
            check(f"e2 {mod.__name__}: never opens a file for writing", not writes and "os.remove" not in src and "replace(" not in src.replace(".replace(", ""), str(writes))
            check(f"e3 {mod.__name__}: GET only", "@router.post" not in src and "@router.put" not in src and "@router.delete" not in src)
            os.environ[env] = "0"
            off = mod.enabled()
            del os.environ[env]
            keep_cfg = getattr(mod, cfg_attr)
            cf = os.path.join(nd, f"{env}.json")
            open(cf, "w").write('{"enabled": false}')
            setattr(mod, cfg_attr, cf)
            off2 = mod.enabled()
            open(cf, "w").write("{broken")
            on_broken = mod.enabled()
            setattr(mod, cfg_attr, keep_cfg)
            check(f"e4 {mod.__name__}: off switch ({env}=0 and its data/*.json), a broken switch file = on (the default)", off is False and off2 is False and on_broken is True and mod.enabled())
        T7 = DS.DepthTailer(folder=None, clock=clk)
        T7.files_for = lambda ds: (_ for _ in ()).throw(OSError("denied"))   # noqa: E731
        r7 = T7.poll_once()
        check("e5 poll_once never raises (a failing folder lookup)", isinstance(r7, dict) and r7["ok"] is False)
        check("e6 status / history / since / days / day_window never raise on junk", all(isinstance(x, dict) for x in (
            T7.status(), T7.history("x"), T7.since(None, "y"), T7.days("z"), DS.day_window(None, None, None), DS.day_window("2026-12-08", "09:30", "x"))))
        check("e7 marketsnap never raises on junk", isinstance(MS.root_row("NQ", "/nonexistent", None or [], 0), dict) and MS.last_before("/nonexistent", 1) is None and MS.last_trade("/nonexistent") is None)
        # bounded per poll
        ldb = os.path.join(nd, "bounded", "le_depth")
        os.makedirs(ldb)
        pb = os.path.join(ldb, "NQ_2026-12-09.csv")
        open(pb, "w").write(HEAD + "\n")
        Tb = DS.DepthTailer(folder=os.path.dirname(ldb), clock=clk)
        Tb.poll_once()
        open(pb, "a").write("\n".join(drow(t0 + i, 26400.0 + (i % 40) * 0.25) for i in range(12000)) + "\n")
        before = Tb.off
        a_cpu = time.process_time(); Tb.poll_once(); cpu = time.process_time() - a_cpu
        check("e8 one poll reads <= CHUNK bytes and costs < 0.8 s CPU; the ring stays <= RING_N", Tb.off - before <= DS.CHUNK and cpu < 0.8 and len(Tb.ring) <= DS.RING_N, f"{Tb.off - before} {cpu:.3f}")
        for _ in range(10):
            Tb.poll_once()
        check("e9 a long catch-up stays inside the ring cap", len(Tb.ring) <= DS.RING_N and not Tb.catching_up)
        T8 = DS.DepthTailer(folder=nd, clock=time.time)
        old_idle = DS.IDLE_S
        DS.IDLE_S = 0.4
        try:
            T8.touch()
            alive = T8.thread is not None and T8.thread.is_alive()
            time.sleep(1.2)
            stopped = not T8.thread.is_alive()
        finally:
            DS.IDLE_S = old_idle
        check("e10 lazy: the thread runs while a phone asks and stops by itself when idle", alive and stopped)
        os.environ["LE_DEPTHSTREAM"] = "0"
        try:
            T9 = DS.DepthTailer(folder=nd, clock=time.time)
            T9.touch()
            check("e11 switched off: no thread is ever started", T9.thread is None)
        finally:
            del os.environ["LE_DEPTHSTREAM"]
        sv = open(os.path.join(os.path.dirname(DS.__file__), "..", "server.py"), encoding="utf-8").read()
        check("e12 server.py mounts both inside a try (an import failure never stops the server)",
              re.search(r'for _mod_name, _tag in \(\("engine\.depthstream", "depth"\), \("engine\.marketsnap", "markets"\)\):\n\s+try:', sv) is not None)
        eng = os.path.dirname(DS.__file__)
        nimp = [f for f in os.listdir(eng) if f.endswith(".py") and f not in ("depthstream.py", "marketsnap.py")
                and re.search(r"\b(depthstream|marketsnap)\b", open(os.path.join(eng, f), encoding="utf-8", errors="replace").read())]
        check("e13 nothing in the bot imports them", not nimp)
        lock_ok = isinstance(DS._DAY_LOCK, type(threading.Lock()))
        check("e14 the day loader holds a non-blocking lock (never queues work on the PC)", lock_ok and "acquire(blocking=False)" in open(DS.__file__, encoding="utf-8").read())
    finally:
        shutil.rmtree(nd, ignore_errors=True)
    print(f"\n{len(PASS)} passed, {len(FAIL)} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
