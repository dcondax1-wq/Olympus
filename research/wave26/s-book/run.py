"""s-book main run: every book, the nulls, does-the-record-persist, ES, MFFU odds. Writes results.json (~1 min)."""
import time
from multiprocessing import Pool
from core import *
sys.path.insert(0, os.path.join(ROOT, "research/foundry/s-prop"))
import mffu_sim as M  # noqa: E402

NM = ["ict/S4", "s-trend/C1", "s-calendar2/T1", "auction/ONI", "calendar/C4", "orb/ACDA", "s-volbreak/WVBD", "orb/DUAL", "s-volume/W4", "calendar/C1",
      "auction/POC", "auction/OD", "orb/ACDC", "auction/IBW", "auction/SPF", "xmarket/S3", "auction/PHL", "orb/ZBA5"]
ND = 500


def setup():
    m = Mkt("NQ"); T = dayflat(pd.read_pickle(os.path.join(HERE, "cache/trades_NQ.pkl")), m)
    return m, T, load_atlas(m)


def score_matrix(S, months, nd):
    Z = np.zeros((nd, S.shape[1]))
    for a in range(len(S)):
        Z[months[a]:months[a + 1]] = np.nan_to_num(S[a], nan=-9)
    return Z


def exact(M3, W):
    return ((M3[0] - M3[1]) * W).sum(1), (M3[0] * W).sum(1), (M3[1] * W).sum(1)


def null_job(a):
    kind, seed, n, base, alt, months, Ks = a
    rng = np.random.default_rng(seed); nd = base.shape[1]; out = []
    for _ in range(n):
        if kind == "SIDE":
            f = rng.random(nd) < .5; X = np.where(f[None, :, None], alt, base)
        else:
            o = rng.integers(0, alt.shape[0], nd); X = np.ascontiguousarray(alt[o, :, np.arange(nd)].transpose(1, 0, 2))
        row = []
        for K in Ks:
            P, _ = pick(X, months, K, 10**6, 40, 1.05, .30, False)
            row.append(float(exact(X, weights(P, months, nd, X.shape[2]))[0].sum()))
        out.append(row)
    return out


# ------------------------------------------------------------------------------------------------ MFFU
def sim_job(a):
    key, acc, dly, low, traded, idx = a
    ev, fu = {"B50": (M.B50_EVAL, M.B50_FUND), "B25": (M.B25_EVAL, M.B25_FUND), "R25": (M.R25_EVAL, M.R25_FUND), "F25": (None, M.B25_FUND)}[acc]
    dll = fu.dll; hit = low <= -dll; d = np.where(hit, -dll, dly); l = np.where(hit, -dll, low)
    L = [[(d[i], l[i])] if traded[i] else [] for i in range(len(d))]
    R = [M.run_chain((L[i] for i in p), ev, fu, 60, 126) for p in idx]
    own = np.array([r["owner_usd"] for r in R]); fp = [r["first_pay_day"] for r in R if r["first_pay_day"] is not None]
    return key, acc, {"pass": round(np.mean([r["passed"] for r in R]) * 100, 1), "first_payout": round(100 * len(fp) / len(R), 1),
                      "days_to_payout": float(np.median(fp)) if fp else None, "blown_before_payout": round(100 * np.mean([r["blown_first"] for r in R]), 1),
                      "blown": round(100 * np.mean([r["blown"] for r in R]), 1), "usd_month": round(own.mean() / (188 / 21)), "ev_after_price": round(own.mean() - (ev.price if ev else 0))}


def boot(n, paths, length=188, block=5, seed=7):
    rng = np.random.default_rng(seed); I = np.empty((paths, length), np.int64); i = rng.integers(n, size=paths)
    for t in range(length):
        I[:, t] = i; new = rng.random(paths) < 1 / block; i = np.where(new, rng.integers(n, size=paths), (i + 1) % n)
    return I


