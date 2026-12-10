"""tools/hermes_check.py (HERMES stage 1, the read-only NinjaTrader bar-feed audit; docs/HERMES.md), on synthetic files only.

  a. a clean week across the DST change (Thu Oct 29 -> Tue Nov 3 2026): no warning, open stamps, 1m = 5m, no false gap at
     the weekend / daily break / the Nov 1 clock change; the session clock matches engine/live.market_open; Thanksgiving
  b. planted faults: a 20-min RTH gap (a 2-min miss stays "quiet"), duplicate + revised + out-of-order lines, a torn last
     line and a junk line, flat and repeated (frozen) runs, a stray break bar
  c. stamps: close-stamped 1m and 5m, one bar early, a 1 h time-zone shift, and 1m vs 5m one bar apart
  d. staleness against now (the bot's FEED STALE rule), future bars, a closed market never stale
  e. le_feed_status.txt (fresh / old / disconnected / append failed / restart) parsed like engine/ninjatrader.parse_feed_status;
     le_feed_log.txt re-subscribes; the stage-2 <ROOT>_hb.csv (seq gap, restart, frozen = connected without trades, bars
     stuck, an append missing from the file)
  f. audit() of a NinjaTrader-shaped folder (+ shadow\\): verdict, no folder path in the JSON, nothing written or changed;
     the CLI (exit codes 0 / 1 / 2, --json, --out)
  g. the stage-2 proposal in docs/HERMES.md: its diff applies to today's ninjatrader/LE_BarFeed.cs (git apply on a temp copy;
     a drifted diff is a NOTE, not a failure: it is a proposal), its added lines are C# 5, its Heartbeat class compiles
     (mono mcs -langversion:5) and the lines it writes read back here (skipped without git / mono)
    python -X utf8 -m tests.test_hermes_check          (temp folders only; nothing else touched)
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import hermes_check as H  # noqa: E402

ET = H.ET
FAILS = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


def ts(y, m, d, hh, mm):
    return int(dt.datetime(y, m, d, hh, mm, tzinfo=ET).timestamp())


def make_1m(t0, t1, seed=7):
    """Open-stamped 1m bars on every open minute in [t0, t1): a random walk on the 0.25 tick, never flat."""
    rnd, px, out = random.Random(seed), 21000.0, []
    for t in range(t0 - t0 % 60, t1, 60):
        if not H.slot_open(t, 60):
            continue
        o = px
        c = o + 0.25 * rnd.choice([-3, -2, -1, 1, 2, 3])
        h = max(o, c) + 0.25 * rnd.randint(1, 3)
        lo = min(o, c) - 0.25 * rnd.randint(1, 3)
        out.append((t, o, h, lo, c, float(rnd.randint(50, 900))))
        px = c
    return out


def to_5m(rows):
    b = {}
    for t, o, h, lo, c, v in rows:
        k = t - t % 300
        if k not in b:
            b[k] = [k, o, h, lo, c, v]
        else:
            x = b[k]
            x[2], x[3], x[4], x[5] = max(x[2], h), min(x[3], lo), c, x[5] + v
    return [tuple(x) for _, x in sorted(b.items())]


def csv(rows, header=True):
    def f(x):
        return ("%.2f" % x).rstrip("0").rstrip(".")
    s = "time,open,high,low,close,volume\n" if header else ""
    return s + "".join(f"{t},{f(o)},{f(h)},{f(lo)},{f(c)},{int(v)}\n" for t, o, h, lo, c, v in rows)


def levels(rep):
    return [lvl for lvl, _ in rep["items"]]


T0, T1 = ts(2026, 10, 29, 18, 0), ts(2026, 11, 3, 12, 0)      # Thu evening -> Tue noon, DST ends Sun Nov 1
R1 = make_1m(T0, T1)
R5 = to_5m(R1)
NOW_OK = R1[-1][0] + 90                                         # 30 s after the last 1m bar closed (a Tuesday, open)


def part_a():
    r = H.check_bars(R1, 60, now=NOW_OK)
    check("a1. clean 1m: no warning / bad item", not [x for x in r["items"] if x[0] in ("warn", "bad")], str(r["items"]))
    check("a2. clean 1m: coverage 100%, no gap over the weekend, the daily breaks or the DST change",
          r["coverage"]["missing"] == 0 and r["coverage"]["pct"] == 100.0 and not r["gaps"], str(r["coverage"]))
    check("a3. clean 1m: open stamps, breaks seen, an 18:00 ET bar each session, no 17:00 bar",
          r["stamps"]["verdict"] == "open" and r["stamps"]["breaks_seen"] == 2 and r["stamps"]["bars_at_1800"] == 3
          and r["stamps"]["bars_at_1700"] == 0, str(r["stamps"]))
    r5 = H.check_bars(R5, 300, now=NOW_OK)
    check("a4. clean 5m: open stamps, no gap", r5["stamps"]["verdict"] == "open" and not r5["gaps"], str(r5["items"]))
    cc = H.cross_check(R1, R5)
    check("a5. 1m vs 5m: same stamps", cc["verdict"] == "same" and cc["match"]["same"] == 1.0, str(cc))
    # DST: the 18:00 ET open is 22:00 UTC before Nov 1 and 23:00 UTC after
    opens = sorted(t for t, *_ in R1 if dt.datetime.fromtimestamp(t, ET).strftime("%H:%M") == "18:00")
    utc_h = [dt.datetime.fromtimestamp(t, dt.timezone.utc).hour for t in opens]
    check("a6. DST: session opens at 22:00 UTC (EDT) then 23:00 UTC (EST)", utc_h == [22, 23, 23], str(utc_h))
    try:
        from engine.live import market_open as live_open
        rnd = random.Random(3)
        sample = [T0 + rnd.randint(0, 60 * 86400) for _ in range(3000)] + [ts(2026, 11, 26, 14, 0), ts(2026, 12, 25, 10, 0)]
        bad = [t for t in sample if live_open(t) != H.market_open(t)]
        check("a7. session clock = engine/live.market_open (3,000 random times + holidays)", not bad, str(bad[:3]))
    except ImportError as e:
        print(f"SKIP a7: engine.live not importable here ({e})")
    check("a8. Thanksgiving afternoon is closed (engine/cme_calendar), the morning open",
          not H.market_open(ts(2026, 11, 26, 14, 0)) and H.market_open(ts(2026, 11, 26, 10, 0)))


def part_b():
    rows = list(R1)
    i = next(k for k, r in enumerate(rows) if r[0] == ts(2026, 11, 2, 10, 0))
    rows = rows[:i] + rows[i + 20:]                                     # 10:00-10:20 ET Monday gone
    j = next(k for k, r in enumerate(rows) if r[0] == ts(2026, 11, 2, 3, 0))
    rows = rows[:j] + rows[j + 2:]                                      # a 2-minute quiet miss overnight
    r = H.check_bars(rows, 60, now=NOW_OK)
    g = r["gaps"]
    check("b1. the 20-min gap: one gap, 20 min, RTH, from Mon 10:00 ET",
          len(g) == 1 and g[0]["minutes"] == 20 and g[0]["when"] == "RTH" and g[0]["from_et"].endswith("11-02 10:00"), str(g))
    check("b2. the 2-min overnight miss is quiet, not a gap", r["coverage"]["quiet"] == 2 and r["coverage"]["missing"] == 22,
          str(r["coverage"]))
    rows = list(R1)
    k = len(rows) - 50
    dup = rows[k]
    rev = (rows[k + 1][0], rows[k + 1][1], rows[k + 1][2] + 1.0, rows[k + 1][3], rows[k + 1][4], 5.0)
    old = rows[k - 10]
    rows = rows[:k + 5] + [dup, rev] + rows[k + 5:]
    rows.remove(old)
    rows.append(old)                                                   # an old bar appended at the end
    r = H.check_bars(rows, 60)
    check("b3. duplicate / revised / out-of-order counted",
          r["dup_same"] == 1 and r["dup_revised"] == 1 and r["out_of_order"] == 1 and r["bars"] == len(R1), str({
              k_: r[k_] for k_ in ("dup_same", "dup_revised", "out_of_order", "bars")}))
    check("b4. ... as warnings", sum(1 for x in r["items"] if x[0] == "warn") == 2, str(r["items"]))
    pb = H.parse_bars((csv(R1[:100]) + "junk,line\n" + "1796860800,21000,21001").encode())
    check("b5. junk line counted, torn last line not parsed", pb["junk"] == 1 and pb["torn"] and len(pb["rows"]) == 100 and pb["header"])
    rows = list(R1)
    k = next(n for n, r_ in enumerate(rows) if r_[0] == ts(2026, 11, 2, 21, 0))
    for n in range(k, k + 8):                                          # 8 flat bars at one price (the frozen-price picture)
        rows[n] = (rows[n][0], 21111.0, 21111.0, 21111.0, 21111.0, 0.0)
    for n in range(k + 30, k + 34):                                    # the same bar 4 times with new times
        rows[n] = (rows[n][0],) + rows[k + 30][1:]
    r = H.check_bars(rows, 60)
    fz = {f["kind"]: f for f in r["frozen"]}
    check("b6. frozen: 8 flat bars at 21111 and 4 repeated bars",
          fz.get("flat", {}).get("bars") == 8 and fz["flat"]["px"] == 21111.0 and fz.get("repeated", {}).get("bars") == 4, str(r["frozen"]))
    rows = list(R1) + [(ts(2026, 11, 2, 17, 30), 21000, 21001, 20999, 21000, 1)]
    r = H.check_bars(rows, 60)
    check("b7. one stray bar in the break: info, stamps still open", r["stamps"]["verdict"] == "open"
          and r["stamps"]["closed"] == 1 and "bad" not in levels(r), str(r["items"]))


def shifted(rows, d):
    return [(r[0] + d,) + tuple(r[1:]) for r in rows]


def part_c():
    r = H.check_bars(shifted(R1, 60), 60)
    check("c1. close-stamped 1m: verdict close, subtract 1 min, 17:00 bars seen",
          r["stamps"]["verdict"] == "close" and r["stamps"]["best_shift_s"] == -60 and r["stamps"]["bars_at_1700"] == 2
          and "bad" in levels(r), str(r["stamps"]))
    r = H.check_bars(shifted(R5, 300), 300)
    check("c2. close-stamped 5m: verdict close (-5 min)", r["stamps"]["verdict"] == "close" and r["stamps"]["best_shift_s"] == -300,
          str(r["stamps"]))
    r = H.check_bars(shifted(R1, -60), 60)
    check("c3. stamped one bar early: verdict early (+1 min)", r["stamps"]["verdict"] == "early", str(r["stamps"]))
    r = H.check_bars(shifted(R1, 3600), 60)
    check("c4. 1 h time-zone error: verdict shifted, -1 h", r["stamps"]["verdict"] == "shifted" and r["stamps"]["best_shift_s"] == -3600,
          str(r["stamps"]))
    cc = H.cross_check(R1, shifted(R5, 300))
    check("c5. 5m close-stamped vs 1m: 5m_late", cc["verdict"] == "5m_late", str(cc))
    cc = H.cross_check(shifted(R1, 60), R5)
    check("c6. 1m close-stamped vs 5m: 1m_late", cc["verdict"] == "1m_late", str(cc))
    cc = H.cross_check(R1, to_5m(make_1m(T0, T1, seed=99)))
    check("c6b. a 5m file from another price source: differ", cc["verdict"] == "differ", str(cc))
    r = H.check_bars([x for x in R1 if ts(2026, 11, 2, 9, 0) <= x[0] < ts(2026, 11, 2, 12, 0)], 60)
    check("c7. 3 h inside one session: convention unknown, not bad", r["stamps"]["verdict"] == "unknown" and "bad" not in levels(r),
          str(r["stamps"]))


def part_d():
    last = R1[-1][0]
    r = H.check_bars(R1, 60, now=last + 60 + 30 * 60)
    check("d1. 30 min without a bar on a Tuesday: STALE (bad)", r.get("stale") and "bad" in levels(r), str(r["items"]))
    r = H.check_bars(R1, 60, now=last + 60 + 300)
    check("d2. 5 min: not stale (the bot's 7-min rule)", not r.get("stale"), str(r.get("age_s")))
    sat = [x for x in R1 if x[0] < ts(2026, 10, 30, 17, 0)]
    r = H.check_bars(sat, 60, now=ts(2026, 10, 31, 12, 0))
    check("d3. Saturday noon with Friday's bars: not stale", not r.get("stale") and "bad" not in levels(r), str(r["items"]))
    r = H.check_bars(R1, 60, now=last - 3600)
    check("d4. bars 1 h in the future: bad", any("future" in t for _, t in r["items"]), str(r["items"]))


def part_e():
    last = R1[-1][0]
    now = NOW_OK
    line = f"{now - 20},source=addon,instruments=MNQ 12-26;NQ 12-26,last_1m={last},resubs=2,connected=1,started={now - 3600},mode=live,v=7\n"
    st = H.check_status(line, now, last)
    check("e1. fresh status: restart noted, re-subscribes noted, nothing bad",
          st["age_s"] == 20 and st["resubs"] == 2 and st["mode"] == "live" and "bad" not in levels(st), str(st))
    try:
        from engine.ninjatrader import parse_feed_status
        ref = parse_feed_status(line)
        same = all(ref[k] == st[k] for k in ("time", "source", "instruments", "last_1m", "resubs", "connected"))
        check("e2. parse_status = engine/ninjatrader.parse_feed_status on the shared keys", same, str(ref))
    except ImportError as e:
        print(f"SKIP e2: engine.ninjatrader not importable ({e})")
    st = H.check_status(line.replace(f"{now - 20},", f"{now - 900},", 1), now, last)
    check("e3. status 15 min old while CME trades: bad", "bad" in levels(st), str(st["items"]))
    st = H.check_status(line.replace("connected=1", "connected=0"), now, last)
    check("e4. connected=0 while CME trades: bad", any("no price connection" in t for _, t in st["items"]))
    st = H.check_status(line, now, last - 300)
    check("e5. status names a bar the file lacks: bad (append failed)", any("append failed" in t for _, t in st["items"]))
    log = ("2026-12-09 20:43:10 LE_Feed: MNQ 12-26: RE-SUBSCRIBE #1 (no new 1-minute bar for 3 min)\n"
           "2026-12-09 20:45:00 something else\n2026-12-09 22:35:02 LE_Feed: MNQ 12-26: RE-SUBSCRIBE #2 (connection back)\n")
    lg = H.check_log(log)
    check("e6. le_feed_log.txt: 2 re-subscribes with reasons", lg["resubscribes"] == 2 and lg["last"][1]["why"] == "connection back", str(lg))
    # stage-2 heartbeat file
    t = ts(2026, 11, 2, 20, 0)
    ep = t - 600
    rows, seq, n1 = [], 0, 0
    bars1 = []
    for k in range(0, 60 * 60, 15):                                    # one hour of beats every 15 s
        u = t + k
        seq += 1
        if k == 600:
            seq += 2                                                   # two beats lost
        b = u - u % 60 - 60
        if 1200 <= k < 2100:                                           # 20:20-20:35: connected, no trade (frozen)
            tick, px = t + 1200 - 5, 26796.5
            b = t + 1140
        else:
            tick, px = u - 2, 21000.25
        if not bars1 or b > bars1[-1]:
            bars1.append(b)
            n1 += 1
        rows.append([u, ep, seq, 1, b, b - b % 300, n1, 0, tick, px])
    bars_file = [x for x in bars1 if x != bars1[10]]                     # one append never reached the 1m file
    rows.append([t + 3600, t + 3590, 1, 1, rows[-1][4], 0, 0, 0, t + 3599, 21000.0])   # a restart: new epoch
    text = "utc,epoch,seq,conn,last_1m,last_5m,n_1m,n_5m,tick_utc,px\n" + "".join(",".join(str(x) for x in r) + "\n" for r in rows)
    hb = H.check_hb(text, t + 3600 + 10, bars_file)
    check("e7. hb: 2 missed beats, 1 restart", hb["seq_missed"] == 2 and len(hb["restarts"]) == 1, str({k: hb[k] for k in ("seq_missed", "restarts")}))
    check("e8. hb: frozen stretch (connected, no trade) at 26796.5, ~15 min",
          len(hb["no_tick"]) == 1 and hb["no_tick"][0]["px"] == 26796.5 and 13 * 60 <= hb["no_tick"][0]["seconds"] <= 16 * 60,
          str(hb["no_tick"]))
    check("e9. hb: one append missing from the file", hb["appends_missing"] == 1, str(hb["appends_missing"]))
    check("e10. hb: bad items for frozen + missing append", sum(1 for x in hb["items"] if x[0] == "bad") >= 2, str(hb["items"]))
    stuck = "".join(f"{t + k},{ep},{k // 15 + 1},1,{t - 600},0,5,0,{t + k - 1},21000\n" for k in range(0, 600, 15))
    hb = H.check_hb(stuck, t + 600, [t - 600])
    check("e11. hb: trades arrive but no 1m bar for 10+ min: bars stuck", len(hb["bars_stuck"]) == 1 and not hb["no_tick"], str(hb))
    five = "".join(f"{t + k},{t},{k // 15 + 1},1,0,{t - 300},0,1,{t + k - 1},21000\n" for k in range(0, 600, 15))
    hb = H.check_hb(five, t + 600, None)
    check("e12. hb of a 5m-only chart: never 'bars stuck'", not hb["bars_stuck"], str(hb["bars_stuck"]))


def snapshot(d):
    out = {}
    for base, _, files in os.walk(d):
        for f in files:
            p = os.path.join(base, f)
            st = os.stat(p)
            out[p] = (st.st_size, st.st_mtime_ns)
    return out


def part_f(tmp):
    nt = os.path.join(tmp, "Users", "PrivateName", "Documents", "NinjaTrader 8")
    lf = os.path.join(nt, "le_feed")
    os.makedirs(os.path.join(lf, "shadow"))
    with open(os.path.join(lf, "MNQ_1m.csv"), "w") as fh:
        fh.write(csv(R1))
    with open(os.path.join(lf, "MNQ_5m.csv"), "w") as fh:
        fh.write(csv(R5))
    with open(os.path.join(lf, "MNQ_1m_open.csv"), "w") as fh:
        fh.write(f"{R1[-1][0] + 60},21000.5\n")
    with open(os.path.join(lf, "le_feed_status.txt"), "w") as fh:
        fh.write(f"{NOW_OK - 30},source=addon,instruments=MNQ 12-26,last_1m={R1[-1][0]},resubs=0,connected=1,started=0,mode=live\n")
    with open(os.path.join(lf, "shadow", "MNQ_1m.csv"), "w") as fh:
        fh.write(csv(shifted(R1, 60)))                                  # a close-stamped shadow copy
    before = snapshot(tmp)
    rep = H.audit(nt, now=NOW_OK)
    after = snapshot(tmp)
    check("f1. audit: both sets read, le_feed clean, shadow bad (close-stamped) -> BAD",
          set(rep["sets"]) == {"le_feed", "le_feed/shadow"} and not [x for x in rep["sets"]["le_feed"]["items"] if x[0] in ("warn", "bad")]
          and rep["verdict"] == "BAD" and rep["n_files"] == 3, json.dumps({k: v["items"] for k, v in rep["sets"].items()})[:600])
    check("f2. audit: 1m/5m pair checked, open file and status read", rep["sets"]["le_feed"]["pairs"]["MNQ"]["verdict"] == "same"
          and "MNQ_1m_open.csv" in rep["sets"]["le_feed"].get("open_files", {}) and "status" in rep["sets"]["le_feed"])
    blob = json.dumps(rep)
    check("f3. the report holds no folder path (a Windows path can hold the user's name)", "PrivateName" not in blob and tmp not in blob)
    check("f4. read-only: no file written, changed or removed", before == after)
    out = os.path.join(tmp, "rep.json")
    env = dict(os.environ, PYTHONPATH=ROOT)
    cli = [sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "hermes_check.py")]
    p = subprocess.run(cli + ["--dir", lf, "--now", str(NOW_OK), "--out", out], capture_output=True, text=True, env=env, timeout=120)
    check("f5. CLI on a BAD folder: exit 1, plain summary, --out written", p.returncode == 1 and "HERMES feed audit" in p.stdout
          and os.path.isfile(out) and json.load(open(out))["verdict"] == "BAD", p.stdout[-300:] + p.stderr[-300:])
    shutil.rmtree(os.path.join(lf, "shadow"))
    p = subprocess.run(cli + ["--dir", nt, "--now", str(NOW_OK), "--json"], capture_output=True, text=True, env=env, timeout=120)
    check("f6. CLI on a clean folder: exit 0, JSON verdict OK", p.returncode == 0 and json.loads(p.stdout)["verdict"] == "OK",
          p.stdout[-300:] + p.stderr[-300:])
    empty = os.path.join(tmp, "empty")
    os.makedirs(empty)
    p = subprocess.run(cli + ["--dir", empty], capture_output=True, text=True, env=env, timeout=60)
    check("f7. CLI with no bar files: exit 2", p.returncode == 2, p.stdout)


def part_g(tmp):
    doc = os.path.join(ROOT, "docs", "HERMES.md")
    try:
        text = open(doc, encoding="utf-8").read()
    except OSError:
        check("g0. docs/HERMES.md exists", False)
        return
    m = re.search(r"```diff\n(.*?)```", text, re.S)
    check("g1. docs/HERMES.md holds the stage-2 diff", bool(m))
    if not m:
        return
    w = os.path.join(tmp, "g")
    os.makedirs(os.path.join(w, "ninjatrader"))
    if not shutil.which("git"):
        print("SKIP g2: git not installed")
    else:
        shutil.copy(os.path.join(ROOT, "ninjatrader", "LE_BarFeed.cs"), os.path.join(w, "ninjatrader", "LE_BarFeed.cs"))
        with open(os.path.join(w, "stage2.diff"), "w", encoding="utf-8", newline="") as fh:
            fh.write(m.group(1))
        p = subprocess.run(["git", "apply", "stage2.diff"], cwd=w, capture_output=True, text=True, timeout=60)
        if p.returncode:                   # a proposal, not live code: drift is a note for whoever does stage 2, not a failure
            print("NOTE g2: the stage-2 diff in docs/HERMES.md no longer applies to ninjatrader/LE_BarFeed.cs: refresh it "
                  "before stage 2 (" + p.stderr.strip()[-160:] + ")")
        else:
            check("g2. the stage-2 diff applies to today's ninjatrader/LE_BarFeed.cs", True)
    added = [ln[1:] for ln in m.group(1).splitlines() if ln.startswith("+") and not ln.startswith("+++")]
    hits = [ln for ln in added if '$"' in ln or "?." in ln or "=>" in ln or "nameof(" in ln]
    check("g3. the added lines stay C# 5 (no $\"\", ?., =>, nameof)", not hits, str(hits[:2]))
    src = "\n".join(added)
    i = src.index("        // ---- HERMES stage 2 (docs/HERMES.md)")
    j = src.index("private sealed class Heartbeat", i)
    depth, k = 0, src.index("{", j)
    while True:
        depth += {"{": 1, "}": -1}.get(src[k], 0)
        k += 1
        if depth == 0:
            break
    cls = src[i:k]
    if not (shutil.which("mcs") and shutil.which("mono")):
        print("SKIP g4: mono (mcs) not installed")
        return
    drv = ("using System;\npublic class Outer\n{\n" + cls + """
    public static int Main(string[] a)
    {
        Heartbeat hb = new Heartbeat(a[0], "MNQ", new object(), false);
        hb.SetConnected(true);
        hb.Bar(1, 1796860800L);
        hb.Bar(5, 1796860500L);
        hb.Tick(21000.25);
        for (int i = 0; i < 2600; i++) hb.Beat();
        hb.Dispose();
        return 0;
    }
}
""")
    with open(os.path.join(w, "drv.cs"), "w", encoding="utf-8") as fh:
        fh.write(drv)
    p = subprocess.run(["mcs", "-langversion:5", "-out:" + os.path.join(w, "drv.exe"), os.path.join(w, "drv.cs")],
                       capture_output=True, text=True, timeout=180)
    check("g4. the Heartbeat class compiles as C# 5", p.returncode == 0, (p.stdout + p.stderr)[-400:])
    if p.returncode:
        return
    out = os.path.join(w, "out")
    os.makedirs(out)
    p = subprocess.run(["mono", os.path.join(w, "drv.exe"), out], capture_output=True, text=True, timeout=180)
    lines = open(os.path.join(out, "MNQ_hb.csv")).read().splitlines() if p.returncode == 0 else []
    check("g5. it writes a header + beats and trims to the newest 2000 (+ new ones)",
          lines and lines[0].startswith("utc,epoch,seq") and 2000 < len(lines) <= 2501, str(len(lines)))
    hb = H.check_hb("\n".join(lines) + "\n", None, [1796860800])
    seqs = [int(x.split(",")[2]) for x in lines[1:]]
    check("g6. hermes_check reads its lines: seq continuous to 2601, one epoch, no missing append",
          hb["lines"] == len(lines) - 1 and seqs[-1] == 2601 and hb["seq_missed"] == 0 and not hb["restarts"]
          and hb["appends_missing"] == 0, str({k: hb[k] for k in ("lines", "seq_missed", "restarts", "appends_missing")}))


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="hermes_chk_")
    try:
        part_a()
        part_b()
        part_c()
        part_d()
        part_e()
        part_f(tmp)
        part_g(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED: {FAILS}")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())
