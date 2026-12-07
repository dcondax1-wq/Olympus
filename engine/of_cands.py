"""The PC's nightly ORDER-FLOW STRATEGY TEST (day-ofstrat 2026-12-07). READ-ONLY + PAPER: never trades, sizes, arms or routes.

What it runs, on the PC's own per-day order-flow summaries (logs/datapipe/days/<day>/of/NQ_bars5m.csv.gz, engine/ofsum; never the
raw ticks), its full tick year (~313 days; the cloud has only ~53):
  - the 3 PRE-REGISTERED candidates of research/handoff/2026-12-07/of2 (engine/of_candidates.py = a byte-identical copy of
    of2/of_candidates.py, sha256 FROZEN_SHA below): LF large-lot fade, DF delta flip after a sweep, HC first-hour CVD (vs its
    price-only twin HP), each with the frozen verdict (outside the 53-day sample: 30+ trades, PF >= 1.3, net > 0, both 2026
    halves >= 0);
  - TRIDENT, the order-flow strategy pre-registered in research/orderflow/strategy/SPEC.md (engine/of_strat.py): pick on
    Jan-Jun 2026, check on Jul-Nov minus the discovery window.
Bounded: each kick works at most budget_s (default 4 min) and at most NIGHT_S (10 min) per ET night; finished sessions are cached
(logs/orderflow/ofcands_cache.json, keyed by each day file's size + time), so an unfinished run picks up at the next kick / night.
Runs only outside 09:25-16:10 ET on weekdays (its caller, engine/tickrec.autopilot, also stops 15 min before 02:00 ET).
LE_OFCANDS=0 = off. Writes logs/orderflow/ofcands_{result,tiny,state,cache}.json only (logs/ is not tracked). Never raises.

The <= 200-byte verdict (ofcands_tiny.json) rides the PC's status post inside the core "ods" block as "c" (tools/pc_report), the
first thing the post drops when it is too big: {"v": 1, "t", "s" sessions, "l" last session, "h" weekday holes,
 "LF" / "DF" / "HC" / "S": [P|F|W, trades, PF, net $, halves "+-." (H1, H2 2026), (S only) pick]}; while unfinished: "p": [done, total].

    python -X utf8 -m engine.of_cands <days_dir> [vix_csv]     # one full run, no cache, prints the result (cloud / tests)
"""
from __future__ import annotations

import datetime as dt
import json
import os
import time

from . import of_candidates as C
from . import of_strat as T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FROZEN_SHA = "1bdb551481c9f2aeca586a94210210e5b8a7c605ec9bf748b375bce50a85ff0a"   # of2/of_candidates.py as landed (7462d5322)
NAMES = ("LF", "DF", "HC", "HP")
KICK_S, NIGHT_S = 240.0, 600.0
CHUNK, LEAD = 20, 5                 # day files per load; files read before a chunk (prior session + Sunday / holiday evenings)
TINY_MAX = 200
V = 1
CACHE_V = 1


# ------------------------------------------------------------------------------------------------ data
def day_files(days_dir: str) -> dict:
    """{day: "size:mtime"} of every <day>/of/NQ_bars5m.csv.gz."""
    out = {}
    try:
        names = sorted(os.listdir(days_dir))
    except OSError:
        return out
    for d in names:
        p = os.path.join(days_dir, d, "of", "NQ_bars5m.csv.gz")
        if len(d) == 10 and d[4] == "-" and os.path.isfile(p):
            try:
                st = os.stat(p)
                out[d] = f"{st.st_size}:{int(st.st_mtime)}"
            except OSError:
                pass
    return out


