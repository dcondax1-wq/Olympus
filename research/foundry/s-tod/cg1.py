"""CG-1 re-score of s-tod (lead gate update 2026-12-23, s-gatecheck 1d262ca3). Reads results.json + trades csv; no re-run.
    python -X utf8 research/foundry/s-tod/cg1.py   -> cg1.json"""
import json, os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "quant")); import harness as H  # noqa: E402
out = []
for r in json.load(open(os.path.join(HERE, "results.json"))):
    tr = pd.read_csv(os.path.join(HERE, f"trades_{r['id']}_NQ.csv"), parse_dates=["day"])
    es = pd.read_csv(os.path.join(HERE, f"trades_{r['id']}_ES.csv"))
    P = {p["name"]: p["net"] for p in r["periods"]}
    n26 = float(tr.loc[tr["day"] >= "2026-01-01", "usd"].sum())
    dsr1 = H.deflated_sharpe(H.daily(tr, end="2026-12-22"), 1).get("dsr")
    es_all = float(es["usd"].sum()) if len(es) else 0.0
    nb = [n["periods"][0]["net"] for n in r["neighbours"]]
    chk = {"1_periods": P["2021-10..2025-12"] > 0 and P["2026H1"] > 0 and P["2026Jul1-Oct16"] > 0 and n26 > 0,
           "2_placebo": (r["placebo_p_side"] or 1) <= 0.05 and (r["placebo_p_time"] or 1) <= 0.05,
           "3_dsr_n1": (dsr1 or 0) >= 0.95, "4_es_all": es_all > 0, "5_neighbours": all(x > 0 for x in nb),
           "6_month_share": r["month_share_max"] is not None and r["month_share_max"] <= 0.40}
    out.append({"id": r["id"], "cg1": "PASS" if all(chk.values()) else "FAIL", "checks": chk, "net_2026": round(n26),
                "dsr_n1": dsr1, "es_all_net": round(es_all), "old_verdict": r["verdict"],
                "failed": [k for k, v in chk.items() if not v]})
    print(r["id"], out[-1]["cg1"], out[-1]["failed"], "2026", round(n26), "dsr1", dsr1, "ES", round(es_all))
json.dump(out, open(os.path.join(HERE, "cg1.json"), "w"), indent=1)
