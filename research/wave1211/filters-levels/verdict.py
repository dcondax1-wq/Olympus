"""Pre-registered gates + Holm over all 23 tests (DESIGN.md) -> results.json, summary.json. PAPER RESEARCH ONLY."""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LI = json.load(open(os.path.join(HERE, "lit_raw.json")))
AT = json.load(open(os.path.join(HERE, "atlas_raw.json")))


def holm(ps):
    items = sorted(ps.items(), key=lambda kv: kv[1])
    m, run, out = len(items), 0.0, {}
    for r, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - r) * p))
        out[k] = round(run, 4)
    return out


ps = {f"LIT {k}": v for k, v in LI["raw_p"].items()}
ps.update({f"ATLAS {k}": v for k, v in AT["raw_p"].items()})
assert len(ps) == 23, len(ps)
HP = holm(ps)


def lit_gates(v):
    s, s0 = LI["var"][v]["A"], LI["base"]
    a, b = s["spans"], s0["spans"]
    g = {"picked_H1": a["H1"]["net"] > b["H1"]["net"] and (a["H1"]["pf"] or 0) >= (b["H1"]["pf"] or 0),
         "JulOct_up": a["Jul-Oct"]["net"] > b["Jul-Oct"]["net"], "JulDec3_up": a["H2"]["net"] > b["H2"]["net"],
         "stress_H2_up": s["stress"]["H2"]["net"] > s0["stress"]["H2"]["net"],
         "2021_25_not_worse": a["2021-25"]["net"] >= b["2021-25"]["net"],
         "tpw_2_4": all(2.0 <= (a[sp]["tpw"] or 0) <= 4.0 for sp in ("H1", "H2")),
         "eval50k_2wk_not_worse": all(s["eval50k_harness"][sp]["p10"] >= s0["eval50k_harness"][sp]["p10"] - 2.0 for sp in ("H1", "H2")),
         "holm_p_lt_0.05": HP[f"LIT {v}"] < 0.05}
    g["PASS"] = all(g.values())
    return g


def atlas_gates(v):
    s, s0 = AT["var"][v], AT["base"]
    k25, k0 = AT["acct25k"][v], AT["acct25k"]["live"]
    g = {"picked_H1": s["bt"]["H1"]["net"] > s0["bt"]["H1"]["net"] and (s["bt"]["H1"]["pf"] or 0) >= (s0["bt"]["H1"]["pf"] or 0),
         "H2_up_bt": s["bt"]["H2"]["net"] > s0["bt"]["H2"]["net"], "H2_up_meas": s["meas"]["H2"]["net"] > s0["meas"]["H2"]["net"],
         "stress_H2_up": s["stress"]["H2"]["net"] > s0["stress"]["H2"]["net"],
         "2021_25_not_worse": s["bt"]["2021-25"]["net"] >= s0["bt"]["2021-25"]["net"]
         and s["meas"]["2021-25"]["net"] >= s0["meas"]["2021-25"]["net"],
         "eval25k_2wk_not_worse": all(k25[sp]["p10"] >= k0[sp]["p10"] - 2.0 for sp in ("Jan-Jun 2026", "Jul-Nov 2026")),
         "holm_p_lt_0.05": HP[f"ATLAS {v}"] < 0.05}
    g["PASS"] = all(g.values())
    return g


res = {"holm": HP, "raw_p": ps, "lit": {v: lit_gates(v) for v in LI["raw_p"]}, "atlas": {v: atlas_gates(v) for v in AT["raw_p"]}}
json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1)
npass = sum(g["PASS"] for g in list(res["lit"].values()) + list(res["atlas"].values()))
picked = [f"LIT {v}" for v, g in res["lit"].items() if g["picked_H1"]] + [f"ATLAS {v}" for v, g in res["atlas"].items() if g["picked_H1"]]
print("picked on H1:", picked)
for k in picked:
    st, v = k.split()
    print(k, json.dumps(res[st.lower()][v]))
print("pass:", npass, "holm:", json.dumps(HP))
v6 = LI["var"]["V06"]["A"]
s0 = LI["base"]
summ = {"lane": "filters-levels", "verdict": "PASS" if npass else "REJECT",
        "headline": (f"0 of 23 level filters pass. Closest: LIT V06 (skip when the prior-day value area edge is within 1R ahead) "
                     f"improves every split (Jan-Jun +${v6['spans']['H1']['net'] - s0['spans']['H1']['net']:,}, Jul-Oct "
                     f"+${v6['spans']['Jul-Oct']['net'] - s0['spans']['Jul-Oct']['net']:,}, 2021-25 "
                     f"+${v6['spans']['2021-25']['net'] - s0['spans']['2021-25']['net']:,}) but Holm p "
                     f"{HP['LIT V06']} and 1.9 trades/week Jul-Dec; ATLAS 0 picked."),
        "usd_month": v6["spans"]["Jul-Oct"]["per_month"] - s0["spans"]["Jul-Oct"]["per_month"],
        "trades_week": v6["spans"]["H2"]["tpw"], "pf": v6["spans"]["H2"]["pf"], "oos_ok": False,
        "proposal": "none live; LIT V06 = a lead to re-test on 1m 2027 forward data / pre-registered 5m 2021-25 replication",
        "needs_owner": False}
json.dump(summ, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
print(json.dumps(summ, indent=1))