def load(days_dir: str, names) -> object:
    """engine/of_candidates.load_bars on a subset of the day folders (same columns, same post-processing)."""
    import pandas as pd
    out = []
    for d in sorted(names):
        p = os.path.join(days_dir, d, "of", "NQ_bars5m.csv.gz")
        if len(d) == 10 and os.path.exists(p):
            try:
                out.append(pd.read_csv(p, usecols=["t", "o", "h", "l", "c", "vol", "buy", "sell", "b20"]))
            except Exception:  # noqa: BLE001
                pass
    if not out:
        return None
    B = pd.concat(out, ignore_index=True).drop_duplicates("t").sort_values("t").reset_index(drop=True)
    et = pd.to_datetime(B.t, unit="s", utc=True).dt.tz_convert("America/New_York")
    B["date"], B["hm"], B["wd"] = et.dt.strftime("%Y-%m-%d"), et.dt.hour * 100 + et.dt.minute, et.dt.weekday
    B["delta"] = B.buy - B.sell
    return B


def _slim(t):
    """A frozen candidate trade as plain JSON (numpy floats -> float, exact: the verdict must equal the frozen code's)."""
    return {k: (float(v) if isinstance(v, float) else int(v) if hasattr(v, "dtype") else v) for k, v in t.items()} if t else None


def day_entry(s: dict) -> dict:
    """One session's cached results: the 4 frozen candidates' trades + TRIDENT's variants."""
    return {"ses": 1, **{nm: _slim(C.signal(nm, s)) for nm in NAMES}, "S": T.day_all(s)}


def compute(days_dir: str, todo: list, files: list, vix, deadline: float, cache: dict) -> tuple:
    """Compute the sessions of the day files in todo (chunks of CHUNK, each loaded with the LEAD files before it) into
    cache["days"] until the deadline. -> (done list, timed_out)."""
    idx = {d: i for i, d in enumerate(files)}
    done = []
    todo = sorted(todo)
    for k in range(0, len(todo), CHUNK):
        if time.time() >= deadline:
            return done, True
        part = todo[k:k + CHUNK]
        i0 = idx[part[0]]
        lead = files[max(0, i0 - LEAD):i0]
        B = load(days_dir, lead + part)
        want = set(part)
        got = {}
        if B is not None:
            for s in T.sessions(B, vix):
                if s["date"] in want:
                    got[s["date"]] = day_entry(s)
        for d in part:
            cache["days"][d] = got.get(d) or {"ses": 0}
            cache["sig"][d] = cache["_now_sig"].get(d)
            done.append(d)
    return done, False


# ------------------------------------------------------------------------------------------------ verdicts from the cache
def cand_verdict(days: dict, name: str) -> dict:
    """engine/of_candidates.verdict, computed from cached per-session trades (tests: equal to the frozen code on the same days)."""
    dates = sorted(d for d, e in days.items() if e.get("ses"))
    oos = [d for d in dates if not (C.SAMPLE[0] <= d <= C.SAMPLE[1])]
    tr = [days[d][name] for d in oos if days[d].get(name)]
    st = C.stats(tr, len(oos))
    halves = {k: C.stats([t for t in tr if lo <= t["date"] <= hi], 1) for k, lo, hi in
              (("h1_2026", "2026-01-01", "2026-06-30"), ("h2_2026", "2026-07-01", "2026-12-31"))}
    allst = C.stats([days[d][name] for d in dates if days[d].get(name)], len(dates))
    if st["n"] < C.MIN_OOS:
        return {"all": allst, "verdict": "weak", "oos": st, "halves": halves}
    ok = (st["pf"] or 0) >= 1.3 and st["net"] > 0 and all(h["n"] < 5 or h["net"] >= 0 for h in halves.values())
    if name == "HC":
        twin = C.stats([days[d]["HP"] for d in oos if days[d].get("HP")], len(oos))
        ok = ok and (st["mean_R"] or -9) > (twin["mean_R"] or -9)
    return {"all": allst, "verdict": "pass" if ok else "fail", "oos": st, "halves": halves}


def holes(days: dict) -> list:
    """Weekdays between the first and the last session with no full RTH session on this machine (US holidays included)."""
    ses = sorted(d for d, e in days.items() if e.get("ses"))
    if len(ses) < 2:
        return []
    have, out = set(ses), []
    d, end = dt.date.fromisoformat(ses[0]), dt.date.fromisoformat(ses[-1])
    while d <= end:
        if d.weekday() < 5 and d.isoformat() not in have:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def result(days: dict) -> dict:
    ses = {d: e for d, e in days.items() if e.get("ses")}
    dates = sorted(ses)
    out = {"v": V, "sessions": len(dates), "first": dates[0] if dates else None, "last": dates[-1] if dates else None}
    hs = holes(days)
    out["holes"] = {"n": len(hs), "days": hs[-60:]}
    for nm in NAMES:
        out[nm] = cand_verdict(days, nm)
    out["S"] = T.evaluate({d: e["S"] for d, e in ses.items()})
    return out


