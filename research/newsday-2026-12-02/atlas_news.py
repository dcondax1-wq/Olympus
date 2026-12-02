"""ATLAS part (DESIGN.md). PAPER RESEARCH ONLY. python -X utf8 research/newsday-2026-12-02/atlas_news.py -> atlas_results.json"""
import datetime as dt, json, os, pickle, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01"))
import cal  # noqa: E402
import atlas_run as AR  # noqa: E402
import numpy as np  # noqa: E402

VAR = {"V1 ATLAS release hour": "hour", "V2 ATLAS RTH": "rth", "V3 ATLAS whole day": "day"}
FP = []


def run_funded_fp(days, by, rule):
    """atlas_run.run_funded_fp + the first payout $ (trader share)."""
    from tools import second_account_b as AB
    M = AB.M
    FD = M.FD
    bal = peak = 0.0
    floor = -FD["mll"]
    paid, n_pay, last_bal, cyc, first, first_amt = 0.0, 0, 0.0, [], None, 0.0
    res = None
    for k, day in enumerate(days):
        cum, recs, failed = M.play_day(by.get(day, ()), day, bal, floor, 99, rule, False, dll=FD["dll"], reserve=False)
        if failed or bal + cum <= floor:
            res = {"paid": paid, "n": n_pay, "blown": k + 1}
            break
        bal += cum
        peak = max(peak, bal)
        floor = min(max(floor, peak - FD["mll"]), FD["lock"])
        if recs:
            cyc.append(cum)
        if k + 1 < FD["first_wait"] or len(cyc) < FD["cycle_days"]:
            continue
        prof = bal - last_bal
        if prof <= 0 or max(cyc) > FD["cons"] * prof:
            continue
        amt = min(bal - FD["buffer"], FD["pay_max"])
        if amt < FD["pay_min"]:
            continue
        paid += amt * FD["split"]; n_pay += 1; bal -= amt; last_bal, cyc = bal, []
        if first is None:
            first, first_amt = k + 1, amt * FD["split"]
        if n_pay >= FD["max_payouts"]:
            break
    if res is None:
        res = {"paid": paid, "n": n_pay, "blown": None}
    FP.append((len(days), first, res["blown"], first_amt))
    return res


def atlas25(books, sess, lit_units):
    from tools import atlas as A
    from tools import second_account_b as AB
    from tools import second_mix as M
    M._UC["u"] = {"LIT": lit_units, "Asia": [], "_asia_all": [], "EMA": [], "MD": [], "SR": [], "sessions": list(sess)}
    M.SPANS["2021-25"] = AR.SPANS["2021-25"]; M.SPANS["H2"] = AR.SPANS["Jul-Nov 2026"]; M.SPANS["H1"] = AR.SPANS["Jan-Jun 2026"]
    orig_mu, orig_rf = A.member_units, AB.run_funded
    AB.run_funded = run_funded_fp
    out = {}
    try:
        for v, UB in books.items():
            A.member_units = lambda name, V, _U=UB: list(_U[name])
            o = {}
            for s in ("H1", "H2", "2021-25"):
                FP.clear()
                r = A.score({**A.BASE, "members": ["EMA", "MD", "SR"], "armed": False}, spans=(s,))[s]
                f3 = [x for x in FP if x[0] == 63]
                r["fund_paid_share_3m"] = round(100.0 * sum(1 for x in f3 if x[1]) / len(f3), 1) if f3 else None
                fps = [x[1] for x in f3 if x[1]]
                r["first_pay_med_sessions"] = float(np.median(fps)) if fps else None
                r["first_pay_mean_usd"] = round(float(np.mean([x[3] for x in f3])), 1) if f3 else None
                r["paths_3m"] = len(f3)
                o[{"H1": "Jan-Jun 2026", "H2": "Jul-Nov 2026"}.get(s, s)] = {
                    k: r.get(k) for k in ("p10", "f10", "dead10", "pass_med", "fund_paid_share_3m", "first_pay_med_sessions",
                                          "first_pay_mean_usd", "paths_3m", "n", "tpw", "net", "per_month", "pf", "dd")}
            out[v] = o
            print(f"  25K {v}: " + " | ".join(f"{s} 2w {o[s]['p10']}/{o[s]['dead10']} 1st pay {o[s]['first_pay_med_sessions']} "
                                             f"paid {o[s]['fund_paid_share_3m']}% mean 1st ${o[s]['first_pay_mean_usd']}" for s in o), flush=True)
    finally:
        A.member_units, AB.run_funded = orig_mu, orig_rf
    return out


def news_stress(T):
    out = []
    for t in T:
        x = dict(t)
        if cal.news_hit(t):
            x["run_pts"] = t["run_pts"] - 2.0; x["pts"] = t["pts"] - 2.0
            x.pop("usd500", None)
        out.append(x)
    return out


