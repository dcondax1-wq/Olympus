"""CHRONOS (tools/chronos.py + engine/chronos_hook.py + tools/ninjascript/LE_HistoryGuard.cs), night-chronos 2026-12-10.
Fake recorder files in a temp NinjaTrader folder (le_feed / le_ticks / le_depth / le_chronos) and a temp data/ folder.

    python -X utf8 -m tests.test_chronos

 a. calendar: session bounds across DST and the Thanksgiving early close; front contract + CME code around the Dec 10 roll.
 b. bars: bronze = the session's lines byte for byte; silver = integer ticks, open + close times, de-duplicated (last write wins),
    a bad OHLC row out, the 10-minute hole reported as a gap; manifest sha256 / rows / bytes match the files.
 c. idempotent: a second run writes no new bronze, the same silver sha256; a rewritten le_feed file (hole filled) -> bronze .r2 and
    a silver without the gap; the rolling file trimmed past the date -> the silver stays.
 d. History Guard: a date with missing bars is requested (guard_requests.txt); its answer fills the hole with source
    nt_barsrequest; a bar it contradicts by > 1 tick goes to quarantine, le_feed's bar stays.
 e. ticks: only the session's lines in bronze, malformed line counted, quote-rule sides, the RTH hole found; raw deleted -> silver
    kept (never downgraded to the store copy); store-only day -> silver from the store, no bronze, said so.
 f. depth: LE_DepthRec rows with flow columns, exact duplicates dropped; never built from bars.
 g. export: data/NQ_*.csv's columns and number style, 5m / 1h buckets add up, 1d stamped 00:00 UTC, contracts.json.
 h. atomic publish: a failed read-back leaves no file and keeps the old silver; csv.gz path (no pyarrow) reads back too.
 i. disk guard: under min_free_gb nothing is written, the status says paused; prune drops tick / depth bronze payloads after 14
    days (manifest keeps sha256), never bars bronze or silver; verify says pruned, not missing.
 j. coverage + tiny line (<= 200 bytes) and the pc_report "cv" core block (dropped first when the post is too big).
 k. hook: not in 01:30-16:10 ET, once per ET date after 17:20, one child at a time, off with LE_CHRONOS=0.
 l. LE_HistoryGuard.cs compiles as C# 5 against the NinjaTrader stubs and, with the fake history server, answers the request
    file with 1m bars at bar OPEN times inside the session (skipped without mono).
 m. safety: tools/chronos.py and engine/chronos_hook.py import no trading module.
 r. red team 2026-12-10: low free memory -> bars only; a paused run writes no export; a failed write leaves no .tmp; a book day
    parses without one Python string per cell; the hook never starts a child it could not record and caps its log; pc_report
    survives a damaged cv line and puts cv back into room the accounts cut left.
"""
from __future__ import annotations

import datetime as dt
import glob
import gzip
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pandas as pd  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []
D = dt.date(2026, 12, 8)                     # a Tuesday (front NQ 12-26; the roll is Thu Dec 10)
D_MON = dt.date(2026, 12, 7)
NOW = dt.datetime(2026, 12, 8, 20, 0, tzinfo=ET).timestamp()


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail and not ok else ""), flush=True)


def load_chronos():
    spec = importlib.util.spec_from_file_location("chronos_t", os.path.join(ROOT, "tools", "chronos.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def et(y, mo, d, h, mi):
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=ET).timestamp())


