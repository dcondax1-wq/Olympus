"""From where the accounts stand (states read from foundry s-size, 12-23): live size against fixed $; and when to stop buying evals."""
import json, os, sys
import numpy as np
import sim as S
t, s = S.load(); L, n = S.pools(t, s); base = L["O"][0]
L["W"] = (S.pack(t, s, "2021-10-18", "2026-12-22", slip=5.0), 0.0, None); L["Y26"] = (base, 1.0, None)
LV = ["W", "Z", "O", "M10", "M25", "M50", "Y26"]
# (profit, best close, best day): from s-size PREREG section 4: profit and floor -> best close = floor + max loss
ST = {"50K eval": ("B50", 1238, 2079, 0, 0), "25K eval": ("B25", 155, 882, 0, 0), "ATLAS funded 25K": ("B25", 429, 883, 676, 1),
      "Rapid 25K": ("R25", 238, 386, 238, 0), "Rapid 25K #2": ("R25", -114, 20, 0, 0)}
N, D = 30000, 252
out = {"now": [], "stop": []}
for nm, (p, b, pk, best, sf) in ST.items():
    m = S.PLANS[p][1]
    for rn, k in (("live", dict(live=True)), ("fixed $", dict(ek=1, eusd=(.25 if p[0] == "B" else .10) * m, fk=1 if p[0] == "B" else 0, fusd=.15 * m, ff=.4)), ("half of that", dict(ek=1, eusd=(.125 if p[0] == "B" else .05) * m, fk=1 if p[0] == "B" else 0, fusd=.075 * m, ff=.2))):
        r = {"account": nm, "rule": rn}
        for lv in LV:
            I = S.paths(L[lv], n, N=N, D=D)
            x = S.go(p, L[lv], I, S.policy(p, b0=b, pk0=pk, best0=best, start_funded=sf, one_ticket=1, **k))
            fee = 0 if sf else S.PLANS[p][7]                            # already paid: not counted again
            r[lv] = {"ev": round(float(x[:, 0].mean() + fee)), "pass": round(100 * float((x[:, 5] == 1).mean())), "paid": round(100 * float((x[:, 4] > 0).mean())),
                     "days": int(np.median(x[x[:, 4] > 0, 4])) if (x[:, 4] > 0).any() else None}
        out["now"].append(r)
        print(f"{nm:18s} {rn:13s}", *[f"{lv} ${r[lv]['ev']} p{r[lv]['pass']} pay{r[lv]['paid']}" for lv in LV], flush=True)
# when to stop buying: prior over the edge levels, learn from each finished eval (paid something or not)
prior = {"W": .2, "Z": .2, "O": .2, "M10": .15, "M25": .15, "M50": .05, "Y26": .05}
RULE = {"B25": dict(ek=1, eusd=250, fk=1, fusd=150), "B50": dict(ek=1, eusd=500, fk=1, fusd=300)}
for p in ("B50", "B25"):
    tk = {}
    for lv in LV:
        x = S.go(p, L[lv], S.paths(L[lv], n, N=N, D=378), S.policy(p, one_ticket=1, **RULE[p]))
        tk[lv] = (float((x[:, 1] > 0).mean()), float(x[:, 0].mean()), float((x[:, 5] == 1).mean()))
    for k in range(0, 41, 2):
        w = np.array([prior[l] * (1 - tk[l][0]) ** k for l in LV]); w /= w.sum()
        ev = float(sum(a * tk[l][1] for a, l in zip(w, LV)))
        out["stop"].append({"plan": p, "dead_in_a_row": k, "next_eval_worth": round(ev), "spent": round(k * S.PLANS[p][7]), "chance_edge_is_zero_or_less": round(float(w[0] + w[1]) * 100),
                            "luck_if_old": round(100 * (1 - tk["O"][0]) ** k)})
        if k % 4 == 0: print(out["stop"][-1])
    print({l: [round(v, 3) for v in tk[l]] for l in LV})
json.dump(out, open(os.path.join(S.HERE, "now.json"), "w"), indent=1)
