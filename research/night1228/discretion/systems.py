"""Part 2b: the whole systems S1-S3 and the noise area on the same days. python systems.py S1|S2|S3|N [all]  ('all' = practice days in too)"""
from lane import *
who = sys.argv[1]; ALL = len(sys.argv) > 2; M = Mkt(); R = M.R; h = set() if ALL else held()
K = [int(k) for k, a, l, d in zip(R.k, R.adr, R["loc"], R.day) if a == a and l == l and d not in h]; days = [M.B.days[k] for k in K]; out = dict(days=len(K))
EV = (("2021-25", "2021", "2025-12-31"), ("2025-26", "2025", "2026-12-31"), ("all", "2000", "2100"))
def full(W, mk=M, dd=days):
    a = dict(mid=score(W, dd, FILL, mk.pv), worst=score([dict(w, usd=w["usd8"]) if "usd8" in w else w for w in W], dd, WORST, mk.pv)); p = sorted((w.get("usd", pnl(w, FILL, mk.pv)) for w in W), reverse=True)
    a["without_10_best"] = round(sum(p[10:])); a["net"] = round(sum(p)); a["long"] = round(sum(w.get("usd", pnl(w, FILL, mk.pv)) for w in W if w["d"] > 0)); a["short"] = a["net"] - a["long"]; return a
def ev(W): return {n: dict(as_tested=evalsim(W, days, a, z), no_edge=evalsim(W, days, a, z, True)) for n, a, z in EV}
if who == "N":
    ks = set(K); W = [w for w in noise(M) if w["k"] in ks]; out.update(full(W)); out["eval"] = ev(W); sp = {}
    for c in ("ot", "loc", "orb", "ibw"):
        for v in sorted(R[c].dropna().unique()):
            kk = {k for k in K if R[c].iloc[k] == v}; X = [w for w in W if w["k"] in kk and (c != "ibw" or w["j"] >= IB - 1)]; dd = [M.B.days[k] for k in sorted(kk)]
            sp[f"{c}={v}"] = {n: dict(days=sum(a <= d <= z for d in dd), n=s["n"], net=s["net"], per_day=round(s["net"] / max(1, sum(a <= d <= z for d in dd)), 1), pf=s["pf"], t=s["t"]) for n, a, z in SPANS if n in ("2021-25", "26H1", "26H2", "all") and (s := score(X, dd).get(n))}
    sp["10:30 always-in with / against (trades from 10:30)"] = {t: {n: x[n] for n in ("2021-25", "all") if n in x} for t, f in (("with", 1), ("against", -1), ("none", 0)) if (x := score([w for w in W if w["j"] >= IB - 1 and w["d"] * R.ai.iloc[w["k"]] == f], days))}
    out["split"] = sp
    if ALL: E_ = lambda t: str(pd.Timestamp(t, unit="s", tz="UTC").tz_convert("America/New_York"))[11:16]; pd.DataFrame([dict(date=w["day"], time_in=E_(w["t_in"]), time_out=E_(w["t_out"]), side="long" if w["d"] > 0 else "short", price_in=w["entry"], price_out=w["exit_px"], usd=round(w["usd"], 2), usd_worst_fills=round(w["usd8"], 2)) for w in W]).to_csv(os.path.join(HERE, "trades_N.csv"), index=False)
else:
    fn = getattr(M, who.lower()); go = lambda late=0, **q: [w for k in K if (w := fn(k, late=late, **q))]
    W = go(); out.update(full(W)); out["late_one_bar"] = {n: x for n, x in score(go(late=1), days).items() if n in ("2021-25", "26H1", "26H2", "all")}; out["eval"] = ev(W); nb = {}
    for st in ("mid", "far"):
        for ex in ("hold", "2R"):
            for la in (29, 53): nb[f"stop {st}, {ex}, last {'12:00' if la == 29 else '14:00'}"] = {n: (x["net"], x["pf"]) for n, x in score(go(stopm=st, ex=ex, last=la), days).items() if n in ("2021-25", "26H1", "26H2", "all")}
    out["neighbours"] = nb; out["neighbours_positive_2021_25"] = f"{sum(v['2021-25'][0] > 0 for v in nb.values())}/{len(nb)}"
    # same-day twins: coin-flip side, entry bar drawn from the system's own entry bars, same stop distance, same kind of exit
    J = sorted({w["j"] for w in W}); cnt = collections.Counter(w["j"] for w in W); pj = np.array([cnt[j] for j in J], float); pj /= pj.sum(); G = np.full((len(W), 2, len(J)), np.nan)
    for i, w in enumerate(W):
        td = None if w["tgt"] is None else abs(w["tgt"] - w["entry"])
        for a, d in enumerate((1, -1)):
            for b, j in enumerate(J):
                e = M.B.O[w["k"], j + 1]; x = M.walk(w["k"], j, d, e - d * w["risk"], None if td is None else e + d * td)
                if x: G[i, a, b] = pnl(x)
    G = np.nan_to_num(G); rng = np.random.default_rng(7); n = len(W); real = np.array([pnl(w) for w in W]); yy = np.array([w["day"] for w in W]); Q = {}
    sims = np.stack([G[np.arange(n), rng.integers(0, 2, n), rng.choice(len(J), n, p=pj)] for _ in range(2000)])
    for nm, a, z in SPANS:
        m = (yy >= a) & (yy <= z)
        if m.sum() > 5 and nm in ("2021-25", "26H1", "26H2", "all"): Q[nm] = dict(real=round(real[m].sum()), coin_mean=round(sims[:, m].sum(1).mean()), p_side_and_time=round(float((sims[:, m].sum(1) >= real[m].sum()).mean()), 3))
    out["twins"] = Q; E = Mkt("ES"); ke = [k for k in range(len(E.B.days)) if E.adr[k] == E.adr[k] and k]; we = [w for k in ke if (w := getattr(E, who.lower())(k))]; out["ES"] = full(we, E, [E.B.days[k] for k in ke])
    if ALL: pd.DataFrame([dict(date=w["day"], time_in=str(pd.Timestamp(w["t_in"], unit="s", tz="UTC").tz_convert("America/New_York"))[11:16], time_out=str(pd.Timestamp(w["t_out"], unit="s", tz="UTC").tz_convert("America/New_York"))[11:16], side="long" if w["d"] > 0 else "short", price_in=w["entry"], stop=w["stop"], price_out=w["exit_px"], exit=w["exit"], usd=round(pnl(w), 2), usd_worst_fills=round(pnl(w, WORST), 2)) for w in W]).to_csv(os.path.join(HERE, f"trades_{who}.csv"), index=False)
json.dump(out, open(os.path.join(HERE, f"sys_{who}{'_all' if ALL else ''}.json"), "w"), indent=1, default=float)
print("==", who, "days", len(K)); print(line(out["mid"], ("2021", "2022", "2023", "2024", "2025"))); print(line(out["mid"])); print("worst:", line(out["worst"])); print("no 10 best", out["without_10_best"], "long", out["long"], "short", out["short"], "months", out["mid"]["all"]["losing_months"])
for q in ("late_one_bar", "neighbours", "neighbours_positive_2021_25", "twins", "eval", "split"):
    if q in out: print(q, json.dumps(out[q], default=float)[:3800])
if "ES" in out: print("ES", line(out["ES"]["mid"], ("2025", "26H1", "26H2", "all")))