def _halves(h: dict) -> str:
    return "".join("." if (x or {}).get("n", 0) < 5 else ("+" if (x.get("net") or 0) >= 0 else "-")
                   for x in (h.get("h1_2026"), h.get("h2_2026")))


def tiny(res: dict, now: float) -> dict:
    """<= TINY_MAX bytes for the status post (core "ods" -> "c")."""
    L = {"pass": "P", "fail": "F"}
    out = {"v": V, "t": int(now), "s": res.get("sessions"), "l": res.get("last"), "h": (res.get("holes") or {}).get("n")}
    for nm in ("LF", "DF", "HC"):
        r = res.get(nm) or {}
        o = r.get("oos") or {}
        out[nm] = [L.get(r.get("verdict"), "W"), o.get("n"), o.get("pf"), o.get("net"), _halves(r.get("halves") or {})]
    out["S"] = T.tiny(res.get("S") or {})
    return fit(out)


def fit(out: dict) -> dict:
    """Never over TINY_MAX bytes: the least useful keys go first."""
    for k in ("h", "l", "s", "t"):
        if len(json.dumps(out, separators=(",", ":"))) <= TINY_MAX:
            break
        out.pop(k, None)
    return out


# ------------------------------------------------------------------------------------------------ the PC's nightly step
def _fsig(sig: dict) -> str:
    import hashlib
    return hashlib.sha256(json.dumps(sorted(sig.items())).encode()).hexdigest()[:16]


def _quiet(now: float) -> bool:
    from zoneinfo import ZoneInfo
    e = dt.datetime.fromtimestamp(now, ZoneInfo("America/New_York"))
    return e.weekday() >= 5 or not (9 * 60 + 25 <= e.hour * 60 + e.minute <= 16 * 60 + 10)


def _rj(path: str, default):
    try:
        with open(path, encoding="utf-8") as fh:
            x = json.load(fh)
        return x if isinstance(x, dict) else default
    except Exception:  # noqa: BLE001
        return default


def _wj(path: str, obj) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, default=str, separators=(",", ":"))
    from . import fsutil                               # Windows: a reader holding the file must not break the write
    fsutil.replace(tmp, path)


