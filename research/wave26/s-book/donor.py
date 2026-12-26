"""Is the 'random day' placebo fair? It moves a trade to a random day within +-20 days. Days BEFORE a signal helped make the signal (a breakout needs an
up-move), so they are not neutral. Per rule: mean $ a trade on donor days before, after, both; then p values for every rule with each kind of donor. Writes donor.json."""
from run import *

if __name__ == "__main__":
    m, T, A = setup(); nd = len(m.days); rs = sorted(T.rule.unique()); act = reb(T, m)
    offs = [o for o in range(-20, 21) if o]; U = np.stack([reb(T, m, off=o) for o in offs])        # [40, trades]
    code = pd.Categorical(T.rule, categories=rs).codes; b4 = np.array(offs) < 0; out = {"rules": {}}; rng = np.random.default_rng(9)
    di = T.di.to_numpy(); al = act[np.isfinite(act)]
    for g, q in (("all", b4 | True), ("before", b4), ("after", ~b4)):
        out[f"mean_usd_per_trade_{g}"] = round(float(np.nanmean(U[q])), 2)
    for k, r in enumerate(rs):
        j = np.flatnonzero(code == k)
        if len(j) < 40:
            continue
        V = np.nan_to_num(U[:, j]); a = float(np.nansum(act[j])); d = di[j]; uq, inv = np.unique(d, return_inverse=True); row = {"n": len(j), "net": round(a)}
        for g, pool in (("both", np.arange(40)), ("after", np.flatnonzero(~b4)), ("before", np.flatnonzero(b4))):
            x = np.array([V[pool[rng.integers(0, len(pool), len(uq))][inv], np.arange(len(j))].sum() for _ in range(1000)])
            row[g] = {"null_per_trade": round(float(x.mean() / len(j)), 1), "p": round(float((1 + (x >= a).sum()) / 1001), 4)}
        # 5-bar proof of the cause: did price already move the trade's way in the 20 days before?
        c = m.C[m.d1 - 1]; di0 = np.maximum(d - 20, 0); row["prior20d_move_in_trade_direction_pts"] = round(float(np.mean((c[np.maximum(d - 1, 0)] - c[di0]) * T.side.to_numpy()[j])), 1)
        out["rules"][r] = row
    q = pd.DataFrame({r: {"net": v["net"], "both": v["both"]["p"], "after": v["after"]["p"], "gap": v["before"]["null_per_trade"] - v["after"]["null_per_trade"], "mv": v["prior20d_move_in_trade_direction_pts"]} for r, v in out["rules"].items()}).T
    out["corr_gap_vs_prior_move"] = round(float(q.gap.rank().corr(q.mv.rank())), 2)
    out["changed_at_5pct"] = {r: [float(q.both[r]), float(q.after[r])] for r in q.index if (q.both[r] <= .05) != (q.after[r] <= .05)}
    json.dump(out, open(os.path.join(HERE, "donor.json"), "w"), indent=1)
    print({k: v for k, v in out.items() if k != "rules"}); print(q.sort_values("both").head(25).round(3).to_string()); print(q.sort_values("gap").iloc[np.r_[0:8, -12:0]].round(2).to_string())
