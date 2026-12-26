"""Why foundry s-size had fixed $500 on the 50K worse than live in 2021-25 (-$26 a month) and this lane has it better."""
import json, os, sys
import numpy as np
import sim as S
out = {}
for D in (126, 252, 504):
    for ab in ("combo", "ATLAS"):
        t, s = S.load_both(1, 1) if ab == "combo" else S.load(); L, n = S.pools(t, s)
        I = S.paths(L["O"], n, N=30000, D=D)
        lt, ls = (S.load_both(.5, .5) if ab == "combo" else (t, s)); LL, _ = S.pools(lt, ls)
        a = S.go("B50", LL["O"], I, S.policy("B50", ef=.4 if ab == "combo" else .2, ff=.6 if ab == "combo" else .3, gap=5))[:, 0]
        for nm, e, f in (("$500/$500", 500, 500), ("$500/$300", 500, 300)):
            b = S.go("B50", L["O"], I, S.policy("B50", ek=1, eusd=e, fk=1, fusd=f, gap=5))[:, 0]
            out[f"{ab} {D} sessions {nm}"] = (round(a.mean() / D * 21), round(b.mean() / D * 21)); print(ab, D, nm, "live", round(a.mean() / D * 21), "fixed", round(b.mean() / D * 21), flush=True)
json.dump(out, open(os.path.join(S.HERE, "reconcile.json"), "w"), indent=1)
