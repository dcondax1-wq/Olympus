"""AEGIS autopsy round 2: three MACD-member filters from the Dec 9 loss (MACD_FILTERS_PREREG.md, committed before this ran).
PAPER RESEARCH ONLY: reads the data, writes macd_filters.json next to this file, changes nothing live.

    python -X utf8 research/aegis/autopsy/run_macd_filters.py

Base = the live macd_sweep member, the identity-checked copy in research/dol-targets-2026-12-01/atlas_run.py (md_trades),
$500 a trade, live ATLAS costs. Variants (one at a time, applied inside the member's own selection = second_md.greedy, so
a skipped candidate leaves the day open for the next one):
  F1  skip when the entry bar opens at 09:30 ET (minute 570)
  F2  skip when the sweep depth f["depth"] > 2.5 ATR
  F3  skip when LIT's I-a inducement count (engine/lit.py candidates, the idm_a block, live idm_a [1.0 ATR, 36 bars, >= 1])
      on the MACD candidate's own level / sweep bar / extreme bar is below 1
Splits H1 2026-01-01..06-30 (pick), H2 2026-07-01..data end, 2021-25 (checks). Pure-skip numbers are descriptive only.
"""
from __future__ import annotations

import bisect
import collections
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01"))

import numpy as np  # noqa: E402

from tools import runlib as rl  # noqa: E402

# a sparse checkout has research/runs only in git: read the one session list we need from git into a temp dir
_TMP = None
if not os.path.exists(os.path.join(rl.RUNS, "baseline.json")):
    _TMP = tempfile.mkdtemp(prefix="macd_filters_")
    with open(os.path.join(_TMP, "baseline.json"), "wb") as fh:
        fh.write(subprocess.run(["git", "-C", REPO, "show", "HEAD:research/runs/baseline.json"], capture_output=True,
                                check=True).stdout)
    rl.RUNS = _TMP

import lit_run as LR  # noqa: E402
import atlas_run as AR  # noqa: E402

SM = AR.SM
OUT = os.path.join(HERE, "macd_filters.json")
AR.SPANS.clear()
AR.SPANS.update({"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-31"), "2021-25": ("2021-11-01", "2025-12-31")})
SPN = ("H1", "H2", "2021-25")
YEARS = ("2021", "2022", "2023", "2024", "2025", "2026")
IDM = (1.0, 36, 1)          # live_model.json idm_a: max distance ATR, max age bars, min count
REF_BACK = 36
DEPTH_MAX = 2.5


def say(*a):
    print(*a, flush=True)


# ================================================================================================ the three rules
def idm_a(M, z, ref_back=REF_BACK):
    """LIT's I-a inducement list (engine/lit.py candidates, the idm_a block) on a MACD candidate, direction space:
    ee = the sweep extreme bar, sb = the sweep bar, lev_near = the swept level, s = the start of the trigger bar's day
    (LIT's day k; a MACD candidate's sweep and trigger are always on the same day). check_idm() proves the copy on LIT's own
    candidates."""
    d = int(z["dir"])
    if d == 1:
        hi_d, lo_d, swing_lo = M.h, M.l, M.fl
    else:
        hi_d, lo_d, swing_lo = -M.l, -M.h, M.fh
    ee, sb = int(z["x"]), int(z["sweep_i"])
    lev_near = d * float(z["level"])
    s = int(M.days[int(M.day_of[int(z["j"])])][1])
    at = M.atr
    out = []
    leg_top = int(ee - np.argmax(hi_d[max(ee - ref_back, s - 600):ee + 1][::-1])) if ee > s else ee
    lo_i2 = bisect.bisect_left(swing_lo, sb - 72)
    for m in swing_lo[lo_i2:bisect.bisect_left(swing_lo, ee)]:
        m = int(m)
        if lo_d[m] <= lev_near:
            continue
        sg = lo_d[m + 1:ee + 1] < lo_d[m]
        if not sg.any():
            continue
        tk = m + 1 + int(np.argmax(sg))
        if tk < max(leg_top, m + 3) or tk > ee:
            continue
        out.append((round((lo_d[m] - lev_near) / max(at[sb], 1e-9), 3), int(sb - m)))
    return out


