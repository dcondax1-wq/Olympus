"""Addendum 1 b-g. python part3.py -> part3.json, days.csv (every session's read and hindsight day type)"""
import practice as PR
from lane import *
M = Mkt(); R = M.R; B = M.B; rng = np.random.default_rng(11); out = {}
K = [int(k) for k, a, l in zip(R.k, R.adr, R["loc"]) if a == a and l == l]; days = [B.days[k] for k in K]; yr = np.array(days) >= "2026"
# b. practice against a coin
key = json.load(open(os.path.join(HERE, "practice", "key.json"))); calls = {k: v for i in (1, 2, 3) for k, v in json.load(open(os.path.join(HERE, "practice", f"calls_r{i}.json"))).items() if not v.get("recognised")}
def flip(c, q):
    if c["side"] == "none": return c
    f = lambda x: None if x is None else 2 * q["base"] - x
    return dict(c, side="short" if c["side"] == "long" else "long", entry=f(c["entry"]), stop=f(c["stop"]), target=f(c.get("target")))
def coin(sel):
    A = [(PR.play(M, key[k], c), PR.play(M, key[k], flip(c, key[k]))) for k, c in calls.items() if sel(c)]; u = np.array([[x["usd"] if x else 0 for x in a] for a in A]); r = np.array([[x["R"] if x else 0 for x in a] for a in A])
    s = rng.integers(0, 2, (10000, len(A))); w = np.take_along_axis(u[None], s[..., None], 2)[..., 0].sum(1); wr = np.take_along_axis(r[None], s[..., None], 2)[..., 0].sum(1)
    return dict(orders=len(A), mine=round(u[:, 0].sum()), opposite=round(u[:, 1].sum()), coin_mean=round(w.mean()), p=round(float((w >= u[:, 0].sum()).mean()), 3), mine_R=round(r[:, 0].sum(), 1), p_R=round(float((wr >= r[:, 0].sum()).mean()), 3))
