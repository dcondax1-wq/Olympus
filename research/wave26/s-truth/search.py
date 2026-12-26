"""Test 4 a + b: how much of the Jan-Jun result is the search itself, from the stored grids (md_variants, sr_grid). -> search.json
EMA's grid was never stored; its published table (second-ema.md: top 0.1% by H1 t: 68% positive in H2) is quoted in REPORT.md."""
import gzip, json, math, os
from statistics import NormalDist
import numpy as np
import lib as L

N = NormalDist()
emax = lambda n: (1 - 0.5772) * N.inv_cdf(1 - 1 / n) + 0.5772 * N.inv_cdf(1 - 1 / (n * math.e))


def grid(name):
    if name == "MD":
        d = json.load(gzip.open(os.path.join(L.ROOT, "research/second/md_variants.json.gz")))
        rows = [r["st"] for r in d["rows"] if r["fam"] == "md"]
        # n, R, tpw, pf, t, win
        f = lambda r, k: (r[k][0], r[k][1], r[k][4], r[k][2])
        a = np.array([[*f(r, "H1"), *f(r, "H2"), *f(r, "2025"), *f(r, "2124")] for r in rows], float)
    else:
        d = json.load(gzip.open(os.path.join(L.ROOT, "research/second/sr_grid.json.gz")))
        f = lambda s: (s[0], s[2], s[5], s[1])
        a = np.array([[*f(r[4]), *f(r[5]), *f(r[7]), *f(r[8])] for r in d["rows"]], float)
    return a        # H1 n R t tpw | H2 | 2025 | 2021-24


PICK = {"MD": "md_best.json", "SR": "sr_best.json"}
T = json.load(open(os.path.join(os.environ["ATL_TMP"], "T.json")))
out = {}
for m in ("EMA", "MD", "SR"):
    h1 = L.st(T[m], "2026-01-01", "2026-06-30"); h2 = L.st(T[m], "2026-07-01", "2026-10-16"); un = L.st(T[m], *L.PER["UNSEEN"]); old = L.st(T[m], *L.PER["2021-25"])
    row = {"H1_t": h1["t"], "H1_avg_R": h1["avg_r"], "H2_avg_R": h2["avg_r"], "UNSEEN_avg_R": un["avg_r"], "2021-25_avg_R": old["avg_r"], "2021-25_t": old["t"]}
    pub = {"EMA": 192776, "MD": 221184, "SR": 201908}[m]
    row["published_versions"] = pub
    row["best_t_expected_from_luck_published"] = round(emax(pub), 2)
    if m != "EMA":
        a = grid(m)
        ok = (a[:, 0] >= 25) & (a[:, 3] >= 1) & (a[:, 3] <= 5)
        a = a[ok]
        u, i = np.unique(np.round(a, 2), axis=0, return_index=True)
        d = a[i]
        row["eligible"], row["distinct"] = int(ok.sum()), len(d)
        row["spread_of_H1_t_over_distinct"] = round(float(d[:, 2].std()), 2)
        row["mean_H1_t_over_distinct"] = round(float(d[:, 2].mean()), 2)
        row["best_t_expected_from_luck_distinct"] = round(emax(len(d)), 2)
        row["best_H1_t_seen_in_grid"] = round(float(d[:, 2].max()), 2)
        rng = lambda S: {"versions": len(S), "H1_avg_R": round(float((S[:, 1] / S[:, 0]).mean()), 3), "H2_avg_R": round(float((S[:, 5] / np.maximum(S[:, 4], 1)).mean()), 3),
                         "H2_positive_pct": round(100 * float((S[:, 5] > 0).mean()), 1), "2021-25_avg_R": round(float(((S[:, 9] + S[:, 13]) / np.maximum(S[:, 8] + S[:, 12], 1)).mean()), 3),
                         "2021-25_positive_pct": round(100 * float(((S[:, 9] + S[:, 13]) > 0).mean()), 1)} if len(S) else {"versions": 0}
        near = d[np.abs(d[:, 2] - h1["t"]) <= 0.25]
        row["all"] = rng(d); row["looked_as_good"] = rng(near)
        row["looked_as_good_and_2021_25_not_negative"] = rng(near[(near[:, 9] >= 0) & (near[:, 13] >= 0)])
        g = row["looked_as_good_and_2021_25_not_negative"]
        row["share_of_H1_left_in_H2"] = round(g["H2_avg_R"] / g["H1_avg_R"], 2) if g["versions"] else None
        row["share_of_H1_left_in_H2_no_screen"] = round(row["looked_as_good"]["H2_avg_R"] / row["looked_as_good"]["H1_avg_R"], 2)
    out[m] = row
json.dump(out, open(os.path.join(L.HERE, "search.json"), "w"), indent=1)
print(json.dumps(out, indent=0))
