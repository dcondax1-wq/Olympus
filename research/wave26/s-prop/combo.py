"""LIT + ATLAS on one Builder account (what the 50K eval really runs): the live room rule against fixed $."""
import json, os
import sim as S
LV = ["Z", "O", "H1", "H2", "M10", "M25", "M50", "S"]
out = []
for ab, mm in {"both, ATLAS half": (0.5, 0.5), "both, full": (1, 1), "ATLAS only": (None, None), "LIT only": "lit"}.items():
    t, s = S.load("lit") if mm == "lit" else (S.load() if mm[0] is None else S.load_both(*mm))
    L, n = S.pools(t, s)
    for p, m in (("B50", 2000), ("B25", 1000)):
        rules = {"live (the bot's size)": dict(live=True, fpct=.6 if m == 2000 else .4)}
        for e, f in ((.15, .15), (.25, .125), (.25, .15)):
            rules[f"${e*m:.0f} eval ${f*m:.0f} funded"] = dict(ek=1, eusd=e * m, fk=1, fusd=f * m)
        for k, q in rules.items():
            r = {"stream": ab, "plan": p, "rule": k}
            for lv in LV:
                x = S.summ(S.go(p, L[lv], S.paths(L[lv], n, N=8000), S.policy(p, **q)))
                r[lv] = {a: x[a] for a in ("usd_month", "losing_pct", "back_per_fee", "evals_year")}
            out.append(r)
            print(f"{ab:17s} {p} {k:26s}", *[f"{r[l]['usd_month']:7.0f}" for l in LV], " evals", r["O"]["evals_year"], "losing", r["O"]["losing_pct"], flush=True)
json.dump(out, open(os.path.join(S.HERE, "combo.json"), "w"))
