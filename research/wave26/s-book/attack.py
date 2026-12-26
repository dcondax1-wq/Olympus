"""s-book, second look (all of this was decided AFTER the first run: checks on the result, never a way to rescue it). Writes attack.json."""
from run import *

OUT_RULES = ["s-vix/V5", "s-momentum/M5"]     # V5 = the mined s-ibext trades one for one; M5 = up to 13 positions a day at once, not "equal risk"


def fair_job(a):
    """hindsight pool under luck: in each null world take the 18 rules that LOOK best over the whole period, then run the honest monthly machine on them"""
    kind, seed, n, base, alt, months = a
    rng = np.random.default_rng(seed); nd = base.shape[1]; out = []
    for i in range(n):
        if kind == "REAL":
            X = base
        elif kind == "SIDE":
            X = np.where((rng.random(nd) < .5)[None, :, None], alt, base)
        else:
            X = np.ascontiguousarray(alt[rng.integers(0, alt.shape[0], nd), :, np.arange(nd)].transpose(1, 0, 2))
        D = X[0] - X[1]; t = np.where(X[2].sum(0) >= 40, D.mean(0) / D.std(0), -9); top = np.argsort(-t)[:18]
        Y = np.ascontiguousarray(X[:, :, top]); P, _ = pick(Y, months, 8, 10**6, 40, 1.05, .30, False)
        P2, _ = pick(X, months, 8, 10**6, 40, 1.05, .30, False)
        out.append((float(exact(Y, weights(P, months, nd, 18))[0].sum()), float(exact(X, weights(P2, months, nd, X.shape[2]))[0].sum())))
    return out


