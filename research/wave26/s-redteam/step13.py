"""step 13: the question the $250 finding raises: how much risk a trade does the opening-range break need before it works? One line per limit, 1 micro at least."""
import json
from step1_rules import *
out = {}; t0 = run(m, signals(m, R["C1_IBX"]))
for lim in (150, 250, 350, 500, 750, 1300):
    tr = [dict(t, usd=t["usd1"] * min(40, int(lim / (t["risk"] * 2)))) for t in t0 if t["risk"] * 2 <= lim]; t = table(tr)
    out[lim] = {**{p: t[p] for p in ("A", "B1", "B2", "F", "2026")}, "2026_minus_best_3": drop(tr, 3, "2026-01-01", "2026-12-17"), "fits_2026_%": round(100 * t["2026"]["n"] / table(t0)["2026"]["n"])}
    print(lim, {p: (t[p]["n"], t[p]["net"], t[p]["pf"], t[p]["dd"]) for p in ("A", "B1", "B2", "F", "2026")}, out[lim]["2026_minus_best_3"], out[lim]["fits_2026_%"])
one = table(t0, "usd1"); out["1 micro always"] = one; print("1 micro", {p: (one[p]["n"], one[p]["net"], one[p]["pf"], one[p]["dd"]) for p in ("A", "B1", "B2", "F", "2026")}, drop(t0, 3, "2026-01-01", "2026-12-17", "usd1"))
json.dump(out, open("step13.json", "w"), indent=1)
