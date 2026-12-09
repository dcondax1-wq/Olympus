"""day-ofcont 2026-12-09: the order-flow CONTINUATION pack (engine/of_cont.py, pre-registered research/ofcont-2026-12-09/DESIGN.md),
its PC nightly runner (engine/of_cont_night.py, from engine/tickrec.autopilot), its <= 160-byte verdict in the status core
("ods" -> "k", dropped first), the phone rows (nq/orderflow.js ofkCell / ofcModel). Synthetic summary days in a temp folder only;
no network, nothing written in the repo, nothing that can trade.
  a. frozen: sha256(engine/of_cont.py) == FROZEN_SHA; a changed file is refused (nothing computed)
  b. the rules on hand-built sessions (each candidate fires WITH the flow, its twin fires without; flow against = twin only);
     on a synthetic year every candidate trade is its twin's trade on the same day (subset)
  c. pc_nightly: trading hours, off switch, budget 0, chunked + cached == one full run, partial "p" then resume, nothing new,
     a new day recomputes its LEAD neighbours, tonight's cap, old verdict kept while updating, of_cands' files untouched, never raises
  d. tiny <= 160 bytes with the biggest numbers (and with "p")
  e. pc_report: "k" rides the core inside "ods", is the FIRST thing _fit_core drops, put back last; a fat file never rides;
     tickrec.autopilot calls it with the 02:00 ET margin
  f. node: ofkCell parses the cells; ofcModel shows the continuation rows (alone or after the of_cands rows)
    python -X utf8 -m tests.test_of_cont
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import types
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
ET = ZoneInfo("America/New_York")
RES: list = []

import numpy as np  # noqa: E402

from engine import of_candidates as C  # noqa: E402
from engine import of_cont as O  # noqa: E402
from engine import of_cont_night as N  # noqa: E402
from tests.test_of_cands import Clock, write_days  # noqa: E402


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(info)[:400]}"))


def sess(path, delta, lv=None, date="2026-03-03"):
    """A session dict (engine/of_candidates.sessions shape) from a list of closes: each bar opens at the previous close and
    spans it +- 1 point; delta per bar as given (a number = every bar)."""
    n = len(path)
    c = np.array(path, float)
    o = np.concatenate([[c[0]], c[:-1]])
    h, l = np.maximum(o, c) + 1, np.minimum(o, c) - 1
    D = np.array(delta if isinstance(delta, (list, tuple, np.ndarray)) else [delta] * n, float)
    hm = np.array([((9 * 60 + 30 + 5 * i) // 60) * 100 + (9 * 60 + 30 + 5 * i) % 60 for i in range(n)])
    return {"o": o, "h": h, "l": l, "c": c, "vol": np.full(n, 1000.0), "delta": D, "b20": np.zeros(n), "date": date, "hm": hm,
            "rh": float(h.max()), "rl": float(l.min()), "lv": lv or {"onh": None, "onl": None, "pdh": None, "pdl": None}}


def main() -> int:
    # ---- a. frozen
    sha = hashlib.sha256(open(os.path.join(ROOT, "engine", "of_cont.py"), "rb").read().replace(b"\r\n", b"\n")).hexdigest()
    check("a. engine/of_cont.py sha256 == of_cont_night.FROZEN_SHA (a rule change = a new pre-registration)", sha == N.FROZEN_SHA and N.frozen_ok(), sha)
    keep_root = N.ROOT
    with tempfile.TemporaryDirectory() as tr:
        os.makedirs(os.path.join(tr, "engine"))
        src = open(os.path.join(ROOT, "engine", "of_cont.py"), "rb").read().replace(b"\r\n", b"\n")
        open(os.path.join(tr, "engine", "of_cont.py"), "wb").write(src.replace(b"\n", b"\r\n"))
        try:
            N.ROOT = tr
            crlf = N.frozen_ok()
            open(os.path.join(tr, "engine", "of_cont.py"), "wb").write(src.replace(b"CAP 80", b"CAP 90", 1))
            edited = N.frozen_ok()
        finally:
            N.ROOT = keep_root
    check("a. a Windows (CRLF) checkout of the same file still matches; an edited one does not", crlf and not edited, (crlf, edited))
    check("a. the pack is 6 candidates + 6 twins, mechanics = the frozen of_candidates (cost, tick, sample)",
          len(O.CANDS) == 6 and len(set(O.NAMES)) == 12 and O.SAMPLE == C.SAMPLE and O.C.COST == C.COST == 2.9)

    # ---- b. rules on hand-built sessions
    n = 78
    flat = [100 + (i % 2) * 3 for i in range(12)]                       # IB 99..104
    up = flat + [110] + [110 + 0.5 * i for i in range(1, n - 12)]       # bar 12 closes above the IB
    dl = [10] * 12 + [500] + [5] * (n - 13)
    d1 = O.day(sess(up, dl))
    check("b. IB: a close above the IB on the day's biggest buying -> long next open, stop 1 tick under the breakout bar; twin too",
          d1["IB"] and d1["IP"] and d1["IB"]["dir"] == 1 and d1["IB"]["stop"] == 103 - 1 - 0.25 and d1["IB"]["entry"] == 110
          and d1["IB"]["usd"] == d1["IP"]["usd"], (d1["IB"], d1["IP"]))
    d2 = O.day(sess(up, [10] * 12 + [-500] + [5] * (n - 13)))
    check("b. IB: the same break on SELLING (flow against) -> no candidate, twin still trades", d2["IB"] is None and d2["IP"], d2["IB"])
    lv = {"onh": 105.5, "onl": 80.0, "pdh": None, "pdl": None}
    sg = [100] * 3 + [104, 108] + [108 + 0.5 * i for i in range(1, n - 4)]
    d3 = O.day(sess(sg, 20, lv))
    d4 = O.day(sess(sg, -20, lv))
    check("b. SG: first trade through ONH, close beyond within 3 bars, buyers pushing -> long (sweep-and-GO); sellers -> twin only",
          d3["SG"] and d3["SG"]["dir"] == 1 and d3["SP"] and d4["SG"] is None and d4["SP"], (d3["SG"], d4["SG"], d4["SP"]))
    drive = [100 + 10 * i for i in range(1, 7)]                          # 09:30-09:55 up 60 pts (prior range 200: >= 0.15 x)
    od = drive + [158, 165] + [165 + 0.5 * i for i in range(1, n - 7)]    # 10:00 pullback bar, 10:05 resumption close > prior high
    lv2 = {"onh": None, "onl": None, "pdh": 300.0, "pdl": 100.0}
    d5 = O.day(sess(od, [50] * 6 + [-10, 30] + [5] * (n - 8), lv2))
    d6 = O.day(sess(od, [50] * 6 + [-400, 30] + [5] * (n - 8), lv2))
    check("b. OD: drive + weak counter flow in the pullback -> long at the resumption; heavy selling in the pullback -> twin only",
          d5["OD"] and d5["OD"]["dir"] == 1 and d5["OP"] and d6["OD"] is None and d6["OP"], (d5["OD"], d6["OD"]))
    td = [100 + 2 * i for i in range(n)]
    d7 = O.day(sess(td, [10 if i % 3 else -5 for i in range(n)]))
    d8 = O.day(sess(td, [10 if i % 2 else -15 for i in range(n)]))
    check("b. TD: noon close at the top, CVD up and >= 18 of 30 bars buying -> long 12:00; buying on half the bars only -> twin only",
          d7["TD"] and d7["TD"]["entry"] == td[29] and d8["TD"] is None and d8["TP"], (d7["TD"], d8["TD"]))
    check("b. AC: 13:55 close at the top beyond the 11:55 close, CVD + afternoon CVD up -> long 14:00",
          d7["AC"] and d7["AC"]["entry"] == td[53] and d7["AP"], d7["AC"])
    vw = [100 + 3 * i for i in range(14)] + [125] + [126 + i for i in range(n - 15)]   # bar 14 (10:40) dips through VWAP, closes above
    s9 = sess(vw, 10)
    j = 14
    s9["l"][j] = 110.0
    d9 = O.day(s9)
    s10 = sess(vw, 10)
    s10["l"][j], s10["delta"][j] = 110.0, -10
    d10 = O.day(s10)
    check("b. VW: 12 closes above VWAP, a 10:40 bar tags VWAP and closes above with buying -> long; with selling -> twin only",
          d9["VW"] and d9["VW"]["dir"] == 1 and d10["VW"] is None and d10["VP"], (d9["VW"], d10["VW"], d10["VP"]))
    check("b. a short session / missing bars -> nothing, never raises", all(v is None for v in O.day(sess([100] * 40, 0)).values()))

    sat = dt.datetime(2026, 5, 9, 20, 0, tzinfo=ET).timestamp()            # a Saturday evening
    with tempfile.TemporaryDirectory() as td:
        dd = os.path.join(td, "logs", "datapipe", "days")
        days = write_days(dd, "2026-01-04", "2026-04-30", skip=("2026-02-11",))
        days += write_days(dd, "2026-10-04", "2026-10-16", seed=9)            # inside the 53-day sample: never out-of-sample
        full = N.run(dd)
        B = C.load_bars(dd)
        per = {s["date"]: O.day(s) for s in C.sessions(B)}
        sub = all(e[k] is None or e[k] == {**e[O.TWIN[k]], "c": k} for e in per.values() for k in O.CANDS)
        nc = {k: sum(1 for e in per.values() if e[k]) for k in O.NAMES}
        check("b. on a synthetic year every candidate trade == its twin's trade that day (subset); every rule fires",
              sub and all(nc[k] > 0 for k in O.NAMES) and all(nc[k] <= nc[O.TWIN[k]] for k in O.CANDS), nc)
        check("b. verdicts: in-sample days never count (oos sessions < sessions), twin + flow-against + placebo reported",
              full["oos_sessions"] < full["sessions"] and all(set(("oos", "twin", "against", "placebo_p", "beats_twin", "verdict")) <= set(full[k])
                                                               for k in O.CANDS), {k: full[k]["verdict"] for k in O.CANDS})

        # ---- c. pc_nightly
        mon = dt.datetime(2026, 5, 11, 10, 0, tzinfo=ET).timestamp()
        check("c. refuses trading hours (Mon 10:00 ET)", N.pc_nightly(td, now=mon) == {"ran": False, "why": "trading hours"})
        os.environ["LE_OFCONT"] = "0"
        try:
            check("c. LE_OFCONT=0 = off", N.pc_nightly(td, now=sat) == {"ran": False, "why": "off"})
        finally:
            os.environ.pop("LE_OFCONT", None)
        od = os.path.join(td, "logs", "orderflow")
        tp = os.path.join(od, "ofcont_tiny.json")
        keep_sha = N.FROZEN_SHA
        N.FROZEN_SHA = "0" * 64
        try:
            rx = N.pc_nightly(td, now=sat)
        finally:
            N.FROZEN_SHA = keep_sha
        check("a. a changed engine/of_cont.py (sha256 differs) -> refused, nothing written", rx.get("ran") is False and "sha256" in rx.get("why", "")
              and not os.path.exists(od), rx)
        r0 = N.pc_nightly(td, now=sat, budget_s=0)
        check("c. no time left (budget 0) -> nothing run, nothing written", r0.get("ran") is False and not os.path.exists(tp), r0)
        keep_chunk, keep_time = N.CHUNK, N.time
        N.CHUNK = 7
        try:
            N.time = types.SimpleNamespace(time=Clock(1.0).time)
            r1 = N.pc_nightly(td, now=sat, budget_s=6)
            ti = json.load(open(tp))
            check("c. a tight budget stops part-way: partial, tiny 'p' [done, total], no verdict yet", r1.get("partial") and ti.get("p")
                  and ti["p"][1] == len(days) and 0 < ti["p"][0] < len(days) and "IB" not in ti, (r1, ti))
            k = 1
            while r1.get("partial") and k < 60:
                r1 = N.pc_nightly(td, now=sat, budget_s=6)
                k += 1
            check(f"c. it resumes where it stopped and completes ({k} kicks)", r1.get("ran") and not r1.get("partial") and k > 2, r1)
            N.time = keep_time
            res = json.load(open(os.path.join(od, "ofcont_result.json")))
            same = all(res[c][x] == json.loads(json.dumps(full[c][x])) for c in O.CANDS for x in ("all", "oos", "halves", "twin", "against", "verdict", "placebo_p"))
            check("c. chunked + cached run == one full run (every candidate: all, oos, halves, twin, flow-against, verdict, placebo)", same,
                  [(c, res[c]["oos"], full[c]["oos"]) for c in O.CANDS if res[c]["oos"] != full[c]["oos"]][:2])
            ti = json.load(open(tp))
            check("c. tiny: 6 cells, sessions, <= 160 bytes, no 'p'", all(isinstance(ti.get(c), str) for c in O.CANDS) and ti.get("s") == res["sessions"]
                  and len(json.dumps(ti, separators=(",", ":"))) <= N.TINY_MAX and "p" not in ti, ti)
            check("c. only its own files under logs/orderflow (of_cands' cache / tiny untouched)",
                  sorted(os.listdir(od)) == sorted(N.FILES), os.listdir(od))
            r2 = N.pc_nightly(td, now=sat + 60)
            check("c. nothing new -> no run", r2 == {"ran": False, "why": "nothing new"}, r2)
            write_days(dd, "2026-05-01", "2026-05-01", seed=5)               # a new day (Friday)
            r3 = N.pc_nightly(td, now=sat + 120)
            check("c. a new day file -> recomputed with the LEAD files after it", r3.get("ran") and r3.get("computed") == 1 + N.LEAD, r3)
            write_days(dd, "2026-01-04", "2026-04-30", seed=77, only=("2026-03-03",))
            os.utime(os.path.join(dd, "2026-03-03", "of", "NQ_bars5m.csv.gz"), (sat + 999, sat + 999))
            r4 = N.pc_nightly(td, now=sat + 180)
            full2 = N.run(dd)
            res2 = json.load(open(os.path.join(od, "ofcont_result.json")))
            check("c. a changed day recomputes it + its next files only, and still == a full run", r4.get("computed") == 1 + N.LEAD
                  and all(res2[c]["oos"] == json.loads(json.dumps(full2[c]["oos"])) for c in O.CANDS), r4)
            sp = os.path.join(od, "ofcont_state.json")
            st = json.load(open(sp))
            json.dump({**st, "spent": N.NIGHT_S, "complete": False}, open(sp, "w"))
            r5 = N.pc_nightly(td, now=sat + 240)
            check("c. tonight's cap used -> waits for tomorrow night", r5.get("why", "").startswith("tonight's budget"), r5)
            json.dump({**st, "spent": 0}, open(sp, "w"))
            write_days(dd, "2026-01-04", "2026-04-30", seed=78, only=("2026-01-06",))
            os.utime(os.path.join(dd, "2026-01-06", "of", "NQ_bars5m.csv.gz"), (sat + 1999, sat + 1999))
            N.CHUNK = 1
            N.time = types.SimpleNamespace(time=Clock(10.0).time)
            N.pc_nightly(td, now=sat + 300, budget_s=6)
            ti2 = json.load(open(tp))
            check("c. while it updates, the earlier verdict stays on the phone, marked 'p', still <= 160 bytes",
                  isinstance(ti2.get("IB"), str) and ti2.get("p") and len(json.dumps(ti2, separators=(",", ":"))) <= N.TINY_MAX, ti2)
            json.dump({"v": 1, "rules": "junk", "days": [1], "sig": 5}, open(os.path.join(od, "ofcont_cache.json"), "w"))
            N.time, N.CHUNK = keep_time, 7
            r6 = N.pc_nightly(td, now=sat + 400, budget_s=60)
            check("c. a damaged cache is rebuilt from scratch (no raise)", r6.get("ran") and not r6.get("error"), r6)
        finally:
            N.CHUNK, N.time = keep_chunk, keep_time
        check("c. never raises (a file where the days folder should be)", isinstance(N.pc_nightly(td, now=sat, days_dir=tp), dict))

    # ---- d. tiny size
    big = {"sessions": 9999, "last": "2026-12-31"}
    for c in O.CANDS:
        big[c] = {"verdict": "fail", "beats_twin": True, "oos": {"n": 9999, "pf": 99.99, "net": -123456},
                  "halves": {"h1_2026": {"n": 99, "net": -1}, "h2_2026": {"n": 99, "net": 1}}}
    tb = N.tiny(big, 1796600000)
    part = N.fit({**tb, "p": [9999, 9999]})
    check("d. tiny <= 160 bytes with the biggest numbers (and with 'p'): keys, then PF, then the last cells go",
          len(json.dumps(tb, separators=(",", ":"))) <= 160 and len(json.dumps(part, separators=(",", ":"))) <= 160 and "p" in part
          and "IB" in tb, (len(json.dumps(tb, separators=(",", ":"))), tb, part))
    norm = {"sessions": 263, "last": "2026-12-07"}
    for c in O.CANDS:
        norm[c] = {"verdict": "fail", "beats_twin": False, "oos": {"n": 96, "pf": 1.22, "net": 1973},
                   "halves": {"h1_2026": {"n": 40, "net": 5}, "h2_2026": {"n": 50, "net": -5}}}
    tn = N.tiny(norm, 1796600000)
    check("d. a normal year keeps every cell whole ('F96 1.22 1973 +-n') + the session count",
          all(tn.get(c) == "F96 1.22 1973 +-n" for c in O.CANDS) and tn.get("s") == 263, tn)

    # ---- e. pc_report + tickrec wiring
    import pc_report as PR
    ods = {"v": "W", "sd": 300, "s": 230, "n": 12, "pf": 1.4, "net": 900, "pm": 80, "dd": -700, "fn": 2, "fnet": 50, "l": "2026-12-04", "t": 1}
    ofc = {"v": 1, "t": 1796600000, "s": 230, "LF": ["F", 62, 1.1, -340, "+-"]}
    ofk = {**tn, "junk": "x"}
    want_k = {k: v for k, v in ofk.items() if k != "junk"}
    out = PR.full({"t": 1796600000, "ods": ods, "ofc": ofc, "ofk": ofk})
    core, ext = PR.split(json.loads(json.dumps(out)))
    check("e. the verdict rides the CORE inside 'ods' as 'k' next to 'c' (unknown keys dropped), drive-stack keys kept",
          (core.get("ods") or {}).get("k") == want_k and core["ods"].get("c") == ofc and all(core["ods"].get(k) == ods[k] for k in ods), core.get("ods"))
    only = PR.full({"t": 1796600000, "ofk": ofk})
    fatk = PR.full({"t": 1796600000, "ofk": {"IB": "x" * 400}})
    check("e. alone -> 'ods' = {'k': ...}; a damaged / fat file never rides", only.get("ods") == {"k": want_k} and "ods" not in fatk, (only.get("ods"), fatk.get("ods")))
    fat = {"v": 1, "kind": "le-live", "t": 1, "ods": {**ods, "c": ofc, "k": want_k}, "wb": {"x": 1}, "pc": {"running": True}}
    fit = PR._fit_core(json.loads(json.dumps(fat)), PR._size(fat) - 20)
    check("e. _fit_core drops ods.k FIRST (ods.c, wb, the drive-stack line kept)", "k" not in fit.get("ods", {}) and fit["ods"].get("c") == ofc
          and "wb" in fit and fit["ods"].get("v") == "W", fit.get("ods"))
    acc = {"rows": ["z" * 60 for _ in range(20)]}
    fat3 = {"v": 1, "kind": "le-live", "t": 1, "ods": {**ods, "c": ofc, "k": want_k}, "accounts": acc, "pc": {"running": True}}
    lim = PR._size(fat3) - PR._size(acc) + 40
    fit3 = PR._fit_core(json.loads(json.dumps(fat3)), lim)
    check("e. room left by the accounts cut: drive-stack line + 'c' + 'k' all back, never over the size",
          fit3.get("ods") == {**ods, "c": ofc, "k": want_k} and PR._size(fit3) <= lim, (PR._size(fit3), lim))
    lim4 = PR._size(fat3) - PR._size(acc) - PR._size(want_k) + 30
    fit4 = PR._fit_core(json.loads(json.dumps(fat3)), lim4)
    check("e. ... and only what fits: 'c' back before 'k' (k was cut first, it comes back last)", fit4.get("ods") == {**ods, "c": ofc}
          and PR._size(fit4) <= lim4, (PR._size(fit4), lim4, fit4.get("ods")))
    tsrc = open(os.path.join(ROOT, "engine", "tickrec.py"), encoding="utf-8").read()
    check("e. tickrec.autopilot runs of_cont_night.pc_nightly with a budget ending 15 min before 02:00 ET, reports 'of_cont'",
          "of_cont_night.pc_nightly(_base(), budget_s=max(0.0, min(of_cont_night.KICK_S, left_now - 900)))" in tsrc and '"of_cont": of_ct' in tsrc)
    psrc = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    check("e. pc_report reads the tiny as plain JSON (no engine import of the pack)", "ofcont_tiny.json" in psrc and "import of_cont" not in psrc and "of_cont_night import" not in psrc)

    # ---- f. node: the phone rows
    js = os.path.join(ROOT, "tools", "web_public", "nq", "orderflow.js")
    drv = r"""
