"""Where does the paper profit go when one small account trades the clean book? Descriptive. Writes leak.json."""
from run import *
if __name__ == "__main__":
    m, T, A = setup(); days, nd = m.days, len(m.days); months, _ = month_edges(days); out = {}
    rs = [r for r in sorted(T.rule.unique()) if not r.startswith("mined/") and r not in ("s-vix/V5", "s-momentum/M5")]; X = T[T.rule.isin(rs)].reset_index(drop=True)
    R = mats(X, X.usd.to_numpy(), rs, nd); P, S = pick(R, months, 8, 10**6, 40, 1.05, .30, False); W, Z = weights(P, months, nd, len(rs)), score_matrix(S, months, nd)
    on = W[X.di, pd.Categorical(X.rule, categories=rs).codes] > 0; Y = X[on].copy(); yr = days[Y.di].year
    f = lambda q: {"trades": int(q.sum()), "net": round(Y.usd[q].sum()), "pf": round(pf(Y.usd[q].to_numpy()), 2), "net_2023_25": round(Y.usd[q & (yr < 2026)].sum()), "net_2026": round(Y.usd[q & (yr == 2026)].sum())}
    out["by_stop"] = {n: f((Y.risk > a) & (Y.risk <= b)) for n, a, b in (("up to 30 pts", 0, 30), ("30-60", 30, 60), ("60-125", 60, 125), ("over 125 pts (1 micro risks over $250)", 125, 1e9))}
    q = np.minimum(np.floor(RISK / (Y.risk * 2)), 20); Y["whole"] = (Y.pts * 2 - COMM) * q
    out["ladder"] = {"1 exact $250 on every trade": round(Y.usd.sum()), "2 whole micros, skip what does not fit": round(Y.whole.sum())}
    for n, k in (("3 + one side at a time", 99), ("4 + at most 2 open (the account)", 2)):
        out["ladder"][n] = round(account(X, m, W, rs, Z, maxopen=k)[0].usd.sum())
    out["one micro on every trade"] = {"net": round(((Y.pts * 2 - COMM)).sum()), "2023_25": round((Y.pts * 2 - COMM)[yr < 2026].sum()), "2026": round((Y.pts * 2 - COMM)[yr == 2026].sum()), "worst drawdown": round(dd(((Y.pts * 2 - COMM).groupby(Y.di).sum()).to_numpy()))}
    G = T[T.rule.isin(rs)]; G = G.assign(y=np.where(days[G.di].year < 2026, "2021-25", "2026"), gross=(G.pts + 2 * TICK) * 2 * G.q, b=pd.cut(G.risk, [0, 15, 30, 60, 125, 250, 9999])); o = {}
    for k, g in G.groupby(["b", "y"], observed=True):
        o[f"{k[0]} {k[1]}"] = {"trades": len(g), "usd_per_trade": round(g.usd.mean(), 1), "before_costs": round(g.gross.mean(), 1), "rules_making_money": f"{(g.groupby('rule').usd.sum() > 0).sum()}/{g.rule.nunique()}"}
    out["all_rules_by_stop_points"] = o
    json.dump(out, open(os.path.join(HERE, "leak.json"), "w"), indent=1, default=float); print(json.dumps(out, indent=0))
