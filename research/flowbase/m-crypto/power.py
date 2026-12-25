"""If the true NQ effect were as big as in crypto, what could ONE NQ tick year (250 days, one market) show? Descriptive. python -X utf8 power.py"""
import json
from math import erf, sqrt
import numpy as np, pandas as pd
import lab, stats
T, ch = stats.load(); T = T[T["var"] == "main"]; T = T[(T.sid != "D12") | (T.coin == "ETHUSDT")]
Phi = lambda z: .5 * (1 + erf(z / sqrt(2))); res = {}
md = {}
for c in ch: k = c["tr"].coin.iloc[0] + c["tr"].sess.iloc[0]; md[k] = md.get(k, 0) + c["days"]
def line(day_sum, n_tr, days, mean, sd):
    n = n_tr / days * 250; z = mean * sqrt(n) / sd
    return {"trades_a_year": round(n), "R_per_trade": round(mean, 3), "chance_one_year_shows_it_pct": round(100 * Phi(z - 1.645)), "years_needed_80pct": round((2.49 * sd / mean) ** 2 / n, 1) if mean > 0 else None}
for sid, x in T.groupby("sid"):
    tot = sum(md[c + s] for c, s in x[["coin", "sess"]].drop_duplicates().itertuples(index=False)) if sid not in lab.BOOK_TOP + ("S07",) else None
    if tot: res[sid] = {"gross": line(None, len(x), tot, x.g.mean(), x.g.std()), "net": line(None, len(x), tot, x.r.mean(), x.r.std())}
fam = ["S10", "D03", "D08", "S05", "D04"]; F = T[T.sid.isin(fam)]
for nm, col in (("gross", "g"), ("net", "r")):
    d = F.groupby(["coin", "sess", "day"])[col].sum(); N = sum(md.values()); m = d.sum() / N; sd = sqrt((d ** 2).sum() / N - m * m); z = m * sqrt(250) / sd
    res.setdefault("FAMILY of 5 (one unit each, R a day, one market)", {})[nm] = {"R_per_day": round(m, 3), "sd_day": round(sd, 2), "R_a_year": round(m * 250, 1), "chance_one_year_shows_it_pct": round(100 * Phi(z - 1.645)), "years_needed_80pct": round((2.49 * sd / m) ** 2 / 250, 1)}
    y = {int(k): round(v.sum() / sum(c["days"] for c in ch if c["tr"].year.iloc[0] == k), 3) for k, v in F.groupby("year")[col]}
    res["FAMILY of 5 (one unit each, R a day, one market)"][nm]["R_per_day_by_year"] = y
json.dump(res, open(f"{lab.HERE}/power.json", "w"), indent=1)
for k, v in res.items(): print(k, v["gross"], "| NET", v["net"])
