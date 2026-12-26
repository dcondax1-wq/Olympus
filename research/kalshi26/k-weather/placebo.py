"""Could season, city or price alone make the slope? The spread labels are shuffled between days of the same city and month (2,000 times), and the slope is refitted with city and price removed.
Also: calm bets by month, how many a week, and what traded in that hour.  python placebo.py old|final|all"""
from primary import *


def main(what):
    ms = load(False) * (what != "final") + (load(True) if what != "old" else []); R = [(s, bet(m, "yes", q, t, "P"), m) for s, m, q, t in fav(ms, -5)]; R = [r for r in R if r[1]]
    x = np.array([r[0] for r in R], float); y = np.array([r[1]["pnl"] for r in R]); c = np.array([r[1]["price"] for r in R]); g = np.array([r[1]["s"] + r[1]["day"][:7] for r in R]); s = np.array([r[1]["s"] for r in R])
    S = lambda x: float(((x - x.mean()) * y).sum() / ((x - x.mean()) ** 2).sum()); rng = np.random.default_rng(26); real = S(x); P = []
    idx = [np.flatnonzero(g == u) for u in np.unique(g)]
    for _ in range(2000):
        z = x.copy()
        for i in idx: z[i] = x[rng.permutation(i)]
        P.append(S(z))
    D = np.c_[x, c, np.array([s == u for u in np.unique(s)], float).T]; b = np.linalg.lstsq(D, y, rcond=None)[0]
    calm = [r[1] for r in R if r[0] <= 1]; wk = collections.Counter(dt.date.fromisoformat(b["day"]).isocalendar()[:2] for b in calm)
    out = dict(what=what, slope_c=round(real * 100, 2), placebo_mean_c=round(100 * float(np.mean(P)), 2), placebo_as_low=round(float(np.mean(np.array(P) <= real)), 4), slope_with_city_and_price_removed_c=round(float(b[0]) * 100, 2),
               calm_by_month={m: [z["n"], z["cents"]] for m in sorted({b["day"][:7] for b in calm}) for z in [stat([b for b in calm if b["day"][:7] == m], 100)]}, bets_a_week=round(float(np.mean(list(wk.values()))), 1), cities=len({b["s"] for b in calm}))
    json.dump(out, open(f"{HERE}/placebo_{what}.json", "w"), indent=0); print(out)


if __name__ == "__main__": main(sys.argv[1])
