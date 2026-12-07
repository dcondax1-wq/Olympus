"""day-ofstrat 2026-12-07: the PC's nightly ORDER-FLOW STRATEGY TEST (engine/of_cands.py): the 3 pre-registered of2 candidates
(engine/of_candidates.py, byte-identical to research/handoff/2026-12-07/of2/of_candidates.py) + TRIDENT (engine/of_strat.py),
its <= 200-byte verdict in the status core ("ods" -> "c"), the phone card (nq/orderflow.js ofcModel). Synthetic summary days in a
temp folder only; no network, nothing written in the repo, nothing that can trade.
  a. the frozen file: sha256 = FROZEN_SHA (= the of2 copy when this checkout has it)
  b. the verdicts from the per-session cache == the frozen code's own run() on the same days (LF / DF / HC, all + oos + halves)
  c. pc_nightly: refuses trading hours, off switch, chunked + cached == one full run; a tight budget stops and resumes (partial
     tiny "p"), nothing new = no run, a new / changed day recomputes only its neighbours, tonight's cap, no time = nothing touched,
     an earlier verdict stays on the phone while it updates; holes = weekdays without a session
  d. tiny <= 200 bytes even with the biggest numbers
  e. pc_report: "c" rides the CORE inside "ods" and is the FIRST thing _fit_core drops (wb, ods kept); tickrec.autopilot calls it
  f. node: the phone card ofcModel (pending "Runs tonight on the PC's full tick year", rows, partial, all-fail red)
    python -X utf8 -m tests.test_of_cands
"""
from __future__ import annotations

import datetime as dt
import gzip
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
from engine import of_cands as K  # noqa: E402
from engine import of_strat as T  # noqa: E402


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(info)[:400]}"))


def write_days(base: str, first: str, last: str, seed: int = 3, skip=(), only=None) -> list:
    """Random-walk 5m summary days (t o h l c vol buy sell b20) for every calendar day first..last (Sat none, Sun from 18:00)."""
    rng = np.random.default_rng(seed)
    d, end, px, out = dt.date.fromisoformat(first), dt.date.fromisoformat(last), 20000.0, []
    while d <= end:
        ds = d.isoformat()
        if d.weekday() == 5 or ds in skip:
            d += dt.timedelta(days=1)
            continue
        rows = ["t,o,h,l,c,vol,buy,sell,unk,n,b10,b20,b50,bth"]
        t = dt.datetime(d.year, d.month, d.day, 18 if d.weekday() == 6 else 0, 0, tzinfo=ET)
        while t.date() == d:
            r = float(np.round(rng.normal(0, 5) / 0.25) * 0.25)
            o, c = px, px + r
            h = max(o, c) + float(np.round(abs(rng.normal(0, 3)) / 0.25) * 0.25)
            lo = min(o, c) - float(np.round(abs(rng.normal(0, 3)) / 0.25) * 0.25)
            vol = int(rng.integers(200, 2000))
            dl = int(np.clip(r * 40 + rng.normal(0, 150), -vol, vol))
            buy = (vol + dl) // 2
            b20 = int(rng.choice([1, -1]) * rng.integers(200, 320)) if rng.random() < 0.03 else int(rng.integers(-60, 60))
            rows.append(f"{int(t.timestamp())},{o},{h},{lo},{c},{vol},{buy},{vol - buy},0,50,0,{b20},0,")
            px = c
            t += dt.timedelta(minutes=5)
        if only is None or ds in only:
            p = os.path.join(base, ds, "of")
            os.makedirs(p, exist_ok=True)
            with gzip.open(os.path.join(p, "NQ_bars5m.csv.gz"), "wt") as fh:
                fh.write("\n".join(rows) + "\n")
            out.append(ds)
        d += dt.timedelta(days=1)
    return out