def idm_count(M, z):
    return sum(1 for dd, aa in idm_a(M, z) if dd <= IDM[0] and aa <= IDM[1])


def entry_min(X, r):
    return int(X.Xm[r["x0"]]) // 5 * 5


def make_rules(M, X):
    return {"F1": lambda z, r: entry_min(X, r) == 570,
            "F2": lambda z, r: float(z["f"]["depth"]) > DEPTH_MAX,
            "F3": lambda z, r: idm_count(M, z) < IDM[2]}


def check_idm(M, limit=None):
    """The copy above must give LIT's own idm_a on every LIT candidate (engine/lit.py candidates, the live cisd detector):
    ee = ext_i, sb = sweep_i, lev_near = the highest swept level in direction space, trigger bar i."""
    from engine import lit
    Z = lit.candidates(M, ref="cisd")
    bad = n = 0
    for z in Z[:limit]:
        if not z.get("sw"):
            continue
        d = int(z["dir"])
        zz = {"dir": d, "x": z["ext_i"], "sweep_i": z["sweep_i"], "level": d * max(z["sw"].values()), "j": z["i"]}
        n += 1
        bad += [tuple(a) for a in idm_a(M, zz)] != [tuple(a) for a in z["idm_a"]]
    return n, bad


# ================================================================================================ member with an extra skip
def greedy_skip(X, cands, outs, kz, maxpd, filt, skip):
    """second_md.greedy + one extra rule checked with the member's own filter (a skipped candidate leaves the day open)."""
    busy = -1
    cnt = collections.Counter()
    res = []
    for z, r in zip(cands, outs):
        if r is None or r["x0"] <= busy:
            continue
        if not filt(z["f"]):
            continue
        if skip is not None and skip(z, r):
            continue
        if not SM.in_kz(int(X.Xm[r["x0"]]), kz):
            continue
        d = int(X.Xday[r["x0"]])
        if cnt[d] >= maxpd:
            continue
        cnt[d] += 1
        busy = r["x1"]
        res.append((z, r))
    return res


def post(X, T):
    """atlas_run.md_trades' sizing / cost step, unchanged (plus the candidate for the pure-skip rows)."""
    out = []
    for z, r in T:
        q = SM.q_usd(float(AR.MD_CFG.get("usd", 500)), r["risk"])
        if q <= 0:
            continue
        rk = dict(r)
        rk["kind"] = str(r["kind"]).split("+")[-1]
        rec = SM.tr_rec(X, z, rk, q, "MACD-div")
        dr = int(rec["dir"])
        mkt = r.get("mkt", 0.0 if r["kind"] == "target" else 1.0)
        usd = rec["pnl_usd"] - q * AR.PV * (AR.ENTRY_X + mkt * AR.EXIT_X)
        out.append({"day": rec["day"], "entry_t": int(rec["entry_t"]), "exit_t": int(rec["exit_t"]), "dir": dr, "src": "MD",
                    "entry": rec["entry"], "stop": rec["stop"], "target": rec["target"], "exit": rec["exit"],
                    "exit_kind": str(r["kind"]).upper(), "risk": float(r["risk"]), "run_pts": float(r["pts"]),
                    "pts": float(r["pts"]), "mkt_share": mkt, "worst": float(r["worst"]), "mfe_r": round(float(r["mfe"]), 2),
                    "q": q, "usd500": round(usd, 2), "usd500_stress": round(usd - q * AR.PV * AR.STRESS, 2),
                    "hit": bool(r["hit"]), "tR": round(float(r["tR"]), 3), "_z": z, "_r": r})
    return out


# ================================================================================================ stats
def low500(t, pnl):
    q = t["q"]
    return min(0.0, pnl, AR.PV * q * (float(t["worst"]) - AR.ENTRY_X) - q * AR.COMM)