if __name__ == "__main__":
    t0 = time.time(); m, T, A = setup(); days, nd = m.days, len(m.days)
    allr = sorted(T.rule.unique()); mined = [r for r in allr if r.startswith("mined/")]; Pool0 = [r for r in allr if r not in mined]
    months, mn = month_edges(days); out = {"data_to": str(days[-1].date()), "rules_P": len(Pool0), "NM": NM, "books": {}}
    real = mats(T, T.usd.to_numpy(), allr, nd); ix = {r: i for i, r in enumerate(allr)}
    sub = lambda rs: np.ascontiguousarray(real[:, :, [ix[r] for r in rs]])
    MP = sub(Pool0)
    spec = {"MAIN": (Pool0, 8, 10**6), "K4": (Pool0, 4, 10**6), "K12": (Pool0, 12, 10**6), "R24": (Pool0, 8, 504), "NM": (NM, 8, 10**6), "P+M": (allr, 8, 10**6)}
    acct, picks = {}, {}

    def book(name, rules, W, Z, w_scale=1.0, **kw):
        M3 = sub(rules); d, g, l = exact(M3, W)
        B, dly, low = account(T, m, W, rules, Z, **kw); acct[name] = (dly, low, B)
        tab = table(days, dly, days[B.di], B.usd.to_numpy()); ex = table(days, d)
        for r, (n, a, z) in zip(ex, PER + [("2026", "2026-01-01", "2026-12-31"), ("ALL", "2023-01-01", "2026-12-31")]):
            q = (days >= a) & (days <= z); r["pf"] = round(g[q].sum() / max(l[q].sum(), 1), 2)
        x = dly[days >= "2023-01-01"]; mo = pd.Series(dly, days)["2023":].resample("ME").sum()
        out["books"][name] = {"account": tab, "exact": ex, "best_month_share": round(float(mo.max() / mo.sum()), 2) if mo.sum() > 0 else None,
                              "drop5days": round(float(x.sum() - np.sort(x)[-5:].sum())), "sharpe": round(float(x.mean() / x.std() * 252**.5), 2)}

    for name, (rs, K, look) in spec.items():
        P, S = pick(sub(rs), months, K, look, 40, 1.05, .30, False)
        W, Z = weights(P, months, nd, len(rs)), score_matrix(S, months, nd); picks[name] = (rs, P, W, Z); book(name, rs, W, Z)
        if name in ("MAIN", "NM"):
            book(name + "+ATLAS", rs, W, Z, atlas=A)
    out["picks"] = {n: {mm: [rs[i] for i in P[a] if i >= 0] for a, mm in enumerate(mn)} for n, (rs, P, _, _) in picks.items() if n in ("MAIN", "NM", "R24")}
    P, S = pick(MP, months, len(Pool0), 10**6, 40, 0, 9.0, True); book("ALL", Pool0, weights(P, months, nd, len(Pool0)), score_matrix(S, months, nd))
    # MV: shrunk weights on MAIN's members
    rs, P, W, Z = picks["MAIN"]; D = MP[0] - MP[1]; Wm = np.zeros_like(W)
    for a in range(len(P)):
        p = P[a][P[a] >= 0]
        if len(p):
            X = D[:months[a], p]; C = np.cov(X.T).reshape(len(p), len(p)); C = .5 * C + .5 * np.diag(np.diag(C))
            w = np.maximum(np.linalg.solve(C, X.mean(0)), 0); w = w / w.sum() * len(p) if w.sum() > 0 else np.ones(len(p))
            for _ in range(20):
                w = np.minimum(w, 2); w *= len(p) / w.sum()
            Wm[months[a]:months[a + 1], p] = np.minimum(w, 2)
    book("MV", Pool0, Wm, Z)
    for r_, tag in ((125, "MAIN $125"), (375, "MAIN $375")):
        book(tag, Pool0, W, Z, risk=r_)
    for r_, tag in ((250, "MAIN 50K $250"), (500, "MAIN 50K $500"), (750, "MAIN 50K $750")):
        book(tag, Pool0, W, Z, risk=r_, cap=40)
    book("MAIN+ATLAS 50K $500", Pool0, W, Z, risk=500, cap=40, atlas=A)
    book("NM+ATLAS 50K $500", NM, picks["NM"][2], picks["NM"][3], risk=500, cap=40, atlas=A)
    book("ATLAS", Pool0, W * 0, Z, atlas=A); book("ATLAS 50K $500", Pool0, W * 0, Z, risk=500, cap=40, atlas=A)
    # hindsight
    Ph, _ = pick(MP, np.array([nd, nd]), 8, 10**6, 40, 1.05, .30, False); Wh = np.zeros_like(W); Wh[months[0]:, [i for i in Ph[0] if i >= 0]] = 1
    book("HINDSIGHT", Pool0, Wh, Z); out["hindsight_rules"] = [Pool0[i] for i in Ph[0] if i >= 0]
    print("books", round(time.time() - t0, 1), flush=True)

    # random 8 among rules with 40+ trades
    rng = np.random.default_rng(3); R8 = []
    for _ in range(ND):
        w = np.zeros_like(W)
        for a in range(len(months) - 1):
            ok = np.flatnonzero(~np.isnan(S[a])); w[months[a]:months[a + 1], rng.choice(ok, 8, replace=False)] = 1
        R8.append(float(exact(MP, w)[0].sum()))
    main_ex = float(exact(MP, W)[0].sum()); R8 = np.array(R8)
    out["random8"] = {"main": round(main_ex), "mean": round(R8.mean()), "p5": round(np.percentile(R8, 5)), "p95": round(np.percentile(R8, 95)), "share_beating_main": round(float((R8 >= main_ex).mean()), 3)}

    # does the record persist?
    pers = {}
    for h in (1, 3, 6):
        ic = []
        for a in range(0, len(months) - 1 - h + 1):
            ok = ~np.isnan(S[a]); f = D[months[a]:months[a + h]].sum(0)
            act = MP[2][months[a]:months[a + h]].sum(0) > 0; q = ok & act
            ic.append(pd.Series(S[a][q]).rank().corr(pd.Series(f[q]).rank()))
        ic = np.array(ic); r2 = np.random.default_rng(5); n = len(ic); bl = 6
        b = [np.mean([ic[(s + k) % n] for s in r2.integers(0, n, n // bl + 1) for k in range(bl)][:n]) for _ in range(2000)]
        pers[h] = {"mean": round(float(ic.mean()), 3), "lo": round(float(np.percentile(b, 2.5)), 3), "hi": round(float(np.percentile(b, 97.5)), 3), "months": n}
    out["persistence"] = pers

    # nulls on the rebuilt trades: the whole machine again
    rP = T.rule.isin(Pool0).to_numpy(); TP = T[rP].reset_index(drop=True)
    base = mats(TP, reb(TP, m), Pool0, nd); mir = mats(TP, reb(TP, m, side=-TP.side.to_numpy(np.int64)), Pool0, nd)
    offs = [o for o in range(-20, 21) if o]; day = np.stack([mats(TP, reb(TP, m, off=o), Pool0, nd) for o in offs]).astype(np.float32).astype(float)
    P0, _ = pick(base, months, 8, 10**6, 40, 1.05, .30, False); act = float(exact(base, weights(P0, months, nd, len(Pool0)))[0].sum())
    iN = [Pool0.index(r) for r in NM]
    with Pool(4) as pool:
        res = {}
        for kind, alt in (("SIDE", mir), ("DAY", day)):
            j = [pool.apply_async(null_job, ((kind, 100 + s, ND // 4, base, alt, months, [8]),)) for s in range(4)]
            x = np.array([r for q in j for r in q.get()])[:, 0]
            res[kind] = {"actual_rebuilt": round(act), "null_mean": round(x.mean()), "null_p95": round(np.percentile(x, 95)), "p": round(float((1 + (x >= act).sum()) / (len(x) + 1)), 4), "draws": len(x)}
            bN, aN = np.ascontiguousarray(base[:, :, iN]), np.ascontiguousarray(alt[..., iN])
            PN, _ = pick(bN, months, 8, 10**6, 40, 1.05, .30, False); aa = float(exact(bN, weights(PN, months, nd, len(NM)))[0].sum())
            j = [pool.apply_async(null_job, ((kind, 200 + s, ND // 4, bN, aN, months, [8]),)) for s in range(4)]
            x = np.array([r for q in j for r in q.get()])[:, 0]
            res[kind + "_NM"] = {"actual_rebuilt": round(aa), "null_mean": round(x.mean()), "null_p95": round(np.percentile(x, 95)), "p": round(float((1 + (x >= aa).sum()) / (len(x) + 1)), 4)}
        out["nulls"] = res; print("nulls", round(time.time() - t0, 1), flush=True)

        # ES: NQ's picks on ES trades
        e = Mkt("ES"); TE = dayflat(pd.read_pickle(os.path.join(HERE, "cache/trades_ES.pkl")), e); out["es"] = {}
        for n in ("MAIN", "K4", "K12", "NM"):
            rs, _, W_, Z_ = picks[n]; pos = days.searchsorted(e.days); We, Ze = W_[np.minimum(pos, nd - 1)], Z_[np.minimum(pos, nd - 1)]
            B, dly, low = account(TE, e, We, rs, Ze); ME = mats(TE, TE.usd.to_numpy(), rs, len(e.days)); d, g, l = exact(ME, We)
            out["es"][n] = {"from": "2025-04", "exact_net": round(d.sum()), "exact_pf": round(g.sum() / max(l.sum(), 1), 2), "account_net": round(dly.sum()), "account_pf": round(pf(B.usd), 2), "trades": len(B),
                            "by_year": {str(y): round(float(v)) for y, v in pd.Series(d, e.days).groupby(e.days.year).sum().items()}}

        # MFFU
        jobs = []
        for pn, a, z in (("2023-25", "2023-01-01", "2025-12-31"), ("2026", "2026-01-01", "2026-12-31")):
            q = np.flatnonzero((days >= a) & (days <= z)); I = boot(len(q), 5000)
            for acc, names in (("B25", ["ATLAS", "MAIN", "NM", "MAIN+ATLAS", "NM+ATLAS", "MAIN $125", "MAIN $375", "HINDSIGHT"]), ("R25", ["ATLAS", "MAIN", "NM", "MAIN+ATLAS", "NM+ATLAS"]),
                               ("F25", ["ATLAS", "MAIN", "NM", "MAIN+ATLAS", "NM+ATLAS"]), ("B50", ["ATLAS 50K $500", "MAIN 50K $250", "MAIN 50K $500", "MAIN 50K $750", "MAIN+ATLAS 50K $500", "NM+ATLAS 50K $500"])):
                for n in names:
                    dly, low, B = acct[n]; tr = np.zeros(nd, bool); tr[B.di.unique()] = True
                    jobs.append(((pn, n), acc, dly[q], low[q], tr[q], I))
        out["mffu"] = {}
        for (pn, n), acc, r in pool.imap_unordered(sim_job, jobs):
            out["mffu"].setdefault(pn, {}).setdefault(acc, {})[n] = r
    c = pd.DataFrame({k: v[0] for k, v in acct.items() if k in ("ATLAS", "MAIN", "NM")}, index=days)["2023":]; out["corr"] = c.corr().round(3).to_dict()
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    pd.to_pickle({"days": days, **{k: (v[0], v[1]) for k, v in acct.items()}}, os.path.join(HERE, "cache/acct.pkl"))
    print("done", round(time.time() - t0, 1))