if __name__ == "__main__":
    t0 = time.time(); m, T, A = setup(); days, nd = m.days, len(m.days); months, mn = month_edges(days); out = {}
    rs = [r for r in sorted(T.rule.unique()) if not r.startswith("mined/") and r not in OUT_RULES]; R = len(rs); out["rules"] = R
    TP = T[T.rule.isin(rs)].reset_index(drop=True); real = mats(TP, TP.usd.to_numpy(), rs, nd)
    acct = {}; books = {}
    for K in (4, 8, 12):
        P, S = pick(real, months, K, 10**6, 40, 1.05, .30, False); W, Z = weights(P, months, nd, R), score_matrix(S, months, nd)
        for tag, kw in ((f"CLEAN K{K}", {}), (f"CLEAN K{K} + ATLAS", {"atlas": A})):
            B, dly, low = account(TP, m, W, rs, Z, **kw); d, g, l = exact(real, W)
            acct[tag] = (dly, low, B); books[tag] = {"account": table(days, dly, days[B.di], B.usd.to_numpy()), "exact": table(days, d), "drop5days": round(float(dly.sum() - np.sort(dly)[-5:].sum()))}
        if K == 8:
            n_ = np.array([(P[a] >= 0).sum() for a in range(len(P))]); cnt = pd.Series(P[P >= 0]).value_counts(); out["months_held"] = {rs[i]: int(c) for i, c in cnt.items()}; out["rules_a_month"] = [int(n_.min()), int(n_.max())]
            # each rule's $ in the months it was held, and what it had shown before
            D = real[0] - real[1]; out["held_usd"] = {rs[i]: round(float((D[:, i] * W[:, i]).sum())) for i in cnt.index}
    out["books"] = books
    # persistence: all rules, only the rules that looked good, and per trade before costs
    D = real[0] - real[1]; gross = TP.pts.to_numpy() * m.pv * TP.q.to_numpy(); MG = mats(TP, gross, rs, nd); G = MG[0] - MG[1]; N = real[2]
    _, S = pick(real, months, 8, 10**6, 40, 0, 9., True)
    _, SG = pick(MG, months, 8, 10**6, 40, 0, 9., True)
    def ic(Sx, Y, mask, h):
        v = []
        for a in range(0, len(months) - h, h):                           # no overlapping windows
            e, f = months[a], months[a + h]; n1 = N[e:f].sum(0); q = ~np.isnan(Sx[a]) & (n1 > 0) & mask(a)
            if q.sum() >= 6:
                v.append(pd.Series(Sx[a][q]).rank().corr(pd.Series(Y[e:f].sum(0)[q] / n1[q]).rank()))
        v = np.array(v); return {"mean": round(float(v.mean()), 3), "t": round(float(v.mean() / v.std(ddof=1) * len(v) ** .5), 1), "windows": len(v)}
    good = lambda a: np.nan_to_num(S[a], nan=-9) > 0
    out["persistence_per_trade"] = {h: {"all_after_costs": ic(S, D, lambda a: True, h), "all_before_costs": ic(SG, G, lambda a: True, h),
                                        "only_past_winners": ic(S, D, good, h), "only_past_winners_before_costs": ic(SG, G, lambda a: np.nan_to_num(SG[a], nan=-9) > 0, h)} for h in (1, 3, 6)}
    # what past winners / losers did next (per trade, $250 risk)
    rowsW = {k: [0., 0.] for k in ("past winners", "past losers", "top 8 by record")}
    for a in range(len(months) - 1):
        e, f = months[a], months[a + 1]; s = np.nan_to_num(S[a], nan=-99); ok = s > -99; o = np.argsort(-s)[:8]
        for k, q in (("past winners", ok & (s > 0)), ("past losers", ok & (s <= 0)), ("top 8 by record", np.isin(np.arange(R), o))):
            rowsW[k][0] += D[e:f][:, q].sum(); rowsW[k][1] += N[e:f][:, q].sum()
            b = rowsW.setdefault(k + " BEFORE", [0., 0.]); b[0] += D[:e][:, q].sum(); b[1] += N[:e][:, q].sum()
    out["usd_per_trade_next"] = {k: round(v[0] / v[1], 2) for k, v in rowsW.items()}
    print("books", round(time.time() - t0, 1), flush=True)

    base = mats(TP, reb(TP, m), rs, nd); mir = mats(TP, reb(TP, m, side=-TP.side.to_numpy(np.int64)), rs, nd)
    offs = [o for o in range(-20, 21) if o]; day = np.stack([mats(TP, reb(TP, m, off=o), rs, nd) for o in offs]).astype(np.float32).astype(float)
    act = fair_job(("REAL", 0, 1, base, None, months))[0]; out["nulls"] = {"actual_looks_best_18": round(act[0]), "actual_clean_main": round(act[1])}
    B0 = np.ascontiguousarray(base[:, :, [rs.index(r) for r in NM]]); PN, _ = pick(B0, months, 8, 10**6, 40, 1.05, .30, False); nmv = float(exact(B0, weights(PN, months, nd, len(NM)))[0].sum())
    with Pool(4) as pool:
        for kind, alt in (("SIDE", mir), ("DAY", day), ("DAY_AFTER", day[20:])):       # AFTER = donor days after the signal only (donor.py: days before it are not neutral)
            j = [pool.apply_async(fair_job, ((kind, 300 + s, ND // 4, base, alt, months),)) for s in range(4)]; x = np.array([r for q in j for r in q.get()])
            pv = lambda col, v: round(float((1 + (x[:, col] >= v).sum()) / (len(x) + 1)), 4)
            out["nulls"][kind] = {"clean_main_p": pv(1, act[1]), "clean_main_null_mean": round(x[:, 1].mean()), "clean_main_null_p95": round(np.percentile(x[:, 1], 95)),
                                  "looks_best_18_null_mean": round(x[:, 0].mean()), "looks_best_18_null_p95": round(np.percentile(x[:, 0], 95)), "looks_best_18_p": pv(0, act[0]), "near_miss_pool_net": round(nmv), "near_miss_pool_p": pv(0, nmv)}
        print("nulls", round(time.time() - t0, 1), flush=True)
        # how good would a book have to be? the near-miss book's own days, shifted to a chosen yearly Sharpe
        P, S2 = pick(np.ascontiguousarray(T.pipe(lambda t: mats(t[t.rule.isin(NM)].reset_index(drop=True), t[t.rule.isin(NM)].usd.to_numpy(), NM, nd))), months, 8, 10**6, 40, 1.05, .30, False)
        jobs = []; z = days >= "2023-01-01"; I = boot(int(z.sum()), 4000)
        B, dly, low = account(T, m, weights(P, months, nd, len(NM)), NM, score_matrix(S2, months, nd)); tr = np.zeros(nd, bool); tr[B.di.unique()] = True
        x, lw, tz = dly[z], low[z], tr[z]; sd = x.std(); base_mu = x.mean()
        for sh in (0, 1, 2, 3, 4, 6):
            add = np.where(tz, (sh / 252**.5 * sd - base_mu) / tz.mean(), 0.0)
            for acc in ("B25", "F25"):
                jobs.append((sh, acc, x + add, np.minimum(lw + add, np.minimum(x + add, 0)), tz, I))
        need = {}
        for sh, acc, r in pool.imap_unordered(sim_job, jobs):
            need.setdefault(acc, {})[sh] = {**r, "book_usd_month": round(sh / 252**.5 * sd * 21)}
        out["needed"] = {a: dict(sorted(v.items())) for a, v in need.items()}
        jobs = []
        for pn, a, zz in (("2023-25", "2023-01-01", "2025-12-31"), ("2026", "2026-01-01", "2026-12-31")):
            q = np.flatnonzero((days >= a) & (days <= zz)); I = boot(len(q), 5000)
            for acc in ("B25", "F25"):
                for n in ("CLEAN K8", "CLEAN K8 + ATLAS"):
                    d_, l_, B_ = acct[n]; tr = np.zeros(nd, bool); tr[B_.di.unique()] = True; jobs.append(((pn, n), acc, d_[q], l_[q], tr[q], I))
        out["mffu"] = {}
        for (pn, n), acc, r in pool.imap_unordered(sim_job, jobs):
            out["mffu"].setdefault(pn, {}).setdefault(acc, {})[n] = r
    json.dump(out, open(os.path.join(HERE, "attack.json"), "w"), indent=1, default=float); print("done", round(time.time() - t0, 1))
