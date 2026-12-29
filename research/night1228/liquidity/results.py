"""puts every stage into one file: python -X utf8 results.py -> results.json (needs the stage jsons + _cache, see run_all.py)"""
import json, os, pickle
import numpy as np
import liq as E, grid as R, book as BK, dayread as G
SP = ("2021", "2022", "2023", "2024", "2025", "2021-25", "2026 Jan-Jun", "2026 Jul-Dec", "all"); S3 = SP[5:]
J = lambda n: json.load(open(os.path.join(E.HERE, n + ".json")))
def slim(T, sp=S3): return {s: {k: T[s][k] for k in ("n", "wk", "win", "pf", "net", "mo", "dd", "lose_mo")} for s in sp if s in T}
def rng(m, W):
    """$ a month with a rough 95% range from the day to day swings"""
    d = E.daily(m, W); o = {}
    for s, a, z in (("2021-25", "2021", "2025-12-31"), ("all", "2021", "2027")):
        x = d[(np.arange(len(d)) >= m.first) & (m.days >= a) & (m.days <= z)]; q = x.std(ddof=1) / len(x) ** .5; o[s] = [round(v * 21) for v in (x.mean(), x.mean() - 1.96 * q, x.mean() + 1.96 * q)]
    return o
if __name__ == "__main__":
    m = E.Mkt("NQ"); gr, ch, li, ba, wh, ee, ec, ex, dr, at, bk, la = map(J, "grid checks lit bare why extra_e extra_c extra_x dayread attack book later".split())
    P = lambda n: pickle.load(open(f"{R.CACHE}/{n}.pkl", "rb")); A, F, L, DR, M = P("grid")["W"], P("bare"), P("lit"), P("dayread"), P("lead")[0]; NA = BK.noise(m); HF = "F|cisd|limit60|VIX|1"
    LV = "+ exits, Monday and week rules = live LIT"; lt = "type M alone"; add = "+ 1 micro on each trend-day dip (type M)"
    tm = at["type M"]; r = lambda W: E.table(m, W); tie = r(M)
    assert tie["all"]["net"] == tm["by_year"]["all"][1] and len(M) == tie["all"]["n"] and round(sum(w["usd"] for w in A[R.BASE_C])) == gr[R.BASE_C]["all"]["net"]          # files belong together
    picks = {
        "1 trend-day dip (type M), as 1 micro more beside the noise-area trade": dict(verdict="LEAD, not proven: paper log only", table=slim(tie, SP), range95_mo=rng(m, M), evals={k: v for k, v in bk[lt].items() if k[:4] == "eval"}, attack={k: tm[k] for k in ("t", "worst", "late", "no_best5", "no_best10", "ES", "longs", "shorts", "same_state", "other_day", "median_risk")}, neighbours=at["near M"], with_noise=bk[add], random_adds=bk["random adds"], share_while_noise_trade_on=bk["overlap"][0], luck={k: bk["luck " + k] for k in ("2021-25", "all")}, csv="trades_1_trend_day_dip.csv"),
        "2 night sweep, New York turn (Power of Three)": dict(verdict="FAILS (without its 10 best, random entries, neighbourhood)", table=slim(gr[R.BASE_C], SP), range95_mo=rng(m, A[R.BASE_C]), evals={k: v for k, v in ex["C-base"].items() if k[:4] == "eval"}, attack=ch[R.BASE_C], no_sweep_needed={k: slim(v) for k, v in ec.items()}, csv="trades_2_night_sweep_ny_turn.csv"),
        "3 LIT without its filters": dict(verdict="LOSES in 2021-25 (right target, 5m fills in every year)", table=slim(ba["grid"][HF], SP), range95_mo=rng(m, F[HF]), evals={k: v for k, v in ex["LIT without filters"].items() if k[:4] == "eval"}, attack={k: v for k, v in ba.items() if k != "grid"}, csv="trades_3_lit_without_filters.csv"),
        "0 broad sweeps, the question of this lane": dict(verdict="LOSES: the costs", table=slim(gr[R.HEAD_A], SP), range95_mo=rng(m, A[R.HEAD_A]), evals={k: v for k, v in ex["A headline (broad sweeps)"].items() if k[:4] == "eval"}, attack=ch[R.HEAD_A], csv="trades_0_broad_sweeps_headline.csv")}
    yard = {"noise-area rule, 1 micro (yardstick, not from this lane)": dict(table=slim(r(NA), SP), range95_mo=rng(m, NA), book=bk["noise-area rule, 1 micro"]), "live LIT": dict(table=slim(li[LV], SP), evals={k: v for k, v in ex["live LIT"].items() if k[:4] == "eval"}), "live LIT with 1-minute fills in 2026 (extra line)": dict(table=slim(li["extra line: live LIT with 1-minute fills in 2026"], SP), evals={k: v for k, v in ex["live LIT, 1m fills in 2026"].items() if k[:4] == "eval"}), "LIT rung by rung": {k: slim(v) for k, v in li.items()}}
    pos = lambda G, *s: sum(all(v.get(x, {"net": 0})["net"] > 0 for x in s) for v in G.values()); fam = {"A broad sweeps": {k: v for k, v in gr.items() if k[0] == "A"}, "C night sweep, NY turn": {k: v for k, v in gr.items() if k[0] == "C"}, "F LIT without filters": ba["grid"]}
    hood = {k: dict(versions=len(G), makes_money_2021_25=pos(G, "2021-25"), in_2026=pos(G, "2026"), both=pos(G, "2021-25", "2026"), all_three=pos(G, *S3[:3])) for k, G in fam.items()}
    out = dict(ruler="1 MNQ, $1.90 a round trip, entry 4 ticks worse, stop 2 ticks worse, target needs 1 tick through, out 15:55; $ after costs", versions_tried=369, reruns_after_data_fix=48, lit_rungs=9, picks=picks, yardsticks=yard, neighbourhoods=dict(hood, **{"G type M": at["near M"], "G type R": at["near R"]}), judged=ch, random_checks=la, exits_and_sides=wh, one_minute_2026=ee, luck=dict(bk_2021_25=bk["luck 2021-25"], bk_all=bk["luck all"]), correlation_with_noise_rule=ex["corr"], night_sweep_as_noise_filter=ex["split"], trend_day_versions={k: slim(v) for k, v in dr["grid"].items()}, all_versions={k: slim(v) for k, v in {**gr, **ba["grid"], **dr["grid"]}.items()}, trend_day_neighbours=at["all_near"])
    json.dump(out, open(os.path.join(E.HERE, "results.json"), "w"), indent=0, default=float)
    for k, v in {**picks, **{a: b for a, b in yard.items() if "table" in b}}.items(): print(k, {s: (q["wk"], q["win"], q["pf"], q["mo"], q["dd"], q["lose_mo"]) for s, q in v["table"].items() if s in S3}, v.get("range95_mo", ""))
    print(json.dumps(hood))
