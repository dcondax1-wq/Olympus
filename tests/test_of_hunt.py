"""night-ofhunt 2026-12-14: the order-flow HUNT pack (engine/of_hunt.py, pre-registered research/ofhunt-2026-12-14/DESIGN.md), its
PC nightly runner (engine/of_hunt_night.py, from engine/tickrec.autopilot) and its <= 160-byte ext block "ofh" (tools/pc_report).
Synthetic summary days (bars + footprint) in a temp folder only; no network, nothing written in the repo, nothing that can trade.
  a. frozen: sha256(engine/of_hunt.py) == FROZEN_SHA (LF text; CRLF matches, an edit does not); 6 rules + 6 twins, of_candidates costs
  b. each rule on a hand-built session fires WITH its flow, and only its twin fires when the flow is against; helpers (stack runs,
     LVNs); a thin session is skipped; no footprint -> the footprint rules stay silent, never raise
  c. a synthetic year: every rule and twin fires, the candidate is the first FLOW event, verdict keys, in-sample days never count
  d. pc_nightly: trading hours, off switch, a timed-out kick leaves "p" and resumes, cached == one direct run, nothing new, own
     files only, a damaged cache is rebuilt, an edited pack is refused
  e. tiny <= 160 B worst case ("p" never cut, "dp" = depth days); pc_report reads plain JSON, "ofh" rides the ext tail before
     "ofe", its progress is no news; tickrec.autopilot calls it with the 02:00 ET margin
  f. safety: of_hunt / of_hunt_night import nothing that can trade; the bot never imports them
    python -X utf8 -m tests.test_of_hunt
"""
from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import json
import os
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
ET = ZoneInfo("America/New_York")
RES: list = []

import numpy as np  # noqa: E402

from engine import of_candidates as C  # noqa: E402
from engine import of_hunt as O  # noqa: E402
from engine import of_hunt_night as N  # noqa: E402
from tests.test_of_cands import Clock, write_days  # noqa: E402

TK = 0.25


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(info)[:400]}"))


