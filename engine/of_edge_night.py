"""The PC's nightly ORDER-FLOW EDGE test (wave1211 lane of-edge, 2026-12-10). READ-ONLY + PAPER: never trades, sizes, arms or routes.

Runs engine/of_edge.py (pre-registered in research/wave1211/of-edge/DESIGN.md; sha256 FROZEN_SHA below) on the PC's own per-day
order-flow summaries (logs/datapipe/days/<day>/of/NQ_bars5m.csv.gz, never the raw ticks), its full tick year:
  part 1: delta / CVD / absorption / large-lot / effort features at every LIT and ATLAS backtest entry of the frozen ledger
          research/wave1211/of-edge/entries.json (sha256 LEDGER_SHA): do winners and losers differ?
  part 2: six HC / DF continuation variants vs their base.
Same machinery and safety as engine/of_cont_night (of_cands' day_files / load / quiet hours / atomic writes): each kick at most
budget_s (KICK_S), at most NIGHT_S per ET night, finished days cached in logs/orderflow/ofedge_cache.json keyed by each day file's
size + time, only outside 09:25-16:10 ET on weekdays (its caller engine/tickrec.autopilot also stops 15 min before 02:00 ET). Own
files only: logs/orderflow/ofedge_{result,tiny,state,cache}.json. LE_OFEDGE=0 = off. Never raises.

The <= TINY_MAX-byte line (ofedge_tiny.json) rides the PC's status ext post as block "ofe" (tools/pc_report):
 {"n": out-of-sample entries with data, "e": "D1,D6,GS,AB,LL,EF" = mean R (YES - NO) in hundredths of R ("*" = LEAD),
  "v": "HS,HT,HO,H2,DH,HE" = verdict letter P/F/W + out-of-sample trades + "/" + PF x 100}; while unfinished: "p": [done, total].

    python -X utf8 -m engine.of_edge_night <days_dir>       # one full run, no cache, prints the result + the tiny line
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import time

from . import of_cands as K
from . import of_edge as E

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FROZEN_SHA = "f43f11909706641894e966f74e0bb5c130fd4ffa57dd9e9bda5cb97022a00fea"            # engine/of_edge.py as pre-registered (research/wave1211/of-edge)
LEDGER_SHA = "5239d7ea2956fa9960499a2c0e9a6917c964dd27afa2ab6565ba67378a569b7e"            # research/wave1211/of-edge/entries.json (the frozen LIT / ATLAS backtest entries)
KICK_S, NIGHT_S = 150.0, 360.0
CHUNK, LEAD = 20, 5
TINY_MAX = 90
V = 1
CACHE_V = 1
FILES = ("ofedge_result.json", "ofedge_tiny.json", "ofedge_state.json", "ofedge_cache.json")


def _sha(path: str) -> str | None:
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()
    except OSError:
        return None


def frozen_ok(root: str = ROOT) -> bool:
    """engine/of_edge.py and the ledger are the pre-registered files (sha256 of the LF text: a CRLF checkout still matches)."""
    return (_sha(os.path.join(root, "engine", "of_edge.py")) == FROZEN_SHA
            and _sha(os.path.join(root, "research", "wave1211", "of-edge", "entries.json")) == LEDGER_SHA)


def _by_day(entries: list) -> dict:
    out = {}
    for e in entries:
        out.setdefault(E.et_day(int(e["entry_t"])), []).append(e)
    return out


def day_entry(s: dict | None, ents: list, A: dict | None) -> dict:
    out = {"ses": 1 if s is not None else 0}
    if s is not None:
        out.update({k: K._slim(t) for k, t in E.day(s).items()})
    if ents:
        out["E"] = {e["id"]: (E.features(A, int(e["entry_t"]), int(e["dir"])) if A is not None else None) for e in ents}
    return out


def compute(days_dir: str, todo: list, files: list, deadline: float, cache: dict, byday: dict) -> tuple:
    """Chunks of CHUNK day files, each loaded with the LEAD files before it (prior levels, the overnight, the 24 h before an
    entry). -> (done list, timed_out)."""
    idx = {d: i for i, d in enumerate(files)}
    done = []
    todo = sorted(todo)
    for k in range(0, len(todo), CHUNK):
        if time.time() >= deadline:
            return done, True
        part = todo[k:k + CHUNK]
        i0 = idx[part[0]]
        B = K.load(days_dir, files[max(0, i0 - LEAD):i0] + part)
        A = E.arrays(B) if B is not None else None
        ses = {}
        if B is not None:
            ses = {s["date"]: s for s in E.sessions(B) if s["date"] in set(part)}
        for d in part:
            cache["days"][d] = day_entry(ses.get(d), byday.get(d, []), A)
            cache["sig"][d] = cache["_now_sig"].get(d)
            done.append(d)
    return done, False


def result(days: dict, entries: list) -> dict:
    ses = {d: e for d, e in days.items() if e.get("ses")}
    F = {}
    for e in days.values():
        F.update(e.get("E") or {})
    ents = [{**x, "F": F.get(x["id"])} for x in entries]
    out = E.evaluate(ses, ents)
    hs = K.holes(days)
    out["holes"] = {"n": len(hs), "days": hs[-60:]}
    return out


def tiny(res: dict, now: float) -> dict:
    ev = res.get("E") or {}
    cells = []
    for f in E.FEATS:
        a = (ev.get("F") or {}).get(f) or {}
        cells.append("-" if a.get("diff") is None else f"{int(round(100 * float(a['diff'])))}{'*' if a.get('verdict') == 'lead' else ''}")
    vs = []
    for k in E.VARS:
        r = res.get(k) or {}
        o = r.get("oos") or {}
        pf = o.get("pf")
        vs.append(f"{ {'pass': 'P', 'fail': 'F'}.get(r.get('verdict'), 'W')}{int(o.get('n') or 0)}"
                  f"/{'-' if pf is None else int(round(100 * float(pf)))}")
    return fit({"n": int(ev.get("n") or 0), "e": ",".join(cells), "v": ",".join(vs)})


def _n(x) -> int:
    return len(json.dumps(x, separators=(",", ":")))


def fit(out: dict) -> dict:
    """Never over TINY_MAX bytes: "n" first, then the variants' PFs, then "v", then "e" ("p" is never cut)."""
    out = {k: v for k, v in out.items() if v is not None}
    if _n(out) > TINY_MAX:
        out.pop("n", None)
    if _n(out) > TINY_MAX and isinstance(out.get("v"), str):
        out["v"] = ",".join(c.split("/")[0] for c in out["v"].split(","))
    for k in ("v", "e"):
        if _n(out) > TINY_MAX:
            out.pop(k, None)
    return out


