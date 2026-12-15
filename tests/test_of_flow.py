"""day-1215-flow: the order-flow FLOW pack (engine/of_flow.py, pre-registered research/day-1215-flow/DESIGN.md), its PC nightly
runner (engine/of_flow_night.py, from engine/tickrec.autopilot) and its <= 160-byte ext block "ofw" (tools/pc_report).
Synthetic data only (temp folders); no network, nothing written in the repo, nothing that can trade.
  a. frozen sha256 + names; b. scale-out management math (stop, BE, T2, runner to the close, stress);
  c. rules on hand-built sessions (HCX flow vs twin, DFX opposite-extreme T2, AJ heavy level volume, EX thin extreme, VC POC
     touch, PB pullback); d. synthetic year + pc_nightly (hours, off switch, resume, cache == direct, own files, refusal);
  e. tiny + pc_report "ofw" + tickrec wiring; f. safety (imports nothing that can trade; the bot never imports it)
    python -X utf8 -m tests.test_of_flow
"""
from __future__ import annotations

import datetime as dt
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

from engine import of_flow as F  # noqa: E402
from engine import of_flow_night as N  # noqa: E402
from tests.test_of_cands import Clock, write_days  # noqa: E402
from tests.test_of_hunt import fp_uniform, sess, write_fp  # noqa: E402


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(info)[:400]}"))


