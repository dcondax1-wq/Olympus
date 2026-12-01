"""DOL targets: pre-registered pick + PASS rule (DESIGN.md) over lit_results.json + atlas_results.json -> verdict.json + markdown rows.
    python -X utf8 research/dol-targets-2026-12-01/verdict.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
L = json.load(open(os.path.join(HERE, "lit_results.json")))
A = json.load(open(os.path.join(HERE, "atlas_results.json")))
H1, H2, OLD = "Jan-Jun 2026", "Jul-Nov 2026", "2021-25"
LMAP = {H1: "H1", H2: "H2", OLD: "2021-25"}
RULES = tuple(f"{r}{m}" for r in "ABCDE" for m in ("1.0", "1.5"))


def holm(ps):
    ks = sorted(ps, key=lambda k: ps[k])
    m, run, out = len(ks), 0.0, {}
    for i, k in enumerate(ks):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = round(run, 4)
    return out


rows = {}
for fam in ("EMA", "MD", "SR", "ALL"):
    base = A["money_500"][f"{fam} live"]
    bst = A["money_500_stress"][f"{fam} live"]
    for rn in RULES:
        k = f"{fam} {rn}"
        x, xs = A["money_500"][k], A["money_500_stress"][k]
        rows[k] = {"fam": fam, "pm": {s: x[s]["per_month"] for s in (H1, H2, OLD)}, "pm0": {s: base[s]["per_month"] for s in (H1, H2, OLD)},
                   "net": {s: x[s]["net"] for s in (H1, H2, OLD)}, "net0": {s: base[s]["net"] for s in (H1, H2, OLD)},
                   "snet": {s: xs[s]["net"] for s in (H1, H2, OLD)}, "snet0": {s: bst[s]["net"] for s in (H1, H2, OLD)},
                   "pf": {s: x[s]["pf"] for s in (H1, H2, OLD)}, "p": A["p"][k], "tr": {s: x[s]["trades"] for s in (H1, H2, OLD)},
                   "tr0": {s: base[s]["trades"] for s in (H1, H2, OLD)}}
lb = L["baseline"]
for rn in RULES:
    v = L["variants"][rn]
    rows[f"LIT {rn}"] = {"fam": "LIT", "pm": {s: v["lit"][LMAP[s]]["per_month"] for s in (H1, H2, OLD)},
                         "pm0": {s: lb["lit"][LMAP[s]]["per_month"] for s in (H1, H2, OLD)},
                         "net": {s: v["lit"][LMAP[s]]["net"] for s in (H1, H2, OLD)}, "net0": {s: lb["lit"][LMAP[s]]["net"] for s in (H1, H2, OLD)},
                         "snet": {s: v["stress"][LMAP[s]]["net"] for s in (H1, H2, OLD)},
                         "snet0": {s: lb["stress"][LMAP[s]]["net"] for s in (H1, H2, OLD)},
                         "pf": {s: v["lit"][LMAP[s]]["pf"] for s in (H1, H2, OLD)}, "p": v["p"],
                         "tr": {s: v["lit"][LMAP[s]]["n"] for s in (H1, H2, OLD)}, "tr0": {s: lb["lit"][LMAP[s]]["n"] for s in (H1, H2, OLD)},
                         "eval": {s: v["eval"][s] for s in ("H1", "H2")}, "eval0": {s: lb["eval"][s] for s in ("H1", "H2")}}
HP = holm({k: r["p"] for k, r in rows.items()})
A25 = A.get("atlas_25k", {})
B25 = A25.get("ATLAS live")
picks = {}
for fam in ("EMA", "MD", "SR", "ALL", "LIT"):
    c = [(r["net"][H1], k) for k, r in rows.items() if r["fam"] == fam and r["net"][H1] > r["net0"][H1]]
    picks[fam] = max(c)[1] if c else None
for k, r in rows.items():
    why = []
    for s in (H1, H2):
        if r["net"][s] <= r["net0"][s]:
            why.append(f"{s} ${r['pm'][s]:,}/mo vs live ${r['pm0'][s]:,}")
        if r["snet"][s] <= r["snet0"][s]:
            why.append(f"stress {s}")
    if r["net"][OLD] < r["net0"][OLD]:
        why.append(f"2021-25 ${r['pm'][OLD]:,}/mo vs ${r['pm0'][OLD]:,}")
    if r["tr"] != r["tr0"]:
        why.append(f"trades {r['tr']} vs {r['tr0']}")
    a = A25.get(k if r["fam"] != "LIT" else "-")
    if a and B25:
        for s in (H1, H2):
            if a[s]["p10"] < B25[s]["p10"] - 2:
                why.append(f"25K 2-wk pass {s} {a[s]['p10']} vs {B25[s]['p10']}")
            if a[s]["dead10"] > B25[s]["dead10"] + 2:
                why.append(f"25K fail+stuck {s} {a[s]['dead10']} vs {B25[s]['dead10']}")
    if r["fam"] == "LIT":
        for s in ("H1", "H2"):
            if r["eval"][s]["net"] <= r["eval0"][s]["net"]:
                why.append(f"50K eval {s} ${r['eval'][s]['net']:,} vs ${r['eval0'][s]['net']:,}")
            if r["eval"][s]["f10"] > r["eval0"][s]["f10"]:
                why.append(f"50K fail {s}")
    gates = not why
    r["holm"] = HP[k]
    if HP[k] >= 0.05:
        why.append(f"Holm p {HP[k]}")
    r["pick"] = picks[r["fam"]] == k
    r["verdict"] = ("PASS" if gates and HP[k] < 0.05 else "WATCH" if gates else "NO") if r["pick"] else "NO (not the Jan-Jun pick)" if gates else "NO"
    r["why"] = why
json.dump({"picks": picks, "holm": HP, "rows": rows}, open(os.path.join(HERE, "verdict.json"), "w"), indent=1)
print("picks", picks)
for k, r in rows.items():
    a = A25.get(k)
    e = (f" | 25K 2wk {a[H1]['p10']}/{a[H2]['p10']} paid3m {a[H1]['fund_paid_share_3m']}/{a[H2]['fund_paid_share_3m']}%"
         f" ${a[H1]['fund_paid_3m']}/{a[H2]['fund_paid_3m']}") if a else ""
    if r["fam"] == "LIT":
        e = f" | 50K eval ${r['eval']['H1']['net']:,}/{r['eval']['H2']['net']:,} pass {r['eval']['H1']['p10']}/{r['eval']['H2']['p10']}"
    print(f"{k:8s} {r['pm'][H1]:>6,} ({r['pm0'][H1]:,}) {r['pm'][H2]:>6,} ({r['pm0'][H2]:,}) {r['pm'][OLD]:>6,} ({r['pm0'][OLD]:,}) "
          f"p {r['p']} holm {r['holm']} {r['verdict']}{e}")
if B25:
    print("25K live", {s: (B25[s]["p10"], B25[s]["dead10"], B25[s]["fund_paid_share_3m"], B25[s]["fund_paid_3m"],
                           B25[s]["first_pay_med_sessions"]) for s in B25})

print("holm n", len(HP), "min raw p", min(r["p"] for r in rows.values()), "min holm", min(HP.values()))
print("verdicts", {k: r["verdict"] for k, r in rows.items() if r["verdict"] != "NO"})