def vix_csv(path: str):
    with open(path, "w") as fh:
        fh.write("date,open,high,low,close\n")
        d = dt.date(2025, 12, 1)
        while d <= dt.date(2026, 12, 31):
            if d.weekday() < 5:
                fh.write(f"{d.isoformat()},1,1,1,{18 + (d.toordinal() % 7)}\n")
            d += dt.timedelta(days=1)


def same_cands(a: dict, b: dict) -> list:
    bad = []
    for nm in ("LF", "DF", "HC", "HP"):
        for k in ("all", "verdict", "oos", "halves"):
            if a.get(nm, {}).get(k) != b.get(nm, {}).get(k):
                bad.append((nm, k, a.get(nm, {}).get(k), b.get(nm, {}).get(k)))
    return bad


class Clock:
    def __init__(self, step=1.0):
        self.t, self.step = 1_000_000.0, step

    def time(self):
        self.t += self.step
        return self.t


def main() -> int:
    # ---- a. frozen file
    src = os.path.join(ROOT, "engine", "of_candidates.py")
    sha = hashlib.sha256(open(src, "rb").read()).hexdigest()
    ref = os.path.join(ROOT, "research", "handoff", "2026-12-07", "of2", "of_candidates.py")
    ref_sha = hashlib.sha256(open(ref, "rb").read()).hexdigest() if os.path.exists(ref) else sha
    check("a. engine/of_candidates.py is byte-identical to the pre-registered of2 file (sha256 frozen)", sha == K.FROZEN_SHA == ref_sha, (sha, ref_sha))

    sat = dt.datetime(2026, 5, 9, 20, 0, tzinfo=ET).timestamp()            # a Saturday evening
    with tempfile.TemporaryDirectory() as td:
        dd = os.path.join(td, "logs", "datapipe", "days")
        days = write_days(dd, "2026-01-04", "2026-04-30", skip=("2026-02-11",))
        days += write_days(dd, "2026-10-04", "2026-10-16", seed=9)            # inside the 53-day sample: never out-of-sample
        os.makedirs(os.path.join(td, "data"))
        vix_csv(os.path.join(td, "data", "VIX_1d.csv"))

        # ---- b. cache verdicts == frozen run
        fr = C.run(dd)
        mine = K.run(dd, os.path.join(td, "data", "VIX_1d.csv"))
        bad = same_cands(fr, mine)
        check("b. LF / DF / HC / HP from the per-session entries == the frozen of_candidates.run (all, verdict, oos, halves)", not bad, bad)
        check("b. the synthetic year makes the verdicts real (>= 30 out-of-sample trades for LF and HC)",
              mine["LF"]["oos"]["n"] >= 30 and mine["HC"]["oos"]["n"] >= 30 and mine["DF"]["oos"]["n"] > 0,
              {k: mine[k]["oos"]["n"] for k in ("LF", "DF", "HC")})
        hs = K.holes({d: {"ses": 1} for d in ("2026-02-09", "2026-02-10", "2026-02-12", "2026-02-16")})
        check("b. holes = weekdays with no session between the first and the last (02-11, 02-13; weekend not)", hs == ["2026-02-11", "2026-02-13"]
              and mine["holes"]["n"] > 0, (hs, mine["holes"]["n"]))
        check("b. TRIDENT evaluated on the same sessions (pick half Jan-Jun present)", mine["S"]["windows"].get("pick", 0) > 50, mine["S"].get("windows"))

        # ---- c. pc_nightly
        mon = dt.datetime(2026, 5, 11, 10, 0, tzinfo=ET).timestamp()
        check("c. refuses trading hours (Mon 10:00 ET)", K.pc_nightly(td, now=mon) == {"ran": False, "why": "trading hours"})
        os.environ["LE_OFCANDS"] = "0"
        try:
            check("c. LE_OFCANDS=0 = off", K.pc_nightly(td, now=sat) == {"ran": False, "why": "off"})
        finally:
            os.environ.pop("LE_OFCANDS", None)
        od = os.path.join(td, "logs", "orderflow")
        tp = os.path.join(od, "ofcands_tiny.json")
        r0 = K.pc_nightly(td, now=sat, budget_s=0)
        check("c. no time left (budget 0) -> nothing run, nothing written", r0.get("ran") is False and not os.path.exists(tp), r0)
        keep_chunk, keep_time = K.CHUNK, K.time
        K.CHUNK = 7
        try:
            K.time = types.SimpleNamespace(time=Clock(1.0).time)
            r1 = K.pc_nightly(td, now=sat, budget_s=6)
            ti = json.load(open(tp))
            check("c. a tight budget stops part-way: partial, tiny 'p' [done, total], no verdict yet", r1.get("partial") and ti.get("p")
                  and ti["p"][1] == len(days) and 0 < ti["p"][0] < len(days) and "S" not in ti, (r1, ti))
            n = 1
            while r1.get("partial") and n < 40:
                r1 = K.pc_nightly(td, now=sat, budget_s=6)
                n += 1
            check(f"c. it resumes where it stopped and completes ({n} kicks)", r1.get("ran") and not r1.get("partial") and n > 2, r1)
            K.time = keep_time
            res = json.load(open(os.path.join(od, "ofcands_result.json")))
            check("c. chunked + cached run == one full run (the candidates)", not same_cands(res, mine), same_cands(res, mine))
            check("c. chunked + cached run == one full run (TRIDENT, every variant x window)", res["S"] == json.loads(json.dumps(mine["S"])),
                  (res["S"].get("variants", {}).get("A"), mine["S"].get("variants", {}).get("A")))
            ti = json.load(open(tp))
            check("c. tiny: LF / DF / HC / S lists, sessions, last day, holes, <= 200 bytes", all(isinstance(ti.get(k), list) for k in ("LF", "DF", "HC", "S"))
                  and ti["s"] == res["sessions"] and len(json.dumps(ti, separators=(",", ":"))) <= 200 and "p" not in ti, ti)
            r2 = K.pc_nightly(td, now=sat + 60)
            check("c. nothing new -> no run", r2 == {"ran": False, "why": "nothing new"}, r2)
            write_days(dd, "2026-05-01", "2026-05-01", seed=5)               # a new day (Friday)
            r3 = K.pc_nightly(td, now=sat + 120)
            check("c. a new day file -> recomputed with the LEAD files after it (their prior day / overnight changed)", r3.get("ran")
                  and r3.get("computed") == 1 + K.LEAD, r3)
            write_days(dd, "2026-01-04", "2026-04-30", seed=77, only=("2026-03-03",))   # an earlier day rebuilt (a backfill)
            os.utime(os.path.join(dd, "2026-03-03", "of", "NQ_bars5m.csv.gz"), (sat + 999, sat + 999))
            r4 = K.pc_nightly(td, now=sat + 180)
            full2 = K.run(dd, os.path.join(td, "data", "VIX_1d.csv"))
            res2 = json.load(open(os.path.join(od, "ofcands_result.json")))
            check("c. a changed day recomputes it + its next files only, and still == a full run", r4.get("computed") == 1 + K.LEAD
                  and not same_cands(res2, full2) and res2["S"] == json.loads(json.dumps(full2["S"])), (r4, same_cands(res2, full2)))
            write_days(dd, "2026-01-04", "2026-04-30", seed=79, only=("2026-03-31",))   # changed again: a stop right after it
            os.utime(os.path.join(dd, "2026-03-31", "of", "NQ_bars5m.csv.gz"), (sat + 2999, sat + 2999))
            K.CHUNK = 1
            K.time = types.SimpleNamespace(time=Clock(3.0).time)
            rp = K.pc_nightly(td, now=sat + 200, budget_s=5.5)              # computes 2026-03-31 only, then stops
            K.time, K.CHUNK = keep_time, 7
            rq = K.pc_nightly(td, now=sat + 210)
            full3 = K.run(dd, os.path.join(td, "data", "VIX_1d.csv"))
            res3 = json.load(open(os.path.join(od, "ofcands_result.json")))
            check("c. a stop part-way keeps the changed day's neighbours 'to do': the next kick finishes them (== a full run)",
                  rp.get("partial") and rp.get("done") == 1 and rq.get("computed") == K.LEAD and not same_cands(res3, full3)
                  and res3["S"] == json.loads(json.dumps(full3["S"])), (rp, rq))
            sp = os.path.join(od, "ofcands_state.json")
            st = json.load(open(sp))
            json.dump({**st, "spent": K.NIGHT_S, "complete": False}, open(sp, "w"))
            r5 = K.pc_nightly(td, now=sat + 240)
            check("c. tonight's cap used -> waits for tomorrow night", r5.get("why", "").startswith("tonight's budget"), r5)
            json.dump({**st, "spent": 0}, open(sp, "w"))
            write_days(dd, "2026-01-04", "2026-04-30", seed=78, only=("2026-01-06",))
            os.utime(os.path.join(dd, "2026-01-06", "of", "NQ_bars5m.csv.gz"), (sat + 1999, sat + 1999))
            K.time = types.SimpleNamespace(time=Clock(10.0).time)
            K.pc_nightly(td, now=sat + 300, budget_s=6)
            ti2 = json.load(open(tp))
            check("c. while it updates, the earlier verdict stays on the phone, marked 'p'", isinstance(ti2.get("S"), list) and ti2.get("p"), ti2)
        finally:
            K.CHUNK, K.time = keep_chunk, keep_time
        check("c. never raises (a file where the days folder should be)", isinstance(K.pc_nightly(td, now=sat, days_dir=tp), dict))

    # ---- d. tiny size
    big = {"sessions": 9999, "last": "2026-12-31", "holes": {"n": 999}}
    for nm in ("LF", "DF", "HC"):
        big[nm] = {"verdict": "fail", "oos": {"n": 9999, "pf": 99.99, "net": -123456}, "halves": {"h1_2026": {"n": 99, "net": -1}, "h2_2026": {"n": 99, "net": 1}}}
    big["S"] = {"verdict": "pass", "pick": "AB", "variants": {"AB": {"clean": {"n": 9999, "pf": 99.99, "net": -123456}, "pick": {"n": 9, "net": 1},
                                                                    "check": {"n": 9, "net": -1}}}}
    tb = K.tiny(big, 1796600000)
    part = K.fit({**tb, "p": [9999, 9999]})
    check("d. tiny <= 200 bytes with the biggest numbers (and with 'p'): least useful keys dropped first",
          len(json.dumps(tb, separators=(",", ":"))) <= 200 and len(json.dumps(part, separators=(",", ":"))) <= 200
          and all(k in part for k in ("LF", "DF", "HC", "S", "p")), (len(json.dumps(tb)), part))

    # ---- e. pc_report + tickrec wiring
    import pc_report as PR
    ods = {"v": "W", "sd": 300, "s": 230, "n": 12, "pf": 1.4, "net": 900, "pm": 80, "dd": -700, "fn": 2, "fnet": 50, "l": "2026-12-04", "t": 1}
    ofc = {"v": 1, "t": 1796600000, "s": 230, "l": "2026-12-04", "h": 9, "LF": ["F", 62, 1.1, -340, "+-"], "DF": ["W", 21, 1.4, 210, "+."],
           "HC": ["F", 180, 1.6, 900, "++"], "S": ["W", 14, 1.5, 820, "+.", "A"], "junk": "x"}
    out = PR.full({"t": 1796600000, "ods": ods, "ofc": ofc})
    core, ext = PR.split(json.loads(json.dumps(out)))
    want_c = {k: v for k, v in ofc.items() if k != "junk"}
    check("e. the verdict rides the CORE inside 'ods' as 'c' (no new key; unknown keys dropped), drive-stack keys kept",
          (core.get("ods") or {}).get("c") == want_c and all(core["ods"].get(k) == ods[k] for k in ods)
          and not any("ods" in (e.get("x") or {}) for e in ext), core.get("ods"))
    only = PR.full({"t": 1796600000, "ofc": ofc})
    check("e. without a drive-stack line, 'ods' = {'c': ...}", only.get("ods") == {"c": want_c}, only.get("ods"))
    fat = {"v": 1, "kind": "le-live", "t": 1, "ods": {**ods, "c": want_c}, "wb": {"x": 1}, "df": {"x": "y" * 50}, "pc": {"running": True}}
    fit = PR._fit_core(json.loads(json.dumps(fat)), PR._size(fat) - 20)
    check("e. _fit_core drops ods.c FIRST (wb, the drive-stack line and df kept)", "c" not in fit.get("ods", {}) and "wb" in fit
          and fit["ods"].get("v") == "W" and "df" in fit, fit)
    fat2 = {"v": 1, "kind": "le-live", "t": 1, "ods": {"c": want_c}, "wb": {"x": 1}, "pc": {"running": True}}
    fit2 = PR._fit_core(json.loads(json.dumps(fat2)), PR._size(fat2) - 20)
    check("e. an 'ods' left empty goes with it", "ods" not in fit2 and "wb" in fit2, fit2)
    acc = {"rows": ["z" * 60 for _ in range(20)]}                    # the accounts block: cut from every real core post (12-07)
    fat3 = {"v": 1, "kind": "le-live", "t": 1, "ods": {**ods, "c": want_c}, "accounts": acc, "pc": {"running": True}}
    lim = PR._size(fat3) - PR._size(acc) + 40                         # only cutting the accounts block brings it under
    fit3 = PR._fit_core(json.loads(json.dumps(fat3)), lim)
    check("e. the order-flow lines come back into the room the accounts cut left (drive-stack line + 'c'), never over the size",
          "accounts" not in fit3 and fit3.get("ods") == {**ods, "c": want_c} and PR._size(fit3) <= lim, (PR._size(fit3), lim, fit3.get("ods")))
    lim4 = PR._size(fat3) - PR._size(acc) - PR._size(want_c) + 60     # room for the drive-stack line only
    fit4 = PR._fit_core(json.loads(json.dumps(fat3)), lim4)
    check("e. ... and only what fits: the drive-stack line back, 'c' left out", fit4.get("ods") == ods and PR._size(fit4) <= lim4,
          (PR._size(fit4), lim4, fit4.get("ods")))
    fat5 = {"v": 1, "kind": "le-live", "t": 1, "ods": {**ods, "c": want_c}, "wb": {"h": "w" * 40}, "df": {"p": "d" * 40},
            "board": {"lines": ["line " * 8], "lit": {"waiting": "for a sweep"}}, "accounts": acc, "pc": {"running": True}}
    room = PR._size(fat5) - PR._size(acc) - PR._size(want_c) - PR._size(fat5["wb"]) + 30   # room for all but wb and c
    fit5 = PR._fit_core(json.loads(json.dumps(fat5)), room)
    check("e. the refill goes MOST important first: board lines + waiting + df + the drive-stack line back; wb and 'c' (cut first) stay out",
          "accounts" not in fit5 and fit5["board"].get("lines") and fit5["board"]["lit"].get("waiting") and "df" in fit5
          and fit5.get("ods") == ods and "wb" not in fit5 and PR._size(fit5) <= room, (PR._size(fit5), room, list(fit5)))
    tsrc = open(os.path.join(ROOT, "engine", "tickrec.py"), encoding="utf-8").read()
    check("e. tickrec.autopilot runs of_cands.pc_nightly with a budget ending 15 min before 02:00 ET, reports 'of_cands'",
          "of_cands.pc_nightly(_base(), budget_s=max(0.0, min(of_cands.KICK_S, left_now - 900)))" in tsrc
          and "left_now = seconds_left(et if now is not None else dt.datetime.now(ET))" in tsrc and '"of_cands": of_cs' in tsrc)
    check("e. pc_report reads the tiny as plain JSON (no engine import)", "ofcands_tiny.json" in open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read())

    # ---- f. node: the phone card
    js = os.path.join(ROOT, "tools", "web_public", "nq", "orderflow.js")
    drv = r"""
import * as O from '%s';
const now = 1796600000, c = %s;
const out = { none: O.ofcModel(null, now), noc: O.ofcModel({ ods: { v: 'W' } }, now), full: O.ofcModel({ ods: { c } }, now - 0 + 7200),
  part: O.ofcModel({ ods: { c: { v: 1, t: now, p: [40, 313] } } }, now), upd: O.ofcModel({ ods: { c: { ...c, p: [300, 313] } } }, now),
  allno: O.ofcModel({ ods: { c: { ...c, DF: ['F', 9, 0.5, -10, '--'], S: ['F', 30, 0.9, -100, '-+', 'A'] } } }, now),
  pass: O.ofcModel({ ods: { c: { ...c, S: ['P', 44, 1.6, 2400, '++', 'AL'] } } }, now) };
console.log(JSON.stringify(out));
""" % ("file://" + js, json.dumps(want_c))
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
        check("f. nothing posted yet -> 'Runs tonight on the PC's full tick year' (pending)", o["none"]["pending"] and o["none"]["big"] == "Runs tonight on the PC's full tick year"
              and o["noc"]["pending"] and o["none"]["chip"] == "tonight", o["none"])
        fu = o["full"]
        check("f. a verdict: 4 rows (TRIDENT first, its pick named), words FAIL / TOO FEW YET, $ per micro / at $250, halves in words, ran 2 h ago",
              [x["k"] for x in fu["rows"]] == ["S", "DF", "LF", "HC"] and "pick A" in fu["rows"][0]["name"] and fu["rows"][2]["word"] == "FAIL"
              and fu["rows"][0]["word"] == "TOO FEW YET" and any("at $250 a trade" in x for x in fu["rows"][0]["nums"])
              and any("per micro" in x for x in fu["rows"][1]["nums"]) and "Jan-Jun up · Jul-Dec too few" in fu["rows"][1]["nums"]
              and "2 h ago" in fu["note"] and fu["chip"] == "230 sessions to 2026-12-04" and fu["level"] == "warn", fu)
        check("f. running for the first time: 'Running: 40 of 313 days done'", o["part"]["pending"] and o["part"]["big"] == "Running: 40 of 313 days done", o["part"])
        check("f. updating with an old verdict: rows kept + 'Updating now: 300 of 313 days.'", o["upd"]["rows"] and "Updating now: 300 of 313" in o["upd"]["note"], o["upd"])
        check("f. every row FAIL -> 'Nothing passed on the full year', red chip", o["allno"]["big"] == "Nothing passed on the full year"
              and o["allno"]["level"] == "bad" and all(x["kind"] == "no" for x in o["allno"]["rows"]), o["allno"])
        check("f. a PASS is gold (warn), never green, and says paper forward, nothing live", o["pass"]["level"] == "warn"
              and "paper forward test is next, nothing live" in o["pass"]["big"] and o["pass"]["rows"][0]["kind"] == "yes", o["pass"])
    html = open(os.path.join(ROOT, "tools", "web_public", "nq", "orderflow.html"), encoding="utf-8").read()
    check("f. the page has the card: 'Order-flow strategy test (PC, full year)' + ofc ids", "Order-flow strategy test (PC, full year)" in html
          and all(f'id="{i}"' in html for i in ("ofc", "ofcChip", "ofcBig", "ofcNote", "ofcList")))
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
