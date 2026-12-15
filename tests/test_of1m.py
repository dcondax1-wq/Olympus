"""1-minute order flow (night-1215-ofdata, engine/of1m.py + engine/datafeed "of1m" asks + tools/data_pull --of1m / --of-harvest).

Offline: the local fake ntfy of tests.test_datafeed, a fake clock, synthetic ticks.
  python -X utf8 -m tests.test_of1m        # ~10 s
"""
from __future__ import annotations

import ast
import datetime as dt
import gzip
import json
import os
import secrets
import sys
import tempfile
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import datafeed as DF, of1m, ofpack, ofsum  # noqa: E402
from tests.test_datafeed import FakeNtfy  # noqa: E402
from tools import data_pull as PULL  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []


def check(name, ok, detail=""):
    RES.append((name, bool(ok)))
    print(f"  [{'ok' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail and not ok else ""))


def et(y, mo, d, h, mi=0):
    return dt.datetime(y, mo, d, h, mi, tzinfo=ET)


def tiny_ticks():
    """Two minutes, hand-checked: minute 1 = buy 2 @100, sell 5 @100.25 (high), buy 1 @99.75 (low); minute 2 = sell 3 @100."""
    t0 = int(et(2026, 11, 2, 10, 0).timestamp()) * 10**9
    rows = [(t0 + 1, 100.0, 2, 1), (t0 + 2, 100.25, 5, -1), (t0 + 3, 99.75, 1, 1), (t0 + 60 * 10**9 + 5, 100.0, 3, -1)]
    return pd.DataFrame({"t_ns": [r[0] for r in rows], "root": "NQ", "price": [r[1] for r in rows], "size": [r[2] for r in rows],
                         "bid": 0.0, "ask": 0.0, "side": [r[3] for r in rows]})


def main() -> int:
    print("of1m: the per-minute table")
    m = of1m.minutes(tiny_ticks())
    r0, r1 = m.iloc[0], m.iloc[1]
    check("two minutes", len(m) == 2)
    check("minute 1 prices", (r0.o, r0.h, r0.l, r0.c) == (100.0, 100.25, 99.75, 99.75))
    check("minute 1 buy/sell/n", (r0.vol, r0.buy, r0.sell, r0.n) == (8, 3, 5, 3))
    check("minute 1 running delta max/min", (r0.dmax, r0.dmin) == (2, -3), f"{r0.dmax},{r0.dmin}")
    check("minute 1 at the high / low", (r0.hb, r0.ha, r0.lb, r0.la) == (5, 0, 0, 1))
    check("minute 2 starts its delta at 0", (r1.dmax, r1.dmin, r1.sell) == (-3, -3, 3))
    x = ofsum.synth_day(n=40_000)
    mm = of1m.minutes(x)
    check("synthetic: volume adds up", int(mm.vol.sum()) == int(x["size"].sum()))
    check("synthetic: close delta inside [dmin, dmax]", bool(((mm.buy - mm.sell) <= mm.dmax).all() and ((mm.buy - mm.sell) >= mm.dmin).all()))
    check("MNQ only when no NQ", len(of1m.minutes(tiny_ticks().assign(root="MNQ"))) == 2 and of1m.minutes(tiny_ticks().assign(root="ES")).empty)

    print("the switch")
    with tempfile.TemporaryDirectory() as td:
        ff = os.path.join(td, "of1m.on")
        check("off by default", not of1m.enabled({}, ff))
        open(ff, "w").close()
        check("flag file = on", of1m.enabled({}, ff))
        check("LE_OF1M=0 wins over the file", not of1m.enabled({"LE_OF1M": "0"}, ff))
        check("LE_OF1M=1 = on", of1m.enabled({"LE_OF1M": "1"}, os.path.join(td, "none")))
        check("the repo ships it ON since 2026-12-15 (data/of1m.on; LE_OF1M=0 still turns it off)",
              os.path.exists(of1m.FLAG_FILE) and of1m.enabled({}) and not of1m.enabled({"LE_OF1M": "0"}))

    print("the nightly build")
    with tempfile.TemporaryDirectory() as td:
        days = ["2026-11-02", "2026-11-03", "2026-11-04"]
        reader = lambda d: ofsum.synth_day(day=d, n=8_000)  # noqa: E731
        r = of1m.build_1m(60, td, now=et(2026, 11, 5, 20), env={"LE_OF1M": "0"}, days=days, reader=reader)
        check("OFF: builds nothing", not r.get("ran") and not of1m.days_held(td))
        r = of1m.build_1m(60, td, now=et(2026, 11, 5, 11), env={"LE_OF1M": "1"}, days=days, reader=reader)
        check("weekday 11:00 ET (RTH): refuses", not r.get("ran") and r.get("why") == "trading hours")
        r = of1m.build_1m(60, td, now=et(2026, 11, 5, 3, 0), env={"LE_OF1M": "1"}, days=days, reader=reader)
        check("weekday 03:00 ET: refuses (bot window 02:00-16:05)", not r.get("ran"))
        r = of1m.build_1m(0, td, now=et(2026, 11, 5, 20), env={"LE_OF1M": "1"}, days=days, reader=reader)
        check("budget 0 (no time before 02:00 ET): builds nothing", r.get("made") == 0 and r.get("left") == 3, str(r))
        order = []
        r = of1m.build_1m(60, td, now=et(2026, 11, 3, 20), env={"LE_OF1M": "1"}, days=days, reader=lambda d: order.append(d) or reader(d))
        check("today / future days skipped, newest first", of1m.days_held(td) == ["2026-11-02"] and order == ["2026-11-02"], str(order))
        order.clear()
        r = of1m.build_1m(60, td, now=et(2026, 11, 5, 20), env={"LE_OF1M": "1"}, days=days, reader=lambda d: order.append(d) or reader(d))
        check("only missing days, newest first", order == ["2026-11-04", "2026-11-03"], str(order))
        r = of1m.build_1m(60, td, now=et(2026, 11, 7, 12), env={"LE_OF1M": "1"}, days=days, reader=reader)
        check("Saturday noon: allowed, all days", r.get("ran") and of1m.days_held(td) == days)
        r = of1m.build_1m(60, td, now=et(2026, 11, 7, 12), env={"LE_OF1M": "1"}, days=days, reader=lambda d: 1 / 0)
        check("a broken reader never raises", r.get("ran") and r.get("made") == 0)

    print("the page: PC -> ntfy -> cloud")
    fake = FakeNtfy()
    topic = "test-of1m-" + secrets.token_hex(4)
    env = {"LE_DATAFEED_BASE": fake.base, "LE_DATAFEED_TOPIC": topic, "LE_PR_NO_NET": "", "LE_OF1M": "1"}
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        with tempfile.TemporaryDirectory() as td:
            dpw, work, cloud = os.path.join(td, "dp"), os.path.join(td, "feed"), os.path.join(td, "cloud")
            root = os.path.join(dpw, "days")
            days = [(dt.date(2026, 8, 3) + dt.timedelta(days=i)).isoformat() for i in range(12)]
            for d in days:
                of1m.write_1m(d, root, x=ofsum.synth_day(day=d, n=6_000, seed=hash(d) % 1000))
            now = int(et(2026, 12, 15, 20).timestamp())
            fake.clock = lambda: now
            rid = "abc1m" + secrets.token_hex(2)
            ok, _w = DF.post_request(rid, "2026-08-01", now, env=env, what="of1m", until="2026-08-31")
            check("cloud ask posted", ok)
            spawned = []
            res = DF.maybe_answer(now, env={**env, "LE_OF1M": "0"}, say=lambda *_: None, work=work, spawn_fn=lambda w: spawned.append(w) or 0)
            check("PC switched OFF: the ask is ignored (no child, no message)", not spawned and fake.n("PUT", topic) == 0)
            res = DF.maybe_answer(int(et(2026, 12, 15, 11).timestamp()), env=env, say=lambda *_: None, work=work,
                                  spawn_fn=lambda w: spawned.append(w) or 4242)
            check("weekday 11:00 ET: never answers", res is None and not spawned)
            res = DF.maybe_answer(now, env=env, say=lambda *_: None, work=work, spawn_fn=lambda w: spawned.append(w) or 4242)
            check("PC ON, evening: one child for the of1m ask", bool(res) and res["req"]["what"] == "of1m" and res["req"].get("until") == "2026-08-31")
            req = json.load(open(os.path.join(work, "pending.json"), encoding="utf-8"))
            os.remove(os.path.join(work, "running.json"))
            out = DF.answer(req, now, work=work, env=env, dp_work=dpw, max_zip=60_000, sleep=lambda s: None)
            check("answered in pages (small page cap)", out.get("ok") and out.get("pages", 0) >= 2 and out.get("days") == 12, str(out))
            st = DF._state(work)
            check("sent rows carry p1m, not page", all("p1m" in s and "page" not in s for s in st.get("sent") or []))
            check("an 'of' ask the same night is not held back by of1m pages", not DF.of_answered_recently(st, now))
            ok, _w = DF.post_request("second" + secrets.token_hex(2), "2026-08-01", now + 400, env=env, what="of1m")
            fake.clock = lambda: now + 400
            sp2 = []
            DF.maybe_answer(now + 400, env=env, say=lambda *_: None, work=work, spawn_fn=lambda w: sp2.append(w) or 4243)
            check("a 2nd of1m ask the same night waits", not sp2)
            r = PULL.harvest_of(cloud, now=now + 400)
            check("cloud harvest: every day, newest first pages", r["of1m"] == 12 and r["pages"] == out["pages"], str(r))
            rd = lambda b, d: gzip.decompress(open(os.path.join(b, d, "of", of1m.NAME), "rb").read())  # noqa: E731
            check("cloud tables = PC tables (content, lossless)", all(rd(cloud, d) == rd(root, d) for d in days))
            fake.tamper = True
            r = PULL.harvest_of(os.path.join(td, "cloud2"), now=now + 400)
            check("a tampered download is refused", r["of1m"] == 0 and r["errors"])
            fake.tamper = False
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    print("extract refuses foreign files")
    good = of1m.to_bytes(of1m.minutes(tiny_ticks()))
    with tempfile.TemporaryDirectory() as td:
        for name, files in (("other name", {"days/2026-11-02/of/NQ_fp5m.csv.gz": good}),
                            ("path escape", {"days/2026-11-02/../x/of/NQ_of1m.csv.gz": good}),
                            ("not a table", {"days/2026-11-02/of/NQ_of1m.csv.gz": gzip.compress(b"hello\n")})):
            try:
                of1m.extract(ofpack.pack(files), td)
                check(f"refused: {name}", False)
            except ValueError:
                check(f"refused: {name}", not os.listdir(td))
    check("datafeed.DAY_FILE allows the 1m file (store round trip)", bool(DF.DAY_FILE.match("days/2026-11-02/of/NQ_of1m.csv.gz")))

    print("the delta proxy (research/night-1215/ofdata/delta_proxy.py)")
    import importlib.util
    spec = importlib.util.spec_from_file_location("dproxy", os.path.join(ROOT, "research", "night-1215", "ofdata", "delta_proxy.py"))
    DPX = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(DPX)
    rng = np.random.default_rng(3)
    n = 600
    c = 21000 + np.cumsum(rng.normal(0, 2, n))
    bars = pd.DataFrame({"time": 1790000000 + 300 * np.arange(n), "open": np.r_[c[0], c[:-1]], "close": c,
                         "volume": rng.integers(200, 900, n)})
    bars["high"] = bars[["open", "close"]].max(axis=1) + 0.5
    bars["low"] = bars[["open", "close"]].min(axis=1) - 0.5
    pf = DPX.proxy_frame(bars)
    check("proxy columns", all(k in pf for k in ("tick", "clv", "dp", "zsv100", "bvc100", "bvct100")))
    up = pf.dp > 0
    check("BVC sign = price-change sign", bool((np.sign(pf.bvc100[up]) >= 0).all() and (np.sign(pf.bvc100[~up & (pf.dp < 0)]) <= 0).all()))
    check("|BVC| <= volume", bool((pf.bvc100.abs() <= pf.volume + 1e-9).all()))
    y = 4 * pf.dp + rng.normal(0, 1, n)
    sc = DPX.score(y, pf.dp, pf.volume, np.arange(n) < n // 2)
    check("score: r and the fitted slope", sc["r"] > 0.9 and abs(sc["k"] - 4) < 0.3, str(sc))
    res = os.path.join(ROOT, "research", "night-1215", "ofdata", "proxy_results.json")
    if os.path.exists(res):
        with tempfile.TemporaryDirectory() as td:
            bp, op = os.path.join(td, "NQ_5m.csv"), os.path.join(td, "out.csv")
            bars.to_csv(bp, index=False)
            DPX.emit(bp, op, res)
            e = pd.read_csv(op)
            check("--emit: a calibrated dproxy per bar + its error", len(e) == n and {"dproxy", "err_sd"} <= set(e.columns))

    print("safety (ast)")
    src = open(os.path.join(ROOT, "engine", "of1m.py"), encoding="utf-8").read()
    names = {(n.module or "") for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)} | \
            {a.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
    bad = {"ninjatrader", "live", "lit_live", "tradovate", "account_b", "server"}
    check("engine/of1m imports nothing that trades", not ({n.split(".")[-1] for n in names} & bad), str(names))
    tsrc = open(os.path.join(ROOT, "engine", "tickrec.py"), encoding="utf-8").read()
    check("tickrec.autopilot calls of1m.build_1m inside a try", "of1m.build_1m(" in tsrc and tsrc.index("from . import of1m") > tsrc.index("of_sum = build_summaries("))
    for mod in ("server.py", os.path.join("engine", "live.py"), os.path.join("engine", "lit_live.py")):
        p = os.path.join(ROOT, mod)
        check(f"{mod} never imports of1m", not os.path.exists(p) or "of1m" not in open(p, encoding="utf-8").read())

    bad = [n for n, ok in RES if not ok]
    print(f"\nof1m: {len(RES) - len(bad)}/{len(RES)} ok" + (f"  FAILED: {bad}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
