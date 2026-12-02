"""Pre-registered PASS rule (DESIGN.md) over lit_results.json + atlas_results.json -> verdict.json + table rows.
    python -X utf8 research/edge-context-2026-12-02/verdict.py"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
L = json.load(open(os.path.join(HERE, "lit_results.json")))
A = json.load(open(os.path.join(HERE, "atlas_results.json")))
RULES = ("Q1", "Q2", "B1", "B2", "R1", "R2")
H1, H2, OLD = "H1", "H2", "2021-25"
AS = {"H1": "Jan-Jun 2026", "H2": "Jul-Nov 2026", "2021-25": "2021-25"}


def holm(ps):
    ks = sorted(ps, key=lambda k: ps[k])
    m, run, out = len(ks), 0.0, {}
    for i, k in enumerate(ks):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = round(run, 4)
    return out


rows = {}
b = L["baseline"]
for k in RULES:
    v = L["variants"][k]
    why = []
    for s in (H1, H2):
        if v["lit"][s]["net"] <= b["lit"][s]["net"]:
            why.append(f"{s} ${v['lit'][s]['per_month']:,}/mo vs ${b['lit'][s]['per_month']:,}")
        if v["stress"][s]["net"] <= b["stress"][s]["net"]:
            why.append(f"stress {s}")
        if v["lit"][s]["tpw"] < 2.0:
            why.append(f"{s} {v['lit'][s]['tpw']} trades/wk < 2")
        if v["eval"][s]["p10"] < b["eval"][s]["p10"] - 2:
            why.append(f"50K 2-wk pass {s} {v['eval'][s]['p10']} vs {b['eval'][s]['p10']}")
        if v["eval"][s]["f10"] > b["eval"][s]["f10"] + 2:
            why.append(f"50K fail {s}")
    if v["lit"][OLD]["net"] < b["lit"][OLD]["net"]:
        why.append(f"2021-25 ${v['lit'][OLD]['per_month']:,}/mo vs ${b['lit'][OLD]['per_month']:,}")
    rows[f"L-{k}"] = {"bot": "LIT", "rule": k, "p": v["p"], "why": why,
                      "pm": {s: v["lit"][s]["per_month"] for s in (H1, H2, OLD)}, "pf": {s: v["lit"][s]["pf"] for s in (H1, H2, OLD)},
                      "tpw": {s: v["lit"][s]["tpw"] for s in (H1, H2, OLD)}, "dd": {s: v["lit"][s]["dd"] for s in (H1, H2, OLD)},
                      "net": {s: v["lit"][s]["net"] for s in (H1, H2, OLD)},
                      "acct": {s: (v["eval"][s]["p10"], v["eval"][s]["f10"]) for s in (H1, H2)}}
rows["L-live"] = {"bot": "LIT", "rule": "live", "pm": {s: b["lit"][s]["per_month"] for s in (H1, H2, OLD)},
                  "pf": {s: b["lit"][s]["pf"] for s in (H1, H2, OLD)}, "tpw": {s: b["lit"][s]["tpw"] for s in (H1, H2, OLD)},
                  "dd": {s: b["lit"][s]["dd"] for s in (H1, H2, OLD)}, "net": {s: b["lit"][s]["net"] for s in (H1, H2, OLD)},
                  "acct": {s: (b["eval"][s]["p10"], b["eval"][s]["f10"]) for s in (H1, H2)}}
mb, sb, ab = A["money"]["live"], A["stress"]["live"], A["acct25k"]["live"]
for k in ("live",) + RULES:
    v, st, ac = A["money"][k], A["stress"][k], A["acct25k"][k]
    why = []
    if k != "live":
        for s in (H1, H2):
            if v[AS[s]]["net"] <= mb[AS[s]]["net"]:
                why.append(f"{s} ${v[AS[s]]['per_month']:,}/mo vs ${mb[AS[s]]['per_month']:,}")
            if st[AS[s]]["net"] <= sb[AS[s]]["net"]:
                why.append(f"stress {s}")
            if v[AS[s]]["tpw"] < 2.0:
                why.append(f"{s} tpw < 2")
            if ac[AS[s]]["p10"] < ab[AS[s]]["p10"] - 2:
                why.append(f"25K 2-wk pass {s} {ac[AS[s]]['p10']} vs {ab[AS[s]]['p10']}")
            if ac[AS[s]]["f10"] > ab[AS[s]]["f10"] + 2:
                why.append(f"25K fail {s}")
        if v[OLD]["net"] < mb[OLD]["net"]:
            why.append(f"2021-25 ${v[OLD]['per_month']:,}/mo vs ${mb[OLD]['per_month']:,}")
    rows[f"A-{k}"] = {"bot": "ATLAS", "rule": k, "p": A["p"].get(k), "why": why,
                      "pm": {s: v[AS[s]]["per_month"] for s in (H1, H2, OLD)}, "pf": {s: v[AS[s]]["pf"] for s in (H1, H2, OLD)},
                      "tpw": {s: v[AS[s]]["tpw"] for s in (H1, H2, OLD)}, "dd": {s: v[AS[s]]["max_dd"] for s in (H1, H2, OLD)},
                      "net": {s: v[AS[s]]["net"] for s in (H1, H2, OLD)},
                      "acct": {s: (ac[AS[s]]["p10"], ac[AS[s]]["f10"]) for s in (H1, H2)}}
HP = holm({k: r["p"] for k, r in rows.items() if r["rule"] != "live"})
for k, r in rows.items():
    if r["rule"] == "live":
        r["verdict"] = "live"
        continue
    r["holm"] = HP[k]
    gates = not r["why"]
    if HP[k] >= 0.05:
        r["why"] = r["why"] + [f"Holm p {HP[k]}"]
    r["verdict"] = "PASS" if gates and HP[k] < 0.05 else "WATCH" if gates else "NO"
json.dump({"rows": rows, "holm": HP, "calib": {"LIT": L["calib"], "ATLAS": A["calib"]}},
          open(os.path.join(HERE, "verdict.json"), "w"), indent=1)
for k, r in rows.items():
    print(f"| {k} | {r['tpw'][H1]} / {r['tpw'][H2]} | {r['pf'][H1]} / {r['pf'][H2]} / {r['pf'][OLD]} | "
          f"${r['pm'][H1]:,} / ${r['pm'][H2]:,} / ${r['pm'][OLD]:,} | ${r['dd'][H1]:,} / ${r['dd'][H2]:,} | "
          f"{r['acct'][H1][0]} / {r['acct'][H2][0]}% ({r['acct'][H1][1]} / {r['acct'][H2][1]}%) | {r.get('p', '-')} / {r.get('holm', '-')} | "
          f"{r['verdict']} |")
print({k: r["verdict"] for k, r in rows.items()})
