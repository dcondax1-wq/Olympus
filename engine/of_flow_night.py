"""The PC's nightly ORDER-FLOW FLOW pack test (8 taught footprint setups + HC / DF complete) (day-1215-flow 2026-12-15). READ-ONLY + PAPER: never trades, sizes, arms or routes.

Runs engine/of_flow.py (8 practitioner order-flow / footprint rules (scale-out management) + their price-only twins, pre-registered in
research/day-1215-flow/DESIGN.md; sha256 FROZEN_SHA below) on the PC's own per-day order-flow summaries
(logs/datapipe/days/<day>/of/NQ_bars5m.csv.gz + NQ_fp5m.csv.gz, never the raw ticks), its full tick year. Same machinery and
safety as engine/of_cont_night (of_cands' day_files / quiet hours / atomic writes): each kick at most budget_s (default KICK_S),
at most NIGHT_S per ET night; finished sessions cached in logs/orderflow/offlow_cache.json keyed by each day file's size + time
(a stopped run resumes at the next kick / night); only outside 09:25-16:10 ET on weekdays (its caller engine/tickrec.autopilot
also stops 15 min before 02:00 ET). Own files only: logs/orderflow/offlow_{result,tiny,state,cache}.json. LE_OFFLOW=0 = off.
Never raises. It has no trading path at all: Sim / paper research, OFF for every live account by construction.

The <= TINY_MAX-byte line (offlow_tiny.json) rides the PC's status post as ext block "ofw" (tools/pc_report, leftover room):
 {"v": 1, "s": sessions, "o": out-of-sample sessions, "dp": summary days that carry a depth file (NQ_depth5m: the DOM recorder),
  "HCX" / "DFX" / "AJ" / "AS" / "AK" / "EX" / "VC" / "PB": "<P|F|W><oos trades> <PF> <net $> <halves +-.><y|n beats its twin>"}, e.g.
 "F41 0.92 -310 -+n"; while unfinished: "p": [done, total].

    python -X utf8 -m engine.of_hunt_night <days_dir>       # one full run, no cache, prints the result + the tiny line
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time

from . import of_cands as K
from . import of_flow as O
from . import of_hunt as H

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FROZEN_SHA = "375c2c540bc95957c93c8bdf93319859fbe822f01b232e59f90959241444e6d1"   # engine/of_flow.py as pre-registered (58e7653c)
KICK_S, NIGHT_S = 150.0, 360.0
CHUNK, LEAD = 20, 5
TINY_MAX = 160
V = 1
CACHE_V = 1
DEPTH = "NQ_depth5m.csv.gz"
FILES = ("offlow_result.json", "offlow_tiny.json", "offlow_state.json", "offlow_cache.json")


def day_entry(s: dict) -> dict:
    """One session's cached results: every candidate's / twin's trade (plain JSON) + the placebo pool."""
    r = O.day(s)
    if r.get("thin"):
        return {"ses": 1, "thin": 1}
    return {"ses": 1, "pool": r["pool"], **{nm: K._slim(r.get(nm)) for nm in O.NAMES}}


def compute(days_dir: str, todo: list, files: list, deadline: float, cache: dict) -> tuple:
    """Chunks of CHUNK day files, each loaded (bars + footprint) with the LEAD files before it (the prior session's range and
    CVD). -> (done list, timed_out)."""
    idx = {d: i for i, d in enumerate(files)}
    done = []
    todo = sorted(todo)
    for k in range(0, len(todo), CHUNK):
        if time.time() >= deadline:
            return done, True
        part = todo[k:k + CHUNK]
        i0 = idx[part[0]]
        B, fps = H.load(days_dir, files[max(0, i0 - LEAD):i0] + part)
        want, got = set(part), {}
        for s in O.sessions(B, fps):
            if s["date"] in want:
                got[s["date"]] = day_entry(s)
        for d in part:
            cache["days"][d] = got.get(d) or {"ses": 0}
            cache["sig"][d] = cache["_now_sig"].get(d)
            done.append(d)
    return done, False


