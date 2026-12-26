"""Lane s-es, part Q (after retune.py for h = 0..4). python -X utf8 research/wave26/s-es/mirror.py <folder> -> mirror.json"""
import json, os, sys
import numpy as np
S = sys.argv[1]; raw = [json.load(open(f"{S}/raw{h}.json")) for h in range(5)]; R = {}
for m in ("EMA", "SR"):
    A = [r[m] for r in raw]; keys = sorted(set.intersection(*(set(a) for a in A))); X = np.array([[a[k] for k in keys] for a in A], float)      # offset x rule x [n1 sum1 mean1 n2 sum2 mean2]
    o = {}
    for h in range(5):
        ok = np.flatnonzero(X[h, :, 0] >= 15); top = ok[np.argsort(-X[h, ok, 1])[:max(5, len(ok) // 100)]]
        r = lambda j, c: float(X[j, top, c + 1].sum() / X[j, top, c].sum()); oth = [j for j in range(5) if j != h]
        o[f"tuned on +{h}"] = dict(rules=len(top), r_where_tuned=round(r(h, 0), 3), r_on_other_four=round(float(np.mean([r(j, 0) for j in oth])), 3), kept=round(float(np.mean([r(j, 0) for j in oth])) / r(h, 0), 2),
                                   later_same=round(r(h, 3), 3), later_other=round(float(np.mean([r(j, 3) for j in oth])), 3))
    o["average rule"] = {f"+{h}": [round(float(X[h, :, 1].sum() / X[h, :, 0].sum()), 3), round(float(X[h, :, 4].sum() / X[h, :, 3].sum()), 3)] for h in range(5)}; R[m] = o
json.dump(R, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mirror.json"), "w"), indent=1); [print(m, k, v) for m, o in R.items() for k, v in o.items()]
