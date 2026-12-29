"""Addendum 2: day-session breakouts, Mondays, the shelf chosen on 2021-25 only, and how much five years can show -> follow2.json"""
from follow import *
from statistics import NormalDist
day_only = lambda t: t[(m.mod[t["i"].to_numpy(np.int64)] >= 570) & (m.mod[t["i"].to_numpy(np.int64)] < 955)].reset_index(drop=True)


if __name__ == "__main__":
    F = {}; N = noise(); pn = usd(m, N); dn = daily(N, pn)
    # ---- A. day-session breakouts
    F["day"] = {}
    for r in ("T20", "T55", "DT", "VOTE"):
        t = day_only(RULES[r](m)); p = usd(m, t); d = daily(t, p); e = F["day"][r] = dict(table=table(m, t), worst=split(t, WORST), twins=twins(t, True), late=split(day_only(RULES[r](m, late=1))), without_best_10=round(np.sort(p)[:-10].sum()), longs=split(t[t.side == 1]), shorts=split(t[t.side == -1]), eval=evals(t), clocks=[split(day_only(RULES[r](m, clock=c))) for c in range(0, 60, 5)])
        k = Mkt("ES"); x = RULES[r](k); x = x[(k.mod[x["i"].to_numpy(np.int64)] >= 570) & (k.mod[x["i"].to_numpy(np.int64)] < 955)]; e["ES"] = dict(net=round(usd(k, x).sum()), pf=pf(usd(k, x)))
        both = (d != 0) & (dn != 0); sn = daily(N, N["side"].to_numpy(float)); st = daily(t, t["side"].to_numpy(float)); e["noise"] = dict(days=int((d != 0).sum()), share_with_noise=round(float(both.sum() / (d != 0).sum()), 2), same_side=round(float((np.sign(sn) == np.sign(st))[both].mean()), 2), corr=round(float(np.corrcoef(d, dn)[0, 1]), 2), pair=summary(pd.concat([N, t]).sort_values("i", kind="stable").reset_index(drop=True)), pair_eval=evals(pd.concat([N, t]).sort_values("i", kind="stable").reset_index(drop=True)))
        q = e["table"]; c = np.array(e["clocks"]); print(f"DAY {r}: {q['all']['a_week']}/wk win {q['all']['win']} | 21-25 PF {q['2021-25']['pf']} ${q['2021-25']['month']}/mo | 2026 PF {q['2026']['pf']} ${q['2026']['month']}/mo | dd {q['all']['dd']} losing {q['all']['losing_months']}", {s: q[s]["net"] for s in q}, "\n   worst", e["worst"], "twins", e["twins"], "late", e["late"], "w/o10", e["without_best_10"], "L", e["longs"], "S", e["shorts"], "ES", e["ES"], "\n   eval", {a: (v["pass_pct"], v["no_edge_pass_pct"], v["median_days"]) for a, v in e["eval"].items()}, "clocks + 21-25", int((c[:, 0] > 0).sum()), "mean", round(c[:, 0].mean()), "2026 +", int((c[:, 1] > 0).sum()), "mean", round(c[:, 1].mean()), "\n   noise", {a: e["noise"][a] for a in ("days", "share_with_noise", "same_side", "corr", "pair")}, {a: (v["pass_pct"], v["no_edge_pass_pct"], v["median_days"]) for a, v in e["noise"]["pair_eval"].items()})
    G = {f"{n}/{n // 2} {k}N {tf}m{' skip' if s else ''}": split(day_only(breakout(m, tf, n, n // 2, k, bool(s)))) for s in (0, 1) for tf in (30, 60, 120) for k in (1, 2, 3) for n in (10, 15, 20, 30, 40, 55, 80)}
    x = np.array(list(G.values())); F["day_neighbours"] = G; print("DAY neighbours", len(x), "21-25 +", int((x[:, 0] > 0).sum()), "median", np.median(x[:, 0]), "2026 +", int((x[:, 1] > 0).sum()), "median", np.median(x[:, 1]), "both", int((x > 0).all(1).sum()))
    # ---- B. Mondays
    es = Mkt("ES"); B = F["monday"] = {}
    def long_(mk, wd, a=1080, z=955, stop=0.0):
        t = clocked(mk, a, z, np.where(mk.days.dayofweek == wd, 1.0, 0.0))
        if stop:
            for q in range(len(t)):
                i, j = int(t.at[q, "i"]), int(t.at[q, "j"]); lv = mk.O[i] * (1 - stop / 100); h = np.flatnonzero(mk.L[i:j] <= lv)
                if len(h): t.at[q, "j"], t.at[q, "out"], t.at[q, "kind"], t.at[q, "worst"] = i + h[0], min(lv, mk.O[i + h[0]]) if h[0] else lv, STOP, (lv if h[0] == 0 else min(lv, mk.O[i + h[0]])) - mk.O[i]
        return t
    t = long_(m, 0); p = usd(m, t); half = pd.Series(p, m.days[m.day[t["i"].to_numpy(np.int64)]]).groupby(lambda x: f"{x.year} H{1 + (x.month > 6)}").sum().round().to_dict()
    B["half_years"] = half; B["cells"] = {f"in {a // 60 % 24:02d}:{a % 60:02d} out {z // 60:02d}:{z % 60:02d}": split(long_(m, 0, a, z)) for a in (1080, 1200, 0, 180, 480, 570) for z in (570, 720, 955) if (z - 1080) % 1440 > (a - 1080) % 1440}
    B["stops"] = {f"stop {s}%": (split(long_(m, 0, stop=s)), round(dd(usd(m, long_(m, 0, stop=s))))) for s in (1.0, 2.0, 0)}; B["table"] = table(m, t); B["worst_fills"] = split(t, WORST); B["eval"] = evals(t)
    b = pd.concat([N, t]).sort_values("i", kind="stable").reset_index(drop=True); B["with_noise"] = summary(b); B["with_noise_eval"] = evals(b); B["corr_noise"] = round(float(np.corrcoef(daily(t, p), dn)[0, 1]), 2)
    B["weekdays"] = {w: dict(night=split(long_(m, k, 1080, 570)), day=split(long_(m, k, 570, 955)), ES_all=round(usd(es, long_(es, k)).sum())) for k, w in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri"))}
    for k, v in B.items(): print("MON", k, v)
    # ---- C. the shelf, chosen on 2021-25 only
    R = {"noise": (N, None)}; days = {}; rows = json.load(open(os.path.join(HERE, "follow.json")))["shelf"]["rows"]; days["noise"] = (dn, dict(net_2021_25=split(N)[0], worst_2021_25=split(N, WORST)[0], pf_2021_25=pf(pn[yr(N) < 2026]), a_week=5.5, net_2026=split(N)[1], pf_2026=pf(pn[yr(N) == 2026])))
    pos = {str(d.date()): k for k, d in enumerate(m.days)}
    for k in rows:
        t = pd.read_csv(os.path.join(ROOT, "research/foundry", k["lane"], f"trades_{k['rule']}.csv")); t = t[t["sym"] == "NQ"] if k["lane"] == "s-ibext" and "sym" in t else t; why = t["reason"] if "reason" in t else t["why"]
        if "pieces" in t: x = t["usd1"] - 1.5 * t["pieces"] - .5 * why.isin(["STOP", "CHANNEL", "FLIP", "TRAIL"])
        else: x = t["pts"] * 2 - COMM - 1.5 - .5 * (why == "STOP")
        c = np.zeros(m.nd); ix = np.array([pos.get(str(d)[:10], -1) for d in t["day"]]); np.add.at(c, ix[ix >= 0], x.to_numpy(float)[ix >= 0]); days[k["lane"] + " " + k["rule"]] = (c, k)
    a, b = m.days.year < 2026, m.days.year == 2026; S_ = F["shelf"] = {}
    for mark in (1.1, 1.15, 1.2, 1.3):
        pick = [n for n, (c, k) in days.items() if k["pf_2021_25"] and k["pf_2021_25"] >= mark and k["worst_2021_25"] > 0 and k["a_week"] >= 1.0]; tot = sum(days[n][0] for n in pick); mo = pd.Series(tot, m.days).groupby(m.days.to_period("M")).sum()
        S_[str(mark)] = dict(rules=pick, trades_week=round(sum(days[n][1]["a_week"] for n in pick), 1), month_2021_25=round(tot[a].sum() / MO21), month_2026=round(tot[b].sum() / MO26), pf_days=(pf(tot[a]), pf(tot[b])), dd_2021_25=round(dd(tot[a])), dd_2026=round(dd(tot[b])), losing_months=f"{int((mo < 0).sum())} of {len(mo)}", each_2026={n: days[n][1]["net_2026"] for n in pick}); print("SHELF", mark, S_[str(mark)])
    from scipy.stats import spearmanr
    k = [v[1] for v in days.values() if v[1]["pf_2021_25"] and v[1].get("pf_2026") and v[1]["a_week"] >= .5]; s = spearmanr([x["pf_2021_25"] for x in k], [x["pf_2026"] for x in k]); F["carry_over"] = dict(rules=len(k), rank_corr=round(float(s[0]), 2), p=round(float(s[1]), 2)); print("carry-over", F["carry_over"])
    # ---- D. what five years can show
    nd = NormalDist(); F["power"] = {str(s): round(100 * (1 - nd.cdf(1.645 - s * 5.2 ** .5))) for s in (.2, .3, .5, .8, 1.0, 1.2, 1.5)}; sh = lambda d: round(float(d.mean() / d.std() * 252 ** .5), 2)
    F["sharpe"] = {"noise": sh(dn), **{r: sh(daily(RULES[r](m), usd(m, RULES[r](m)))) for r in RULES}, "Monday": sh(daily(long_(m, 0), usd(m, long_(m, 0))))}; print("power %", F["power"], "\nsharpe", F["sharpe"])
    json.dump(F, open(os.path.join(HERE, "follow2.json"), "w"), indent=1, default=float)
