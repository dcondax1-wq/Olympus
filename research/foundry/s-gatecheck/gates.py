"""Score gates on the simulated strategies (sims.csv.gz from gatecheck.py): % pass per (true PF x trades/week), rule by rule.

    python -X utf8 research/foundry/s-gatecheck/gates.py     -> power.json + prints the tables
"""
import json
import math
import os
from statistics import NormalDist

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
_N = NormalDist()
CELLS = ["random", "PF1.00", "PF1.10", "PF1.20", "PF1.30", "PF1.50"]
NULLS = ["random", "PF1.00"]
TPW = [1, 3, 10]
FOUNDRY_RULES = ["periods", "placebo_side", "placebo_time", "dsr", "es", "neighbours", "month_share"]


def load():
    parts = sorted(f for f in os.listdir(HERE) if f.startswith("sims_part") and f.endswith(".csv.gz"))
    d = pd.concat([pd.read_csv(os.path.join(HERE, f)) for f in parts] or [pd.read_csv(os.path.join(HERE, "sims.csv.gz"))],
                  ignore_index=True)
    return d


def pz(z):
    return 1 - _N.cdf(z)


# ------------------------------------------------------------------------------- rule library (each: frame -> bool Series)
def r_periods(pf=1.15):
    return lambda d: np.logical_and.reduce([(d[f"{p}_n"] > 0) & (d[f"{p}_net"] > 0) & (d[f"{p}_pf"] >= pf)
                                           for p in ("P1", "P2", "P3", "P4")])


def r_net_all_periods(d):
    return np.logical_and.reduce([(d[f"{p}_n"] > 0) & (d[f"{p}_net"] > 0) for p in ("P1", "P2", "P3", "P4")])


def r_net_3periods(d):            # 2021-25, 2026 H1, 2026 Jul-Oct (the 2-month FRESH window shown, not judged alone)
    return np.logical_and.reduce([(d[f"{p}_n"] > 0) & (d[f"{p}_net"] > 0) for p in ("P1", "P2", "P3")])


def r_pf_blocks(pf1=1.15, pf26=1.10):  # PF over 2021-25 and over all of 2026 (H1 + Jul-Oct + FRESH pooled)
    return lambda d: (d["P1_pf"] >= pf1) & (d["Y26_pf"] >= pf26) & (d["Y26_net"] > 0)


def r_raw_p(col, a):
    return lambda d: d[col] <= a


RULES = {
    "periods": lambda d: d["rule_periods"], "placebo_side": lambda d: d["rule_placebo_side"],
    "placebo_time": lambda d: d["rule_placebo_time"], "dsr": lambda d: d["rule_dsr"], "es": lambda d: d["rule_es"],
    "neighbours": lambda d: d["rule_neighbours"], "month_share": lambda d: d["rule_month_share"],
}


def table(d, rules: dict, cells=CELLS):
    """{cell: {tpw: {"pass": %, "rule %": {...}, "killer": rule failed most often alone-or-first}}}"""
    out = {}
    for c in cells:
        out[c] = {}
        for t in TPW:
            x = d[(d["cell"] == c) & (d["tpw"] == t)]
            ok = {k: np.asarray(f(x), bool) for k, f in rules.items()}
            allok = np.logical_and.reduce(list(ok.values()))
            only = {k: float(np.mean(~v & np.logical_and.reduce([ok[j] for j in ok if j != k] or [np.ones(len(x), bool)])))
                    for k, v in ok.items()}
            fail = {k: round(100 * float(np.mean(~v)), 1) for k, v in ok.items()}
            out[c][t] = {"n": int(len(x)), "pass": round(100 * float(allok.mean()), 2), "fail_pct": fail,
                         "killer": max(fail, key=fail.get), "sole_killer_pct": {k: round(100 * v, 1) for k, v in only.items()}}
    return out


def show(title, tb):
    print(f"\n== {title}  (% of simulated strategies that pass; killer = rule failed most often)")
    print("true edge      | " + " | ".join(f"{t}/wk".rjust(16) for t in TPW))
    for c in tb:
        print(f"{c:14} | " + " | ".join(f"{tb[c][t]['pass']:6.1f}% {tb[c][t]['killer'][:8]:>8}" for t in TPW))


P3 = ("P1", "P2", "P3")
CG = {   # the calibrated gate (GATE_PREREG.md), on the simulated columns
    "periods": lambda d: np.logical_and.reduce([d[f"{p}_net"] > 0 for p in P3]) & (d["Y26_net"] > 0),
    "placebo": lambda d: (d["p_side"] <= 0.05) & (d["p_time"] <= 0.05),
    "sharpe": lambda d: d["dsr1"] >= 0.95,
    "es": lambda d: d["es_net_all"] > 0,
    "neighbours": lambda d: (d["nb1.2_2125"] > 0) & (d["nb1.8_2125"] > 0),
    "month_share": lambda d: (d["month_share"] <= 0.40).fillna(False),
}
NO_PLACEBO_HOLM = {k: v for k, v in RULES.items() if k not in ("placebo_side", "placebo_time")}


if __name__ == "__main__":
    d = load()
    res = {"n_sims": int(len(d)), "foundry": table(d, RULES), "foundry_without_placebo": table(d, NO_PLACEBO_HOLM),
           "calibrated": table(d, CG)}
    show("FOUNDRY GAUNTLET as run (tools/foundry/run.py)", res["foundry"])
    show("FOUNDRY GAUNTLET minus the two Holm placebo rules", res["foundry_without_placebo"])
    show("CALIBRATED GATE (GATE_PREREG.md)", res["calibrated"])
    med = d.groupby(["cell", "tpw"])[["usd_month_250", "maxdd_250", "sr_ann", "P4_n"]].median().round(1)
    res["medians"] = {f"{c}|{t}": r.to_dict() for (c, t), r in med.iterrows()}
    print(med.to_string())
    json.dump(res, open(os.path.join(HERE, "power.json"), "w"), indent=1)