def sess(path, delta, vol=1000.0, lv=None, pcvd=None, date="2026-03-03"):
    """A session (engine/of_hunt.sessions shape): each bar opens at the previous close and spans it +- 1 point; no footprint."""
    n = len(path)
    c = np.array(path, float)
    o = np.concatenate([[c[0]], c[:-1]])
    h, l = np.maximum(o, c) + 1, np.minimum(o, c) - 1
    D = np.array(delta if isinstance(delta, (list, tuple, np.ndarray)) else [delta] * n, float)
    V = np.array(vol if isinstance(vol, (list, tuple, np.ndarray)) else [vol] * n, float)
    hm = np.array([((9 * 60 + 30 + 5 * i) // 60) * 100 + (9 * 60 + 30 + 5 * i) % 60 for i in range(n)])
    return {"o": o, "h": h, "l": l, "c": c, "vol": V, "delta": D, "b20": np.zeros(n), "date": date, "hm": hm,
            "t": np.arange(n, dtype=np.int64) * 300, "rh": float(h.max()), "rl": float(l.min()),
            "lv": lv or {"onh": None, "onl": None, "pdh": None, "pdl": None}, "cvd": float(D.sum()), "pcvd": pcvd,
            "fp": [None] * n}


def fp_uniform(s, i, per=10.0, b_share=0.5):
    """Bar i's footprint: `per` lots at every tick of its range, split bid / ask."""
    n = int(round((s["h"][i] - s["l"][i]) / TK)) + 1
    k = np.arange(n)
    tot = np.full(n, per)
    return [k, tot * b_share, tot * (1 - b_share), np.zeros(n)]


def write_fp(base: str, seed: int = 11) -> None:
    """A random footprint for every bar of every synthetic day (heavy-tailed per tick, so stacks / heavy extremes happen)."""
    rng = np.random.default_rng(seed)
    for d in sorted(os.listdir(base)):
        p = os.path.join(base, d, "of", "NQ_bars5m.csv.gz")
        if not os.path.exists(p):
            continue
        import pandas as pd
        b = pd.read_csv(p)
        rows = ["bar,k,b,a,u"]
        for i, r in enumerate(b.itertuples()):
            n = int(round((r.h - r.l) / TK)) + 1
            w = rng.gamma(0.6, 1.0, n) + 1e-3
            v = np.maximum(0, np.round(w / w.sum() * r.vol)).astype(int)
            sh = np.clip(rng.beta(2, 2, n) + (r.buy - r.sell) / max(r.vol, 1) * 0.5, 0, 1)
            a = np.round(v * sh).astype(int)
            for k in range(n):
                if v[k]:
                    rows.append(f"{i},{k},{v[k] - a[k]},{a[k]},0")
        with gzip.open(os.path.join(base, d, "of", "NQ_fp5m.csv.gz"), "wt") as fh:
            fh.write("\n".join(rows) + "\n")


def main() -> int:
    # ---- a. frozen
    sha = hashlib.sha256(open(os.path.join(ROOT, "engine", "of_hunt.py"), "rb").read().replace(b"\r\n", b"\n")).hexdigest()
    check("a. engine/of_hunt.py sha256 == of_hunt_night.FROZEN_SHA (a rule change = a new pre-registration)", sha == N.FROZEN_SHA and N.frozen_ok(), sha)
    keep_root = N.ROOT
    with tempfile.TemporaryDirectory() as tr:
        os.makedirs(os.path.join(tr, "engine"))
        src = open(os.path.join(ROOT, "engine", "of_hunt.py"), "rb").read().replace(b"\r\n", b"\n")
        open(os.path.join(tr, "engine", "of_hunt.py"), "wb").write(src.replace(b"\n", b"\r\n"))
        try:
            N.ROOT = tr
            crlf = N.frozen_ok()
            open(os.path.join(tr, "engine", "of_hunt.py"), "wb").write(src.replace(b"PD_DRIVE = 0.10", b"PD_DRIVE = 0.12", 1))
            edited = N.frozen_ok()
        finally:
            N.ROOT = keep_root
    check("a. a Windows (CRLF) checkout of the same file still matches; an edited one does not", crlf and not edited, (crlf, edited))
    check("a. 6 candidates + 6 twins; mechanics = the frozen of_candidates (cost $2.90, tick); in-sample = every cloud day to 12-11",
          len(O.CANDS) == 6 and len(set(O.NAMES)) == 12 and O.COST == C.COST == 2.9 and O.TICK == C.TICK
          and O.SAMPLE == ("2026-09-27", "2026-12-11"))

    # ---- b. hand-built sessions
    n = 78
    pd_path = [100 + 10 * i for i in range(1, 7)] + [160 + 0.5 * i for i in range(1, n - 5)]
    lv = {"onh": None, "onl": None, "pdh": 300.0, "pdl": 100.0}
    d1 = O.day(sess(pd_path, 50, lv=lv, pcvd=-500.0))
    d2 = O.day(sess(pd_path, 50, lv=lv, pcvd=500.0))
    check("b. PD: a 09:30-09:55 drive up against yesterday's SELLING, today's CVD up -> long 10:00, stop under the 30-min range",
          d1["PD"] and d1["PD"]["dir"] == 1 and d1["PD"]["entry"] == 160 and d1["PD"]["stop"] == 109 - TK and d1["PP"], d1["PD"])
    check("b. PD: the same drive WITH yesterday's buying -> twin only", d2["PD"] is None and d2["PP"], d2["PD"])

    vb = [100 + (i % 2) for i in range(12)] + [100] + [100 + 0.01 * i for i in range(n - 13)]
    s3 = sess(vb, [5.0] * 12 + [50.0] + [1.0] * (n - 13))
    s3["h"][12], s3["l"][12] = 110.0, 99.5
    s4 = sess(vb, [5.0] * 12 + [-50.0] + [1.0] * (n - 13))
    s4["h"][12], s4["l"][12] = 110.0, 99.5
    d3, d4 = O.day(s3), O.day(s4)
    check("b. VB: 10:30 bar tags VWAP + 2 sd, closes weak on BUYING (absorbed) -> short, stop 1 tick over the bar",
          d3["VB"] and d3["VB"]["dir"] == -1 and d3["VB"]["stop"] == 110.25 and d3["BP"], d3["VB"])
    check("b. VB: the same rejection on selling -> twin only", d4["VB"] is None and d4["BP"], (d4["VB"], d4["BP"]))

    de = [100 + i for i in range(10)] + [113, 110] + [110 - 0.5 * i for i in range(1, n - 11)]
    vol = [1000.0] * 10 + [3000.0] + [1000.0] * (n - 11)
    s5 = sess(de, [10 if i % 2 else -10 for i in range(10)] + [400] + [-5] * (n - 11), vol=vol)
    s5["h"][10], s5["l"][10] = 114.0, 108.0
    s5["h"][11] = 113.5
    s6 = sess(de, [10 if i % 2 else -10 for i in range(10)] + [-400] + [-5] * (n - 11), vol=vol)
    s6["h"][10], s6["l"][10] = 114.0, 108.0
    s6["h"][11] = 113.5
    d5, d6 = O.day(s5), O.day(s6)
    check("b. DE: a new high on 3x volume and the day's biggest buying, next bar closes under its middle -> short at the bar after",
          d5["DE"] and d5["DE"]["dir"] == -1 and d5["DE"]["entry"] == 110 and d5["DE"]["stop"] == 114.25 and d5["DP"], d5["DE"])
    check("b. DE: the same reversal after SELLING into the high -> twin only", d6["DE"] is None and d6["DP"], (d6["DE"], d6["DP"]))

    ab = [100.0] * 8 + [101.0] + [101 - 0.2 * i for i in range(1, n - 8)]
    s7 = sess(ab, 5.0)
    s7["h"][8], s7["l"][8], s7["c"][8] = 105.0, 100.0, 101.0
    s7["o"][9] = 101.0
    x = fp_uniform(s7, 8)
    x[1][-3:], x[2][-3:] = 10.0, 40.0                                  # heavy buying into the top 3 ticks
    s7["fp"][8] = x
    s8 = sess(ab, 5.0)
    s8["h"][8], s8["l"][8], s8["c"][8] = 105.0, 100.0, 101.0
    y = fp_uniform(s8, 8)
    y[1][-3:], y[2][-3:] = 0.0, 1.0                                    # a thin tail at the top
    s8["fp"][8] = y
    d7, d8 = O.day(s7), O.day(s8)
    check("b. AB: a new high closing low with heavy buying AT the top 3 ticks (absorbed) -> short, stop 1 tick over the high",
          d7["AB"] and d7["AB"]["dir"] == -1 and d7["AB"]["stop"] == 105.25 and d7["AP"], d7["AB"])
    check("b. AB: a thin tail at the top -> twin only", d8["AB"] is None and d8["AP"], (d8["AB"], d8["AP"]))

    sz = [100.0] * 6 + [104.0, 106.0, 107.0, 104.5] + [104.5 + 0.5 * i for i in range(1, n - 9)]
    def sz_sess(dl):
        s = sess(sz, [5.0] * 9 + [dl] + [5.0] * (n - 10))
        s["l"][6], s["h"][6] = 99.0, 105.0
        f = fp_uniform(s, 6, per=5.0)
        f[2][8:11] = 30.0                                              # ask 30 at 101.00-101.50 over bid 2 one tick lower
        f[1][7:10] = 2.0
        s["fp"][6] = f
        s["l"][9] = 101.25
        return s
    d9, d10 = O.day(sz_sess(20.0)), O.day(sz_sess(-20.0))
    check("b. SZ: a buy stack zone 101.00-101.50 at 10:00, first return at 10:15 holds it and closes above on buying -> long",
          d9["SZ"] and d9["SZ"]["dir"] == 1 and d9["SZ"]["stop"] == 101.0 and d9["SZ"]["entry"] == 104.5 and d9["ZP"], d9["SZ"])
    check("b. SZ: the same retest on selling -> twin only", d10["SZ"] is None and d10["ZP"], (d10["SZ"], d10["ZP"]))
    runs = O._stack_runs(np.arange(6), np.array([5, 1, 1, 1, 5, 5.0]), np.array([5, 5, 9, 9, 9, 5.0]))
    check("b. stack runs: ask >= 3 x the bid one tick lower and >= 5 lots, 3 in a row -> one buy run at ticks 2..4",
          runs == [(1, 2, 4)], runs)
    prof = {49: 1200.0, 50: 1500.0, 51: 10.0, 52: 10.0, 53: 10.0, 54: 10.0, 55: 10.0, 56: 2880.0, 57: 360.0}
    lvn = O._profile_lvns(prof)
    check("b. LVNs: thin bins between two heavy ones (<= 35% of the POC after the 3-bin mean)", lvn == [52, 53, 54], lvn)

    lvp = [100.0] * 6 + [105.0, 109.0, 113.0, 113.0, 113.0, 113.0, 112.5] + [112.5 + 0.2 * i for i in range(1, n - 12)]
    def lv_sess(dl):
        s = sess(lvp, [10.0] * 12 + [dl] + [5.0] * (n - 13))
        for i in range(6):
            s["h"][i], s["l"][i] = 101.0, 99.0
            s["fp"][i] = fp_uniform(s, i, per=50.0)
        for i in (6, 7, 8):
            s["fp"][i] = fp_uniform(s, i, per=2.0)
        for i in (9, 10, 11):
            s["h"][i], s["l"][i] = 114.0, 112.0
            s["fp"][i] = fp_uniform(s, i, per=120.0)
        s["h"][12], s["l"][12] = 113.0, 108.5
        return s
    d11, d12 = O.day(lv_sess(10.0)), O.day(lv_sess(-10.0))
    check("b. LV: an up trend, a 10:30 dip to the LVN at 109 that closes back on top with buying -> long, stop 1 tick under",
          d11["LV"] and d11["LV"]["dir"] == 1 and d11["LV"]["stop"] == 108.25 and d11["LV"]["entry"] == 112.5 and d11["LP"], d11["LV"])
    check("b. LV: the same dip on selling -> twin only", d12["LV"] is None and d12["LP"], (d12["LV"], d12["LP"]))
    thin = O.day(sess(pd_path, 50, vol=100.0, lv=lv, pcvd=-500.0))
    check("b. a thin session (median bar volume < 300) is skipped", thin == {"thin": 1}, thin)
    nofp = O.day(sess([100 + (i % 5) for i in range(n)], 3.0))
    check("b. no footprint -> AB / SZ / LV silent, nothing raises",
          all(nofp[k] is None for k in ("AB", "SZ", "LV")) and nofp["pool"]["SZ"] == [] and nofp["pool"]["LV"] == [], nofp["pool"])

    # ---- c. a synthetic year
    sat = dt.datetime(2026, 5, 9, 20, 0, tzinfo=ET).timestamp()            # a Saturday evening
    wk = dt.datetime(2026, 5, 6, 11, 0, tzinfo=ET).timestamp()             # a Wednesday 11:00 ET
    with tempfile.TemporaryDirectory() as td:
        dd = os.path.join(td, "logs", "datapipe", "days")
        write_days(dd, "2026-01-04", "2026-04-30", skip=("2026-02-11",))
        write_days(dd, "2026-10-04", "2026-10-16", seed=9)                # inside the sample: never out-of-sample
        write_fp(dd)
        B, fps = O.load(dd)
        S = O.sessions(B, fps)
        per = {s["date"]: O.day(s) for s in S}
        nc = {k: sum(1 for e in per.values() if e.get(k)) for k in O.NAMES}
        check("c. on a synthetic year every rule and every twin fires", all(nc[k] > 0 for k in O.NAMES), nc)
        first_flow = True
        for s in S[:40]:
            for k in O.CANDS:
                evs = [e for e in O.EVENTS[k](s) if C.trade(s, e["e"], e["d"], e["stop"], O.CAPS[k], O.TWIN[k])]
                want = next((e for e in evs if e["flow"]), None)
                got = per[s["date"]][k]
                if (want is None) != (got is None) or (got and got["entry"] != s["o"][want["e"]]):
                    first_flow = False
        check("c. the candidate = the first FLOW event whose risk fits; the twin = the first event", first_flow)
        full = N.run(dd)
        check("c. verdicts: in-sample days never count; twin, halves, pool placebo, Holm reported",
              full["oos_sessions"] < full["sessions"] and all({"oos", "twin", "halves", "placebo_p", "beats_twin", "verdict"} <= set(full[k])
                                                              for k in O.CANDS) and "holm" in full, {k: full[k]["verdict"] for k in O.CANDS})

        # ---- d. pc_nightly
        od = os.path.join(td, "od")
        check("d. trading hours -> not run", N.pc_nightly(now=wk, out_dir=od, days_dir=dd) == {"ran": False, "why": "trading hours"})
        os.environ["LE_OFHUNT"] = "0"
        off = N.pc_nightly(now=sat, out_dir=od, days_dir=dd)
        os.environ.pop("LE_OFHUNT")
        check("d. LE_OFHUNT=0 -> off", off == {"ran": False, "why": "off"}, off)
        real = N.time.time
        N.time.time = Clock(step=40.0).time
        try:
            r1 = N.pc_nightly(now=sat, out_dir=od, days_dir=dd, budget_s=60)
        finally:
            N.time.time = real
        t1 = json.load(open(os.path.join(od, "ofhunt_tiny.json")))
        check("d. a kick that runs out of time stops between chunks and leaves 'p'", r1.get("partial") and "p" in t1, (r1, t1))
        r2 = N.pc_nightly(now=sat + 3600, out_dir=od, days_dir=dd)
        res = json.load(open(os.path.join(od, "ofhunt_result.json")))
        direct = json.loads(json.dumps(full, default=str))
        same = all(res[k] == direct[k] for k in O.CANDS) and res["holm"] == direct["holm"]
        check("d. the resumed run finishes; cached answer == one direct run", r2.get("ran") and not r2.get("partial") and same, r2)
        check("d. again -> nothing new", N.pc_nightly(now=sat + 3700, out_dir=od, days_dir=dd).get("why") == "nothing new")
        check("d. own files only: ofhunt_{result,tiny,state,cache}.json", sorted(os.listdir(od)) == sorted(N.FILES), os.listdir(od))
        ti = json.load(open(os.path.join(od, "ofhunt_tiny.json")))
        check("d. tiny: sessions, oos, depth days 0, 6 cells, <= 160 B", ti.get("dp") == 0 and all(k in ti for k in O.CANDS) and N._n(ti) <= N.TINY_MAX, ti)
        json.dump({"v": 9, "rules": "x", "days": [1], "sig": 3}, open(os.path.join(od, "ofhunt_cache.json"), "w"))
        os.remove(os.path.join(od, "ofhunt_state.json"))
        r3 = N.pc_nightly(now=sat + 7200, out_dir=od, days_dir=dd)
        check("d. a damaged cache is rebuilt", r3.get("ran") and not r3.get("partial"), r3)
        os.makedirs(os.path.join(dd, "2026-01-05", "of"), exist_ok=True)
        open(os.path.join(dd, "2026-01-05", "of", N.DEPTH), "wb").write(b"x")
        check("d. depth days are counted (the DOM recorder's output)", N.depth_days(dd) == 1)
        try:
            N.ROOT = td
            refused = N.pc_nightly(now=sat + 9000, out_dir=od, days_dir=dd)
        finally:
            N.ROOT = keep_root
        check("d. a missing / edited pack file is refused, nothing computed", refused.get("ran") is False and "sha256" in refused.get("why", ""), refused)
        check("d. never raises (a broken days folder)", N.pc_nightly(now=sat, out_dir=od, days_dir=os.path.join(td, "nope")).get("ran") is False)

    # ---- e. tiny + wiring
    big = {"sessions": 330, "oos_sessions": 280}
    for k in O.CANDS:
        big[k] = {"verdict": "fail", "oos": {"n": 1234, "pf": 13.35, "net": -12345}, "halves": {"h1_2026": {"n": 9, "net": -1}, "h2_2026": {"n": 9, "net": 1}}}
    tb = N.tiny(big, 0, 123)
    check("e. worst-case tiny fitted <= 160 B (keys, then PFs go; the 6 cells stay)", N._n(tb) <= N.TINY_MAX and all(k in tb for k in O.CANDS), (tb, N._n(tb)))
    tp = N.fit({"p": [10, 300], **{k: "x" * 40 for k in O.CANDS}})
    check("e. 'p' is never cut", "p" in tp and N._n(tp) <= N.TINY_MAX, tp)
    tsrc = open(os.path.join(ROOT, "engine", "tickrec.py"), encoding="utf-8").read()
    check("e. tickrec.autopilot runs of_hunt_night.pc_nightly with a budget ending 15 min before 02:00 ET, reports 'of_hunt'",
          "of_hunt_night.pc_nightly(_base(), budget_s=max(0.0, min(of_hunt_night.KICK_S, left_now - 900)))" in tsrc and '"of_hunt": of_ht' in tsrc)
    psrc = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    check("e. pc_report reads ofhunt_tiny.json as plain JSON (no engine import of the pack)",
          "ofhunt_tiny.json" in psrc and "import of_hunt" not in psrc and "of_hunt_night import" not in psrc)
    import pc_report as P
    check("e. ext news: the 'ofh' progress is no news, a new answer is",
          P._news_of("ofh", {"p": [1, 2], "AB": "W0"}) == P._news_of("ofh", {"p": [2, 2], "AB": "W0"}) != P._news_of("ofh", {"AB": "F31"}))
    check("e. 'ofh' is not a core key; it rides the ext tail just before 'ofe' (leftover room, never moves another block)",
          "ofh" not in P.CORE_KEYS and P.EXT_TAIL[-2:] == ("ofh", "ofe") and "ofh" not in P.EXT_LAST + P.EXT_ORDER)
    x = {"hd": {"hc": 1}, "ofh": {"s": 9, "AB": "W0 - 0 ..n"}, "ofe": {"e": "1,2", "v": "W0/-"}, "rc": {"z": "r" * 30}}
    core, exts = P.split({"v": 1, "t": 1, "kind": "le-live", **x})
    order = [k for e in exts for k in (e.get("x") or {})]
    check("e. split(): 'ofh' rides an ext post after the other blocks, before 'ofe'",
          "ofh" in order and order[-2:] == ["ofh", "ofe"] and "ofh" not in core, (order, list(core)))
    def blk(v):
        try:
            return P.full({"t": int(sat), "ofh": v}).get("ofh")
        except Exception as e:  # noqa: BLE001
            return f"raised {e.__class__.__name__}"
    b1, b2 = blk({"v": 1, "s": 9, "AB": "F31 0.9 -10 +-n", "zz": "drop me"}), blk({"AB": "x" * 300})
    check("e. pc_report.full keeps only the known ofh keys (OFH_KEYS) and refuses a fat file (> 200 B)",
          b1 == {"v": 1, "s": 9, "AB": "F31 0.9 -10 +-n"} and b2 is None, (b1, b2))

    # ---- f. safety
    import ast
    bad = []
    for f in ("of_hunt.py", "of_hunt_night.py"):
        tree = ast.parse(open(os.path.join(ROOT, "engine", f), encoding="utf-8").read())
        mods = {nn.module for nn in ast.walk(tree) if isinstance(nn, ast.ImportFrom) and nn.module} | \
               {a.name for nn in ast.walk(tree) if isinstance(nn, ast.Import) for a in nn.names}
        bad += [f"{f}:{m}" for m in mods if any(x in m for x in ("ninjatrader", "live", "tradovate", "account", "arm", "order", "server", "control"))]
    users = [f for f in ("server.py", os.path.join("engine", "live.py"), os.path.join("engine", "lit_live.py"), os.path.join("engine", "ninjatrader.py"))
             if os.path.exists(os.path.join(ROOT, f)) and "of_hunt" in open(os.path.join(ROOT, f), encoding="utf-8").read()]
    check("f. safety: of_hunt / of_hunt_night import nothing that can trade; the bot never imports them", not bad and not users, (bad, users))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