# ------------------------------------------------------------------------------------------------ the PC's nightly step
def pc_nightly(root: str = ROOT, now: float | None = None, out_dir: str | None = None, days_dir: str | None = None,
               budget_s: float = KICK_S) -> dict:
    """Outside 09:25-16:10 ET: compute the days not cached yet (bounded), then the verdicts + the tiny line. Again only when a
    day file is new or changed. Never raises."""
    try:
        t_start = time.time()
        now = float(now if now is not None else t_start)
        if os.environ.get("LE_OFEDGE") == "0":
            return {"ran": False, "why": "off"}
        if not K._quiet(now):
            return {"ran": False, "why": "trading hours"}
        if not frozen_ok(root):
            return {"ran": False, "why": "engine/of_edge.py or the entry ledger is not the pre-registered file (sha256)"}
        entries = E.load_entries(os.path.join(root, "research", "wave1211", "of-edge", "entries.json"))
        byday = _by_day(entries)
        od = out_dir or os.path.join(root, "logs", "orderflow")
        sp, cp, tp = (os.path.join(od, f) for f in ("ofedge_state.json", "ofedge_cache.json", "ofedge_tiny.json"))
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
        rules = [FROZEN_SHA, LEDGER_SHA, E.V]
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
        for d in dirty:                                # a changed day moves the next days' levels / overnight / 24 h look-back
            i = files.index(d)
            todo.update(files[i + 1:i + 1 + LEAD])
        for d in todo:
            cache["sig"][d] = None
        cache["_now_sig"] = sig
        deadline = t_start + max(0.0, min(float(budget_s), NIGHT_S - spent))
        done, timed_out = compute(dd, sorted(todo), files, deadline, cache, byday)
        cache.pop("_now_sig", None)
        K._wj(cp, cache)
        spent += time.time() - t_start
        left = len(todo) - len(done)
        if timed_out or left:
            prev = K._rj(tp, {})                       # an earlier full answer stays on the phone, marked "updating"
            keep = {k: v for k, v in prev.items() if k in ("e", "v")}
            _wtiny(tp, {**keep, "p": [len(files) - left, len(files)]})
            K._wj(sp, {"day": today, "spent": round(spent, 1), "complete": False, "left": left, "files": fsig})
            return {"ran": True, "partial": True, "done": len(done), "left": left}
        res = result(cache["days"], entries)
        res["made"] = int(now)
        res["summary_days"] = len(files)
        K._wj(os.path.join(od, "ofedge_result.json"), res)
        ti = tiny(res, now)
        _wtiny(tp, ti)
        K._wj(sp, {"day": today, "spent": round(spent, 1), "complete": True, "sessions": res["sessions"], "files": fsig})
        return {"ran": True, "sessions": res["sessions"], "computed": len(done), "tiny": ti}
    except Exception as e:  # noqa: BLE001
        return {"ran": False, "error": f"{e.__class__.__name__}: {str(e)[:80]}"}


def _wtiny(path: str, obj: dict) -> None:
    """Fitted ("p" on top of an old answer must not push it over TINY_MAX either; "p" is never cut)."""
    o = fit(obj)
    while _n(o) > TINY_MAX and any(k in o for k in ("e", "v")):
        o.pop("e" if "e" in o else "v", None)
    K._wj(path, o)


def read_tiny(root: str = ROOT) -> dict | None:
    x = K._rj(os.path.join(root, "logs", "orderflow", "ofedge_tiny.json"), None)
    return x if isinstance(x, dict) else None


def run(days_dir: str) -> dict:
    """One full run without the cache (the cloud's copy of the days, tests)."""
    return E.run(days_dir)


if __name__ == "__main__":
    import sys
    r = run(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "pc_days"))
    print(json.dumps(r, indent=1, default=str))
    print(json.dumps(tiny(r, time.time()), separators=(",", ":")) if "error" not in r else "")
