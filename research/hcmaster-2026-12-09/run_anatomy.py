"""hcmaster 2026-12-09 steps 1-2: reproduce HC / HP and take their wins and losses apart. Paper research only.

    python -X utf8 research/hcmaster-2026-12-09/run_anatomy.py        -> anatomy.json (+ printed tables)

(a) the 44 real order-flow sessions (HC and HP, engine/of_candidates frozen code);
(b) HP on the TradingView NQ1! 5m futures bars 2021-10-18..2026-12-03 (the same frozen signal() on sessions built in the same shape).
The anatomy that DESIGN.md is built from uses ONLY the 2021-24 pick period of (b) (the check periods stay unseen), plus (a).
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as M  # noqa: E402
from common import C  # noqa: E402

PICK = M.PERIODS[0]


def hp_trades(S, name="HP"):
    out = []
    for s in S:
        a = C.signal(name, s)
        if not a:
            continue
        t = M.sim(s, 12, a["dir"], a["stop"], C.CAPS[name], name=name)
        assert abs(t["usd"] - a["usd"]) < 1e-9, (s["date"], a["usd"], t["usd"])
        out.append((s, t))
    return out


def features(s, t):
    o, h, l, c, v = s["o"], s["h"], s["l"], s["c"], s["vol"]
    d, x = t["dir"], s.get("x", {})
    fh, fl = h[:12].max(), l[:12].min()
    rng = fh - fl
    atr = x.get("atr")
    tp = (h[:12] + l[:12] + c[:12]) / 3
    vw = float((tp * v[:12]).sum() / v[:12].sum()) if v[:12].sum() > 0 else float(tp.mean())
    f = {"wd": x.get("wd"), "vix": x.get("vix"),
         "fh_atr": rng / atr if atr else None, "risk_atr": t["risk_pts"] / atr if atr else None,
         "close_loc": ((c[11] - fl) / rng if d > 0 else (fh - c[11]) / rng) if rng > 0 else None,
         "move_fh": abs(c[11] - o[0]) / rng if rng > 0 else None,
         "vwap_R": (c[11] - vw) * d / t["risk_pts"],
         "last30_R": (c[11] - c[5]) * d / t["risk_pts"],       # second half-hour of the first hour, with the trade
         "gap_atr": (o[0] - x["pc"]) * d / atr if atr and x.get("pc") is not None else None,
         "on_atr": (x["onh"] - x["onl"]) / atr if atr and x.get("onh") is not None else None,
         "pd_trend": int(np.sign((x["pc"] - x["po"]) * d)) if x.get("pc") is not None else None,
         "t5": int(np.sign((x["pc"] - x["c5"]) * d)) if x.get("c5") is not None else None,
         "t20": int(np.sign((x["pc"] - x["c20"]) * d)) if x.get("c20") is not None else None,
         "beyond_pd": None}
    lv = s["lv"]
    if lv.get("pdh") is not None:
        f["beyond_pd"] = int((c[11] > lv["pdh"]) if d > 0 else (c[11] < lv["pdl"]))
    return f


def bucket_table(rows, key, edges=None, labels=None):
    """rows: (feature dict, trade). -> list of {bucket, n, win, mean_R, pf, net}."""
    vals = [(f[key], t) for f, t in rows if f.get(key) is not None]
    if not vals:
        return []
    out = []
    if edges is None:                                         # categorical
        cats = sorted(set(v for v, _ in vals))
        groups = [(str(cv), [t for v, t in vals if v == cv]) for cv in cats]
    else:
        groups = []
        for i in range(len(edges) - 1):
            lo, hi = edges[i], edges[i + 1]
            groups.append((labels[i] if labels else f"{lo:.2f}-{hi:.2f}", [t for v, t in vals if lo <= v < hi]))
    for nm, tr in groups:
        if not tr:
            continue
        u = np.array([t["usd"] for t in tr])
        gl = -u[u < 0].sum()
        out.append({"b": nm, "n": len(tr), "win": round(float((u > 0).mean()), 2), "mean_R": round(float(np.mean([t["R"] for t in tr])), 3),
                    "pf": round(float(u[u > 0].sum() / gl), 2) if gl else None, "net": round(float(u.sum()))})
    return out


def terciles(rows, key):
    v = np.array([f[key] for f, _ in rows if f.get(key) is not None], float)
    q = np.quantile(v, [1 / 3, 2 / 3])
    return [-1e9, float(q[0]), float(q[1]), 1e9], [f"low <{q[0]:.2f}", f"mid", f"high >={q[1]:.2f}"]


def win_vs_loss(rows, keys):
    W = [(f, t) for f, t in rows if t["usd"] > 0]
    Lo = [(f, t) for f, t in rows if t["usd"] <= 0]
    out = {}
    for k in keys:
        a = [f[k] for f, _ in W if f.get(k) is not None]
        b = [f[k] for f, _ in Lo if f.get(k) is not None]
        out[k] = {"win_median": round(float(np.median(a)), 3) if a else None, "loss_median": round(float(np.median(b)), 3) if b else None,
                  "win_mean": round(float(np.mean(a)), 3) if a else None, "loss_mean": round(float(np.mean(b)), 3) if b else None}
    return out


def path_anatomy(pairs):
    tr = [t for _, t in pairs]
    ex = {}
    for t in tr:
        ex.setdefault(t["exit"], []).append(t)
    out = {"exits": {k: {"n": len(v), "net": round(sum(t["usd"] for t in v)), "mean_R": round(float(np.mean([t["R"] for t in v])), 3),
                         "median_bars": int(np.median([t["bars"] for t in v]))} for k, v in sorted(ex.items())}}
    W = [t for t in tr if t["usd"] > 0]
    Lo = [t for t in tr if t["usd"] <= 0]
    stops = [t for t in tr if t["exit"] == "stop"]
    q = lambda a, p: round(float(np.quantile(a, p)), 2) if len(a) else None  # noqa: E731
    out["winners"] = {"n": len(W), "mfe_R_median": q([t["mfe_R"] for t in W], .5), "mae_R_median": q([t["mae_R"] for t in W], .5),
                      "mae_R_p80": q([t["mae_R"] for t in W], .8), "mfe_day_R_median": q([t["mfe_day_R"] for t in W], .5),
                      "share_mae_over_0.5R": round(float(np.mean([t["mae_R"] > 0.5 for t in W])), 3) if W else None}
    out["losers"] = {"n": len(Lo), "mfe_R_median": q([t["mfe_R"] for t in Lo], .5), "mae_R_median": q([t["mae_R"] for t in Lo], .5),
                     "share_up_1R_first": round(float(np.mean([t["up1"] for t in Lo])), 3) if Lo else None,
                     "share_up_0.5R_first": round(float(np.mean([t["mfe_R"] >= 0.5 for t in Lo])), 3) if Lo else None,
                     "share_never_0.25R": round(float(np.mean([t["mfe_R"] < 0.25 for t in Lo])), 3) if Lo else None}
    out["stopped"] = {"n": len(stops), "median_bars": int(np.median([t["bars"] for t in stops])) if stops else None,
                      "share_stopped_by_11:30": round(float(np.mean([t["exit_hm"] <= 1130 for t in stops])), 3) if stops else None}
    tg = [t for t in tr if t["exit"] == "target"]
    out["targets"] = {"n": len(tg), "median_bars": int(np.median([t["bars"] for t in tg])) if tg else None,
                      "share_day_mfe_over_3R": round(float(np.mean([t["mfe_day_R"] >= 3 for t in tg])), 3) if tg else None}
    cl = [t for t in tr if t["exit"] == "close"]
    out["close_exits"] = {"n": len(cl), "mfe_R_median": q([t["mfe_R"] for t in cl], .5),
                          "share_reached_1R": round(float(np.mean([t["mfe_R"] >= 1 for t in cl])), 3) if cl else None,
                          "share_reached_1.5R": round(float(np.mean([t["mfe_R"] >= 1.5 for t in cl])), 3) if cl else None,
                          "net": round(sum(t["usd"] for t in cl))}
    # MFE ladder: share of all trades whose MFE (before exit) reached k R, and the R a fixed target there would have paid ignoring stop order
    out["mfe_ladder"] = {str(k): round(float(np.mean([t["mfe_R"] >= k for t in tr])), 3) for k in (0.5, 1, 1.5, 2)}
    # MFE over the whole rest of the session (descriptive only)
    out["day_mfe_ladder"] = {str(k): round(float(np.mean([t["mfe_day_R"] >= k for t in tr])), 3) for k in (1, 2, 3, 4)}
    return out


def by_hour_of_exit(pairs):
    out = {}
    for _, t in pairs:
        if t["exit"] in ("stop", "target"):
            hh = f"{t['exit_hm'] // 100:02d}h"
            out.setdefault(t["exit"], {}).setdefault(hh, 0)
            out[t["exit"]][hh] += 1
    return out


def time_slices(S, pairs):
    """If we held to a fixed time instead (no target, same stop): mean R by exit time (pick period only). Descriptive."""
    out = {}
    for hm in (1130, 1230, 1330, 1430, 1555):
        tr = [M.sim(s, 12, t["dir"], t["stop"], 200, tgt_r=None, exit_hm=hm) for s, t in pairs]
        tr = [x for x in tr if x]
        out[str(hm)] = {"mean_R": round(float(np.mean([x["R"] for x in tr])), 3), "net": round(sum(x["usd"] for x in tr))}
    return out


def flow_anatomy(Sof):
    """(a): HC vs HP on the real order-flow days, with CVD strength / slope / entry-bar delta / flow after entry."""
    rows = []
    for s in Sof:
        a = C.signal("HP", s)
        if not a:
            continue
        t = M.sim(s, 12, a["dir"], a["stop"], 200, name="HP")
        d, D, v = a["dir"], s["delta"], s["vol"]
        cv = float(D[:12].sum())
        f = {"date": s["date"], "dir": d, "usd": round(t["usd"], 1), "R": round(t["R"], 2), "exit": t["exit"],
             "mfe_R": round(t["mfe_R"], 2), "mae_R": round(t["mae_R"], 2),
             "hc": bool(cv != 0 and (cv > 0) == (d > 0)),
             "cvd_with": cv * d, "cvd_share": cv * d / max(float(v[:12].sum()), 1),
             "cvd_slope": float(D[6:12].sum() - D[:6].sum()) * d,
             "delta_entry_bar": float(D[11]) * d,
             "flow_after_30m": float(D[12:18].sum()) * d}
        rows.append(f)
    hc = [r for r in rows if r["hc"]]
    hp_only = [r for r in rows if not r["hc"]]

    def sm(rr):
        if not rr:
            return {"n": 0}
        u = np.array([r["usd"] for r in rr])
        gl = -u[u < 0].sum()
        return {"n": len(rr), "net": round(float(u.sum())), "pf": round(float(u[u > 0].sum() / gl), 2) if gl else None,
                "win": round(float((u > 0).mean()), 2), "mean_R": round(float(np.mean([r["R"] for r in rr])), 3)}
    W = [r for r in rows if r["usd"] > 0]
    Lo = [r for r in rows if r["usd"] <= 0]
    comp = {}
    for k in ("cvd_with", "cvd_share", "cvd_slope", "delta_entry_bar", "flow_after_30m"):
        comp[k] = {"win_median": round(float(np.median([r[k] for r in W])), 3) if W else None,
                   "loss_median": round(float(np.median([r[k] for r in Lo])), 3) if Lo else None}
    post = {"flow_after_with": sm([r for r in rows if r["flow_after_30m"] > 0]),
            "flow_after_against": sm([r for r in rows if r["flow_after_30m"] <= 0])}
    slope = {"slope_with": sm([r for r in hc if r["cvd_slope"] > 0]), "slope_against": sm([r for r in hc if r["cvd_slope"] <= 0])}
    ent = {"entry_bar_delta_with": sm([r for r in rows if r["delta_entry_bar"] > 0]),
           "entry_bar_delta_against": sm([r for r in rows if r["delta_entry_bar"] <= 0])}
    return {"sessions": len(Sof), "HP": sm(rows), "HC": sm(hc), "HP_flow_against": sm(hp_only), "win_vs_loss": comp,
            "after_entry": post, "hc_by_cvd_slope": slope, "by_entry_bar_delta": ent, "rows": rows}


def main():
    S = M.bar_sessions()
    pairs = hp_trades(S)
    trb = [t for _, t in pairs]
    out = {"bars": {"sessions": len(S), "first": S[0]["date"], "last": S[-1]["date"], "HP": M.period_stats(trb, S)}}
    Sof = M.of_sessions()
    of = {}
    for nm in ("HC", "HP"):
        pr = hp_trades(Sof, nm)
        st = M.stats([t for _, t in pr], len(Sof))
        st["mfe_R_median"] = round(float(np.median([t["mfe_R"] for _, t in pr])), 2)
        st["mae_R_median"] = round(float(np.median([t["mae_R"] for _, t in pr])), 2)
        st["exits"] = {k: sum(1 for _, t in pr if t["exit"] == k) for k in ("target", "stop", "close")}
        of[nm] = st
    out["of44"] = {"sessions": len(Sof), "first": Sof[0]["date"], "last": Sof[-1]["date"], **of}
    pick = [(s, t) for s, t in pairs if PICK[1] <= t["date"] <= PICK[2]]
    rows = [(features(s, t), t) for s, t in pick]
    nd = M.news_days()
    for f, t in rows:
        f["news_am"] = int(t["date"] in nd["am"])
        f["news_pm"] = int(t["date"] in nd["pm"])
    keys = ("fh_atr", "risk_atr", "close_loc", "move_fh", "vwap_R", "last30_R", "gap_atr", "on_atr", "vix")
    an = {"period": PICK[0], "n": len(rows), "path": path_anatomy(pick), "exit_hours": by_hour_of_exit(pick),
          "hold_to_time_no_target": time_slices(S, pick), "win_vs_loss": win_vs_loss(rows, keys), "buckets": {}}
    for k in keys:
        e, lb = terciles(rows, k)
        an["buckets"][k] = bucket_table(rows, k, e, lb)
    an["buckets"]["vix_band"] = bucket_table(rows, "vix", [0, 15, 20, 25, 99], ["<15", "15-20", "20-25", ">=25"])
    for k in ("wd", "pd_trend", "t5", "t20", "beyond_pd", "news_am", "news_pm"):
        an["buckets"][k] = bucket_table(rows, k)
    an["buckets"]["dir"] = bucket_table([({"dir": t["dir"]}, t) for _, t in rows], "dir")
    out["anatomy_2021_24"] = an
    out["flow44"] = flow_anatomy(Sof)
    with open(os.path.join(HERE, "anatomy.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, default=float)
    return out


if __name__ == "__main__":
    r = main()
    print(json.dumps({k: v for k, v in r.items() if k != "flow44"}, indent=1, default=float)[:20000])
    f = r["flow44"]
    print(json.dumps({k: v for k, v in f.items() if k != "rows"}, indent=1, default=float))
