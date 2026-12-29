"""Addendum 1: noise-area pairs, context splits, entry session, costs, Mondays, the momentum shelf at real fills -> follow.json"""
from attack import *
import glob
import div_search as S
P = dict(fam="NA", vm=1.0, start=(10, 0), maxn=99, exit="trail", upd="check")          # research/noise27 rule P, unchanged


def noise(late=False):
    """rule P trades as pieces on this engine's bar index (raw prices, so the same cost function applies)"""
    B = S.D(); S._D["d"] = B; W = S.run_na(P, B=B); R = []; dk = {str(d.date()): k for k, d in enumerate(m.days)}
    for w in W:
        d = dk[str(B.days[w["k"]])[:10]]; i = m.at(d, 570 + 5 * (w["j"] + 1)); x = S.pd  # j = the bar whose close gave the signal
        side = w["dir"]; raw = m.O[i]; stop = w["exit"] == "STOP"; out = raw + side * (w["pts"] + .5)     # pts carries 1 tick a side
        R.append((i, i, side, raw, out, STOP if stop else EOD, -abs(w["mae"]), w["risk"], len(R)))
    return pd.DataFrame(R, columns=COLS)


def summary(t, p=None, fills=MID):
    p = usd(m, t, fills) if p is None else p; y = yr(t); c = np.zeros(m.nd); np.add.at(c, m.day[t["i"].to_numpy(np.int64)], p); live = np.arange(m.nd) >= m.day[int(t["i"].min())]; o = {}
    for nm, q, D in (("2021-25", y < 2026, (m.days.year < 2026) & live), ("2026", y == 2026, m.days.year == 2026), ("all", y > 0, live)):
        o[nm] = dict(trades=int(q.sum()), a_week=round(q.sum() / (D.sum() / 5), 1), pf=pf(p[q]), month=round(p[q].sum() / (D.sum() / 21)), net=round(p[q].sum()), dd=round(dd(c[D])), win=round(100 * (p[q] > 0).mean()))
    return o