def stats(T, sess):
    m = AR.money(T, sess)
    st = AR.money(T, sess, stress=True)
    out = {}
    for sp in SPN:
        a, b = AR.SPANS[sp]
        S = [x for x in sess if a <= x <= b]
        tr = [{"day": t["day"], "pnl": t["usd500"], "low": low500(t, t["usd500"])} for t in T if a <= t["day"] <= b]
        ev = rl.eval_speed(rl.days_of(tr, S))
        out[sp] = {"n": m[sp]["trades"], "tpw": m[sp]["tpw"], "win": m[sp]["win"], "pf": m[sp]["pf"], "net": m[sp]["net"],
                   "per_month": m[sp]["per_month"], "dd": m[sp]["max_dd"], "stress_net": st[sp]["net"],
                   "p10": ev["p10"], "f10": ev["f10"], "pass_med": ev["pass_med"]}
    return out


def key(t):
    return (t["day"], t["entry_t"], t["dir"])


def diff_by_year(T0, T1):
    k0, k1 = {key(t): t for t in T0}, {key(t): t for t in T1}
    rem = [t for k, t in k0.items() if k not in k1]
    add = [t for k, t in k1.items() if k not in k0]
    out = {}
    for y in YEARS:
        r = [t["usd500"] for t in rem if t["day"][:4] == y]
        a = [t["usd500"] for t in add if t["day"][:4] == y]
        if r or a:
            out[y] = {"removed": len(r), "removed_win": sum(1 for u in r if u > 0), "removed_usd": round(sum(r)),
                      "added": len(a), "added_win": sum(1 for u in a if u > 0), "added_usd": round(sum(a))}
    spans = {}
    for sp in SPN:
        a_, b_ = AR.SPANS[sp]
        spans[sp] = {"removed": sum(1 for t in rem if a_ <= t["day"] <= b_), "added": sum(1 for t in add if a_ <= t["day"] <= b_)}
    return out, spans, rem, add


def gates(s, s0, p_holm):
    g = {"1_net_up_H1_H2": all(s[sp]["net"] > s0[sp]["net"] and s[sp]["stress_net"] > s0[sp]["stress_net"] for sp in ("H1", "H2")),
         "2_pf_not_lower": all((s[sp]["pf"] or 0) >= (s0[sp]["pf"] or 0) for sp in ("H1", "H2")),
         "3_2021_25_not_hurt": s["2021-25"]["net"] >= s0["2021-25"]["net"] and s["2021-25"]["dd"] >= 1.10 * s0["2021-25"]["dd"],
         "4_eval_50k": all(s[sp]["p10"] >= s0[sp]["p10"] - 2.0 and s[sp]["f10"] <= s0[sp]["f10"] + 2.0 for sp in ("H1", "H2")),
         "5_holm_p": p_holm < 0.05}
    return g


def holm(ps):
    order = sorted(ps, key=lambda k: ps[k])
    out, run = {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (len(ps) - i) * ps[k]))
        out[k] = round(run, 4)
    return out


def row(t):
    return {k: t[k] for k in ("day", "dir", "entry", "stop", "exit", "exit_kind", "q", "usd500")} | \
        {"entry_et": dt.datetime.fromtimestamp(t["entry_t"], AR_NY).strftime("%H:%M")}


