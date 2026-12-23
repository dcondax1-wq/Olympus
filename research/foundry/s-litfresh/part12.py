"""Parts 1+2: market at 02:00-08:00 ET per period, raw-candidate outcomes, filter funnel. -> part12.json"""
from __future__ import annotations
import collections, json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as B
from engine import lit

M, C, LIVE = B.M, B.C, B.LIVE
WIN = (120, 480)

# ---------------- per-day market features (5m, trading day 18:00-16:00 from M.days)
vix = pd.read_csv("data/VIX_1d.csv")[["date", "close"]].set_index("date")["close"]
vxn = pd.read_csv("data/VXN_1d.csv")[["date", "close"]].set_index("date")["close"]
def prior(s, day):
    s2 = s[s.index < day]
    return float(s2.iloc[-1]) if len(s2) else np.nan

rows = []
for day, s, e in M.days:
    day = str(day); sp = B.span_of(day)
    if sp is None or day < B.ALL[0]:
        continue
    mod = M.mod[s:e]; h = M.h[s:e]; l = M.l[s:e]; c = M.c[s:e]; at = M.atr[s:e]
    w = (mod >= WIN[0]) & (mod < WIN[1]); rth = (mod >= 570) & (mod < 960)
    sess = ~((mod >= 960) & (mod < 1080))
    if w.sum() < 60 or rth.sum() < 70:
        continue
    wi = np.flatnonzero(w)
    wh, wl = h[w].max(), l[w].min()
    sh, sl = h[sess].max(), l[sess].min()
    px = float(c[wi[-1]])
    rows.append({"day": day, "sp": sp, "w_rng": wh - wl, "w_rng_pct": 100 * (wh - wl) / px,
                 "atr": float(np.mean(at[w])), "atr_pct": 100 * float(np.mean(at[w])) / px,
                 "w_over_rth": (wh - wl) / (h[rth].max() - l[rth].min()),
                 "on_over_rth": (h[(mod >= 1080) | (mod < 570)].max() - l[(mod >= 1080) | (mod < 570)].min()) / (h[rth].max() - l[rth].min()),
                 "w_hi_is_day": float(wh >= sh), "w_lo_is_day": float(wl <= sl),
                 "hi_min": int(mod[wi[np.argmax(h[w])]]), "lo_min": int(mod[wi[np.argmin(l[w])]]),
                 # trend vs chop in the window: |close-open| / range
                 "w_eff": abs(float(c[wi[-1]]) - float(M.o[s:e][wi[0]])) / max(wh - wl, 1e-9),
                 "vix": prior(vix, day), "vxn": prior(vxn, day)})
D = pd.DataFrame(rows)

# ---------------- raw candidate outcome: 2R before stop (5m), stop = ext - 1 tick, to 15:55 ET
def outcome(z, R=2.0):
    d = z["dir"]; ei = z["entry_i"]
    day_i = int(M.day_of[ei]); _, s, e = M.days[day_i]
    hi = M.h if d == 1 else -M.l; lo = M.l if d == 1 else -M.h
    ent = z["entry_d"]; stop = z["ext_d"] - B.TICK; risk = ent - stop
    if risk <= 0:
        return None, None
    tgt = ent + R * risk
    for k in range(ei, e):
        if M.mod[k] >= 955 and M.mod[k] < 1080:
            return 0, risk
        if lo[k] <= stop:
            return -1, risk
        if hi[k] >= tgt:
            return 1, risk
    return 0, risk

cr = []
for z in C:
    sp = B.span_of(z["day"])
    if sp is None or z["day"] < B.ALL[0] or not (WIN[0] <= z["mod"] < WIN[1]):
        continue
    o, risk = outcome(z)
    if o is None:
        continue
    dm, age, cnt = LIVE["idm_a"]
    idm_ok = sum(1 for dd, aa in z["idm_a"] if dd <= dm and aa <= age) >= cnt
    cr.append({"sp": sp, "day": z["day"], "key": (z["day"], int(z["entry_t"])), "dir": z["dir"], "depth": z["depth_atr"],
               "disp": z["disp"], "idm": idm_ok, "risk_atr": risk / max(z["atr"], 1e-9), "risk": risk,
               "rev": int(o == 1), "stop": int(o == -1), "atr": z["atr"]})
