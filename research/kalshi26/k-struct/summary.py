"""All the counts in one place. python summary.py SCRATCH_FOLDER -> results.json"""
import json
import os
import statistics as st
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1]
j = lambda f: json.load(open(os.path.join(D, f)))
rows = lambda f: [json.loads(x) for x in open(f)] if os.path.exists(f) else []


def minutes(f):
    out = {}
    for c in sorted({r["coin"] for r in rows(f)}):
        R = [r for r in rows(f) if r["coin"] == c and r["minutes"]]
        m = [x for r in R for x in r["minutes"]]
        g = [x["edge"] for x in m if x["edge"] > 1e-6]
        runs = []
        for r in R:
            k = 0
            for x in r["minutes"] + [{"edge": 0}]:
                if x["edge"] > 1e-6:
                    k += 1
                elif k:
                    runs.append(k)
                    k = 0
        out[c] = {"closes_checked": len(R), "minutes": len(m), "minutes_with_gap": len(g), "gaps_of_1c_or_more": sum(x >= .01 for x in g), "largest_gap": max(g, default=0), "longest_minutes_in_a_row": max(runs, default=0)}
    return out


L = defaultdict(list)
for r in rows(os.path.join(HERE, "looks.jsonl")):
    L[r["id"]].append(r)
life = {}
for name, f in (("Kalshi alone", lambda k: k[:3] in ("V1:", "V3:", "V5:", "V7:")), ("Kalshi against Polymarket", lambda k: k.startswith("V8")), ("Polymarket alone", lambda k: k.startswith("V10"))):
    S = [sorted(v, key=lambda r: r["utc"]) for k, v in L.items() if f(k)]
    born = [v for v in S if v[0]["n"] > 0]
    t = {}
    for a, b in ((1, 3), (3, 8), (8, 15), (15, 25), (25, 40), (40, 70)):
        hit = [[r for r in v if a <= (r["utc"] - v[0]["utc"]) / 60 < b] for v in born]
        hit = [h[-1]["n"] > 0 for h in hit if h]
        if hit:
            t[f"{a}-{b} min"] = f"{sum(hit)} of {len(hit)} still there"
    life[name] = {"sets_looked_at_in_the_real_books": len(S), "with_a_gap_at_first_look": len(born), "later": t, "median_profit_first_look": round(st.median([v[0]["profit"] for v in born]), 2) if born else None}
F, P = j("found.json"), j("poly_found.json")
cr = rows(os.path.join(D, "crypto18.jsonl"))
near = defaultdict(list)
for r in rows(os.path.join(D, "near_looks.jsonl")):
    near[r["id"]].append(r)
hold = {"kalshi_look": {k: F[k] for k in ("events", "markets", "utc_from", "utc_to", "counts", "found", "mid_price_false_gaps")} | {"placebo_wrong_way_round": F["placebo_wrong_way_round"]},
        "champion_chains": j("stage_found.json") if os.path.exists(os.path.join(D, "stage_found.json")) else None,
        "polymarket_look": {k: v for k, v in P.items() if k not in ("found", "sets")}, "gap_life": life,
        "near_gaps_watched": {k: [{"utc": r["utc"], "one_set": r["edge1"]} for r in v] for k, v in near.items()},
        "match": j("matchn.json"), "unknown_flags": j("unk.json"),
        "live_hourly_crypto": {"reads": len(cr), "with_gap": sum(1 for r in cr if (r.get("edge") or 0) > 0 or r.get("legs"))},
        "past_minutes_crypto": minutes(os.path.join(D, "hist.jsonl")), "past_minutes_index_close": minutes(os.path.join(D, "histi.jsonl"))}
json.dump(hold, open(os.path.join(HERE, "results.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in hold.items() if k not in ("kalshi_look", "polymarket_look", "champion_chains", "near_gaps_watched")}, indent=1))