out["practice_vs_coin"] = dict(all_orders=coin(lambda c: c["side"] != "none"), market_only=coin(lambda c: c.get("type") == "market"), breakout_only=coin(lambda c: c.get("type") == "stop"))
rows = [dict(chart=k, dir_ok=(M.R.r1030.iloc[key[k]["k"]] * key[k]["m"] > 0) == (c["dir"] == "up"), conf=c["conf"]) for k, c in calls.items()]; D = pd.DataFrame(rows); out["practice_direction_by_confidence"] = {int(c): f"{int(g.dir_ok.sum())}/{len(g)}" for c, g in D.groupby("conf")}
# c. go with it against fade it
def day(W): return np.array([pnl(w) if w else 0. for w in W])
def cmp(a, b):
    d = a - b; bl = np.array([d[i:i + 5].sum() for i in range(len(d) - 5)]); w = rng.choice(bl, (4000, len(d) // 5)).sum(1)
    return dict(total=round(d.sum()), a21_25=round(d[~yr].sum()), y2026=round(d[yr].sum()), t=round(float(d.mean() / d.std() * math.sqrt(len(d))), 2), share_above_zero=round(float((w > 0).mean()), 3))
G = {}
for clk in (10, 1030):
    br, fa, pu = day([M.brk(k, clk) for k in K]), day([M.fade(k, clk) for k in K]), day([M.pull(k, clk, int((R.otd if clk == 10 else R.ai)[k])) for k in K]); G[f"{clk} BREAK-FADE"] = cmp(br, fa); G[f"{clk} BREAK-PULLBACK"] = cmp(br, pu)
out["go_with_vs"] = G
# d. noise-area money by read
N = noise(M); nd = collections.defaultdict(float)
for w in N: nd[w["k"]] += w["usd"]
late = collections.defaultdict(float)
for w in N: late[w["k"]] += w["usd"] if w["j"] >= IB - 1 else 0.          # reads known at 10:30 may only judge trades entered from 10:30 (first run missed this)
x = np.array([nd[k] for k in K]); xl = np.array([late[k] for k in K]); od = (R.ot == "OD").to_numpy()[K]
cols = ("ot", "loc", "orb", "ibw"); L = {c: R[c].to_numpy()[K] for c in cols}
def tt(a, b): return (a.mean() - b.mean()) / math.sqrt(a.var() / len(a) + b.var() / len(b))
V = {c: xl if c == "ibw" else x for c in cols}
def ext(perm): v = [tt(V[c][l == u], V[c][l != u]) for c in cols for l in (L[c][perm],) for u in np.unique(l)]; return max(v), min(v)
idx = np.arange(len(K)); W = np.array([ext(rng.permutation(idx)) for _ in range(5000)]); real = {f"{c}={u}": dict(days=int((L[c] == u).sum()), per_day=round(v[L[c] == u].mean(), 1), per_day_21_25=round(v[(L[c] == u) & ~yr].mean(), 1), per_day_26=round(v[(L[c] == u) & yr].mean(), 1), t_vs_rest=round(tt(v[L[c] == u], v[L[c] != u]), 2)) for c in cols for v in (V[c],) for u in np.unique(L[c])}
hi, lo = ext(idx); out["noise_by_read"] = dict(cells=real, best_t=round(hi, 2), p_best=round(float((W[:, 0] >= hi).mean()), 3), worst_t=round(lo, 2), p_worst=round(float((W[:, 1] <= lo).mean()), 3), all_days=round(x.mean(), 1), all_days_from_1030=round(xl.mean(), 1))
# e. the no-trade list
S2, S3 = day([M.s2(k) for k in K]), day([M.s3(k) for k in K]); o, ib, ai = R["or"].to_numpy()[K], R.ibx.to_numpy()[K], R.ai.to_numpy()[K]; E = {}
S3l = np.where(od, 0., S3)                                              # S3 enters open drives at 10:00: judged by 10:30 reads only on the other days
for n, m in (("first 30 min under 0.25", o < .25), ("first hour over 1.4 x normal", ib > 1.4), ("first hour under 0.6 x normal", ib < .6), ("no side in control at 10:30", ai == 0), ("everything else", ~((o < .25) | (ib > 1.4) | (ib < .6) | (ai == 0)))):
    E[n] = dict(days=int(m.sum()), **{s: dict(per_day_21_25=round(v[m & ~yr].mean(), 1), per_day_26=round(v[m & yr].mean(), 1), net=round(v[m].sum())) for s, v in (("S2", S2),) + ((("S3", S3), ("N", x)) if "30 min" in n else (("S3 without open drives", S3l), ("N from 10:30", xl)))})
out["no_trade_list"] = E
# f. what the read does tell
sp = lambda a, b: round(float(pd.Series(a).rank().corr(pd.Series(b).rank())), 2); a_ = M.adr[K]; left = (B.H[K][:, IB:].max(1) - B.L[K][:, IB:].min(1)) / a_; left10 = (B.H[K][:, OR:].max(1) - B.L[K][:, OR:].min(1)) / a_; mv = np.abs(R.r1030.to_numpy()[K]) / a_
out["read_tells_size"] = {n: dict(first30_vs_range_left=sp(o[m], left10[m]), first_hour_vs_range_left=sp(ib[m], left[m]), first_hour_vs_net_move_left=sp(ib[m], mv[m])) for n, m in (("2021-25", ~yr), ("2026", yr))}
# g. two books
def busy(W, k): return [w for w in W if w["k"] == k]
nk = collections.defaultdict(list)
for w in N: nk[w["k"]].append(w)
for nm, f in (("N+S2", M.s2), ("N+S3", M.s3)):
    X = [w for k in K if (w := f(k))]; ks = set(K); both = [dict(w) for w in N if w["k"] in ks] + X; both.sort(key=lambda w: w["t_in"]); c = same = opp = 0
    for w in X:
        for v in nk[w["k"]]:
            if v["t_in"] < w["t_out"] and w["t_in"] < v["t_out"]: same += v["d"] == w["d"]; opp += v["d"] != w["d"]
    s = score(both, days); sv = day([f(k) for k in K]); out[nm] = dict(score={n: s[n] for n in ("2021-25", "26H1", "26H2", "all")}, overlap_same_side=same, overlap_opposite=opp, daily_corr=round(float(np.corrcoef(sv, x)[0, 1]), 2), eval={n: dict(as_tested=evalsim(both, days, a, z), no_edge=evalsim(both, days, a, z, True)) for n, a, z in (("2021-25", "2021", "2025-12-31"), ("2025-26", "2025", "2026-12-31"), ("all", "2000", "2100"))})
two = [dict(w, usd=2 * w["usd"], mae=2 * w["mae"]) for w in N if w["k"] in set(K)]; s = score(two, days)       # the plain alternative to a second book: noise area at 2 micros
out["N x2"] = dict(score={n: s[n] for n in ("2021-25", "26H1", "26H2", "all")}, eval={n: dict(as_tested=evalsim(two, days, a, z), no_edge=evalsim(two, days, a, z, True)) for n, a, z in (("2021-25", "2021", "2025-12-31"), ("2025-26", "2025", "2026-12-31"), ("all", "2000", "2100"))})
json.dump(out, open(os.path.join(HERE, "part3.json"), "w"), indent=1, default=float)
q = R[R.adr.notna()].copy(); q["day_range"] = [round(B.H[k].max() - B.L[k].min(), 2) for k in q.k]; q = q.rename(columns={"ot": "open_type", "otd": "open_side", "or": "first30_adr", "orb": "first30_size", "loc": "open_location", "ibx": "ib_vs_normal", "ibw": "ib_width", "ai": "always_in_1030", "otf": "one_timeframing", "dt": "day_type_hindsight", "fam": "family", "dirday": "directional", "r10": "move_1000_to_close", "r1030": "move_1030_to_close"})
q[["day", "open_type", "open_side", "open_location", "first30_adr", "first30_size", "ib_vs_normal", "ib_width", "always_in_1030", "one_timeframing", "day_type_hindsight", "family", "directional", "day_range", "move_1000_to_close", "move_1030_to_close"]].round(3).to_csv(os.path.join(HERE, "days.csv"), index=False)
for k, v in out.items(): print(k, json.dumps(v, default=float))