def depth_days(days_dir: str) -> int:
    """How many summary days carry the DOM summary (engine/ofsum.DEPTH_NAME): 0 = the depth recorder has produced nothing."""
    n = 0
    try:
        for d in os.listdir(days_dir):
            if len(d) == 10 and os.path.isfile(os.path.join(days_dir, d, "of", DEPTH)):
                n += 1
    except OSError:
        pass
    return n


def result(days: dict) -> dict:
    ses = {d: e for d, e in days.items() if e.get("ses")}
    out = O.evaluate(ses)
    hs = K.holes(days)
    out["holes"] = {"n": len(hs), "days": hs[-60:]}
    return out


def cell(r: dict) -> str:
    """One candidate: verdict letter + oos trades, PF, net $, halves, beats-twin (engine/of_cont_night.cell's format)."""
    o = r.get("oos") or {}
    pf, v = o.get("pf"), {"pass": "P", "fail": "F"}.get(r.get("verdict"), "W")
    return (f"{v}{int(o.get('n') or 0)} "
            f"{'-' if pf is None else round(float(pf), 2)} {int(round(float(o.get('net') or 0)))} "
            f"{K._halves(r.get('halves') or {})}{'y' if r.get('beats_twin') else 'n'}")


def tiny(res: dict, now: float, dp: int | None = None) -> dict:
    out = {"v": V, "s": res.get("sessions"), "o": res.get("oos_sessions"), "dp": dp}
    for k in O.CANDS:
        if isinstance(res.get(k), dict):
            out[k] = cell(res[k])
    return fit(out)


def _n(x) -> int:
    return len(json.dumps(x, separators=(",", ":")))


def fit(out: dict) -> dict:
    """Never over TINY_MAX bytes: the least useful keys first, then each cell's PF, then the last candidates."""
    out = {k: v for k, v in out.items() if v is not None}
    for k in ("v", "o", "s", "dp"):
        if _n(out) <= TINY_MAX:
            return out
        out.pop(k, None)
    for k in O.CANDS:
        if _n(out) <= TINY_MAX:
            return out
        if isinstance(out.get(k), str) and out[k].count(" ") == 3:
            a, _pf, net, rest = out[k].split(" ")
            out[k] = f"{a} {net} {rest}"
    for k in reversed(O.CANDS):
        if _n(out) <= TINY_MAX:
            break
        out.pop(k, None)
    return out


# ------------------------------------------------------------------------------------------------ the PC's nightly step
def frozen_ok() -> bool:
    """engine/of_flow.py is the pre-registered file (sha256 of its LF text: a Windows CRLF checkout still matches)."""
    import hashlib
    try:
        with open(os.path.join(ROOT, "engine", "of_flow.py"), "rb") as fh:
            return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest() == FROZEN_SHA
    except OSError:
        return False


