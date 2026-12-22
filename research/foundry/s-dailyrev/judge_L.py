"""Addendum (lead note 2026-12-22): judge the pre-registered MFFU-legal L form (PREREG 875084d4) with the full gauntlet.
L neighbours = the pre-registered neighbour parameters in the L form (sensitivity only, +8 variants -> 28 in all)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run as R
H = R.H
NV = 28
out = []
for sid, name, src, main, neigh in R.STRATS:
    sig = {k: R.signals("NQ", sid, p, "L") for k, p in (("main", main), ("down", neigh[0]), ("up", neigh[1]))}
    sig["es"] = R.signals("ES", sid, main, "L")
    tr = {k: H.simulate(v, "ES" if k == "es" else "NQ", **R.SIM) for k, v in sig.items()}
    per = {k: R.per_period(t, "ES" if k == "es" else "NQ")[0] for k, t in tr.items()}
    ps = H.placebo(sig["main"], "NQ", 200, "direction", sim_kw=R.SIM)["p"]
    pt = H.placebo(sig["main"], "NQ", 200, "time", sim_kw=R.SIM)["p"]
    dly = H.daily(tr["main"], sym="NQ")
    dsr = H.deflated_sharpe(dly, NV).get("dsr")
    ms = R.month_share(tr["main"])
    st = H.stats(tr["main"], sym="NQ")
    pf26, _ = R.combined(tr["main"], "2026-01-01", H.END)
    why = [f"{p['name']} PF {p['pf']} net {p['net']:+.0f}" for p in per["main"]
           if not (p["net"] > 0 and p["pf"] is not None and p["pf"] >= H.SURVIVE_PF)]
    if ps >= .05: why.append(f"placebo side p {ps}")
    if pt >= .05: why.append(f"placebo time p {pt}")
    if not (dsr or 0) >= .95: why.append(f"DSR {dsr}")
    es0 = per["es"][0]
    if es0["trades"] == 0: why.append("ES 2021-25: no ES trades yet")
    elif es0["net"] <= 0: why.append(f"ES 2025 net {es0['net']:+.0f}")
    for k in ("down", "up"):
        if per[k][0]["net"] <= 0: why.append(f"neighbour {k} 2021-25 net {per[k][0]['net']:+.0f}")
    if ms is None or ms > .4: why.append(f"top month share {ms}")
    pf21 = per["main"][0]["pf"]
    watch = (all(p["net"] > 0 for p in per["main"]) and (pf21 or 0) >= 1.1 and (pf26 or 0) >= 1.1 and min(ps, pt) < .1
             and per["down"][0]["net"] > 0 and per["up"][0]["net"] > 0)
    v = "STRONG" if not why else ("WATCH" if watch else "FAIL")
    out.append({"id": sid + "L", "name": name + " - MFFU form 18:00->15:55", "source": src, "family": "s-dailyrev",
                "params": {"main": main}, "neighbours": {"down": per["down"], "up": per["up"]}, "variants": 3,
                "periods": per["main"], "per_week": float(st.loc["ALL", "tr_wk"]), "es": {"periods": per["es"]},
                "placebo_p_side": ps, "placebo_p_time": pt, "dsr": dsr, "month_share_max": ms,
                "eval": R.eval_odds(tr["main"], "NQ"), "corr_live": H.corr_with_current(dly),
                "prop_note": "fits every MFFU account (one CME session per leg, flat 15:55, no weekend)",
                "verdict": v, "why": "; ".join(why) or "passes every gauntlet line"})
    print(sid, v, "; ".join(why), out[-1]["eval"])
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results_L.json"), "w"), indent=1, default=float)
