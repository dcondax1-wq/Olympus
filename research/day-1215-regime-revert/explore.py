"""POST-HOC exploration (NOT pre-registered; written after results.json). Descriptive only: never used to pick a rule.
    python -X utf8 research/day-1215-regime-revert/explore.py  -> explore.json"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run as RR  # noqa: E402

def main():
    trades, sess, B = RR.bar_trades()
    R = RR.regime(B, sess)
    res = {}
    # 1. do good months persist? lag-1 / lag-3 autocorrelation of each setup's monthly $
    ac = {}
    for k, T in trades.items():
        m = pd.Series({a: b["net"] for a, b in RR.monthly(T).items()})
        m = m.reindex(sorted({d[:7] for d in sess}), fill_value=0)
        ac[k] = {"lag1": round(float(m.autocorr(1)), 2), "prev3_vs_next": round(float(m.rolling(3).sum().shift(1).corr(m)), 2),
                 "best_quarter": m.groupby(lambda x: x[:4] + "Q" + str((int(x[5:7]) - 1) // 3 + 1)).sum().idxmax(),
                 "best_quarter_usd": int(m.groupby(lambda x: x[:4] + "Q" + str((int(x[5:7]) - 1) // 3 + 1)).sum().max()),
                 "positive_months": int((m > 0).sum()), "months": int(len(m))}
    res["persistence"] = ac
    # 2. basket of all fades: $/trade by prior GEX sign, VIX tercile, news, prior-day range tercile (2024-26)
    rows = [dict(t, setup=k) for k, T in trades.items() for t in T]
    D = pd.DataFrame(rows).set_index("date").join(R, how="inner")
    for v in ("gex", "vix", "ts3", "prng", "onr", "vvix", "dix"):
        x = pd.to_numeric(D[v], errors="coerce")
        q = pd.qcut(x, 3, labels=["low", "mid", "high"])
        res[f"basket_by_{v}_tercile"] = {str(a): [int(len(g)), round(float(g.usd.mean()), 1), round(float(RR.pf(g.usd)), 2)] for a, g in D.groupby(q, observed=True)}
    res["basket_by_gex_sign"] = {("pos" if a else "neg"): [int(len(g)), round(float(g.usd.mean()), 1), round(float(RR.pf(g.usd)), 2)]
                                 for a, g in D.groupby(pd.to_numeric(D.gex) > 0)}
    res["basket_by_news"] = {str(a): [int(len(g)), round(float(g.usd.mean()), 1), round(float(RR.pf(g.usd)), 2)] for a, g in D.groupby(D.news.astype(bool))}
    res["gex_negative_days_share"] = round(float((pd.to_numeric(R.gex) < 0).mean()), 3)
    json.dump(res, open(os.path.join(HERE, "explore.json"), "w"), indent=1)
    print(json.dumps(res, indent=0)[:3500])

if __name__ == "__main__":
    main()