CR = pd.DataFrame(cr)
CR["depth_ok"] = CR.depth >= LIVE["depth"]; CR["disp_ok"] = CR.disp >= LIVE["disp"]

T = B.live_trades()
tr = pd.DataFrame([{"sp": B.span_of(t["day"]), "day": t["day"], "pnl": t["pnl"], "exit": t["exit"], "r": t.get("r"),
                    "mfe": t.get("mfe"), "risk": t["risk_pts"], "dir": t["dir"],
                    "mod": int(M.mod[t["entry_i"]]) if t.get("entry_i") is not None else None} for t in T])

OUT = {"market": {}, "cands": {}, "funnel": {}, "filters": {}, "trades": {}}
ORDER = ["H1", "H2", "FRESH", "REF"]
for sp in ORDER:
    d = D[D.sp == sp]
    OUT["market"][sp] = {"days": len(d), **{k: round(float(d[k].mean()), 3) for k in
                         ("w_rng", "w_rng_pct", "atr", "atr_pct", "w_over_rth", "on_over_rth", "w_hi_is_day", "w_lo_is_day", "w_eff", "vix", "vxn")},
                         "hi_min_med": float(d.hi_min.median()), "lo_min_med": float(d.lo_min.median()),
                         "w_rng_med": round(float(d.w_rng.median()), 1)}
    c = CR[CR.sp == sp]
    OUT["cands"][sp] = {"n": len(c), "per_day": round(len(c) / max(1, len(d)), 2), "rev2R": round(100 * c.rev.mean(), 1),
                        "stopped": round(100 * c.stop.mean(), 1), "depth_med": round(float(c.depth.median()), 2),
                        "disp_med": round(float(c.disp.median()), 2), "risk_atr_med": round(float(c.risk_atr.median()), 2),
                        "risk_pts_med": round(float(c.risk.median()), 1), "long_share": round(100 * (c.dir == 1).mean(), 1)}
    f0 = c; f1 = f0[f0.depth_ok]; f2 = f1[f1.disp_ok]; f3 = f2[f2.idm]
    tt = tr[tr.sp == sp]
    OUT["funnel"][sp] = {k: {"n": len(x), "rev2R": round(100 * x.rev.mean(), 1) if len(x) else None}
                         for k, x in (("raw", f0), ("+depth", f1), ("+disp", f2), ("+idm", f3))}
    OUT["funnel"][sp]["traded"] = {"n": len(tt), "win": round(100 * (tt.pnl > 0).mean(), 1) if len(tt) else None}
    fl = {}
    for nm, col in (("depth", "depth_ok"), ("disp", "disp_ok"), ("idm", "idm")):
        # separation measured among candidates that pass the OTHER two filters (the marginal job of this filter)
        others = [x for x in ("depth_ok", "disp_ok", "idm") if x != col]
        base = c[c[others[0]] & c[others[1]]]
        p, f = base[base[col]], base[~base[col]]
        fl[nm] = {"pass_n": len(p), "pass_rev": round(100 * p.rev.mean(), 1) if len(p) else None,
                  "fail_n": len(f), "fail_rev": round(100 * f.rev.mean(), 1) if len(f) else None,
                  "pass_rate": round(100 * len(p) / max(1, len(base)), 1)}
    OUT["filters"][sp] = fl
    OUT["trades"][sp] = {"n": len(tt), "win": round(100 * (tt.pnl > 0).mean(), 1) if len(tt) else None,
                         "exits": dict(collections.Counter(tt.exit)), "risk_med": float(tt.risk.median()) if len(tt) else None,
                         "mfe_med": float(tt.mfe.median()) if len(tt) else None,
                         "long_share": round(100 * (tt.dir == 1).mean(), 1) if len(tt) else None}

