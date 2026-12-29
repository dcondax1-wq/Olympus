"""Scores 20 trades 1-5 on ten questions. Reach + web gap come from counts.json / sites-*.json; the rest is judgement, said so in REPORT.md.
Then shakes every judgement score (+-1) and every weight (x0.5 to x2) 20,000 times: how often does each trade win? Run: python score.py"""
import collections, json, os, random
H = os.path.dirname(os.path.abspath(__file__))
cnt = json.load(open(os.path.join(H, "counts.json")))["trades"]
sit = {}
for i in (0, 1):
    sit.update(json.load(open(os.path.join(H, f"sites-{i}.json")))["trades"])
W = dict(job=3, pays=2, owner=2, reach=2, gap=2, open_field=2, quick_proof=2, winter=2, legal=1, samples=1)
#                 job pays owner open quick winter legal samples   (fixed before the totals were looked at)
J = {"roofing": (5, 5, 4, 1, 4, 4, 3, 5), "hvac": (4, 4, 3, 2, 4, 3, 4, 5), "plumbing": (3, 4, 3, 2, 5, 3, 4, 4), "electrical": (3, 3, 4, 3, 4, 3, 4, 1),
     "tree": (3, 2, 5, 4, 5, 3, 4, 1), "landscaping": (3, 3, 4, 3, 3, 4, 4, 3), "decks_fence": (5, 4, 4, 3, 3, 4, 4, 4), "remodeling": (5, 4, 4, 3, 2, 4, 4, 2),
     "concrete_paving": (4, 2, 4, 5, 4, 3, 4, 1), "painting": (3, 3, 5, 4, 4, 3, 4, 1), "restoration": (4, 5, 3, 2, 3, 3, 3, 1), "pool": (4, 2, 3, 3, 2, 3, 4, 1),
     "cleaning": (1, 2, 4, 3, 3, 3, 5, 1), "garage_door": (3, 3, 3, 3, 5, 3, 4, 1), "pest": (2, 3, 3, 3, 4, 2, 4, 1), "med_spa": (3, 4, 2, 1, 3, 3, 1, 3),
     "dental": (4, 4, 1, 1, 2, 3, 2, 5), "law": (5, 5, 1, 1, 1, 3, 1, 3), "auto_repair": (2, 1, 4, 4, 3, 3, 4, 5), "auto_detailing": (1, 1, 5, 4, 4, 2, 5, 5)}
JK = ("job", "pays", "owner", "open_field", "quick_proof", "winter", "legal", "samples")
bins = lambda v, b: 1 + sum(v >= x for x in b)
S, facts = {}, {}
for t, j in J.items():
    c, s = cnt[t], sit[t]
    none = c["no_site"] / c["with_phone"] * (1 - s["none_but_has"] / max(1, s["none_sampled"]))
    bad = s["down_or_parked"] / max(1, s["sampled"])
    weak = s["weak4plus"] / max(1, s["readable"])
    gap = none + (1 - none) * (bad + (1 - bad) * weak)
    tb = os.path.join(H, "tiebreak-" + {"roofing": "roofing", "remodeling": "remodeling_core"}.get(t, "-") + ".json")
    if os.path.exists(tb):                     # the two finalists: the bigger tie-break sample (remodeling = kitchen / bath / basement shops only)
        b = json.load(open(tb))
        c, gap = {**c, "md_callable": b["callable_md"]}, b["web_gap_pct"] / 100
    facts[t] = dict(md_callable=c["md_callable"], web_gap_pct=round(100 * gap), md_with_gap=round(gap * c["md_callable"]))
    S[t] = dict(zip(JK, j), reach=bins(c["md_callable"], (60, 100, 200, 400)), gap=bins(100 * gap, (25, 35, 45, 55)))
tot = lambda s, w: sum(s[k] * w[k] for k in w) / (5 * sum(w.values())) * 100
rank = sorted(S, key=lambda t: -tot(S[t], W))
rng, wins, top3 = random.Random(1228), collections.Counter(), collections.Counter()
N = 20000
for _ in range(N):
    w = {k: v * 2 ** rng.uniform(-1, 1) for k, v in W.items()}
    r = sorted(S, key=lambda t: -tot({k: min(5, max(1, v + (rng.choice((-1, 0, 1)) if k in JK else 0))) for k, v in S[t].items()}, w))
    wins[r[0]] += 1
    top3.update(r[:3])
out = {t: dict(total=round(tot(S[t], W), 1), wins_pct=round(100 * wins[t] / N, 1), top3_pct=round(100 * top3[t] / N, 1), **facts[t], scores=S[t]) for t in rank}
json.dump(dict(weights=W, note="judgement scores except reach and gap", trades=out), open(os.path.join(H, "scores.json"), "w"), indent=1)
print("trade".ljust(16), "total wins% top3% callable gap% withgap ", *[k[:6].rjust(6) for k in W])
for t, v in out.items():
    print(t.ljust(16), str(v["total"]).rjust(5), str(v["wins_pct"]).rjust(5), str(v["top3_pct"]).rjust(5), str(v["md_callable"]).rjust(8), str(v["web_gap_pct"]).rjust(4), str(v["md_with_gap"]).rjust(7), " ", *[str(S[t][k]).rjust(6) for k in W])