def main():
    t0 = time.time()
    say = lambda s: print(f"[{time.time() - t0:5.0f}s] {s}", flush=True)  # noqa: E731
    from engine import lit
    SE, SM, SR = AR.SE, AR.SM, AR.SR
    d = SE.load()
    E20e = SM.ema(np.asarray(d["c"], float), 20)
    rows = AR.ema_rows()
    bad = 0
    for row in rows:
        a, b = AR.ema_sim(row, d, E20e, None), SE.simulate(row, AR.EMA_X, d)
        bad += abs(a["run_pts"] - (b[0] * float(row["risk"]) + SE.CPTS)) > 1e-6 or a["kind"] != b[2] or a["xi"] != b[1]
    dS = SR.data()
    E20s = SM.ema(np.asarray(dS["c"], float), 20)
    T_live = SR.run_key(AR.SR_KEY)
    for x, r in T_live:
        a = AR.sr_walk(*AR.sr_seg(dS, x, E20s), x["e"], x["stop"], x["risk"], x["e"] + 2.0 * x["risk"], None)
        bad += abs(a[0] - r[0]) > 1e-6 or a[1] != r[1] or a[2] != r[2]
    M = lit.Market()
    X = SM.Ctx(M, lit.bars_1m(M))
    C = SM.md_cands(X, **AR.MD_CFG["gen"])
    E20m = SM.ema(X.c, 20)
    for z in C:
        a, b = AR.md_sim(X, z, None, E20m), SM.sim_x(X, z, AR.MD_CFG["sim"])
        bad += (a is None) != (b is None) or bool(a and (any(abs(a[k] - b[k]) > 1e-9 for k in ("x0", "x1", "e", "ex", "pts")) or a["kind"] != b["kind"]))
    say(f"identity mismatches (EMA+SR+MD): {bad}")
    assert bad == 0
    AR.INFO = {}
    TV = {"EMA": AR.ema_trades(rows, E20e, "live", []), "MD": AR.md_trades(X, C, "live", E20m, []), "SR": AR.sr_trades(T_live, E20s, "live", [])}
    from tools import runlib as rl
    base_s = [x[0] for x in rl.load("baseline")["days"]]
    sess = [str(x) for x in base_s + [x for x in d["days"] if x > base_s[-1] and dt.date.fromisoformat(str(x)).weekday() < 5]]
    chk = [x for x in sess if any(AR.SPANS[s][0] <= x <= AR.SPANS[s][1] for s in AR.CHECK)]
    ALL0 = sum(TV.values(), [])
    res = {"made": "2026-12-02", "identity_mismatches": bad, "sessions_last": sess[-1], "trades": len(ALL0),
           "news_hit_trades": sum(cal.news_hit(t) for t in ALL0), "money_500": {}, "money_500_stress": {}, "money_500_news": {},
           "removed": {}, "removed_by_year": {}, "p": {}}

    def put(nm, T):
        res["money_500"][nm] = AR.money(T, sess)
        res["money_500_stress"][nm] = AR.money(T, sess, stress=True)
        res["money_500_news"][nm] = AR.money(news_stress(T), sess)
    put("live", ALL0)
    books = {"live": {m: AR.units(TV[m], m) for m in TV}}
    d0 = AR.daily500(ALL0, chk)
    for nm, v in VAR.items():
        keep = {m: [t for t in T if not cal.drop(v, t)] for m, T in TV.items()}
        gone = [t for t in ALL0 if cal.drop(v, t)]
        K = sum(keep.values(), [])
        put(nm, K)
        res["p"][nm] = round(AR.perm_p(AR.daily500(K, chk) - d0), 4)
        res["removed"][nm] = {sp: {"n": len(g), "net500": round(sum(AR.usd500(t) or 0 for t in g))}
                              for sp, (a, z) in AR.SPANS.items() for g in [[t for t in gone if a <= t["day"] <= z]]}
        res["removed_by_year"][nm] = {y: sum(1 for t in gone if t["day"][:4] == y) for y in ("2021", "2022", "2023", "2024", "2025", "2026")}
        books[nm] = {m: AR.units(keep[m], m) for m in keep}
    for k in res["money_500"]:
        v = res["money_500"][k]
        say(f"{k:24s} " + " | ".join(f"{s}: {v[s]['trades']} tr {v[s]['tpw']}/wk PF {v[s]['pf']} ${v[s]['per_month']:,}/mo DD ${v[s]['max_dd']:,}" for s in AR.SPANS)
            + f" | p {res['p'].get(k)} | removed {res['removed'].get(k)}")
    LU = pickle.load(open(os.path.join(REPO, "research", "night-2026-11-30", "exits-atlas", "cache", "lit_units.pkl"), "rb"))["LIT"]
    say("25K scorer ...")
    res["atlas_25k"] = atlas25(books, sess, LU)
    json.dump(res, open(os.path.join(HERE, "atlas_results.json"), "w"), indent=1, default=float)
    say("-> atlas_results.json")


if __name__ == "__main__":
    main()