def pc_nightly(root: str = ROOT, now: float | None = None, out_dir: str | None = None, days_dir: str | None = None,
               budget_s: float = KICK_S) -> dict:
    """Outside 09:25-16:10 ET: compute the sessions not cached yet (bounded), then the verdicts + the tiny line. Again only when a
    day file is new or changed. Never raises."""
    try:
        t_start = time.time()
        now = float(now if now is not None else t_start)
        if os.environ.get("LE_OFFLOW") == "0":
            return {"ran": False, "why": "off"}
        if not K._quiet(now):
            return {"ran": False, "why": "trading hours"}
        if not frozen_ok():
            return {"ran": False, "why": "engine/of_flow.py is not the pre-registered file (sha256)"}
        od = out_dir or os.path.join(root, "logs", "orderflow")
        sp, cp, tp = (os.path.join(od, f) for f in ("offlow_state.json", "offlow_cache.json", "offlow_tiny.json"))
        from zoneinfo import ZoneInfo
        today = dt.datetime.fromtimestamp(now, ZoneInfo("America/New_York")).date().isoformat()
        dd = days_dir or os.path.join(root, "logs", "datapipe", "days")
        sig = K.day_files(dd)
        if not sig:
            return {"ran": False, "why": "no order-flow summary days"}
        fsig = K._fsig(sig)
        st = K._rj(sp, {})
        spent = float(st.get("spent") or 0) if st.get("day") == today else 0.0
        cache = K._rj(cp, {})
        rules = [FROZEN_SHA, O.V]
        if cache.get("v") != CACHE_V or cache.get("rules") != rules or not isinstance(cache.get("days"), dict) \
                or not isinstance(cache.get("sig"), dict):
            cache = {"v": CACHE_V, "rules": rules, "days": {}, "sig": {}}
        cache["days"] = {d: e for d, e in cache["days"].items() if d in sig and isinstance(e, dict)}
        cache["sig"] = {d: v for d, v in cache["sig"].items() if d in sig}
        files = sorted(sig)
        pending = [d for d in files if d in cache["sig"] and cache["sig"][d] is None]
        dirty = [d for d in files if d not in pending and (cache["sig"].get(d) != sig[d] or d not in cache["days"])]
        if not dirty and not pending and st.get("complete") and st.get("files") == fsig and os.path.exists(tp):
            return {"ran": False, "why": "nothing new"}
        if spent >= NIGHT_S:
            return {"ran": False, "why": "tonight's budget is used: resumes tomorrow night"}
        if min(float(budget_s), NIGHT_S - spent) < 5:
            return {"ran": False, "why": "no time left before 02:00 ET"}
        todo = set(dirty) | set(pending)
        for d in dirty:                                # a changed day moves the next sessions' prior range / CVD
            i = files.index(d)
            todo.update(files[i + 1:i + 1 + LEAD])
        for d in todo:
            cache["sig"][d] = None
        cache["_now_sig"] = sig
        deadline = t_start + max(0.0, min(float(budget_s), NIGHT_S - spent))
        done, timed_out = compute(dd, sorted(todo), files, deadline, cache)
        cache.pop("_now_sig", None)
        K._wj(cp, cache)
        spent += time.time() - t_start
        left = len(todo) - len(done)
        dp = depth_days(dd)
        if timed_out or left:
            prev = K._rj(tp, {})                       # an earlier full verdict stays on the phone, marked "updating"
            keep = {k: v for k, v in prev.items() if k != "p"} if any(k in prev for k in O.CANDS) else {"v": V}
            _wtiny(tp, {**keep, "dp": dp, "p": [len(files) - left, len(files)]})
            K._wj(sp, {"day": today, "spent": round(spent, 1), "complete": False, "left": left, "files": fsig})
            return {"ran": True, "partial": True, "done": len(done), "left": left}
        res = result(cache["days"])
        res["made"] = int(now)
        res["summary_days"] = len(files)
        res["depth_days"] = dp
        K._wj(os.path.join(od, "offlow_result.json"), res)
        ti = tiny(res, now, dp)
        _wtiny(tp, ti)
        K._wj(sp, {"day": today, "spent": round(spent, 1), "complete": True, "sessions": res["sessions"], "files": fsig,
                   "verdicts": {k: v[0] for k, v in ti.items() if k in O.CANDS}})
        return {"ran": True, "sessions": res["sessions"], "computed": len(done), "tiny": ti}
    except Exception as e:  # noqa: BLE001
        return {"ran": False, "error": f"{e.__class__.__name__}: {str(e)[:80]}"}


def _wtiny(path: str, obj: dict) -> None:
    """The tiny line, fitted ("p" is never cut)."""
    K._wj(path, fit(obj))


def read_tiny(root: str = ROOT) -> dict | None:
    x = K._rj(os.path.join(root, "logs", "orderflow", "offlow_tiny.json"), None)
    return x if isinstance(x, dict) else None


def run(days_dir: str) -> dict:
    """One full run without the cache (the cloud's copy of the days, tests)."""
    B, fps = H.load(days_dir)
    if B is None:
        return {"error": f"no order-flow days in {days_dir}"}
    days = {s["date"]: day_entry(s) for s in O.sessions(B, fps)}
    res = result(days)
    res["depth_days"] = depth_days(days_dir)
    return res


if __name__ == "__main__":
    import sys
    r = run(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "pc_days"))
    print(json.dumps({k: v for k, v in r.items() if k not in O.CANDS}, default=str))
    print(json.dumps(tiny(r, time.time(), r.get("depth_days")), separators=(",", ":")) if "error" not in r else "")