# displacement buckets among cands passing depth + idm, per period (why disp OFF helped FRESH)
db = {}
for sp in ORDER:
    c = CR[(CR.sp == sp) & CR.depth_ok & CR.idm]
    db[sp] = {}
    for a, z in ((0, 0.5), (0.5, 0.8), (0.8, 1.2), (1.2, 2.0), (2.0, 99)):
        x = c[(c.disp >= a) & (c.disp < z)]
        db[sp][f"{a}-{z}"] = {"n": len(x), "rev2R": round(100 * x.rev.mean(), 1) if len(x) else None}
OUT["disp_buckets"] = db
dpb = {}
for sp in ORDER:
    c = CR[(CR.sp == sp) & CR.disp_ok & CR.idm]
    dpb[sp] = {}
    for a, z in ((0, 0.5), (0.5, 1.0), (1.0, 2.0), (2.0, 99)):
        x = c[(c.depth >= a) & (c.depth < z)]
        dpb[sp][f"{a}-{z}"] = {"n": len(x), "rev2R": round(100 * x.rev.mean(), 1) if len(x) else None}
OUT["depth_buckets"] = dpb
# two-proportion z test FRESH vs H1+H2 raw reverse rate
from math import erf, sqrt
a = CR[CR.sp == "FRESH"]; b = CR[CR.sp.isin(["H1", "H2"])]
p1, p2 = a.rev.mean(), b.rev.mean(); pp = (a.rev.sum() + b.rev.sum()) / (len(a) + len(b))
zz = (p1 - p2) / sqrt(pp * (1 - pp) * (1 / len(a) + 1 / len(b)))
OUT["rev_test"] = {"fresh": round(100 * p1, 1), "h12": round(100 * p2, 1), "z": round(zz, 2),
                   "p": round(2 * (1 - 0.5 * (1 + erf(abs(zz) / sqrt(2)))), 4)}
for nm, sub in (("filtered", CR.depth_ok & CR.disp_ok & CR.idm),):
    a = CR[(CR.sp == "FRESH") & sub]; b = CR[CR.sp.isin(["H1", "H2"]) & sub]
    p1, p2 = a.rev.mean(), b.rev.mean(); pp = (a.rev.sum() + b.rev.sum()) / (len(a) + len(b))
    zz = (p1 - p2) / sqrt(pp * (1 - pp) * (1 / len(a) + 1 / len(b)))
    OUT["rev_test_" + nm] = {"fresh": round(100 * p1, 1), "n": len(a), "h12": round(100 * p2, 1), "z": round(zz, 2),
                             "p": round(2 * (1 - 0.5 * (1 + erf(abs(zz) / sqrt(2)))), 4)}
# monthly view of window market + raw reverse rate (2026)
mo = {}
D["m"] = D.day.str[:7]; CR["m"] = CR.day.str[:7]
for m_, d in D[D.day >= "2026-01-01"].groupby("m"):
    c = CR[CR.m == m_]
    mo[m_] = {"w_rng": round(float(d.w_rng.mean()), 1), "atr": round(float(d.atr.mean()), 1), "on_over_rth": round(float(d.on_over_rth.mean()), 2),
              "w_eff": round(float(d.w_eff.mean()), 2), "vix": round(float(d.vix.mean()), 1),
              "cands": len(c), "rev2R": round(100 * c.rev.mean(), 1) if len(c) else None,
              "filt_rev2R": round(100 * c[c.depth_ok & c.disp_ok & c.idm].rev.mean(), 1) if len(c[c.depth_ok & c.disp_ok & c.idm]) else None}
OUT["monthly"] = mo
json.dump(OUT, open(os.path.join(B.HERE, "part12.json"), "w"), indent=1, default=float)
print(json.dumps(OUT, indent=1, default=float))