def pc_nightly(root: str = ROOT, now: float | None = None, out_dir: str | None = None, days_dir: str | None = None,
               vix_csv: str | None = None, budget_s: float = KICK_S) -> dict:
    """Outside 09:25-16:10 ET: compute the sessions not cached yet (bounded), then the verdicts + the tiny line. Again only when
    a day file is new or changed. Never raises."""
    try:
        t_start = time.time()
        now = float(now if now is not None else t_start)
        if os.environ.get("LE_OFCANDS") == "0":
            return {"ran": False, "why": "off"}
        if not _quiet(now):
            return {"ran": False, "why": "trading hours"}
        od = out_dir or os.path.join(root, "logs", "orderflow")
        sp, cp = os.path.join(od, "ofcands_state.json"), os.path.join(od, "ofcands_cache.json")
        from zoneinfo import ZoneInfo
        today = dt.datetime.fromtimestamp(now, ZoneInfo("America/New_York")).date().isoformat()
        dd = days_dir or os.path.join(root, "logs", "datapipe", "days")
        sig = day_files(dd)
        if not sig:
            return {"ran": False, "why": "no order-flow summary days"}
        fsig = _fsig(sig)
        st = _rj(sp, {})
        spent = float(st.get("spent") or 0) if st.get("day") == today else 0.0
        cache = _rj(cp, {})
        if cache.get("v") != CACHE_V or cache.get("rules") != [FROZEN_SHA, T.V]:
            cache = {"v": CACHE_V, "rules": [FROZEN_SHA, T.V], "days": {}, "sig": {}}
        cache["days"] = {d: e for d, e in cache.get("days", {}).items() if d in sig}       # a deleted day file leaves the cache
        cache["sig"] = {d: v for d, v in cache.get("sig", {}).items() if d in sig}
        files = sorted(sig)
        pending = [d for d in files if d in cache["sig"] and cache["sig"][d] is None]    # left by a run that stopped part-way
        dirty = [d for d in files if d not in pending and (cache["sig"].get(d) != sig[d] or d not in cache["days"])]
        tp = os.path.join(od, "ofcands_tiny.json")
        if not dirty and not pending and st.get("complete") and st.get("files") == fsig and os.path.exists(tp):
            return {"ran": False, "why": "nothing new"}
        if spent >= NIGHT_S:
            return {"ran": False, "why": "tonight's budget is used: resumes tomorrow night"}
        if min(float(budget_s), NIGHT_S - spent) < 5:
            return {"ran": False, "why": "no time left before 02:00 ET"}
        todo = set(dirty) | set(pending)
        for d in dirty:                                # a changed day moves the next sessions' levels / overnight / 18:00 open
            i = files.index(d)
            todo.update(files[i + 1:i + 1 + LEAD])
        for d in todo:                                 # stays "to do" in the saved cache until computed (a stop part-way keeps them)
            cache["sig"][d] = None
        cache["_now_sig"] = sig
        deadline = t_start + max(0.0, min(float(budget_s), NIGHT_S - spent))
        vix = T.load_vix(vix_csv or os.path.join(root, "data", "VIX_1d.csv"))
        done, timed_out = compute(dd, sorted(todo), files, vix, deadline, cache)
        cache.pop("_now_sig", None)
        _wj(cp, cache)
        spent += time.time() - t_start
        left = len(todo) - len(done)
        if timed_out or left:
            prev = _rj(tp, {})                         # an earlier full verdict stays on the phone, marked "updating"
            ti = fit({**({k: v for k, v in prev.items() if k != "p"} if isinstance(prev.get("S"), list) else {"v": V}),
                      "t": int(now), "p": [len(files) - left, len(files)]})
            _wj(tp, ti)
            _wj(sp, {"day": today, "spent": round(spent, 1), "complete": False, "left": left, "files": fsig})
            return {"ran": True, "partial": True, "done": len(done), "left": left}
        res = result(cache["days"])
        res["made"] = int(now)
        res["summary_days"] = len(files)
        _wj(os.path.join(od, "ofcands_result.json"), res)
        ti = tiny(res, now)
        _wj(tp, ti)
        _wj(sp, {"day": today, "spent": round(spent, 1), "complete": True, "sessions": res["sessions"], "files": fsig,
                 "verdicts": {k: v[0] for k, v in ti.items() if isinstance(v, list)}})
        return {"ran": True, "sessions": res["sessions"], "computed": len(done), "tiny": ti}
    except Exception as e:  # noqa: BLE001
        return {"ran": False, "error": f"{e.__class__.__name__}: {str(e)[:80]}"}


def read_tiny(root: str = ROOT) -> dict | None:
    x = _rj(os.path.join(root, "logs", "orderflow", "ofcands_tiny.json"), None)
    return x if isinstance(x, dict) else None


def run(days_dir: str, vix_csv: str | None = None) -> dict:
    """One full run without the cache (the cloud's copy of the days, tests)."""
    B = C.load_bars(days_dir)
    if B is None:
        return {"error": f"no order-flow days in {days_dir}"}
    S = T.sessions(B, T.load_vix(vix_csv))
    days = {s["date"]: day_entry(s) for s in S}
    return result(days)


if __name__ == "__main__":
    import sys
    r = run(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "data", "pc_days"), sys.argv[2] if len(sys.argv) > 2 else None)
    print(json.dumps(r, indent=1, default=str))
    print(json.dumps(tiny(r, time.time()), separators=(",", ":")) if "error" not in r else "")
