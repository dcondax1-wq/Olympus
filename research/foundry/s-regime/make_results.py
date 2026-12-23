"""s-regime: raw_results.json -> results.json (WAVE_BRIEF schema) with the WAVE2 tier per variant.
    python -X utf8 research/foundry/s-regime/make_results.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(os.path.join(HERE, "raw_results.json")))
V = r["variants"]
SRC = {"MAIN": "Ang & Bekaert 2002 + Lo 2004 (routing), Baltussen et al. 2021 (gamma), Crabel 1990 (compression), Connors VIX stretch",
       "NB_S1": "neighbour of MAIN", "NB_S3": "neighbour of MAIN", "GAMMA_ONLY": "Baltussen, Da, Lammers, Martens 2021",
       "COMPRESS_ONLY": "Crabel 1990", "SLOPE_ONLY": "Lo 2004 / trend persistence", "STRETCH_ONLY": "Connors & Alvarez VIX stretch",
       "SWAPPED": "diagnostic (families on the wrong days)", "UNGATED": "reference (same members, every day)"}
NAME = {"MAIN": "Regime switch: 4-vote day class (gamma, compression, slope, vol stretch), |S|>=2, VXN>q90 stand aside",
        "GAMMA_ONLY": "Regime switch by dealer gamma sign only", "COMPRESS_ONLY": "Regime switch by prior range / ATR20 only",
        "SLOPE_ONLY": "Regime switch by 20-day slope / ATR20 only", "STRETCH_ONLY": "Regime switch by VXN stretch vs 10-day mean only",
        "SWAPPED": "Regime switch, families swapped (diagnostic)", "UNGATED": "Same members, no gate (reference)"}
PROP = ("intraday members flat by 16:00 ET fit every MFFU account; WVB (trend member) holds up to 5 days = needs overnight holds, "
        "which no MFFU account allows (intraday only, flat 16:10 ET); without WVB the MAIN book is still positive in every period")


def tier(k, v):
    per = v["periods"]
    allpos = all(p["net"] > 0 for p in per)
    allpf = all((p["pf"] or 0) >= 1.15 for p in per)
    n = v.get("nulls") or {}
    nb = [V["NB_S1"]["periods"][0]["net"], V["NB_S3"]["periods"][0]["net"]] if k == "MAIN" else [None, None]
    nbok = all(x is not None and x > 0 for x in nb)
    strong = (allpos and allpf and n.get("p_side", 1) < 0.05 and n.get("p_time", 1) < 0.05 and (v["dsr"] or 0) >= 0.95
              and v["es"]["net_2021_25"] > 0 and nbok and v["month_share_max"] <= 0.40)
    watch = (allpos and (per[0]["pf"] or 0) >= 1.10 and (v["pf_2026_combined"] or 0) >= 1.10
             and min(n.get("p_side", 1), n.get("p_time", 1)) < 0.10 and nbok)
    return ("STRONG" if strong else "WATCH" if watch else "FAIL"), nb


out = []
for k in ("MAIN", "GAMMA_ONLY", "COMPRESS_ONLY", "SLOPE_ONLY", "STRETCH_ONLY", "SWAPPED", "UNGATED"):
    v = V[k]
    t, nb = tier(k, v)
    if k in ("SWAPPED", "UNGATED"):
        t = "FAIL"
    n = v.get("nulls") or {}
    fails = []
    for p in v["periods"]:
        if not (p["net"] > 0 and (p["pf"] or 0) >= 1.15):
            fails.append(f"{p['name']} net {p['net']:,.0f} PF {p['pf']}")
    why = "; ".join(fails) or "every period net > 0, PF >= 1.15"
    why += f"; placebo time {n.get('p_time')} side {n.get('p_side')}; DSR {v['dsr']}; ES 2025 net {v['es']['net_2021_25']:,.0f}"
    out.append({"id": f"RG-{k}", "name": NAME.get(k, k), "source": SRC[k], "family": "regime switching",
                "data": "NQ 5m/1h trades of 17 foundry members (lane code / lane trade files), NQ RTH day table, VXN/VIX, GEX_1d",
                "params": {"vote_cut": 2, "thresholds_2021_25": r["thresholds_2021_25"]} if k == "MAIN" else {"router": k},
                "neighbours": ([{"name": "NB_S1 |S|>=1", "net_2021_25": nb[0], "periods": V["NB_S1"]["periods"]},
                                {"name": "NB_S3 |S|>=3", "net_2021_25": nb[1], "periods": V["NB_S3"]["periods"]}] if k == "MAIN" else []),
                "variants": 9 if k == "MAIN" else 1, "periods": v["periods"], "es": v["es"],
                "placebo_p_side": n.get("p_side"), "placebo_p_time": n.get("p_time"),
                "placebo_note": "regime nulls: p_time = day-class labels permuted (same counts); p_side = members reassigned to families at random",
                "dsr": v["dsr"], "month_share_max": v["month_share_max"], "pf_2026_combined": v["pf_2026_combined"],
                "net_2026_combined": v["net_2026_combined"],
                "eval": {kk: vv for kk, vv in v["eval"].items()}, "corr_live": v["corr_live"], "class_days": v.get("class_days"),
                "by_family": v["by_family"], "by_member": v["by_member"], "prop_note": PROP, "verdict": t, "why": why})
json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1)
for x in out:
    print(x["id"], x["verdict"], x["why"])