# ================================================================================================ Dec 9 sanity (pack bars)
def dec9_sanity():
    """The three rules on the 09:30 Dec 9 MACD candidate, rebuilt from the PC's own Dec 3-9 bars as engine/second.py does."""
    sys.path.insert(0, HERE)
    import replay_dec9 as RD
    from engine import lit as L
    from engine import lit_live
    from engine import second as S2
    from engine.data import from_frame
    if not os.path.exists(RD.PACK_BARS):
        return {"note": "pack bars not in this checkout"}
    df, _, _ = RD.frame(pack=True)
    w = lit_live._clean5(S2._window(df))
    M = L.Market(bars=from_frame("NQ", "5m", w))
    X = SM.Ctx(M, "none")
    C = SM.md_cands(X, **AR.MD_CFG["gen"])
    outs = [SM.sim_x(X, z, AR.MD_CFG["sim"], live=True) for z in C]
    T = SM.greedy(X, C, outs, AR.MD_CFG["flt"]["kz"], AR.MD_CFG["flt"]["maxpd"], SM.md_filter(AR.MD_CFG["flt"]))
    res = []
    for z, r in T:
        day = X.dates[X.Xday[r["x0"]]]
        if day != "2026-12-09":
            continue
        ia = idm_a(M, z)
        res.append({"day": day, "dir": int(z["dir"]), "entry_et_min": entry_min(X, r), "entry": round(float(r["e"]), 2),
                    "level": float(z["level"]), "depth_atr": round(float(z["f"]["depth"]), 2), "idm_a": ia,
                    "idm_count": sum(1 for dd, aa in ia if dd <= IDM[0] and aa <= IDM[1]),
                    "F1_skip": entry_min(X, r) == 570, "F2_skip": float(z["f"]["depth"]) > DEPTH_MAX,
                    "F3_skip": sum(1 for dd, aa in ia if dd <= IDM[0] and aa <= IDM[1]) < IDM[2],
                    "_sb_min": int(M.mod[z["sweep_i"]]), "macd_extreme_bar_et_min": int(M.mod[z["x"]])})
    # LIT's own candidate on the same bars (why LIT logged "no inducement" while the MACD copy finds one)
    lit_c = []
    for z in L.candidates(M, ref="cisd"):
        if z["day"] == "2026-12-09" and int(z["dir"]) == -1 and 560 <= int(M.mod[z["i"]]) <= 575:
            d = -1
            lit_c.append({"trigger_et_min": int(M.mod[z["i"]]), "swept": {k: round(d * v, 2) for k, v in z["sw"].items()},
                          "nearest_level": round(d * max(z["sw"].values()), 2),
                          "sweep_bar_et_min": int(M.mod[z["sweep_i"]]), "extreme_bar_et_min": int(M.mod[z["ext_i"]]),
                          "idm_a": z["idm_a"], "idm_count": sum(1 for dd, aa in z["idm_a"] if dd <= IDM[0] and aa <= IDM[1])})
    for t in res:
        t["macd_sweep_bar_et_min"] = t.pop("_sb_min", None)
    return {"trades": res, "lit_candidates": lit_c}


