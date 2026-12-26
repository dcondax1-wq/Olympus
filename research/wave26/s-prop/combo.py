"""LIT + ATLAS on one Builder account (what the 50K eval really runs): the live room rule against fixed $."""
import json, os
import sim as S
LV = ["Z", "O", "H1", "H2", "M10", "M25", "M50", "S"]
out = []
for ab, (me, mf) in {"ATLAS half": (0.5, 0.5), "ATLAS full": (1, 1), "ATLAS only": (None, None), "LIT only": (0, 0)}.items():
    t, s = S.load() if me is None else S.load_both(me, mf)
    L, n = S.pools(t, s)
    for p, m in (("B50", 2000), ("B25", 1000)):
        rules = {"live room rule": dict(ef=.4 if me is not None else .2, ff=(.6 if m == 2000 else .4) if me is not None else (.3 if m == 2000 else .2))}
        for e, f in ((.15, .15), (.25, .10), (.25, .15), (.25, .25)):
            rules[f"${e*m:.0f} eval ${f*m:.0f} funded"] = dict(ek=1, eusd=e * m, fk=1, fusd=f * m)
        for k, q in rules.items():
            r = {"stream": ab, "plan": p, "rule": k}
            for lv in LV:
                x = S.summ(S.go(p, L[lv], S.paths(L[lv], n, N=10000), S.policy(p, **q)))
                r[lv] = {a: x[a] for a in ("usd_month", "losing_pct", "back_per_fee", "evals_year")}
            out.append(r)
            print(f"{ab:11s} {p} {k:26s}", *[f"{r[l]['usd_month']:7.0f}" for l in LV], " evals", r["O"]["evals_year"], "losing", r["O"]["losing_pct"], flush=True)
json.dump(out, open(os.path.join(S.HERE, "combo.json"), "w"))