import * as O from '%s';
const now = 1796600000, k = %s;
const out = { cells: ['F96 1.22 1973 +-y', 'W0 - 0 ..n', 'F123 -12345 .-n', 'bad', null].map(O.ofkCell),
  alone: O.ofcModel({ ods: { k } }, now), both: O.ofcModel({ ods: { c: { v: 1, t: now, s: 230, LF: ['F', 62, 1.1, -340, '+-'] }, k } }, now),
  none: O.ofcModel({ ods: { v: 'W' } }, now) };
console.log(JSON.stringify(out));
""" % ("file://" + js, json.dumps({**want_k, "IB": "P40 1.5 900 ++y"}))
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "drv.mjs")
        open(p, "w").write(drv)
        r = subprocess.run(["node", p], capture_output=True, text=True, timeout=60)
    try:
        o = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        check("f. node ran", False, r.stderr[-400:])
        o = None
    if o:
        cl = o["cells"]
        check("f. ofkCell: whole cell, no-trades cell, PF cut for size, junk -> null",
              cl[0] == {"v": "F", "n": 96, "pf": 1.22, "net": 1973, "hv": "+-", "twin": True} and cl[1]["pf"] is None and cl[1]["n"] == 0
              and cl[2]["net"] == -12345 and cl[2]["pf"] is None and cl[3] is None and cl[4] is None, cl)
        a = o["alone"]
        check("f. continuation rows alone: 6 rows, PASS gold ('paper forward test is next'), 'beats price alone' / 'no better', $ per micro",
              [x["k"] for x in a["rows"]] == list(O.CANDS) and a["rows"][0]["word"] == "PASS" and a["level"] == "warn"
              and "beats price alone" in a["rows"][0]["nums"] and "no better than price alone" in a["rows"][1]["nums"]
              and any("per micro" in x for x in a["rows"][1]["nums"]) and "nothing live" in a["big"] and a["chip"].startswith("263 sessions"), a)
        check("f. with of_cands' rows: theirs first, then the 6 continuation rows; nothing posted -> still pending",
              [x["k"] for x in o["both"]["rows"]] == ["LF"] + list(O.CANDS) and o["none"]["pending"], [x["k"] for x in o["both"]["rows"]])
    # ---- g. safety
    import ast
    bad = []
    for f in ("of_cont.py", "of_cont_night.py"):
        tree = ast.parse(open(os.path.join(ROOT, "engine", f), encoding="utf-8").read())
        mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module} | \
               {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        bad += [f"{f}:{m}" for m in mods if any(x in m for x in ("ninjatrader", "live", "tradovate", "account", "arm", "order", "server", "control"))]
    users = [f for f in ("server.py", os.path.join("engine", "live.py"), os.path.join("engine", "lit_live.py"), os.path.join("engine", "ninjatrader.py"))
             if os.path.exists(os.path.join(ROOT, f)) and "of_cont" in open(os.path.join(ROOT, f), encoding="utf-8").read()]
    check("g. safety: of_cont / of_cont_night import nothing that can trade; the bot never imports them", not bad and not users, (bad, users))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