def bars(o, h, l, c, date="2026-03-03"):
    n = len(o)
    hm = np.array([((9 * 60 + 30 + 5 * i) // 60) * 100 + (9 * 60 + 30 + 5 * i) % 60 for i in range(n)])
    return {"o": np.array(o, float), "h": np.array(h, float), "l": np.array(l, float), "c": np.array(c, float), "date": date, "hm": hm}


def main() -> int:
    keep_root = N.ROOT
    # ---- a. frozen
    sha = hashlib.sha256(open(os.path.join(ROOT, "engine", "of_flow.py"), "rb").read().replace(b"\r\n", b"\n")).hexdigest()
    check("a. engine/of_flow.py sha256 == of_flow_night.FROZEN_SHA (a rule change = a new pre-registration)", sha == N.FROZEN_SHA and N.frozen_ok(), sha)
    check("a. 8 rules + 8 twins, $2.90 a trade, stress $2.45 (4.9 ticks)", len(F.CANDS) == 8 and len(set(F.NAMES)) == 16
          and abs(F.COST - 2.90) < 1e-9 and abs(F.SLIP - 2.45) < 1e-9, (F.NAMES, F.COST, F.SLIP))

    # ---- b. management (entry 100, stop 90 -> risk 10, 1R 110, 3R 130)
    s = bars([100, 100, 100], [105, 111, 131], [95, 101, 105], [100, 110, 125])
    t = F.so_trade(s, 0, 1, 90.0, 60, "x", 3.0)
    check("b. half at 1R, runner to 3R: usd = 2 x (0.5 x 10 + 0.5 x 30) - 2.90", t and abs(t["usd"] - (40 - 2.90)) < 1e-9 and t["exit"] == "t2", t)
    s = bars([100, 100, 100], [111, 105, 101], [99, 99.5, 99], [110, 100, 100])
    t = F.so_trade(s, 0, 1, 90.0, 60, "x", 3.0)
    check("b. after 1R the rest is stopped at break-even (from the NEXT bar)", t and t["exit"] == "be" and abs(t["usd"] - (10 - 2.90)) < 1e-9, t)
    s = bars([100, 100], [111, 102], [89, 95], [95, 96])
    t = F.so_trade(s, 0, 1, 90.0, 60, "x", 3.0)
    check("b. a bar touching the stop and 1R = the stop, both halves", t and t["exit"] == "stop" and abs(t["usd"] - (-20 - 2.90)) < 1e-9, t)
    s = bars([100, 100, 100], [111, 112, 113], [99, 101, 102], [110, 111, 112])
    t = F.so_trade(s, 0, 1, 90.0, 200, "x", None)
    check("b. HCX runner: no T2, out at the last close (112)", t and t["exit"] == "close" and abs(t["usd"] - (2 * (5 + 6) - 2.90)) < 1e-9, t)
    t = F.so_trade(s, 0, -1, 110.0, 200, "x", "opp", opp=60.0)
    check("b. short mirror + stress = usd - 2.45", t and abs(t["stress"] - (t["usd"] - 2.45)) < 1e-9 and t["dir"] == -1, t)
    check("b. risk outside 3..CAP -> no trade", F.so_trade(s, 0, 1, 99.0, 60, "x") is None and F.so_trade(s, 0, 1, 30.0, 60, "x") is None)

    # ---- c. rules on hand-built sessions
    n = 70
    up = [100 + 0.5 * i for i in range(n)]
    d1, d2 = F.day(sess(up, 20.0)), F.day(sess(up, -20.0))
    check("c. HCX: first hour up + CVD up -> long at 10:30; CVD against -> twin only",
          d1["HCX"] and d1["HCX"]["dir"] == 1 and d1["HPX"] and d2["HCX"] is None and d2["HPX"], (d1["HCX"], d2["HCX"]))
    path = [100.0] * 20 + [104.0, 98.0] + [97.0 - 0.3 * i for i in range(n - 22)]
    lv = {"onh": None, "onl": None, "pdh": 103.5, "pdl": None}
    dl = [0.0] * 21 + [-50.0] + [0.0] * (n - 22)
    d3 = F.day(sess(path, dl, lv=lv))
    check("c. DFX: sweep of PDH 103.5 then close back inside on selling -> short; T2 = the opposite RTH extreme (>= 2R)",
          d3["DFX"] and d3["DFX"]["dir"] == -1 and d3["DPX"], d3["DFX"])
    d4 = F.day(sess(path, [0.0] * 21 + [50.0] + [0.0] * (n - 22), lv=lv))
    check("c. DFX: the same close back inside on BUYING -> twin only", d4["DFX"] is None and d4["DPX"], d4["DFX"])
    # AJ: a touch of the PDH at bar 20 with heavy buying volume at the level
    p2 = [100.0] * 20 + [102.0] + [101.0 - 0.2 * i for i in range(n - 21)]
    lv2 = {"onh": None, "onl": None, "pdh": 107.5, "pdl": None}
    sj = sess(p2, 0.0, lv=lv2)
    sj["o"][20], sj["h"][20], sj["l"][20], sj["c"][20] = 100.0, 108.0, 99.0, 102.0
    for i in range(20):
        sj["fp"][i] = fp_uniform(sj, i, per=10.0)
    fp = fp_uniform(sj, 20, per=10.0)
    k = fp[0]
    near = np.abs(99.0 + k * 0.25 - 107.5) <= 0.5 + 1e-9
    fp[2] = np.where(near, 200.0, fp[2])                      # buyers lift 200 a tick into the level
    sj["fp"][20] = fp
    d5 = F.day(sj)
    check("c. AJ: >= 3x the regular volume at the PDH, buyers into it, close back below -> short; twin LT too",
          d5["AJ"] and d5["AJ"]["dir"] == -1 and d5["LT"], (d5["AJ"], d5["LT"]))
    sj["fp"][20] = fp_uniform(sj, 20, per=10.0)
    d6 = F.day(sj)
    check("c. AJ: normal volume at the level -> twin only", d6["AJ"] is None and d6["LT"], d6["AJ"])
    # EX: new RTH high at 10:30 (bar 12), weak close, thin buying at the top tick
    p3 = [100.0] * 12 + [99.0] + [99.0 - 0.1 * i for i in range(n - 13)]
    se = sess(p3, 0.0)
    se["o"][12], se["h"][12], se["l"][12], se["c"][12] = 100.0, 104.0, 98.0, 99.0
    f = fp_uniform(se, 12, per=20.0)
    top = f[0] == f[0].max()
    f[2] = np.where(top, 0.0, f[2])
    se["fp"][12] = f
    d7 = F.day(se)
    check("c. EX: new high, close in the lower half, ~no buyers at the top tick -> short", d7["EX"] and d7["EX"]["dir"] == -1 and d7["EXP"], d7["EX"])
    se["fp"][12] = fp_uniform(se, 12, per=20.0)
    d8 = F.day(se)
    check("c. EX: a normal top tick -> twin only", d8["EX"] is None and d8["EXP"], d8["EX"])
    # VC: prior POC 95, price comes down to it at 10:00 and holds with buyers
    p4 = [100.0 - 0.2 * i for i in range(7)] + [96.0] + [97.0 + 0.1 * i for i in range(n - 8)]
    sv = sess(p4, 10.0)
    sv["o"][7], sv["h"][7], sv["l"][7], sv["c"][7] = 98.2, 98.5, 92.0, 96.0
    sv["ppoc"] = 95.0
    d9 = F.day(sv)
    check("c. VC: first touch of the prior POC from above, buyers, close above -> long", d9["VC"] and d9["VC"]["dir"] == 1 and d9["VCP"], d9["VC"])
    sv["delta"] = -sv["delta"]
    d10 = F.day(sv)
    check("c. VC: sellers at the touch -> twin only", d10["VC"] is None and d10["VCP"], d10["VC"])
    check("c. the prior POC comes from the footprint's heaviest 2-point bin",
          abs(F._poc({"l": np.array([100.0]), "fp": [[np.arange(16), np.r_[np.ones(8), 9 * np.ones(8)], np.zeros(16), np.zeros(16)]]}) - 103.0) < 1e-9)
    thin = F.day(sess(up, 20.0, vol=100.0))
    check("c. a thin session (median bar volume < 300) is skipped", thin == {"thin": 1}, thin)
    nofp = F.day(sess([100 + (i % 5) for i in range(n)], 3.0))
    check("c. no footprint -> AJ / EX silent, nothing raises", nofp["AJ"] is None and nofp["EX"] is None and isinstance(nofp["pool"], dict))

    # ---- d. synthetic year + pc_nightly
    sat = dt.datetime(2026, 5, 9, 20, 0, tzinfo=ET).timestamp()
    wk = dt.datetime(2026, 5, 6, 11, 0, tzinfo=ET).timestamp()
    with tempfile.TemporaryDirectory() as td:
        dd = os.path.join(td, "logs", "datapipe", "days")
        write_days(dd, "2026-01-04", "2026-04-30", skip=("2026-02-11",))
        write_days(dd, "2026-10-04", "2026-10-16", seed=9)
        write_fp(dd)
        from engine import of_hunt as H
        B, fps = H.load(dd)
        S = F.sessions(B, fps)
        per = {s["date"]: F.day(s) for s in S}
        nc = {k: sum(1 for e in per.values() if e.get(k)) for k in F.NAMES}
        check("d. on a synthetic year every twin fires", all(nc[F.TWIN[k]] > 0 for k in F.CANDS), nc)
        full = N.run(dd)
        check("d. verdicts: in-sample days never count; twin, halves, placebo, stress, Holm",
              full["oos_sessions"] < full["sessions"] and all({"oos", "twin", "halves", "placebo_p", "beats_twin", "verdict"} <= set(full[k])
                                                              for k in F.CANDS) and "holm" in full, {k: full[k]["verdict"] for k in F.CANDS})
        od = os.path.join(td, "od")
        check("d. trading hours -> not run", N.pc_nightly(now=wk, out_dir=od, days_dir=dd) == {"ran": False, "why": "trading hours"})
        os.environ["LE_OFFLOW"] = "0"
        off = N.pc_nightly(now=sat, out_dir=od, days_dir=dd)
        os.environ.pop("LE_OFFLOW")
        check("d. LE_OFFLOW=0 -> off", off == {"ran": False, "why": "off"}, off)
        real = N.time.time
        N.time.time = Clock(step=40.0).time
        try:
            r1 = N.pc_nightly(now=sat, out_dir=od, days_dir=dd, budget_s=60)
        finally:
            N.time.time = real
        t1 = json.load(open(os.path.join(od, "offlow_tiny.json")))
        check("d. a kick that runs out of time leaves 'p'", r1.get("partial") and "p" in t1, (r1, t1))
        r2 = N.pc_nightly(now=sat + 3600, out_dir=od, days_dir=dd)
        res = json.load(open(os.path.join(od, "offlow_result.json")))
        direct = json.loads(json.dumps(full, default=str))
        same = all(res[k] == direct[k] for k in F.CANDS) and res["holm"] == direct["holm"]
        check("d. the resumed run finishes; cached answer == one direct run", r2.get("ran") and not r2.get("partial") and same, r2)
        check("d. again -> nothing new", N.pc_nightly(now=sat + 3700, out_dir=od, days_dir=dd).get("why") == "nothing new")
        check("d. own files only: offlow_{result,tiny,state,cache}.json", sorted(os.listdir(od)) == sorted(N.FILES), os.listdir(od))
        ti = json.load(open(os.path.join(od, "offlow_tiny.json")))
        check("d. tiny <= 160 B with the cells", N._n(ti) <= N.TINY_MAX and any(k in ti for k in F.CANDS), ti)
        try:
            N.ROOT = td
            refused = N.pc_nightly(now=sat + 9000, out_dir=od, days_dir=dd)
        finally:
            N.ROOT = keep_root
        check("d. a missing / edited pack file is refused", refused.get("ran") is False and "sha256" in refused.get("why", ""), refused)
        check("d. never raises (a broken days folder)", N.pc_nightly(now=sat, out_dir=od, days_dir=os.path.join(td, "nope")).get("ran") is False)

    # ---- e. tiny + wiring
    big = {"sessions": 330, "oos_sessions": 280}
    for k in F.CANDS:
        big[k] = {"verdict": "fail", "oos": {"n": 123, "pf": 1.35, "net": -1234}, "halves": {"h1_2026": {"n": 9, "net": -1}, "h2_2026": {"n": 9, "net": 1}}}
    tb = N.tiny(big, 0, 0)
    check("e. worst-case tiny fitted <= 160 B", N._n(tb) <= N.TINY_MAX, (tb, N._n(tb)))
    tp = N.fit({"p": [10, 300], **{k: "x" * 40 for k in F.CANDS}})
    check("e. 'p' is never cut", "p" in tp and N._n(tp) <= N.TINY_MAX, tp)
    tsrc = open(os.path.join(ROOT, "engine", "tickrec.py"), encoding="utf-8").read()
    check("e. tickrec.autopilot runs of_flow_night.pc_nightly with the 02:00 ET margin, reports 'of_flow'",
          "of_flow_night.pc_nightly(_base(), budget_s=max(0.0, min(of_flow_night.KICK_S, left_now - 900)))" in tsrc and '"of_flow": of_fw' in tsrc)
    psrc = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    check("e. pc_report reads offlow_tiny.json as plain JSON (no engine import of the pack)",
          "offlow_tiny.json" in psrc and "import of_flow" not in psrc and "of_flow_night import" not in psrc)
    import pc_report as P
    check("e. 'ofw' rides the ext tail first, not core", "ofw" not in P.CORE_KEYS and P.EXT_TAIL[0] == "ofw" and "ofw" not in P.EXT_LAST + P.EXT_ORDER)
    check("e. ext news: the 'ofw' progress is no news, a new answer is",
          P._news_of("ofw", {"p": [1, 2], "AJ": "W0"}) == P._news_of("ofw", {"p": [2, 2], "AJ": "W0"}) != P._news_of("ofw", {"AJ": "F31"}))

    def blk(v):
        try:
            return P.full({"t": int(sat), "ofw": v}).get("ofw")
        except Exception as e:  # noqa: BLE001
            return f"raised {e.__class__.__name__}"
    b1, b2 = blk({"v": 1, "s": 9, "HCX": "F31 0.9 -10 +-n", "zz": "drop me"}), blk({"HCX": "x" * 300})
    check("e. pc_report.full keeps only OFW_KEYS and refuses a fat file (> 200 B)", b1 == {"v": 1, "s": 9, "HCX": "F31 0.9 -10 +-n"} and b2 is None, (b1, b2))

    # ---- f. safety
    import ast
    bad = []
    for f in ("of_flow.py", "of_flow_night.py"):
        tree = ast.parse(open(os.path.join(ROOT, "engine", f), encoding="utf-8").read())
        mods = {nn.module for nn in ast.walk(tree) if isinstance(nn, ast.ImportFrom) and nn.module} | \
               {a.name for nn in ast.walk(tree) if isinstance(nn, ast.Import) for a in nn.names}
        bad += [f"{f}:{m}" for m in mods if any(x in m for x in ("ninjatrader", "live", "tradovate", "account", "arm", "order", "server", "control"))]
    users = [f for f in ("server.py", os.path.join("engine", "live.py"), os.path.join("engine", "lit_live.py"), os.path.join("engine", "ninjatrader.py"))
             if os.path.exists(os.path.join(ROOT, f)) and "of_flow" in open(os.path.join(ROOT, f), encoding="utf-8").read()]
    check("f. safety: of_flow / of_flow_night import nothing that can trade; the bot never imports them", not bad and not users, (bad, users))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
