"""Grade a day's discretionary NQ plan on 1-minute bars (owner 2026-12-22 "study discretion"; paper only, nothing is traded).

    python tools/discretion/grade.py                 grade every journal plan that has no graded result yet
    python tools/discretion/grade.py 2026-12-22      grade (or re-grade) one day
    python tools/discretion/grade.py PATH.plan.json  grade one plan file (e.g. the EXAMPLE)
    options: --bars CSV (default data/NQ_1m.csv)  --journal DIR  --force (re-grade days already graded)

Writes <same name>.result.json next to the plan. A day whose bars are not in the bars file yet prints "not graded yet",
writes nothing and exits 0. Exit 1 only for a plan that fails validation.

Bars: data/NQ_1m.csv = unix seconds UTC, the bar's OPEN time (engine/data.py); ET = America/New_York. A bar stamped 10:00
covers 10:00:00-10:00:59. Since 2026-10-16 the rows are the PC's MNQ chart (same price level, MNQ wicks: data/SEAMS.md).

Fill rules (deterministic, conservative; PLAN_FORMAT.md has the plain-word version):
- Each trade's trigger is watched on bars stamped from `from` up to (not including) `until`; it fires on the FIRST bar that
  meets it. break_above: high >= level + 1 tick. break_below: low <= level - 1 tick. pullback_to: the window's first bar
  opens above the level (long) / below it (short), else the setup is void; then the first bar that touches the level.
  reclaim_above / reclaim_below: a bar has traded 1 tick through the level inside the window, then a bar (the same one may
  count) CLOSES back above / below it.
- Entry: break = the level 1 tick worse, or the bar's open 1 tick worse when the bar opened past the level (a gap);
  pullback = the level 1 tick worse (never the better gap price); reclaim = that bar's close 1 tick worse (it fires at the close).
- One position at a time; at most max_trades fills. Triggers are taken in time order (inside one bar: break / pullback
  before reclaim, then plan order). A trigger that fires on a bar during which a position is open (its entry bar through its
  exit bar) is skipped for good, as is one that fires after max_trades fills or at / after the last entry minute
  (15:55 ET; 15 min before an early close).
- Exits: stop and target are checked from the bar AFTER the entry bar; on the entry bar of a break / pullback only the stop
  (bar low / high beyond it = stopped). Stop and target inside one bar = the stop. A stop gapped through fills at the bar's
  open; a target fills at the target, never better. A fill already at / past the target exits at once at the fill (costs only).
  Still open: out at the close of the last bar before 15:55 ET (the bar stamped 15:54), on early-close days 5 min before
  the halt (Dec 24 2026: halt 13:15 -> out at the 13:09 bar's close), per engine/cme_calendar.
- P&L per 1 MNQ: points x $2 minus $2.90 round trip.
- Range: the RTH range (09:30 -> 16:00 ET, or the halt) vs expected_rth_range_pts: hit / too_high (forecast above the
  actual) / too_low. Bias: RTH close vs RTH open. long = up, short = down, neutral = |close - open| <= 25% of the RTH range;
  stand_aside is not scored.
- Proof (no hindsight): the last git commit that touched the plan must be authored before its deadline (the earliest trigger
  window or 09:30 ET) and the file must be unchanged since; the scorecard counts only plans whose proof is "ok". In a
  shallow clone whose history stops above the plan's commit the state is "shallow_history" (deepen, then grade again;
  a no-argument run retries those days).
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import subprocess
import sys
from collections import namedtuple

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import cme_calendar as CAL  # noqa: E402
from tools.discretion import plan as P  # noqa: E402

BARS = os.path.join(ROOT, "data", "NQ_1m.csv")
RULES = "discretion-grade v1 (2026-12-22)"
TICK = P.TICK
FLAT_MOD = 15 * 60 + 55          # 15:55 ET: flat / last entry on a normal day
RTH_CLOSE = 16 * 60
USD_PER_PT = 2.0                 # 1 MNQ
COST_RT = 2.90                   # round trip, 1 MNQ
NEUTRAL_FRAC = 0.25

Bar = namedtuple("Bar", "t smin hhmm o h l c")

_CACHE: dict = {}


def read_bars(path: str):
    """The whole bars file as sorted numpy arrays (t, o, h, l, c), cleaned like engine/data.load: 60 s stamps only, one row
    per stamp (the last wins), no zero-range zero-volume junk rows. Cached per (path, mtime)."""
    import numpy as np
    import pandas as pd
    key = (os.path.abspath(path), os.path.getmtime(path))
    if key in _CACHE:
        return _CACHE[key]
    df = pd.read_csv(path)
    df.columns = [str(c).strip().lower() for c in df.columns]
    if "volume" not in df.columns:
        df["volume"] = 1
    df = df[["time", "open", "high", "low", "close", "volume"]].dropna()
    df["time"] = df["time"].astype("int64")
    df = df[(df["time"] % 60 == 0) & (df["high"] >= df["low"])]
    df = df.sort_values("time").drop_duplicates("time", keep="last")
    df = df[~((df["high"] == df["low"]) & (df["volume"] <= 0))]
    arr = tuple(np.asarray(df[c].values, dtype=float if c != "time" else np.int64)
                for c in ("time", "open", "high", "low", "close"))
    _CACHE.clear()
    _CACHE[key] = arr
    return arr


def session_bars(day: dt.date, path: str):
    """(bars of trading date `day` as Bar tuples, the file's last bar time)."""
    import numpy as np
    t, o, h, l, c = read_bars(path)
    s0 = int(P.at_et(day, "18:00").timestamp())
    s1 = int(dt.datetime(day.year, day.month, day.day, 17, 0, tzinfo=P.ET).timestamp())
    a, b = int(np.searchsorted(t, s0, "left")), int(np.searchsorted(t, s1, "left"))
    out = []
    for i in range(a, b):
        e = dt.datetime.fromtimestamp(int(t[i]), P.ET)
        mod = e.hour * 60 + e.minute
        out.append(Bar(int(t[i]), P.mod_to_smin(mod), f"{e.hour:02d}:{e.minute:02d}", float(o[i]), float(h[i]),
                       float(l[i]), float(c[i])))
    return out, (int(t[-1]) if len(t) else None)


def _et_text(ts) -> str:
    return dt.datetime.fromtimestamp(int(ts), P.ET).strftime("%Y-%m-%d %H:%M") if ts is not None else "nothing"


# ---------------------------------------------------------------- the trade walk
def _trigger(s: dict, b: Bar):
    """None, or the phase the trigger fires in on bar b: 0 = inside the bar (break / pullback), 1 = at its close (reclaim)."""
    lv, typ, long_ = s["level"], s["type"], s["side"] == "long"
    if typ == "break_above":
        return 0 if b.h >= lv + TICK else None
    if typ == "break_below":
        return 0 if b.l <= lv - TICK else None
    if typ == "pullback_to":
        if not s["seen"]:
            s["seen"] = True
            if (long_ and not b.o > lv) or (not long_ and not b.o < lv):
                s["status"] = "setup_not_met"
                s["note"] = (f"at {b.hhmm} price opened {b.o:g}, not {'above' if long_ else 'below'} {lv:g}: "
                             "no pullback to wait for")
                return None
        return 0 if ((b.l <= lv) if long_ else (b.h >= lv)) else None
    if typ == "reclaim_above":
        if b.l <= lv - TICK:
            s["through"] = True
        return 1 if s["through"] and b.c > lv else None
    if typ == "reclaim_below":
        if b.h >= lv + TICK:
            s["through"] = True
        return 1 if s["through"] and b.c < lv else None
    raise ValueError(typ)


def _entry_price(s: dict, b: Bar, phase: int) -> float:
    lv, d = s["level"], 1 if s["side"] == "long" else -1
    if s["type"].startswith("break"):
        return (max(lv, b.o) if d > 0 else min(lv, b.o)) + d * TICK
    if s["type"] == "pullback_to":
        return lv + d * TICK
    return b.c + d * TICK                                     # reclaim: market at the bar's close


def _close(pos: dict, price: float, b: Bar, why: str):
    d = 1 if pos["side"] == "long" else -1
    pts = round(d * (price - pos["entry"]), 2)
    risk = d * (pos["entry"] - pos["stop"])
    r = pos["res"]
    r.update(exit=round(price, 2), exit_bar_et=b.hhmm, exit_reason=why, points=pts,
             r=round(pts / risk, 2) if risk > 0 else None, pnl_usd=round(pts * USD_PER_PT - COST_RT, 2))


def _exit_check(pos: dict, b: Bar):
    """(price, reason) when bar b (a bar after the entry bar) hits the stop or the target; the stop wins a tie."""
    if pos["side"] == "long":
        if b.l <= pos["stop"]:
            return min(pos["stop"], b.o), "stop"
        if b.h >= pos["target"]:
            return pos["target"], "target"
    else:
        if b.h >= pos["stop"]:
            return max(pos["stop"], b.o), "stop"
        if b.l <= pos["target"]:
            return pos["target"], "target"
    return None


def simulate(plan: dict, bars: list, day: dt.date) -> list:
    """The plan's trades walked over the day's 1m bars (rules in the module doc). Returns one result dict per listed trade."""
    entry_cut = P.mod_to_smin(CAL.entry_cut(day, FLAT_MOD))
    flat_cut = P.mod_to_smin(CAL.flat_cut(day, FLAT_MOD))
    tb = [b for b in bars if b.smin < flat_cut]
    st = []
    for i, t in enumerate(plan.get("trades", [])):
        tr = t["trigger"]
        res = {"id": t["id"], "side": t["side"], "trigger": tr["type"], "level": float(tr["level"]),
               "window_et": f"{tr['from']}-{tr['until']}", "stop": float(t["stop"]), "target": float(t["target"]),
               "status": "waiting", "note": ""}
        st.append({"i": i, "type": tr["type"], "side": t["side"], "level": float(tr["level"]), "stop": float(t["stop"]),
                   "target": float(t["target"]), "f": P.mod_to_smin(P.hhmm_to_mod(tr["from"])),
                   "u": P.mod_to_smin(P.hhmm_to_mod(tr["until"])), "seen": False, "through": False,
                   "status": "waiting", "note": "", "res": res})
    pos, fills = None, 0
    for k, b in enumerate(tb):
        busy = pos is not None
        if pos is not None:
            hit = _exit_check(pos, b)
            if hit:
                _close(pos, hit[0], b, hit[1])
                pos = None
        firing = []
        for s in st:
            if s["status"] != "waiting" or b.smin < s["f"]:
                continue
            if b.smin >= s["u"]:
                s["status"] = "not_triggered"
                continue
            ph = _trigger(s, b)
            if ph is not None:
                firing.append((ph, s["i"], s))
        firing.sort(key=lambda x: (x[0], x[1]))
        for ph, _, s in firing:
            s["res"]["fired_bar_et"] = b.hhmm
            if fills >= plan["max_trades"]:
                s["status"], s["note"] = "skipped_max_trades", f"fired at {b.hhmm} after {fills} fill(s) = max_trades"
                continue
            if busy:
                s["status"], s["note"] = "skipped_overlap", f"fired at {b.hhmm} while another trade was open"
                continue
            if b.smin >= entry_cut:
                s["status"], s["note"] = "past_entry_cut", f"fired at {b.hhmm}, at / after the last entry minute " \
                                                            f"{P.smin_to_hhmm(entry_cut)}"
                continue
            entry = _entry_price(s, b, ph)
            s["status"] = "filled"
            s["res"].update(entry=round(entry, 2), entry_bar_et=b.hhmm, entry_at="bar close" if ph else "intrabar")
            pos = {"side": s["side"], "entry": entry, "stop": s["stop"], "target": s["target"], "res": s["res"]}
            fills += 1
            busy = True
            long_ = s["side"] == "long"
            if (entry >= s["target"]) if long_ else (entry <= s["target"]):
                _close(pos, entry, b, "target_already_passed")
                pos = None
            elif ph == 0 and ((b.l <= s["stop"]) if long_ else (b.h >= s["stop"])):
                _close(pos, s["stop"], b, "stop")             # entry bar: the stop only, never the target
                s["res"]["note"] = "stopped on the entry bar (the bar's range reached the stop)"
                pos = None
        if pos is not None and k == len(tb) - 1:
            _close(pos, b.c, b, "flat")
            pos = None
    out = []
    for s in st:
        if s["status"] == "waiting":
            s["status"] = "not_triggered"
        r = s["res"]
        r["status"] = s["status"]
        if s["note"] and not r.get("note"):
            r["note"] = s["note"]
        out.append(r)
    return out


# ---------------------------------------------------------------- day facts, proof, result
def rth_facts(bars: list, day: dt.date) -> dict:
    halt = CAL.early_close(day)
    end = P.mod_to_smin(halt if halt is not None else RTH_CLOSE)
    rth = [b for b in bars if P.mod_to_smin(P.RTH_OPEN) <= b.smin < end]
    want = end - P.mod_to_smin(P.RTH_OPEN)
    if not rth:
        return {"rth_bars": 0, "rth_minutes": want}
    hi, lo = max(b.h for b in rth), min(b.l for b in rth)
    o, c = rth[0].o, rth[-1].c
    return {"rth_bars": len(rth), "rth_minutes": want, "rth_missing_minutes": want - len(rth),
            "rth_open": o, "rth_high": hi, "rth_low": lo, "rth_close": c, "rth_range_pts": round(hi - lo, 2),
            "rth_change_pts": round(c - o, 2), "direction": "up" if c > o else "down" if c < o else "flat",
            "first_bar_et": rth[0].hhmm, "last_bar_et": rth[-1].hhmm}


def grade_range(expected, actual) -> str:
    lo, hi = float(expected[0]), float(expected[1])
    return "too_high" if actual < lo else "too_low" if actual > hi else "hit"


def grade_bias(bias: str, f: dict) -> str:
    if bias == "stand_aside":
        return "n/a"
    if bias == "long":
        return "hit" if f["direction"] == "up" else "miss"
    if bias == "short":
        return "hit" if f["direction"] == "down" else "miss"
    return "hit" if abs(f["rth_change_pts"]) <= NEUTRAL_FRAC * f["rth_range_pts"] else "miss"


def _git(args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=30)


def commit_proof(plan_file: str, plan: dict) -> dict:
    """Was the plan committed (and not changed since) before its deadline? state: ok / late / not_committed /
    changed_after_commit / no_git."""
    dl = P.deadline(plan)
    out = {"deadline_et": dl.strftime("%Y-%m-%d %H:%M")}
    d, name = os.path.dirname(os.path.abspath(plan_file)), os.path.basename(plan_file)
    try:
        if _git(["rev-parse", "--is-inside-work-tree"], d).returncode != 0:
            return {**out, "state": "no_git"}
        if _git(["ls-files", "--error-unmatch", "--", name], d).returncode != 0:
            return {**out, "state": "not_committed"}
        log = _git(["log", "-1", "--format=%at %H", "--", name], d).stdout.split()
        dirty = _git(["status", "--porcelain", "--", name], d).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return {**out, "state": "no_git"}
    if not log:
        return {**out, "state": "not_committed"}
    at = int(log[0])
    out.update(committed_et=_et_text(at), commit=log[1][:12])
    try:                                    # a shallow clone's cut commit "adds" every file: its time proves nothing
        sp = _git(["rev-parse", "--git-path", "shallow"], d).stdout.strip()
        sp = sp if os.path.isabs(sp) else os.path.join(d, sp)
        cut = []
        if os.path.exists(sp):
            with open(sp, encoding="utf-8") as fh:
                cut = fh.read().split()
        if log[1] in cut:
            return {**out, "state": "shallow_history",
                    "fix": "history too short to see the plan's commit: git fetch --deepen=600, then grade again"}
    except OSError:
        pass
    if dirty:
        return {**out, "state": "changed_after_commit"}
    return {**out, "state": "ok" if at <= dl.timestamp() else "late"}


def grade_plan(plan: dict, bars_path: str = BARS, plan_file: str | None = None, proof: bool = True) -> dict:
    """The graded result dict, or {"status": "not_graded_yet" | "no_data", "why": ...} when the bars cannot grade it."""
    day = dt.date.fromisoformat(plan["date"])
    bars, last_t = session_bars(day, bars_path)
    halt = CAL.early_close(day)
    end_mod = halt if halt is not None else RTH_CLOSE
    need = int(dt.datetime(day.year, day.month, day.day, (end_mod - 1) // 60, (end_mod - 1) % 60, tzinfo=P.ET).timestamp())
    if last_t is None or last_t < need:
        return {"date": plan["date"], "status": "not_graded_yet",
                "why": f"{os.path.basename(bars_path)} ends {_et_text(last_t)} ET; grading needs bars through "
                       f"{(end_mod - 1) // 60:02d}:{(end_mod - 1) % 60:02d} ET on {day}"}
    f = rth_facts(bars, day)
    if f["rth_bars"] < 0.5 * f["rth_minutes"]:
        return {"date": plan["date"], "status": "no_data",
                "why": f"only {f['rth_bars']} of {f['rth_minutes']} RTH minutes in {os.path.basename(bars_path)} "
                       f"(a holiday or a data gap): not graded"}
    trades = simulate(plan, bars, day)
    filled = [t for t in trades if t["status"] == "filled"]
    net = round(sum(t["pnl_usd"] for t in filled), 2)
    res = {
        "date": plan["date"], "status": "graded", "rules": RULES,
        "graded_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "plan_file": os.path.relpath(plan_file, ROOT) if plan_file else None,
        "data": {"bars_file": os.path.relpath(os.path.abspath(bars_path), ROOT) if os.path.abspath(bars_path).startswith(ROOT)
                 else os.path.basename(bars_path),
                 "session_bars": len(bars), "rth_missing_minutes": f.get("rth_missing_minutes"),
                 "halt_et": f"{halt // 60:02d}:{halt % 60:02d}" if halt is not None else None,
                 "last_entry_et": P.smin_to_hhmm(P.mod_to_smin(CAL.entry_cut(day, FLAT_MOD))),
                 "flat_et": P.smin_to_hhmm(P.mod_to_smin(CAL.flat_cut(day, FLAT_MOD)))},
        "session": {k: f[k] for k in ("rth_open", "rth_high", "rth_low", "rth_close", "rth_range_pts", "rth_change_pts",
                                      "direction", "first_bar_et", "last_bar_et")},
        "range": {"expected": plan["expected_rth_range_pts"], "actual": f["rth_range_pts"],
                  "verdict": grade_range(plan["expected_rth_range_pts"], f["rth_range_pts"])},
        "bias": {"called": plan["bias"], "direction": f["direction"], "change_pts": f["rth_change_pts"],
                 "verdict": grade_bias(plan["bias"], f)},
        "trades": trades,
        "summary": {"listed": len(trades), "max_trades": plan["max_trades"], "fills": len(filled),
                    "wins": sum(1 for t in filled if t["pnl_usd"] > 0),
                    "losses": sum(1 for t in filled if t["pnl_usd"] <= 0),
                    "points": round(sum(t["points"] for t in filled), 2), "net_usd_per_mnq": net},
    }
    if f.get("rth_missing_minutes"):
        res["data"]["warning"] = f"{f['rth_missing_minutes']} RTH minute(s) missing: a stop / target inside them is not seen"
    if proof and plan_file:
        res["proof"] = commit_proof(plan_file, plan)
    else:
        res["proof"] = {"state": "not_checked"}
    return res


def result_path(plan_file: str) -> str:
    return plan_file[:-len(".plan.json")] + ".result.json" if plan_file.endswith(".plan.json") else plan_file + ".result.json"


def one_line(res: dict) -> str:
    if res.get("status") != "graded":
        return f"{res.get('date')}: {res.get('status', '?').replace('_', ' ')} ({res.get('why', '')})"
    s, rg, bi = res["summary"], res["range"], res["bias"]
    tr = "; ".join(f"{t['id']} {t['status']}" + (f" {t['exit_reason']} ${t['pnl_usd']:+.2f}" if t["status"] == "filled" else "")
                   for t in res["trades"]) or "no trades listed"
    return (f"{res['date']}: {s['fills']} fill(s), net ${s['net_usd_per_mnq']:+.2f} per MNQ [{tr}] | range "
            f"{rg['verdict'].replace('_', ' ')} ({rg['actual']:g} pts vs {rg['expected'][0]:g}-{rg['expected'][1]:g}) | "
            f"bias {bi['called']}: {bi['verdict']} (RTH {bi['direction']} {bi['change_pts']:+g} pts) | proof "
            f"{res.get('proof', {}).get('state')}")


def grade_file(plan_file: str, bars_path: str = BARS, write: bool = True, proof: bool = True) -> tuple:
    """(exit code, result dict or None). Writes the result next to the plan when graded."""
    try:
        plan, warns = P.load(plan_file)
    except P.PlanError as e:
        print(f"BAD PLAN {plan_file}:")
        for x in e.errors:
            print(f"  - {x}")
        return 1, None
    res = grade_plan(plan, bars_path, plan_file, proof=proof)
    if res["status"] == "graded":
        if warns:
            res["plan_notes"] = warns
        if write:
            with open(result_path(plan_file), "w", encoding="utf-8") as fh:
                json.dump(res, fh, indent=1)
                fh.write("\n")
    print(one_line(res))
    return 0, res


def pending(journal: str, force: bool = False) -> list:
    out = []
    for p in sorted(glob.glob(os.path.join(journal, "*.plan.json"))):
        if os.path.basename(p).startswith("EXAMPLE"):
            continue
        rp = result_path(p)
        if force or not os.path.exists(rp):
            out.append(p)
            continue
        try:
            with open(rp, encoding="utf-8") as fh:
                r = json.load(fh)
            if r.get("status") != "graded" or (r.get("proof") or {}).get("state") == "shallow_history":
                out.append(p)
        except (OSError, ValueError):
            out.append(p)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Grade discretionary NQ plans on 1m bars (paper only).")
    ap.add_argument("targets", nargs="*", help="YYYY-MM-DD or a .plan.json path; none = every ungraded plan")
    ap.add_argument("--bars", default=BARS)
    ap.add_argument("--journal", default=P.JOURNAL)
    ap.add_argument("--force", action="store_true", help="with no targets: re-grade days already graded")
    ap.add_argument("--no-proof", action="store_true", help="skip the git commit-time check (tests)")
    a = ap.parse_args(argv)
    files = [P.plan_path(t, a.journal) for t in a.targets] if a.targets else pending(a.journal, a.force)
    if not files:
        print("nothing to grade (every plan in the journal has a graded result)")
        return 0
    rc = 0
    for f in files:
        if not os.path.exists(f):
            print(f"{f}: no such plan")
            rc = 1
            continue
        code, _ = grade_file(f, a.bars, proof=not a.no_proof)
        rc = max(rc, code)
    return rc


if __name__ == "__main__":
    sys.exit(main())
