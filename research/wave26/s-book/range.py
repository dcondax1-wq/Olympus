"""How sure is 'the book lowers ATLAS's odds'? Resample the history itself (20-day blocks, 200 histories), then 400 paths on each, same days for both. Writes range.json."""
from run import *
def one(a):
    s, acc, X, Y = a; rng = np.random.default_rng(s); n = len(X[0]); st = rng.integers(0, n, n // 20 + 1); h = np.concatenate([(np.arange(20) + k) % n for k in st])[:n]; I = boot(n, 400, seed=s)
    r = [sim_job((0, acc, *(v[h] for v in Z), I))[2] for Z in (X, Y)]; return acc, r[1]["first_payout"] - r[0]["first_payout"]
if __name__ == "__main__":
    c = pd.read_pickle(os.path.join(HERE, "cache/acct.pkl")); d = pd.DatetimeIndex(c["days"]); out = {}
    with Pool(4) as p:
        for pn, a, z in (("2023-25", "2023-01-01", "2025-12-31"), ("2026", "2026-01-01", "2026-12-31")):
            q = (d >= a) & (d <= z); v = lambda k: (c[k][0][q], c[k][1][q], (c[k][0][q] != 0) | (c[k][1][q] != 0))
            for bk in ("MAIN+ATLAS", "NM+ATLAS"):
                R = p.map(one, [(s, acc, v("ATLAS"), v(bk)) for acc in ("B25", "F25") for s in range(200)], chunksize=10)
                for acc in ("B25", "F25"):
                    x = np.array([r for k, r in R if k == acc]); out[f"{pn} {acc} {bk}"] = {"change_in_points": round(x.mean(), 1), "lo": round(np.percentile(x, 2.5), 1), "hi": round(np.percentile(x, 97.5), 1), "histories_with_5_more_points_pct": round(100 * (x >= 5).mean())}
    json.dump(out, open(os.path.join(HERE, "range.json"), "w"), indent=1, default=float)
    for k, v in out.items(): print(k, v)
