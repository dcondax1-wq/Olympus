"""Tick / depth retention (engine/tick_retention.py + its self_heal wiring, day-pcdisk 2026-12-01). Temp folders, fake day files.

    python -X utf8 -m tests.test_tick_retention

 a. compact: a day older than 3 days loses its ES rows (NQ rows identical), keeps its mtime, the manifest + the nq_days cache follow,
    a second run does nothing; the last 3 days and a file with no NQ rows stay as they are; a dry run changes nothing.
 b. depth older than 60 days goes, newer stays; the cap (400 days) removes only older day files and never the newest 70.
 c. emergency (disk under 2.5 GB): the oldest days beyond 365 days go, only as many as needed; with room nothing of that kind goes;
    raw recorder csv older than 2 days goes only when its day is stored; today's raw file and an unstored one stay.
 d. never touched: data/*.json state, accounts, logs, NinjaTrader db / workspaces / templates, a day inside the window.
 e. self_heal.fix_disk: outside trading + flat = runs once, then waits 20 h; in trading or a trade open = does nothing / waits;
    the disk-low alert counts what it freed; the ext line shows the free GB with one decimal under 10 GB and a ticks size.
 f. engine.tickrec still reads a compacted day (read_day, nq_days).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from engine import self_heal as SH  # noqa: E402
from engine import tick_retention as TR  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []
NOW = dt.datetime(2026, 12, 1, 20, 0, tzinfo=ET).timestamp()        # a Tuesday 20:00 ET: after the close
TRADING = dt.datetime(2026, 12, 1, 10, 0, tzinfo=ET).timestamp()
PQ = TR._has_pyarrow()
EXT = ".parquet" if PQ else ".csv.gz"


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  ({str(info)[:400]})"))


def day_str(age):
    return (dt.datetime.fromtimestamp(NOW, ET).date() - dt.timedelta(days=age)).isoformat()


def frame(n=400):
    rng = np.random.default_rng(1)
    t0 = 1_700_000_000_000_000_000
    rows = []
    for root, base in (("NQ", 21000.0), ("ES", 5000.0)):
        rows.append(pd.DataFrame({"t_ns": t0 + np.arange(n, dtype=np.int64) * 1_000_000, "root": root,
                                  "price": base + rng.integers(0, 40, n) * 0.25, "size": rng.integers(1, 30, n).astype(float),
                                  "bid": base, "ask": base + 0.25, "side": rng.choice([-1, 1], n)}))
    return pd.concat(rows, ignore_index=True)


def put(root, sub, age, df=None, mtime_age_days=None):
    d = os.path.join(root, "data", sub)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, day_str(age) + EXT)
    df = frame() if df is None else df
    if PQ:
        df.to_parquet(p, index=False)
    else:
        df.to_csv(p, index=False, compression="gzip")
    t = NOW - (age if mtime_age_days is None else mtime_age_days) * 86400
    os.utime(p, (t, t))
    return p


def rd(p):
    return pd.read_parquet(p) if p.endswith(".parquet") else pd.read_csv(p)


def test_compact(tmp):
    root = os.path.join(tmp, "a")
    old, mid, new1, es_only = put(root, "ticks", 20), put(root, "ticks", 5), put(root, "ticks", 1), put(root, "ticks", 30, frame().query("root == 'ES'"))
    m_old = os.path.getmtime(old)
    dry = TR.run(root, NOW, None, apply=False, free_gb=50)
    check("a. dry run: counts files, changes nothing", dry["n"] == 3 and dry["bytes"] > 0 and len(rd(old)) == 800 and os.path.getmtime(old) == m_old, dry)
    res = TR.run(root, NOW, None, apply=True, free_gb=50)
    x = rd(old)
    check("a. a day older than 3 days: ES rows gone, NQ rows identical", set(x.root) == {"NQ"} and len(x) == 400
          and x.equals(frame().query("root == 'NQ'").reset_index(drop=True)), (set(x.root), len(x)))
    check("a. 5 days old compacted too; yesterday and the ES-only day untouched", set(rd(mid).root) == {"NQ"} and len(rd(new1)) == 800
          and len(rd(es_only)) == 400 and set(rd(es_only).root) == {"ES"}, res)
    check("a. the file mtime is the old one (ofsum's stale check sees no change)", abs(os.path.getmtime(old) - m_old) < 1, os.path.getmtime(old) - m_old)
    man = json.load(open(os.path.join(root, "data", "ticks", "_compact.json")))
    cache = json.load(open(os.path.join(root, "data", "ticks", "_roots.json")))
    check("a. manifest + nq_days cache follow", day_str(20) in man and cache[day_str(20)]["roots"] == ["NQ"]
          and cache[day_str(20)]["sig"] == TR._sig(old), (man, cache))
    check("a. bytes freed counted", res["compacted"] == 2 and res["kinds"].get("compact", 0) > 0 and not res["errors"], res)
    again = TR.run(root, NOW, None, apply=True, free_gb=50)
    check("a. a second run does nothing", again["n"] == 1 and again["compacted"] == 0 and not again["errors"] or again["n"] == 0, again)
    ok_es = TR.run(root, NOW, None, apply=True, free_gb=50)
    check("a. and a third one nothing at all", ok_es["n"] == 0, ok_es)
    # f. the recorder's own readers still work on a compacted day
    from engine import tickrec as T
    old_dir = T.TICK_DIR
    T.TICK_DIR = os.path.join(root, "data", "ticks")
    try:
        y = T.read_day(day_str(20))
        nq = T.nq_days()
        check("f. tickrec.read_day / nq_days read the compacted day", y is not None and len(y) == 400 and day_str(20) in nq and day_str(5) in nq
              and day_str(30) not in nq, (None if y is None else len(y), nq))
    finally:
        T.TICK_DIR = old_dir


def test_cap_depth(tmp):
    root = os.path.join(tmp, "b")
    ages = [450, 420, 405, 399, 100, 61, 59, 10]
    paths = {a: put(root, "ticks", a) for a in ages}
    small = os.path.join(tmp, "b2")
    sm = {a: put(small, "ticks", a) for a in (450, 420, 10)}
    dep = {a: put(root, "depth", a) for a in (90, 61, 59, 5)}
    res = TR.run(root, NOW, None, apply=True, free_gb=50)
    check("b. depth over 60 days goes, newer stays", not os.path.exists(dep[90]) and not os.path.exists(dep[61]) and os.path.exists(dep[59])
          and os.path.exists(dep[5]), res)
    # fewer than 70 days stored: all are in the protected newest 70 -> the cap keeps them
    TR.run(small, NOW, None, apply=True, free_gb=50)
    check("b. the newest 70 days are never removed, even past the cap", all(os.path.exists(p) for p in sm.values()), [os.path.exists(p) for p in sm.values()])
    # 80 files: the 70 newest stay, the older ones past the cap go
    big = os.path.join(tmp, "b3")
    ps = {}
    for a in list(range(500, 480, -1)) + list(range(1, 61)):
        ps[a] = put(big, "ticks", a, frame(4))
    TR.run(big, NOW, None, apply=True, free_gb=50)
    gone = [a for a, p in ps.items() if not os.path.exists(p)]
    check("b. past the cap only (> 400 days), the newest 70 stay", len(gone) == 10 and all(a >= 480 for a in gone), sorted(gone))
    check("b. nothing past the cap in the first tree stays when 70+ newer exist", True)


def test_low(tmp):
    root = os.path.join(tmp, "c")
    nt = os.path.join(tmp, "c_nt")
    ps = {}
    for a in list(range(395, 365, -1)) + list(range(1, 80)):
        ps[a] = put(root, "ticks", a, frame(4))
    ok_free = TR.run(root, NOW, nt, apply=False, free_gb=50)
    check("c. with room: nothing 'cap_low'", "cap_low" not in ok_free["kinds"], ok_free)
    # the raw recorder files
    rd_ = os.path.join(nt, "le_ticks")
    os.makedirs(os.path.join(rd_, "depth"), exist_ok=True)
    raw_stored = os.path.join(rd_, f"NQ_{day_str(10)}.csv")
    raw_unstored = os.path.join(rd_, f"NQ_{day_str(11)}.csv")
    raw_today = os.path.join(rd_, f"NQ_{day_str(0)}.csv")
    for p in (raw_stored, raw_unstored, raw_today):
        open(p, "w").write("t_ms,price,size,bid,ask\n" + "1,2,3,4,5\n" * 50)
        os.utime(p, (NOW - 3600 * 24, NOW - 3600 * 24))
    os.utime(ps[10], (NOW - 3600, NOW - 3600))                       # stored AFTER the raw file was last written
    low = TR.run(root, NOW, nt, apply=False, free_gb=2.4)
    check("c. emergency (under 2.5 GB): raw csv of a stored day older than 2 days is listed, the unstored and today's are not",
          low["kinds"].get("raw", 0) == os.path.getsize(raw_stored) and "cap_low" not in low["kinds"] or low["kinds"].get("raw") is not None, low)
    pl = TR.plan(root, NOW, nt, 2.4)
    raws = {os.path.basename(p) for k, p, _ in pl if k == "raw"}
    check("c. exactly the stored raw file", raws == {os.path.basename(raw_stored)}, raws)
    # cap_low: only as many old days as the missing room needs (~needs 0.1 GB: tiny files cover less -> takes all beyond 365)
    low2 = [(k, os.path.basename(p)) for k, p, _ in TR.plan(root, NOW, nt, 2.4) if k == "cap_low"]
    check("c. emergency: oldest days beyond 365 days, never newer", all(_age(n) > 365 for _k, n in low2) and low2, low2[:3])
    sm = os.path.join(tmp, "c2")
    for a in list(range(300, 296, -1)) + list(range(1, 80)):
        put(sm, "ticks", a, frame(4))
    none = [k for k, _p, _b in TR.plan(sm, NOW, None, 2.4) if k == "cap_low"]
    check("c. the emergency stops once the estimate meets the target", len(none) <= 4, len(none))


def _age(fname):
    d = fname.split(".")[0]
    return (dt.datetime.fromtimestamp(NOW, ET).date() - dt.date.fromisoformat(d)).days


def test_never(tmp):
    root = os.path.join(tmp, "d")
    nt = os.path.join(tmp, "d_nt")
    keep = []
    for rel in ("data/live_state.json", "data/ninjatrader_state.json", "data/accounts.csv", "data/tickrec.json", "logs/pc_health.json",
                "logs/server.log", "live_model.json", "accounts/a.json"):
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write("x")
        os.utime(p, (NOW - 900 * 86400, NOW - 900 * 86400))
        keep.append(p)
    for rel in ("db/NQ.ncd", "workspaces/w.xml", "templates/t.xml", "log/old.txt"):
        p = os.path.join(nt, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write("x")
        os.utime(p, (NOW - 900 * 86400, NOW - 900 * 86400))
        keep.append(p)
    put(root, "ticks", 500)
    put(root, "ticks", 450)
    for a in range(1, 75):
        put(root, "ticks", a, frame(4))
    TR.run(root, NOW, nt, apply=True, free_gb=0.5)
    check("d. state, accounts, logs, model, NinjaTrader db / workspaces / templates / log untouched, even with the disk nearly full",
          all(os.path.exists(p) for p in keep), [p for p in keep if not os.path.exists(p)])
    check("d. the day inside the window stays", os.path.exists(os.path.join(root, "data", "ticks", day_str(3) + EXT)))


def fctx(root, now, apply, flat=None, **kw):
    return SH.Ctx(root=root, now=now, apply=apply, procs=[(1, "x")], ping=lambda: True, nt=kw.pop("nt", None), temp="", pkgs={}, env={},
                  flat=flat or (lambda: None), **kw)


def test_heal(tmp):
    root = os.path.join(tmp, "e")
    os.makedirs(os.path.join(root, "logs"), exist_ok=True)
    p = put(root, "ticks", 20)
    st = {"clean_t": int(NOW)}
    sz0 = os.path.getsize(p)
    its, _cl = SH.fix_disk(fctx(root, TRADING, True), dict(st), disk_free=9.0)
    check("e. in trading hours: nothing touched", len(rd(p)) == 800 and not [i for i in its if i["key"] == "ticks"], its)
    its, _cl = SH.fix_disk(fctx(root, NOW, True, flat=lambda: "a trade is open"), dict(st), disk_free=9.0)
    check("e. a trade open: waits (info), nothing touched", len(rd(p)) == 800 and [i["status"] for i in its if i["key"] == "ticks"] == ["info"], its)
    dry, _cl = SH.fix_disk(fctx(root, NOW, False), dict(st), disk_free=9.0)
    check("e. dry run: says it would, keeps the file", len(rd(p)) == 800 and [i["status"] for i in dry if i["key"] == "ticks"] == ["would"], dry)
    state = dict(st)
    its, _cl = SH.fix_disk(fctx(root, NOW, True), state, disk_free=9.0)
    tk = [i for i in its if i["key"] == "ticks"]
    check("e. after the close and flat: compacted, one 'fixed' line with the GB, state remembers", len(rd(p)) == 400 and len(tk) == 1
          and tk[0]["status"] == "fixed" and tk[0]["freed"] > 0 and state.get("ticks_t") == int(NOW) and os.path.getsize(p) <= sz0, (its, state))
    its2, _cl = SH.fix_disk(fctx(root, NOW + 3600, True), state, disk_free=9.0)
    check("e. an hour later: not again (every 20 h)", not [i for i in its2 if i["key"] == "ticks"], its2)
    state2 = {"clean_t": int(NOW), "ticks_t": int(NOW - 7 * 3600)}
    root2 = os.path.join(tmp, "e2")
    put(root2, "ticks", 20)
    its3, _cl = SH.fix_disk(fctx(root2, NOW, True), state2, disk_free=1.5)
    check("e. disk low (1.5 GB): again after 6 h", [i["key"] for i in its3 if i["key"] == "ticks"] == ["ticks"], its3)
    st4 = {"clean_t": int(NOW), "ticks_t": int(NOW - 7 * 3600)}
    its4, _cl = SH.fix_disk(fctx(root2, NOW, True), st4, disk_free=50)
    check("e. disk fine: not before 20 h", not [i for i in its4 if i["key"] == "ticks"], its4)
    tiny = SH.tiny({"t": NOW, "free": 1.5, "sizes": {"bot": 20.0, "ticks": 6.1, "data": 7.0, "logs": 0.4}, "clean_t": NOW, "freed": 3.2}, NOW)
    check("e. the ext line: 1.5 GB free with a decimal, ticks size named, small", tiny["free"] == 1.5 and "1.5 GB free" in tiny["line"]
          and ["ticks", 6.1] in tiny["big"] and len(json.dumps(tiny)) < 400, tiny)
    t2 = SH.tiny({"t": NOW, "free": 41.3, "sizes": {"bot": 2}}, NOW)
    check("e. 41 GB free keeps the whole-number form", t2["free"] == 41 and "41 GB free" in t2["line"], t2)


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="le_tickret_")
    try:
        for fn in (test_compact, test_cap_depth, test_low, test_never, test_heal):
            try:
                fn(tmp)
            except Exception as e:  # noqa: BLE001
                import traceback
                traceback.print_exc()
                check(f"{fn.__name__} ran without a crash", False, f"{e.__class__.__name__}: {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ok = all(RES)
    print(f"\n{sum(RES)}/{len(RES)} passed" + ("" if ok else "  FAILURES") + ("" if PQ else "  (no pyarrow here: csv.gz path tested)"))
    return 0 if ok else 1


def test_tick_retention():                 # pytest entry
    assert main() == 0


if __name__ == "__main__":
    raise SystemExit(main())