if __name__ == "__main__":
    F = {}; N = noise(); pn = usd(m, N); F["noise"] = dict(summary(N), eval=evals(N)); dn = daily(N, pn); print("noise", {k: F["noise"][k] for k in ("2021-25", "2026", "all")}); print("  eval", F["noise"]["eval"])
    F["pairs"] = {}
    for r in ("T20", "VOTE", "MA"):
        t = RULES[r](m); d = daily(t, usd(m, t)); b = pd.concat([N, t]).sort_values("i", kind="stable").reset_index(drop=True); e = {}
        both = (dn != 0) & (d != 0); a = F["pairs"][r] = dict(day_corr=round(float(np.corrcoef(dn, d)[0, 1]), 2), corr_both=round(float(np.corrcoef(dn[both], d[both])[0, 1]), 2), **summary(b), eval=evals(b)); mo = pd.Series(dn + d, m.days).groupby(m.days.to_period("M")).sum(); a["losing_months"] = f"{(mo < 0).sum()} of {len(mo)}"
        print("noise +", r, {k: a[k] for k in ("day_corr", "corr_both", "2021-25", "2026", "all", "losing_months")}); print("  eval", a["eval"])
    # ---- noise in context
    v = pd.read_csv(os.path.join(ROOT, "data", "VIX_1d.csv")); A = json.load(open(os.path.join(HERE, "attacks.json")))
    v.index = pd.to_datetime(v["date"]); vc = v["close"]
    prev = vc.reindex(vc.index.union(m.days)).ffill().shift(1).reindex(m.days).to_numpy(float); i = N["i"].to_numpy(np.int64); dd_ = m.day[i]; y = yr(N); C = F["noise_context"] = {}
    def show(nm, q): C[nm] = dict(trades=int(q.sum()), y2021_25=round(pn[q & (y < 2026)].sum()), avg_2021_25=round(pn[q & (y < 2026)].mean(), 1) if (q & (y < 2026)).any() else None, y2026=round(pn[q & (y == 2026)].sum()), avg_2026=round(pn[q & (y == 2026)].mean(), 1) if (q & (y == 2026)).any() else None); print("  ", nm, C[nm])
    for nm, a, b in (("VIX under 15", 0, 15), ("VIX 15-20", 15, 20), ("VIX 20-25", 20, 25), ("VIX over 25", 25, 999)): show(nm, (prev[dd_] >= a) & (prev[dd_] < b))
    w = d200_want(m)[i]; sd = N["side"].to_numpy(); warm = dd_ >= 201; show("above the 200-day", warm & (w == 1)); show("below the 200-day", warm & (w == 0))
    tr = np.r_[0, breakout(m, 60, 20, 10, state=True)[:-1]][i]; ct = cta_want(m, 60)[i]
    for nm, s in (("T20 side", tr), ("CTA side", ct)): show("agrees with " + nm, s == sd); show("against " + nm, s == -sd)
    # ---- trend rules: where the entry was made, and before costs
    F["entry_session"], F["gross"] = {}, {}
    for r in CLOCKED:
        t = RULES[r](m); p = usd(m, t); g = usd(m, t, (0, 0, 0), 0.0); q = (m.mod[t["i"].to_numpy(np.int64)] >= 570) & (m.mod[t["i"].to_numpy(np.int64)] < 955); y = yr(t)
        F["entry_session"][r] = {k: (int(z.sum()), round(p[z & (y < 2026)].sum()), round(p[z & (y == 2026)].sum())) for k, z in (("night 18:00-09:30", ~q), ("day 09:30-15:55", q))}
        F["gross"][r] = dict(before_costs_month_2021_25=round(g[y < 2026].sum() / MO21), costs_month=round((g - p)[y < 2026].sum() / MO21), after=round(p[y < 2026].sum() / MO21)); print(r, F["entry_session"][r], F["gross"][r])
    # ---- Mondays
    def monday(mk):
        L = clocked(mk, 1080, 955, np.ones(mk.nd)); pl = usd(mk, L); return pl, mk.days[mk.day[L["i"].to_numpy(np.int64)]]
    pl, dl = monday(m); wd = dl.dayofweek.to_numpy(); y = dl.year.to_numpy(); rng = np.random.default_rng(5); ok = wd < 5; x, w0 = pl[ok], wd[ok]
    best = lambda w: max(x[w == k].mean() for k in range(5)); real = best(w0); dr = np.array([best(rng.permutation(w0)) for _ in range(5000)]); mon = wd == 0; z = pl[mon]
    es, ed = monday(Mkt("ES")); em = ed.dayofweek == 0
    F["monday"] = dict(trades=int(mon.sum()), avg=round(z.mean(), 1), t=round(z.mean() / z.std(ddof=1) * len(z) ** .5, 2), best_of_five_p=round(float((dr >= real).mean()), 3), pf=pf(z), dd=round(dd(z)), without_best_10=round(np.sort(z)[:-10].sum()), by_year={int(k): round(z[y[mon] == k].sum()) for k in np.unique(y)}, ES=dict(trades=int(em.sum()), net=round(es[em].sum()), pf=pf(es[em]), other_days=round(es[~em].sum()))); print("Monday", F["monday"])
    # ---- the shelf at real fills
    K = []
    for lane in ("trend", "s-trend", "s-momentum", "s-overnight", "s-tod", "calendar", "s-calendar2", "s-ibext"):
        for f in sorted(glob.glob(os.path.join(ROOT, "research/foundry", lane, "trades*.csv"))):
            nm = os.path.basename(f)[7:-4]
            if "ES" in nm or (lane == "s-trend" and "s_" not in nm): continue
            t = pd.read_csv(f)
            if lane == "s-ibext" and "sym" in t: t = t[t["sym"] == "NQ"]
            if len(t) < 20: continue
            D = pd.to_datetime(t["day"].astype(str).str[:10]); y = D.dt.year.to_numpy(); why = t["reason"] if "reason" in t else t["why"]; st = why.isin(["STOP"]).to_numpy()
            if "pieces" in t: base = t["usd1"].to_numpy(float); n = t["pieces"].to_numpy(float); st = why.isin(["STOP", "CHANNEL", "FLIP", "TRAIL"]).to_numpy()
            else: base = t["pts"].to_numpy(float) * 2 - COMM; n = np.ones(len(t))
            o = {}
            for lab, e, s in (("mid", 1.5, .5), ("worst", 3.5, 1.5)): o[lab] = base - e * n - s * st
            p = o["mid"]; a, b = y < 2026, y == 2026; wk = 268.0
            K.append(dict(lane=lane, rule=nm, trades=len(t), a_week=round(len(t) / wk, 1), net_2021_25=round(p[a].sum()), pf_2021_25=pf(p[a]), net_2026=round(p[b].sum()), pf_2026=pf(p[b]), worst_2021_25=round(o["worst"][a].sum()), worst_2026=round(o["worst"][b].sum()), month=round(p.sum() / 63.9), dd=round(dd(p)), without_best_10=round(np.sort(p)[:-10].sum()), sd=(float(p[a].std() * a.sum() ** .5), float(p[b].std() * b.sum() ** .5))))
    K.sort(key=lambda k: -min(k["net_2021_25"] / 50.4, k["net_2026"] / 11.9)); both = sum(k["net_2021_25"] > 0 and k["net_2026"] > 0 for k in K)
    for k in K: k.pop("sd"); print("  ", k)
    F["shelf"] = dict(rules=len(K), positive_both=both, luck_expects=round(len(K) / 4, 1), rows=K); print("shelf", len(K), "positive in both", both, "; if every rule had no average: about", len(K) / 4)
    json.dump(F, open(os.path.join(HERE, "follow.json"), "w"), indent=1, default=float)