# ----------------------------------------------------------------------------------------------------------- fake recorder files
def bar_line(t, k=0):
    p = 25000 + ((t // 60) % 40) * 0.25
    return f"{t},{p},{p + 1.25},{p - 0.5},{p + 0.25 + k},{10 + (t // 60) % 7}"


def make_feed(nd, root="NQ", contract="NQ 12-26", hole=(et(2026, 12, 8, 10, 0), et(2026, 12, 8, 10, 10)), extra=None, mon_hole=None):
    fd = os.path.join(nd, "le_feed")
    os.makedirs(fd, exist_ok=True)
    lines = ["time,open,high,low,close,volume"]
    t = et(2026, 12, 6, 18, 0)                                   # Sunday evening -> Tuesday 19:00 ET
    while t < et(2026, 12, 8, 19, 0):
        e = dt.datetime.fromtimestamp(t, ET)
        brk = e.hour == 17                                       # the daily 17:00-18:00 ET break: no bars
        if not brk and not (hole and hole[0] <= t < hole[1]) and not (mon_hole and mon_hole[0] <= t < mon_hole[1]):
            lines.append(bar_line(t))
        t += 60
    bad_t = et(2026, 12, 8, 11, 0)                               # one bad OHLC row (low above high) replaces the good one
    lines = [ln if not ln.startswith(f"{bad_t},") else f"{bad_t},25000,24999,25001,25000,5" for ln in lines]
    dup_t = et(2026, 12, 8, 12, 0)                               # a duplicated minute: the LATER line wins
    lines.append(bar_line(dup_t, k=1))
    if extra:
        lines += extra
    with open(os.path.join(fd, f"{root}_1m.csv"), "w", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")
    five = ["time,open,high,low,close,volume"] + [bar_line(x) for x in range(et(2026, 12, 7, 18, 0), et(2026, 12, 8, 17, 0), 300)]
    with open(os.path.join(fd, f"{root}_5m.csv"), "w", newline="\n") as fh:
        fh.write("\n".join(five) + "\n")
    with open(os.path.join(fd, f"{root}_instrument.txt"), "w") as fh:
        fh.write(contract + "\n")
    old = time.time() - 600                                      # the bars are newer than the instrument file
    os.utime(os.path.join(fd, f"{root}_instrument.txt"), (old, old))


def make_ticks(nd, root="NQ"):
    td = os.path.join(nd, "le_ticks")
    os.makedirs(td, exist_ok=True)
    for day, a, b in ((dt.date(2026, 12, 7), et(2026, 12, 7, 16, 0), et(2026, 12, 8, 0, 0)),
                      (dt.date(2026, 12, 8), et(2026, 12, 8, 0, 0), et(2026, 12, 8, 19, 0))):
        rows = ["t_ms,price,size,bid,ask"]
        t = a
        i = 0
        while t < b:
            if not (et(2026, 12, 8, 14, 0) <= t < et(2026, 12, 8, 14, 5)):          # a 5-minute recorder hole in RTH
                p = 25000 + (i % 8) * 0.25
                bid, ask = p - 0.25 * (i % 2), p + 0.25 * (1 - i % 2)               # alternately at the ask / at the bid
                rows.append(f"{t * 1000 + 7},{p:g},{1 + i % 3},{bid:g},{ask:g}")
            i += 1
            t += 20
        if day == dt.date(2026, 12, 8):
            rows.insert(500, "garbage,line,here,x,y")                               # a malformed line inside the session
        with open(os.path.join(td, f"{root}_{day.isoformat()}.csv"), "w", newline="\n") as fh:
            fh.write("\n".join(rows) + "\n" + "17652")                              # a torn last line (being written)


def make_depth(nd, root="NQ"):
    dd = os.path.join(nd, "le_depth")
    os.makedirs(dd, exist_ok=True)
    hdr = "t_ms,bp," + ",".join(f"{g}{k}" for g in ("bd", "bs", "ad", "as") for k in range(1, 11)) + ",ba,br,aa,ar,ne,k"
    rows = [hdr]
    t = et(2026, 12, 8, 9, 30)
    while t < et(2026, 12, 8, 16, 0):
        bd = ",".join(str(k - 1) for k in range(1, 11))
        bs = ",".join(str(5 + k) for k in range(1, 11))
        ad = ",".join(str(k) for k in range(1, 11))
        r = f"{t * 1000},25000.25,{bd},{bs},{ad},{bs},3,1,2,0,9,0"
        rows.append(r)
        if t % 600 == 0:
            rows.append(r)                                                          # an exact duplicate row
        t += 5
    with open(os.path.join(dd, f"{root}_2026-12-08.csv"), "w", newline="\n") as fh:
        fh.write("\n".join(rows) + "\n")


def make_store_day(data, day: dt.date):
    """engine/tickrec's store (no raw file left): data/ticks/<ET day>.csv.gz with a root column."""
    os.makedirs(os.path.join(data, "ticks"), exist_ok=True)
    for x in (day - dt.timedelta(days=1), day):
        a = int(dt.datetime(x.year, x.month, x.day, 0, 0, tzinfo=ET).timestamp())
        t = list(range(a, a + 86400, 30))
        df = pd.DataFrame({"t_ns": [s * 1_000_000_000 for s in t], "root": "NQ", "price": [25000.0 + (s % 4) * 0.25 for s in t],
                           "size": 1, "bid": [25000.0] * len(t), "ask": [25000.25] * len(t), "side": 0})
        df.to_csv(os.path.join(data, "ticks", x.isoformat() + ".csv.gz"), index=False, compression="gzip")


# ----------------------------------------------------------------------------------------------------------- tests
def t_calendar(C, tmp):
    s0, s1 = C.session(D)
    check("a1. Tue 2026-12-08 session = Mon 18:00 ET -> Tue 17:00 ET (EST, 23 h)",
          (s0, s1) == (et(2026, 12, 7, 18, 0), et(2026, 12, 8, 17, 0)) and s1 - s0 == 23 * 3600)
    s0, s1 = C.session(dt.date(2026, 11, 2))
    check("a2. the Monday after the DST change starts Sun 18:00 EST (23:00 UTC) and still has 1380 minutes",
          dt.datetime.fromtimestamp(s0, dt.timezone.utc).hour == 23 and (s1 - s0) // 60 == 1380)
    s0, s1 = C.session(dt.date(2026, 11, 26))
    check("a3. Thanksgiving halts 13:00 ET (1140 minutes)", (s1 - s0) // 60 == 1140, (s1 - s0) // 60)
    check("a4. front contract rolls ON Thu 2026-12-10 (bot's rule): NQ 12-26 on 12-09, NQ 03-27 on 12-10",
          C.front_contract("NQ", dt.date(2026, 12, 9)) == "NQ 12-26" and C.front_contract("NQ", dt.date(2026, 12, 10)) == "NQ 03-27")
    check("a5. CME codes both ways (NQ 12-26 <-> NQZ26, ES 03-27 <-> ESH27)",
          C.contract_code("NQ 12-26") == "NQZ26" and C.code_to_name("ESH27") == "ES 03-27")
    check("a6. Christmas 2026-12-25 is not a trading date; Mon 12-28 is", not C.is_trading_date(dt.date(2026, 12, 25))
          and C.is_trading_date(dt.date(2026, 12, 28)))


def t_bars(C, tmp):
    nd, arc = os.path.join(tmp, "nt"), os.path.join(tmp, "data", "chronos")
    r = C.run(now=NOW, days=1, nd=nd, quiet=True, respect_window=False)
    check("b0. the run worked", r["ok"], r)
    man = json.load(open(os.path.join(arc, "manifest", "2026-12-08.json")))
    sil = [e for e in man["files"] if e["layer"] == "silver" and e["kind"] == "bars_1m" and e["root"] == "NQ"]
    bro = [e for e in man["files"] if e["layer"] == "bronze" and e["kind"] == "bars_1m" and e["root"] == "NQ"]
    check("b1. one silver + one bronze 1m stream, contract NQ 12-26 (from NQ_instrument.txt), front", len(sil) == 1 and len(bro) == 1
          and sil[0]["contract"] == "NQ 12-26" and sil[0]["front"] is True)
    raw = open(os.path.join(nd, "le_feed", "NQ_1m.csv"), "rb").read().split(b"\n")
    s0, s1 = C.session(D)
    want = b"\n".join([raw[0]] + [ln for ln in raw[1:] if ln and s0 <= int(ln.split(b",")[0]) < s1]) + b"\n"
    got = gzip.open(os.path.join(arc, bro[0]["path"]), "rb").read()
    check("b2. bronze = header + the session's recorder lines, byte for byte, in file order (raw_sha256 too)",
          got == want and bro[0]["raw_sha256"] == C._sha(want))
    df = C.read_silver(os.path.join(arc, sil[0]["path"]))
    check("b3. silver rows: 1380 minutes - 10-minute hole - 1 bad OHLC row = 1369", len(df) == 1369, len(df))
    row = df[df["ts_open"] == et(2026, 12, 8, 12, 0)].iloc[0]
    exp = bar_line(et(2026, 12, 8, 12, 0), k=1).split(",")
    check("b4. duplicated minute: the later line wins; prices in integer ticks; close time = open + 60 s",
          int(row["c"]) == round(float(exp[4]) * 4) and int(row["ts_close"]) == int(row["ts_open"]) + 60
          and str(df["o"].dtype).startswith("int"))
    check("b5. the 10-minute hole is a gap [10:00 -> 10:10 ET, 10 bars]; coverage < 100; validation warn",
          sil[0]["gaps"] == [["2026-12-08 10:00", "2026-12-08 10:10", 10]] and sil[0]["coverage_pct"] < 100 and sil[0]["validation"] == "warn",
          sil[0]["gaps"])
    check("b6. the bad OHLC row is counted in problems", sil[0]["problems"].get("ohlc_bad") == 1 and sil[0]["problems"].get("dupes") == 1,
          sil[0]["problems"])
    p = os.path.join(arc, sil[0]["path"])
    check("b7. manifest sha256 / bytes / rows match the silver file; first / last = session edges",
          C._file_sha(p) == sil[0]["sha256"] and os.path.getsize(p) == sil[0]["bytes"] and sil[0]["rows"] == 1369
          and sil[0]["first_ts"] == s0 and sil[0]["last_ts"] == s1)
    five = [e for e in man["files"] if e["layer"] == "silver" and e["kind"] == "bars_5m"]
    check("b8. the 5m stream is archived too (276 bars, no gap)", len(five) == 1 and five[0]["rows"] == 276 and not five[0]["gaps"],
          [(e["rows"], e["gaps"]) for e in five])
    return sil[0]


def t_idempotent(C, tmp, sil0):
    nd, arc = os.path.join(tmp, "nt"), os.path.join(tmp, "data", "chronos")
    C.run(now=NOW, only=D, nd=nd, quiet=True, respect_window=False)
    man = json.load(open(os.path.join(arc, "manifest", "2026-12-08.json")))
    sil = [e for e in man["files"] if e["layer"] == "silver" and e["kind"] == "bars_1m" and e["root"] == "NQ"][0]
    bdir = os.path.join(arc, "bronze", "bars_1m", "NQ", "NQZ26", "2026-12-08")
    check("c1. second run: no new bronze revision, silver sha256 unchanged", os.listdir(bdir) == ["le_feed.csv.gz"]
          and sil["sha256"] == sil0["sha256"], os.listdir(bdir))
    # LE_Feed re-requested the history after a reconnect: the rewritten file has the hole filled
    make_feed(nd, hole=None)
    C.run(now=NOW, only=D, nd=nd, quiet=True, respect_window=False)
    man = json.load(open(os.path.join(arc, "manifest", "2026-12-08.json")))
    sil = [e for e in man["files"] if e["layer"] == "silver" and e["kind"] == "bars_1m" and e["root"] == "NQ"][0]
    check("c2. a rewritten recording -> bronze .r2 next to the first (never overwritten); silver has no gap now",
          sorted(os.listdir(bdir)) == ["le_feed.csv.gz", "le_feed.r2.csv.gz"] and not sil["gaps"] and sil["rows"] == 1379,
          (os.listdir(bdir), sil["rows"], sil["gaps"]))
    # the rolling file moved past the date (LE_Feed keeps ~14 days): the archive keeps what it had
    with open(os.path.join(nd, "le_feed", "NQ_1m.csv"), "w") as fh:
        fh.write("time,open,high,low,close,volume\n" + bar_line(et(2026, 12, 9, 10, 0)) + "\n")
    C.run(now=NOW, only=D, nd=nd, quiet=True, respect_window=False)
    man = json.load(open(os.path.join(arc, "manifest", "2026-12-08.json")))
    sil2 = [e for e in man["files"] if e["layer"] == "silver" and e["kind"] == "bars_1m" and e["root"] == "NQ"][0]
    check("c3. le_feed trimmed past the date -> the silver stays (rebuilt from bronze, same sha256)",
          sil2["rows"] == 1379 and sil2["sha256"] == sil["sha256"])
    make_feed(nd)                                               # back to the first recording for the next tests


def t_guard(C, tmp):
    nd, arc = os.path.join(tmp, "nt"), os.path.join(tmp, "data", "chronos")
    hole = (et(2026, 12, 7, 3, 0), et(2026, 12, 7, 3, 30))
    make_feed(nd, mon_hole=hole)
    C.run(now=NOW, only=D_MON, nd=nd, quiet=True, respect_window=False)
    lines = C.guard_requests(nd=nd, now=NOW)
    body = open(os.path.join(nd, "le_chronos", "guard_requests.txt")).read().splitlines()
    check("d1. the Monday with a 30-minute hole is requested (v1 header, 'NQ 12-26,2026-12-07'); ES (nothing recorded) too",
          body[0].startswith("v1 ") and "NQ 12-26,2026-12-07" in lines and "ES 12-26,2026-12-07" in lines, body[:6])
    gd = os.path.join(nd, "le_chronos", "guard")
    os.makedirs(gd, exist_ok=True)
    rows = ["time,open,high,low,close,volume"] + [bar_line(t) for t in range(hole[0], hole[1], 60)]
    clash_t = et(2026, 12, 7, 4, 0)
    rows.append(f"{clash_t},26000,26001,25999,26000,9")          # disagrees with le_feed's 04:00 bar by 1000 points
    with open(os.path.join(gd, "NQ_12-26_2026-12-07_1m.csv"), "w") as fh:
        fh.write("\n".join(rows) + "\n")
    C.run(now=NOW, only=D_MON, nd=nd, quiet=True, respect_window=False)
    man = json.load(open(os.path.join(arc, "manifest", "2026-12-07.json")))
    sil = [e for e in man["files"] if e["layer"] == "silver" and e["kind"] == "bars_1m" and e["root"] == "NQ"][0]
    df = C.read_silver(os.path.join(arc, sil["path"]))
    filled = df[(df["ts_open"] >= hole[0]) & (df["ts_open"] < hole[1])]
    check("d2. the guard's bars fill the hole (30 bars, src nt_barsrequest); the gap is gone",
          len(filled) == 30 and set(filled["src"]) == {"nt_barsrequest"} and not sil["gaps"] and "nt_barsrequest" in sil["source"],
          (len(filled), sil["gaps"]))
    q = os.path.join(arc, "quarantine", "2026-12-07", "bars_1m_NQ_NQZ26.csv")
    keep = df[df["ts_open"] == clash_t].iloc[0]
    check("d3. the contradicting bar is quarantined, le_feed's bar stays", os.path.exists(q) and len(pd.read_csv(q)) == 1
          and keep["src"] == "le_feed" and sil["problems"].get("contradictions") == 1)
    C.guard_requests(nd=nd, now=NOW)
    check("d4. an answered date is not asked again", "NQ 12-26,2026-12-07" not in open(os.path.join(nd, "le_chronos", "guard_requests.txt")).read())
    make_feed(nd)


def t_ticks(C, tmp):
    nd, arc, data = os.path.join(tmp, "nt"), os.path.join(tmp, "data", "chronos"), os.path.join(tmp, "data")
    man = json.load(open(os.path.join(arc, "manifest", "2026-12-08.json")))
    sil = [e for e in man["files"] if e["layer"] == "silver" and e["kind"] == "ticks" and e["root"] == "NQ"][0]
    bro = [e for e in man["files"] if e["layer"] == "bronze" and e["kind"] == "ticks" and e["root"] == "NQ"][0]
    s0, s1 = C.session(D)
    body = gzip.open(os.path.join(arc, bro["path"]), "rb").read()
    lines = [ln for ln in body.split(b"\n")[1:] if ln]
    ts = [int(ln.split(b",")[0]) for ln in lines if ln[:1].isdigit()]
    check("e1. tick bronze holds only the session's lines (Mon 18:00 -> Tue 17:00 ET), from both ET-day files",
          min(ts) >= s0 * 1000 and max(ts) < s1 * 1000 and len(bro["source_files"]) == 2 and bro["source"] == "le_ticks")
    df = C.read_silver(os.path.join(arc, sil["path"]))
    check("e2. the malformed line inside the session stays in bronze (as recorded); silver = the readable lines, 1 malformed",
          len(lines) == len(ts) + 1 and sil["rows"] == len(ts) and sil["problems"]["malformed"] == 1, (sil["rows"], len(ts), sil["problems"]))
    f0 = lines[0].split(b",")
    check("e3. quote rule sides (+1 at the ask, -1 at the bid), seq kept, prices / quotes in integer ticks",
          set(df["side"].unique()) == {1, -1} and (df["side_m"] == 1).all() and df["seq"].is_monotonic_increasing
          and int(df["px"].iloc[0]) == round(float(f0[1]) * 4) and int(df["bid"].iloc[0]) == round(float(f0[3]) * 4))
    check("e4. the 5-minute RTH hole is reported (13:59 -> 14:05 ET, ~320 s)",
          any(g[0][-5:] in ("13:59", "14:00") and 300 <= g[2] <= 340 for g in sil["gaps"]), sil["gaps"])
    # the raw files go (engine/tickrec deletes them 7 days later); the store has the same day: the raw-backed silver stays
    for f in ("NQ_2026-12-07.csv", "NQ_2026-12-08.csv"):
        os.rename(os.path.join(nd, "le_ticks", f), os.path.join(tmp, f))
    make_store_day(data, D)
    C.run(now=NOW, only=D, nd=nd, quiet=True, respect_window=False)
    man = json.load(open(os.path.join(arc, "manifest", "2026-12-08.json")))
    sil2 = [e for e in man["files"] if e["layer"] == "silver" and e["kind"] == "ticks" and e["root"] == "NQ"][0]
    bro2 = [e for e in man["files"] if e["layer"] == "bronze" and e["kind"] == "ticks" and e["root"] == "NQ"]
    check("e5. raw gone + a store copy with fewer/equal rows -> the raw-backed silver is kept (never downgraded), bronze listed",
          sil2["source"] == "le_ticks" and sil2["sha256"] == sil["sha256"] and len(bro2) == 1, (sil2["source"], len(bro2)))
    for f in ("NQ_2026-12-07.csv", "NQ_2026-12-08.csv"):
        os.rename(os.path.join(tmp, f), os.path.join(nd, "le_ticks", f))
    day3 = dt.date(2026, 12, 3)
    make_store_day(data, day3)
    C.run(now=NOW, only=day3, nd=nd, quiet=True, respect_window=False)
    man = json.load(open(os.path.join(arc, "manifest", "2026-12-03.json")))
    sil3 = [e for e in man["files"] if e["layer"] == "silver" and e["kind"] == "ticks"]
    check("e6. a store-only date -> silver from engine/tickrec's store, no bronze, the note says why",
          len(sil3) == 1 and sil3[0]["source"] == "tickrec_store" and not [e for e in man["files"] if e["layer"] == "bronze" and e["kind"] == "ticks"]
          and any("no bronze" in n for n in sil3[0]["notes"]) and sil3[0]["rows"] == 23 * 120)
    es = [m for m in json.load(open(os.path.join(arc, "manifest", "2026-12-08.json")))["missing"] if m["kind"] == "ticks"]
    check("e7. ES ticks not recorded -> listed as missing with the reason", any(m["root"] == "ES" for m in es), es)


def t_depth(C, tmp):
    arc = os.path.join(tmp, "data", "chronos")
    man = json.load(open(os.path.join(arc, "manifest", "2026-12-08.json")))
    sil = [e for e in man["files"] if e["layer"] == "silver" and e["kind"] == "depth"]
    check("f1. depth archived from le_depth (bronze + silver)", len(sil) == 1 and sil[0]["source"] == "le_depth"
          and any(e["layer"] == "bronze" and e["kind"] == "depth" for e in man["files"]))
    df = C.read_silver(os.path.join(arc, sil[0]["path"]))
    n = (et(2026, 12, 8, 16, 0) - et(2026, 12, 8, 9, 30)) // 5
    check("f2. exact duplicate book rows dropped; flow columns kept; bp in ticks",
          len(df) == n and sil[0]["problems"]["dupes"] > 0 and {"ba", "br", "aa", "ar", "ne", "k"} <= set(df.columns)
          and int(df["bp"].iloc[0]) == 100001, (len(df), n, sil[0]["problems"]))
    check("f3. depth outside 09:30-16:00 is a gap (recorder off), never filled from bars", bool(sil[0]["gaps"])
          and sil[0]["validation"] == "warn")


def t_export(C, tmp):
    arc = os.path.join(tmp, "data", "chronos")
    C.export(now=NOW)
    ex = os.path.join(arc, "export")
    one = pd.read_csv(os.path.join(ex, "NQ_1m.csv"))
    head = open(os.path.join(ex, "NQ_1m.csv")).readline().strip()
    check("g1. NQ_1m.csv has data/NQ_1m.csv's header", head == "time,open,high,low,close,volume", head)
    ln = open(os.path.join(ex, "NQ_1m.csv")).read().splitlines()[1]
    check("g2. number style: integer unix time, pandas floats (25000.0 / 25000.25), integer volume",
          ln.split(",")[0].isdigit() and "." in ln.split(",")[1] and ln.split(",")[5].isdigit(), ln)
    five = pd.read_csv(os.path.join(ex, "NQ_5m.csv"))
    b = et(2026, 12, 8, 13, 0)
    src = one[(one["time"] >= b) & (one["time"] < b + 300)]
    row = five[five["time"] == b].iloc[0]
    check("g3. a 5m bar = its five 1m bars (open first, high max, low min, close last, volume sum)",
          row["open"] == src["open"].iloc[0] and row["high"] == src["high"].max() and row["low"] == src["low"].min()
          and row["close"] == src["close"].iloc[-1] and row["volume"] == src["volume"].sum())
    h1 = pd.read_csv(os.path.join(ex, "NQ_1h.csv"))
    check("g4. 1h buckets on the hour (as data/import_futures)", (h1["time"] % 3600 == 0).all() and len(h1) > 0)
    d1 = pd.read_csv(os.path.join(ex, "NQ_1d.csv"))
    stamp = int(dt.datetime(2026, 12, 8, tzinfo=dt.timezone.utc).timestamp())
    check("g5. 1d: one bar per complete trading date stamped 00:00 UTC (12-08 in)", stamp in set(d1["time"]), list(d1["time"]))
    cj = json.load(open(os.path.join(ex, "NQ_contracts.json")))
    check("g6. NQ_contracts.json names root + contract per date, prices UNADJUSTED",
          cj["days"]["2026-12-08"]["contract"] == "NQ 12-26" and cj["days"]["2026-12-08"]["root"] == "NQ" and "UNADJUSTED" in cj["prices"])
    sys.path.insert(0, os.path.join(ROOT, "data")) if os.path.exists(os.path.join(ROOT, "data", "import_futures.py")) else None
    try:
        import import_futures as IF  # noqa: F401
        check("g7. data/import_futures.detect_interval reads the export as 1m", IF.detect_interval(one["time"]) == 60)
    except ImportError:
        print("SKIP g7: data/import_futures.py not in this checkout")


def t_atomic(C, tmp):
    import numpy as np
    p = os.path.join(tmp, "atomic", "x" + C.silver_ext())
    df = pd.DataFrame({"a": np.arange(10, dtype=np.int64), "b": ["x"] * 10})
    C.write_silver(df, p)
    sha = C._file_sha(p)
    real = pd.read_parquet, pd.read_csv
    pd.read_parquet = lambda *a, **k: df.head(3)
    pd.read_csv = lambda *a, **k: df.head(3)
    try:
        C.write_silver(df.assign(a=df["a"] + 1), p)
        raised = False
    except IOError:
        raised = True
    finally:
        pd.read_parquet, pd.read_csv = real
    check("h1. a read-back mismatch raises, leaves no .tmp and keeps the old file", raised and not os.path.exists(p + ".tmp")
          and C._file_sha(p) == sha)
    was = os.environ.get("CHRONOS_FORMAT")
    os.environ["CHRONOS_FORMAT"] = "csv"
    try:
        q = os.path.join(tmp, "atomic", "y" + C.silver_ext())
        r = C.write_silver(df, q)
        back = C.read_silver(q)
        check("h2. no pyarrow (format csv) -> .csv.gz written and read back the same", q.endswith(".csv.gz") and r["format"] == "csv.gz"
              and (back["a"].to_numpy() == df["a"].to_numpy()).all())
    finally:
        if was is None:
            os.environ.pop("CHRONOS_FORMAT", None)
        else:
            os.environ["CHRONOS_FORMAT"] = was


def t_disk_prune(C, tmp):
    arc, data, nd = os.path.join(tmp, "data", "chronos"), os.path.join(tmp, "data"), os.path.join(tmp, "nt")
    with open(os.path.join(data, "chronos.json"), "w") as fh:
        json.dump({"min_free_gb": 10 ** 9, "bars_min_free_gb": 10 ** 9}, fh)
    before = sorted(os.path.relpath(os.path.join(d, f), arc) for d, _x, fs in os.walk(os.path.join(arc, "silver")) for f in fs)
    ex0 = {f: os.stat(os.path.join(arc, "export", f)).st_mtime_ns for f in os.listdir(os.path.join(arc, "export"))}
    time.sleep(0.02)
    r = C.run(now=NOW, only=dt.date(2026, 12, 4), nd=nd, quiet=True, respect_window=False)
    after = sorted(os.path.relpath(os.path.join(d, f), arc) for d, _x, fs in os.walk(os.path.join(arc, "silver")) for f in fs)
    ex1 = {f: os.stat(os.path.join(arc, "export", f)).st_mtime_ns for f in os.listdir(os.path.join(arc, "export"))}
    check("r1. paused (under bars_min_free_gb): the export files are not rewritten either", ex0 and ex0 == ex1 and "export" not in r,
          (len(ex0), len(ex1), "export" in r))
    t = json.load(open(os.path.join(data, "chronos_tiny.json")))
    check("i1. under bars_min_free_gb: paused, nothing written, the tiny line says p=1", r["paused"] and before == after and t.get("p") == 1,
          (r.get("paused"), t))
    with open(os.path.join(data, "chronos.json"), "w") as fh:       # tight disk: under min_free_gb but over bars_min_free_gb
        json.dump({"min_free_gb": 10 ** 9, "bars_min_free_gb": 0}, fh)
    was = os.environ.get("CHRONOS_DIR")
    os.environ["CHRONOS_DIR"] = os.path.join(tmp, "arc_bars_only")
    try:
        r = C.run(now=NOW, only=D, nd=nd, quiet=True, respect_window=False)
        mb = json.load(open(os.path.join(tmp, "arc_bars_only", "manifest", D.isoformat() + ".json")))
        kinds = {e["kind"] for e in mb["files"]}
        st = json.load(open(os.path.join(tmp, "arc_bars_only", "state.json")))
        t = json.load(open(os.path.join(data, "chronos_tiny.json")))
        check("i1b. tight disk (under min_free_gb, over bars_min_free_gb): bars archived, no ticks / depth, tiny p=2, the night "
              "does not count toward settling", r["ok"] and r["days"] and r["days"][0].get("mode") == "bars" and "bars_1m" in kinds
              and not kinds & {"ticks", "depth"} and t.get("p") == 2 and not (st.get("nights") or {}).get(D.isoformat()),
              (r, sorted(kinds), t, st.get("nights")))
    finally:
        if was is None:
            os.environ.pop("CHRONOS_DIR", None)
        else:
            os.environ["CHRONOS_DIR"] = was
    with open(os.path.join(data, "chronos.json"), "w") as fh:
        json.dump({"min_free_gb": 0, "bars_min_free_gb": 0, "min_free_mem_gb": 0}, fh)
    later = NOW + 20 * 86400
    pr = C.prune(now=later, apply=True)
    man = json.load(open(os.path.join(arc, "manifest", "2026-12-08.json")))
    tb = [e for e in man["files"] if e["layer"] == "bronze" and e["kind"] in ("ticks", "depth")]
    bb = [e for e in man["files"] if e["layer"] == "bronze" and e["kind"].startswith("bars")]
    check("i2. 20 days later: tick / depth bronze payloads pruned (manifest keeps sha256, marked pruned); bars bronze + silver stay",
          tb and all(e.get("pruned") and not os.path.exists(os.path.join(arc, e["path"])) and e.get("sha256") for e in tb)
          and all(os.path.exists(os.path.join(arc, e["path"])) for e in bb) and not pr["silver"], pr)
    v = C.verify_day(D)
    check("i3. verify: every kept file re-hashes to its manifest sha256; pruned ones are 'pruned', not missing",
          v["ok"] and v["pruned"] == len(tb) and not v["missing"], v)
    C.run(now=NOW, only=D, nd=nd, quiet=True, respect_window=False)
    man2 = json.load(open(os.path.join(arc, "manifest", "2026-12-08.json")))
    check("i4. a re-run keeps the pruned bronze entries listed", len([e for e in man2["files"] if e.get("pruned")]) >= len(tb))


def t_coverage(C, tmp):
    data = os.path.join(tmp, "data")
    cov = C.coverage(now=NOW)
    t = open(os.path.join(data, "chronos_tiny.json")).read()
    tiny = C.read_tiny(now=NOW)
    check("j1. coverage.json lists every archived date; tiny <= 200 bytes with n / l / ok / w / x / g / gb",
          cov["archive_days"] >= 3 and len(t.encode()) <= 200 and tiny["l"] == "2026-12-08" and all(k in tiny for k in ("n", "ok", "x", "gb")),
          (cov["archive_days"], len(t), tiny))
    check("j2. a tiny line older than 3 days is not posted", C.read_tiny(now=NOW + 4 * 86400) is None)
    check("j3. the 30-date window counts dates never recorded as missing (no estimate shown as verified)",
          len(cov["window_30"]["missing_or_bad"]) >= 20, cov["window_30"])
    try:
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        import pc_report as PR
        out = {"v": 1, "kind": "le-live", "t": 1, "cv": tiny, "board": {"lines": ["x" * 50] * 10}, "pc": {}, "accounts": [1] * 30}
        check("j4. pc_report: cv is a core key", "cv" in PR.CORE_KEYS)
        small = PR._fit_core(json.loads(json.dumps(out)), 10 ** 6)
        big_lim = PR._size(out) - 20
        cut = PR._fit_core(json.loads(json.dumps(out)), big_lim)
        check("j5. pc_report._fit_core keeps cv when it fits and drops it FIRST when the post is too big",
              "cv" in small and "cv" not in cut and "accounts" in cut, (list(cut)[:12]))
    except Exception as e:  # noqa: BLE001
        check("j4/5. pc_report wiring", False, f"{e.__class__.__name__}: {e}")


def t_estimate(C, tmp):
    e = C.estimate(trades=4000, depth_rows=1500)
    b = e["bytes_per_row"]
    check("k0. estimate: labelled ESTIMATE, every kind measured through the real bronze / silver writers, nothing left behind",
          e["label"].startswith("ESTIMATE") and set(b) == {"ticks", "depth", "bars_1m"} and all(v["raw_csv"] > v["bronze_gz"] > 0 for v in b.values())
          and b["ticks"]["raw_csv"] < 60 and e["rows"]["ticks"] == 4000 and e["rows"]["bars_1m"] == 1380
          and not glob.glob(os.path.join(tempfile.gettempdir(), "chronos_est_*")), e)


def t_hook(C, tmp):
    from engine import chronos_hook as H
    w = os.path.join(tmp, "hookwork")
    calls = []

    def sp(_w):
        calls.append(1)
        return 4242
    env = {"LE_CHRONOS": "1"}
    r1 = H.maybe_run(now=et(2026, 12, 8, 10, 0), env=env, work=w, spawn_fn=sp)
    r2 = H.maybe_run(now=et(2026, 12, 8, 17, 10), env=env, work=w, spawn_fn=sp)
    r3 = H.maybe_run(now=et(2026, 12, 8, 17, 25), env=env, work=w, spawn_fn=sp)
    r4 = H.maybe_run(now=et(2026, 12, 8, 17, 30), env=env, work=w, spawn_fn=sp)
    check("k1. not in the session, not before 17:20 ET; 17:25 starts ONE child; a running child blocks a second",
          r1 is None and r2 is None and r3 == 4242 and r4 is None and len(calls) == 1)
    H.finished({"ok": True}, work=w, now=et(2026, 12, 8, 17, 40))
    r5 = H.maybe_run(now=et(2026, 12, 8, 18, 0), env=env, work=w, spawn_fn=sp)
    r6 = H.maybe_run(now=et(2026, 12, 9, 17, 25), env=env, work=w, spawn_fn=sp)
    check("k2. done for the date -> nothing until the next evening", r5 is None and r6 == 4242)
    r7 = H.maybe_run(now=et(2026, 12, 12, 11, 0), env={"LE_CHRONOS": "0"}, work=os.path.join(tmp, "hw2"), spawn_fn=sp)
    r8 = H.maybe_run(now=et(2026, 12, 12, 11, 0), env={}, work=os.path.join(tmp, "hw3"), spawn_fn=sp) if os.name != "nt" else None
    r9 = H.maybe_run(now=et(2026, 12, 12, 11, 0), env=env, work=os.path.join(tmp, "hw4"), spawn_fn=sp)
    check("k3. off with LE_CHRONOS=0 (and off by default off Windows); Saturday any time", r7 is None and r8 is None and r9 == 4242)
    check("k4. run() skips every date inside 01:30-16:10 ET on a weekday", C.in_trading_window(et(2026, 12, 8, 1, 45))
          and C.in_trading_window(et(2026, 12, 8, 16, 0)) and not C.in_trading_window(et(2026, 12, 8, 16, 15))
          and not C.in_trading_window(et(2026, 12, 12, 10, 0)))


def t_redteam(C, tmp):
    c = dict(C.DEFAULTS, dir=os.path.join(tmp, "arc_mem"), min_free_gb=0, bars_min_free_gb=0)
    real = C.free_mem_gb
    try:
        C.free_mem_gb = lambda: 0.6
        m1 = C.disk_mode(c)
        C.free_mem_gb = lambda: 8.0
        m2 = C.disk_mode(c)
        C.free_mem_gb = lambda: None
        m3 = C.disk_mode(c)
    finally:
        C.free_mem_gb = real
    check("r2. under min_free_mem_gb (1.5 GB) free memory: bars only, said plainly; enough or unknown memory: full",
          m1[0] == "bars" and "memory" in m1[1] and m2[0] == "full" and m3[0] == "full", (m1, m2, m3))
    fm = C.free_mem_gb()
    check("r3. free_mem_gb reads this machine (a positive number, or None where unknown)", fm is None or fm > 0, fm)
    hdr = "t_ms,bp," + ",".join(f"{g}{k}" for g in ("bd", "bs", "ad", "as") for k in range(1, 11)) + ",ba,br,aa,ar,ne,k"
    rows = [f"{1765200000000 + i * 250},25000.25," + ",".join(["1"] * 40) + ",1,2,3,4,5,0" for i in range(50)]
    rows.insert(20, "garbage," + ",".join(["x"] * 46))
    df, pr = C.parse_depth(("\n".join([hdr] + rows) + "\n").encode(), 0.25)
    check("r4. a book line with garbage is counted malformed and dropped; the rest parse to integers (no text columns)",
          len(df) == 50 and pr["malformed"] == 1 and all(df[k].dtype.kind in "iu" for k in df.columns), (len(df), pr))
    bdir = os.path.join(tmp, "rt_bronze")
    real_rep = C._replace

    def boom(a, b):
        raise PermissionError("locked")
    C._replace = boom
    try:
        for fn in (lambda: C._bronze_store(bdir, "le_feed", b"time\n1\n"), lambda: C._write_json(os.path.join(bdir, "x.json"), {"a": 1}),
                   lambda: C._write_bars_csv(pd.DataFrame({"time": [60], "open": [1.0], "high": [1.0], "low": [1.0], "close": [1.0],
                                                           "volume": [1]}), os.path.join(bdir, "NQ_1m.csv"))):
            try:
                fn()
            except PermissionError:
                pass
    finally:
        C._replace = real_rep
    left = [f for f in os.listdir(bdir)] if os.path.isdir(bdir) else []
    check("r5. a write that fails (locked / full disk) leaves no .tmp behind (bronze, json, export csv)", not left, left)
    from engine import chronos_hook as H
    w = os.path.join(tmp, "hook_ro")
    os.makedirs(os.path.join(w, "hook.json"))                       # the state file cannot be written (a folder in its place)
    calls = []
    r = H.maybe_run(now=et(2026, 12, 12, 11, 0), env={"LE_CHRONOS": "1"}, work=w, spawn_fn=lambda _w: calls.append(1) or 7)
    check("r6. hook: a state file that cannot be written starts NO child (was: a new child every 5 minutes)", r is None and not calls,
          (r, calls))
    w2 = os.path.join(tmp, "hook_fast")
    H.maybe_run(now=et(2026, 12, 12, 11, 0), env={"LE_CHRONOS": "1"}, work=w2,
                spawn_fn=lambda ww: (H.finished({"ok": True}, work=ww, now=et(2026, 12, 12, 11, 1)), 99)[1])
    st = json.load(open(os.path.join(w2, "hook.json")))
    check("r7. hook: a child that finished before its pid was recorded stays finished (no lock, the day done)",
          not st.get("running") and st["hook"].get("done_day") == "2026-12-12", st)
    import subprocess as sp_mod
    w3 = os.path.join(tmp, "hook_log")
    os.makedirs(w3)
    with open(os.path.join(w3, "child.log"), "w") as fh:
        fh.write("x" * 1_100_000)
    seen = {}

    class FakeP:
        pid = 31337

        def __init__(self, cmd, **kw):
            seen["cmd"], seen["out"] = cmd, kw.get("stdout")
    real_p = sp_mod.Popen
    sp_mod.Popen = FakeP
    try:
        pid = H.spawn(w3)
    finally:
        sp_mod.Popen = real_p
    check("r8. spawn: the child's log is cut once over 1 MB and the task's own handle is closed",
          pid == 31337 and os.path.getsize(os.path.join(w3, "child.log")) == 0 and seen["out"].closed
          and seen["cmd"][-3:] == ["run", "--from-hook", "--quiet"], (pid, seen))
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import pc_report as PR
    try:
        o = PR.full({"t": int(time.time()), "cv": {"t": "not a number", "n": 3}})
        ok9 = "cv" not in o
    except Exception as e:  # noqa: BLE001
        ok9 = f"{e.__class__.__name__}: {e}"
    check("r9. pc_report.full: a damaged cv line is left out, the status post still builds", ok9 is True, ok9)
    tiny = {"n": 12, "l": "2026-12-09", "ok": 9, "w": 2, "x": 1, "g": 1, "gb": 0.01}
    out = {"v": 1, "kind": "le-live", "t": 1, "cv": tiny, "board": {"lines": ["x" * 40] * 3}, "pc": {}, "accounts": [{"id": "a" * 30}] * 40}
    room = PR._size({k: v for k, v in out.items() if k != "accounts"}) + 30
    cut = PR._fit_core(json.loads(json.dumps(out)), room)
    check("r10. pc_report._fit_core: the accounts cut leaves room -> cv is put back (last); the core stays under the limit",
          "accounts" not in cut and cut.get("cv") == tiny and PR._size(cut) <= room, (list(cut), PR._size(cut), room))


def t_cs(C, tmp):
    if not (shutil.which("mcs") and shutil.which("mono")):
        print("SKIP l: mono (mcs) not installed")
        return
    stub = os.path.join(ROOT, "tests", "nt_stub")
    cs = os.path.join(ROOT, "tools", "ninjascript", "LE_HistoryGuard.cs")
    out = os.path.join(tmp, "cs")
    os.makedirs(out, exist_ok=True)
    r = subprocess.run(["mcs", "-langversion:5", "-target:library", "-out:" + os.path.join(out, "a.dll"), os.path.join(stub, "NtStubs.cs"), cs],
                       capture_output=True, text=True, timeout=180)
    check("l1. LE_HistoryGuard.cs compiles as C# 5 against the NinjaTrader stubs", r.returncode == 0, (r.stdout + r.stderr)[-600:])
    exe = os.path.join(out, "drv.exe")
    r = subprocess.run(["mcs", "-langversion:5", "-out:" + exe, os.path.join(stub, "NtStubsTick.cs"), os.path.join(stub, "HistoryGuardDriver.cs"), cs],
                       capture_output=True, text=True, timeout=180)
    check("l2. guard driver compiles with the fake history server", r.returncode == 0, (r.stdout + r.stderr)[-600:])
    if r.returncode:
        return
    nt = os.path.join(tmp, "nt_guard")
    os.makedirs(os.path.join(nt, "le_chronos"), exist_ok=True)
    with open(os.path.join(nt, "le_chronos", "guard_requests.txt"), "w") as fh:
        fh.write("v1 1\nNQ 12-26,2026-12-07\nZZ 12-26,2026-12-07\n")
    r = subprocess.run(["mono", exe], capture_output=True, text=True, timeout=180, env={**os.environ, "LE_NTSTUB_DIR": nt})
    print(r.stdout[-1500:])
    check("l3. guard driver: ALL PASS", r.returncode == 0 and "ALL PASS" in r.stdout, (r.stdout + r.stderr)[-500:])
    p = os.path.join(nt, "le_chronos", "guard", "NQ_12-26_2026-12-07_1m.csv")
    if os.path.exists(p):
        df = pd.read_csv(p)
        s0, s1 = C.session(D_MON)
        check("l4. the answer is time,open,high,low,close,volume at bar OPEN times inside the session only",
              list(df.columns) == ["time", "open", "high", "low", "close", "volume"] and df["time"].min() >= s0 and df["time"].max() < s1
              and (df["time"] % 60 == 0).all())
        bars = C.guard_files(nt, D_MON)
        check("l5. Python finds it with its contract (source nt_barsrequest)", bars and bars[0]["contract"] == "NQ 12-26")
    else:
        check("l4. the guard wrote its answer file", False, os.listdir(os.path.join(nt, "le_chronos")))


def t_safety(C, tmp):
    bad = ("engine.live", "engine.ninjatrader", "engine.lit_live", "engine.tradovate", "engine.second", "engine.account_b",
           "engine.combo25", "engine.golive", "engine.atlas_exec")
    for f in ("tools/chronos.py", "engine/chronos_hook.py"):
        src = open(os.path.join(ROOT, f), encoding="utf-8").read()
        hits = [b for b in bad if f"import {b.split('.')[-1]}" in src.replace("from engine ", "").replace("from . ", "") or b in src]
        check(f"m. {f} imports no trading module", not hits, hits)
    cs = open(os.path.join(ROOT, "tools", "ninjascript", "LE_HistoryGuard.cs"), encoding="utf-8").read()
    code = "\n".join(ln for ln in cs.splitlines() if not ln.strip().startswith("//"))
    check("m2. LE_HistoryGuard.cs has no Account / Order / Submit / ATI call (read-only)",
          not any(w in code for w in ("Account.", "SubmitOrder", "CreateOrder", "OrderAction", "incoming")))


def one_pass(fmt: str | None, with_cs: bool) -> None:
    tmp = tempfile.mkdtemp(prefix="chronos_t_")
    try:
        nd = os.path.join(tmp, "nt")
        os.environ["OLYMPUS_NT_DIR"] = nd
        os.environ["CHRONOS_DATA_DIR"] = os.path.join(tmp, "data")
        os.environ.pop("CHRONOS_DIR", None)
        if fmt:
            os.environ["CHRONOS_FORMAT"] = fmt
        else:
            os.environ.pop("CHRONOS_FORMAT", None)
        os.makedirs(os.path.join(tmp, "data"), exist_ok=True)
        with open(os.path.join(tmp, "data", "chronos.json"), "w") as fh:
            json.dump({"min_free_gb": 0, "bars_min_free_gb": 0, "min_free_mem_gb": 0}, fh)                 # this test machine's free space is not the point (i1 tests the guard)
        make_feed(nd)
        make_ticks(nd)
        make_depth(nd)
        C = load_chronos()
        print(f"\n=== pass: silver format {C.silver_ext()} (pyarrow {'yes' if C._has_pyarrow() else 'no'}, CHRONOS_FORMAT={fmt})")
        sil0 = None
        try:
            t_calendar(C, tmp)
            sil0 = t_bars(C, tmp)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            check("bars ran without a crash", False, f"{e.__class__.__name__}: {e}")
        steps = [lambda C, t: t_idempotent(C, t, sil0), t_guard, t_ticks, t_depth, t_export, t_atomic, t_disk_prune, t_coverage]
        if with_cs:
            steps += [t_estimate, t_hook, t_redteam, t_cs, t_safety]
        for fn in steps:
            try:
                fn(C, tmp)
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                check(f"{getattr(fn, '__name__', 'step')} ran without a crash", False, f"{e.__class__.__name__}: {e}")
        if fmt == "csv":
            got = [f for d, _x, fs in os.walk(os.path.join(tmp, "data", "chronos", "silver")) for f in fs]
            check("n. csv pass: every silver file is .csv.gz (the PC without pyarrow)", got and all(f.endswith(".csv.gz") for f in got))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    keep = {k: os.environ.get(k) for k in ("OLYMPUS_NT_DIR", "CHRONOS_DATA_DIR", "CHRONOS_DIR", "CHRONOS_FORMAT")}
    try:
        one_pass(None, True)
        one_pass("csv", False)                              # the PC may have no pyarrow: the whole archive path again on csv.gz
    finally:
        for k, v in keep.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    ok = all(RES)
    print(f"\n{sum(RES)}/{len(RES)} passed" + ("" if ok else "  FAILURES"))
    return 0 if ok else 1


def test_chronos():                          # pytest entry
    assert main() == 0


if __name__ == "__main__":
    raise SystemExit(main())