# ================================================================================================ main
def main():
    global AR_NY
    from zoneinfo import ZoneInfo
    AR_NY = ZoneInfo("America/New_York")
    t0 = time.time()
    from engine import lit
    M = LR.E.ctx()["M"]
    X = SM.Ctx(M, lit.bars_1m(M))
    C = SM.md_cands(X, **AR.MD_CFG["gen"])
    E20m = SM.ema(X.c, 20)
    bad = 0
    for z in C:
        a, b = AR.md_sim(X, z, None, E20m), SM.sim_x(X, z, AR.MD_CFG["sim"])
        bad += (a is None) != (b is None) or bool(a and (any(abs(a[k] - b[k]) > 1e-9 for k in ("x0", "x1", "e", "ex", "pts"))
                                                    or a["kind"] != b["kind"]))
    say(f"MACD candidates {len(C)}, identity mismatches vs second_md.sim_x: {bad}  ({time.time() - t0:.0f}s)")
    assert bad == 0
    n_idm, bad_idm = check_idm(M)
    say(f"idm_a copy vs LIT's own on {n_idm} LIT candidates: {bad_idm} mismatches  ({time.time() - t0:.0f}s)")
    assert bad_idm == 0
    outs = [AR.md_one(X, z, "live", E20m, []) for z in C]
    FLT = AR.MD_CFG["flt"]
    base = post(X, greedy_skip(X, C, outs, FLT["kz"], FLT["maxpd"], SM.md_filter(FLT), None))
    ref = AR.md_trades(X, C, "live", E20m, [])
    same = len(ref) == len(base) and all(key(a) == key(b) and abs(a["usd500"] - b["usd500"]) < 1e-6 for a, b in zip(ref, base))
    say(f"base trades {len(base)} == atlas_run.md_trades {len(ref)}: {same}")
    assert same
    base_s = [x[0] for x in rl.load("baseline")["days"]]
    sess = [str(x) for x in base_s + [x for x in X.dates if x > base_s[-1] and dt.date.fromisoformat(x).weekday() < 5]]
    chk = [x for x in sess if x >= "2026-07-01" or "2021-11-01" <= x <= "2025-12-31"]
    s0 = stats(base, sess)
    rules = make_rules(M, X)
    # how often each rule is true on the base trades (pure skip, descriptive)
    res = {"meta": {"generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "data_end": X.dates[-1], "sessions_last": sess[-1], "n_sessions": len(sess), "candidates": len(C),
                    "identity_mismatches": bad, "idm_check": {"lit_candidates": n_idm, "mismatches": bad_idm}, "base_equals_md_trades": same, "usd_per_trade": AR.USD,
                    "comm_rt": AR.COMM, "entry_x_pts": AR.ENTRY_X, "exit_x_pts": AR.EXIT_X, "stress_pts": AR.STRESS,
                    "spans": dict(AR.SPANS), "idm_a": IDM, "depth_max": DEPTH_MAX, "prereg": "MACD_FILTERS_PREREG.md"},
           "base": s0, "variants": {}, "pure_skip": {}}
    D0 = AR.daily500(base, chk)
    ps = {}
    for nm, fn in rules.items():
        T = post(X, greedy_skip(X, C, outs, FLT["kz"], FLT["maxpd"], SM.md_filter(FLT), fn))
        s = stats(T, sess)
        by_year, by_span, rem, add = diff_by_year(base, T)
        ps[nm] = AR.perm_p(AR.daily500(T, chk) - D0)
        fires_2026 = {sp: by_span[sp]["removed"] + by_span[sp]["added"] > 0 for sp in ("H1", "H2")}
        keep = [t for t in base if not fn(t["_z"], t["_r"])]
        res["variants"][nm] = {"stats": s, "by_year": by_year, "by_span": by_span, "fires_2026": fires_2026,
                               "removed_2026": [row(t) for t in rem if t["day"] >= "2026-01-01"],
                               "added_2026": [row(t) for t in add if t["day"] >= "2026-01-01"], "p": round(ps[nm], 4)}
        res["pure_skip"][nm] = {"stats": stats(keep, sess), "skipped": len(base) - len(keep)}
        say(f"{nm}: " + "  ".join(f"{sp} n {s[sp]['n']} net {s[sp]['net']:+} (base {s0[sp]['net']:+})" for sp in SPN)
            + f"  p {ps[nm]:.4f}  ({time.time() - t0:.0f}s)")
    ph = holm(ps)
    for nm in rules:
        v = res["variants"][nm]
        v["p_holm"] = ph[nm]
        v["gates"] = gates(v["stats"], s0, ph[nm])
        g = v["gates"]
        if not all(v["fires_2026"].values()):
            verdict = "REJECT (does not fire in a 2026 half)"
            if nm == "F1":
                verdict = "ALREADY REJECTED (does not fire)"
        elif all(g.values()):
            verdict = "CANDIDATE"
        elif all(g[k] for k in ("1_net_up_H1_H2", "2_pf_not_lower", "3_2021_25_not_hurt", "4_eval_50k")):
            verdict = "KEEP TESTING"
        else:
            verdict = "REJECT"
        v["verdict"] = verdict
        say(nm, verdict, g)
    # how many base trades each rule would touch (and how many base candidates it would touch at all), per span
    res["base_touch"] = {nm: {sp: sum(1 for t in base if AR.SPANS[sp][0] <= t["day"] <= AR.SPANS[sp][1] and fn(t["_z"], t["_r"]))
                              for sp in SPN} for nm, fn in rules.items()}
    try:
        res["dec9_sanity"] = dec9_sanity()
    except Exception as e:    # the sanity check never decides anything
        res["dec9_sanity"] = {"error": f"{type(e).__name__}: {e}"}
    say("Dec 9 sanity:", json.dumps(res["dec9_sanity"])[:600])
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    os.replace(tmp, OUT)
    say(f"wrote {OUT} ({time.time() - t0:.0f}s)")


AR_NY = None

if __name__ == "__main__":
    try:
        main()
    finally:
        if _TMP:
            import shutil
            shutil.rmtree(_TMP, ignore_errors=True)
