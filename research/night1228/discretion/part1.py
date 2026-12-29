"""Part 1: what the day was, and what the early read could see. python part1.py -> part1.json"""
from lane import *
M = Mkt(); R = M.R; R = R[R.adr.notna() & R["loc"].notna() & ~R.day.isin(held())].reset_index(drop=True); out = dict(days=len(R)); rng = np.random.default_rng(1)
P1 = R.day < "2026"; per = {"2021-25": P1, "2026": ~P1, "all": P1 | True}
out["day_types"] = {n: R[m].dt.value_counts(normalize=True).mul(100).round(1).to_dict() for n, m in per.items()}
out["families"] = {n: R[m].fam.value_counts(normalize=True).mul(100).round(1).to_dict() for n, m in per.items()}
out["directional"] = {n: round(100 * R[m].dirday.mean(), 1) for n, m in per.items()}
# textbook calls: a call may name two day types that sit in one family
c10 = np.where(R.ot == "OD", "trend", np.where(R.ot == "OTD", "onesided", np.where(R.ot == "ORR", "twosided", np.where(R["loc"] == "out", "onesided", "twosided"))))
c30 = np.where((R.ibw == "narrow") & (R.ai != 0), "trend", np.where(R.ibw == "wide", "twosided", "onesided"))
def grade(call, m):
    y = R.fam.to_numpy()[m]; c = call[m]; hit = (y == c).mean(); base = pd.Series(y).value_counts(normalize=True).iloc[0]
    sh = np.array([(y == rng.permutation(c)).mean() for _ in range(2000)]); t = c == "trend"
    return dict(n=int(len(y)), hit=round(100 * hit, 1), always_most_common=round(100 * base, 1), shuffled=round(100 * sh.mean(), 1), p=round(float((sh >= hit).mean()), 4), trend_called=int(t.sum()),
                trend_precision=round(100 * float((y[t] == "trend").mean()), 1), trend_base=round(100 * float((y == "trend").mean()), 1), trend_recall=round(100 * float((c[y == "trend"] == "trend").mean()), 1))
out["textbook_1000"] = {n: grade(c10, np.asarray(m)) for n, m in per.items()}; out["textbook_1030"] = {n: grade(c30, np.asarray(m)) for n, m in per.items()}
# what each single read does to the odds
def table(col, m):
    g = R[m].groupby(col); f = g.fam.value_counts(normalize=True).unstack(fill_value=0).mul(100).round(0); f["n"] = g.size(); f["directional"] = g.dirday.mean().mul(100).round(0)
    f["rng_adr"] = g.apply(lambda x: np.median([(M.B.H[k].max() - M.B.L[k].min()) / M.adr[k] for k in x.k])).round(2)
    f["left_adr"] = g.apply(lambda x: np.median([(M.B.H[k, IB:].max() - M.B.L[k, IB:].min()) / M.adr[k] for k in x.k])).round(2); return f.to_dict("index")
R["ai_on"] = np.where(R.ai != 0, "set", "none"); R["otf_on"] = np.where(R.otf != 0, "yes", "no")
out["reads"] = {c: {n: table(c, m) for n, m in per.items() if n != "all"} for c in ("ot", "loc", "orb", "ibw", "ai_on", "otf_on")}
# counting model, walk-forward, shrunk with 30 pseudo-days: Brier against base rates
F = ["trend", "onesided", "twosided"]; Y = np.stack([(R.fam == f).to_numpy(float) for f in F], 1)
def wf(cols):
    keyc = R[cols].astype(str).agg("|".join, axis=1).to_numpy(); cnt = collections.defaultdict(lambda: np.zeros(3)); tot = np.zeros(3); P, Q = [], []
    for i in range(len(R)):
        b = (tot + 1) / (tot.sum() + 3); c = cnt[keyc[i]]; P.append((c + 30 * b) / (c.sum() + 30)); Q.append(b); cnt[keyc[i]] += Y[i]; tot += Y[i]
    P, Q = np.array(P), np.array(Q); d = ((Q - Y) ** 2).sum(1) - ((P - Y) ** 2).sum(1); r = {}
    for n, m in per.items():
        m = np.asarray(m) & (np.arange(len(R)) >= 60); x = d[m]
        r[n] = dict(skill=round(100 * x.sum() / ((Q - Y) ** 2).sum(1)[m].sum(), 1), t=round(float(x.mean() / x.std() * math.sqrt(len(x))), 2), hit=round(100 * float((P[m].argmax(1) == Y[m].argmax(1)).mean()), 1), hit_base=round(100 * float((Q[m].argmax(1) == Y[m].argmax(1)).mean()), 1))
    return r
out["model"] = {"+".join(c): wf(c) for c in (["ot"], ["loc"], ["orb"], ["ot", "orb"], ["ibw"], ["ai_on"], ["ibw", "ai_on"], ["ot", "ibw"])}
# direction: does the rest of the day go the read's way?
def direc(side, col, m):
    s = side[m]; x = R[col].to_numpy()[m]; a = R.adr.to_numpy()[m]; w = s != 0; z = s[w] * x[w] / a[w]
    return dict(n=int(w.sum()), right=round(100 * float((z > 0).mean()), 1), mean_adr=round(float(z.mean()), 3), t=round(float(z.mean() / z.std() * math.sqrt(len(z))), 2))
otd, ai = R.otd.to_numpy(), R.ai.to_numpy()
out["direction"] = {n: {"10:00 open type side": direc(otd, "r10", m := np.asarray(mm)), **{f"10:00 {t}": direc(np.where(R.ot == t, otd, 0), "r10", m) for t in ("OD", "OTD", "ORR")},
                        "10:30 always-in": direc(ai, "r1030", m), "10:30 always-in, narrow IB": direc(np.where(R.ibw == "narrow", ai, 0), "r1030", m), "10:30 always-in, wide IB": direc(np.where(R.ibw == "wide", ai, 0), "r1030", m),
                        "10:30 one-timeframing": direc(R.otf.to_numpy(), "r1030", m)} for n, mm in per.items()}
json.dump(out, open(os.path.join(HERE, "part1.json"), "w"), indent=1, default=float); print(json.dumps(out, default=float))
