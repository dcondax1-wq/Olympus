"""LIT part (DESIGN.md). PAPER RESEARCH ONLY. python -X utf8 research/newsday-2026-12-02/lit_news.py -> lit_results.json"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "research", "dol-targets-2026-12-01"))
import cal  # noqa: E402
import lit_run as LR  # noqa: E402  (chdir to REPO, live LIT replays)
import numpy as np  # noqa: E402

VAR = {"V4 LIT release hour": "hour", "V5 LIT RTH": "rth", "V6 LIT whole day": "day"}


def news_stress(U):
    out = []
    for u in U:
        x = dict(u)
        if cal.news_hit(u):
            x["pts"] = round(u["pts"] - 2.0, 4); x["w1"] = round(u["w1"] - 2.0, 4)
        out.append(x)
    return out


def score(U):
    Ls, Lst, s = LR.summary(U)
    Ln = LR.E.lit_size(LR.costed(news_stress(U)))
    s["news_stress"] = {sp: {k: v for k, v in LR.R.lit_stats(Ln, sp).items() if k in ("pf", "net", "per_month")} for sp in LR.SPANS}
    return Ls, s


def main():
    t0 = time.time()
    U0 = LR.units(None)
    T = LR.E.ctx()["T"]
    bad = sum(1 for t, u in zip(T, U0) if u["exit"] != t["exit"] or abs(u["pts"] - u["live_pts"]) > 0.01)
    print(f"identity: {len(U0)} trades, {bad} mismatches", flush=True)
    assert bad == 0
    chk = [d for d in LR._ALL if d >= "2026-07-01" or d <= "2025-12-31"]
    L0, base = score(U0)
    d0 = LR.daily(L0, chk)
    lb = {l["entry_t"]: l["pnl"] for l in L0}
    res = {"meta": {"identity_mismatches": bad, "trades": len(U0), "first": U0[0]["day"], "last": U0[-1]["day"],
                    "news_hit_trades": sum(cal.news_hit(u) for u in U0), "coverage": cal.coverage()},
           "live": base, "variants": {}}
    for nm, v in VAR.items():
        keep = [u for u in U0 if not cal.drop(v, u)]
        gone = [u for u in U0 if cal.drop(v, u)]
        L, s = score(keep)
        diff = LR.daily(L, chk) - d0
        diff = diff[np.abs(diff) > 0.5]
        p = 1.0
        if len(diff):
            sg = np.random.default_rng(7).choice([-1.0, 1.0], size=(10000, len(diff)))
            p = float(((sg * diff).mean(axis=1) >= diff.mean()).sum() + 1) / 10001
        s["p"] = round(p, 4)
        s["removed"] = {sp: {"n": len(g), "net": round(sum(lb[u["entry_t"]] for u in g))}
                        for sp, (a, z) in LR.SPANS.items() for g in [[u for u in gone if a <= u["day"] <= z]]}
        s["removed_by_year"] = {y: sum(1 for u in gone if u["day"][:4] == y) for y in ("2021", "2022", "2023", "2024", "2025", "2026")}
        res["variants"][nm] = s
        print(nm, {sp: (s["lit"][sp]["per_month"], s["lit"][sp]["pf"]) for sp in LR.SPANS}, s["removed"], "p", s["p"], flush=True)
    print("live", {sp: (base["lit"][sp]["per_month"], base["lit"][sp]["pf"]) for sp in LR.SPANS})
    res["meta"]["secs"] = round(time.time() - t0)
    json.dump(res, open(os.path.join(HERE, "lit_results.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
