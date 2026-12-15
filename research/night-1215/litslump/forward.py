import json, os, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, "../../.."))
T = pd.DataFrame(json.load(open(os.path.join(H, "lit_trades_to_1211.json")))["trades"]).sort_values("entry_t").reset_index(drop=True)
r = T.r.values; out = {}
r10 = pd.Series(r).rolling(10).sum().values
for lab, lo, hi in [("2021-25", "2000", "2026-01-01"), ("2026 to Oct 16", "2026-01-01", "2026-10-17")]:
    idx = [i for i in range(len(T)) if lo <= T.day[i] < hi and r10[i] <= -5.0 and i + 20 < len(T)]
    # first index of each episode
    ep = [i for k, i in enumerate(idx) if k == 0 or i - idx[k - 1] > 10]
    out[lab] = dict(episodes=len(ep), next10_avgR=[round(r[i + 1:i + 11].mean(), 2) for i in ep], next20_avgR=[round(r[i + 1:i + 21].mean(), 2) for i in ep],
                    all_next10_mean=round(np.mean([r[i + 1:i + 11].mean() for i in ep]), 3) if ep else None,
                    span_avgR=round(T[(T.day >= lo) & (T.day < hi)].r.mean(), 3))
# 2021-25 by year
T["y"] = T.day.str[:4]
out["by_year"] = T.groupby("y").agg(n=("r", "size"), avgR=("r", "mean"), net=("pnl", "sum")).round(3).to_dict("index")
# eval bootstrap: fixed $250 risk / trade, pass at +$1,435, fail at -$1,486 (Zlarior 50K now), up to 40 trades (~4 months)
rng = np.random.default_rng(11)
pools = {"2026 Jan-Jun": T[(T.day >= "2026-01-01") & (T.day < "2026-07-01")].r.values,
         "2026 Jul-Oct": T[(T.day >= "2026-07-01") & (T.day < "2026-10-17")].r.values,
         "2021-25 (5m)": T[T.day < "2026-01-01"].r.values,
         "slump repeats": T[T.day >= "2026-10-17"].r.values}
ev = {}
for k, p in pools.items():
    S = rng.choice(p, size=(20000, 40)) * 250; c = np.cumsum(S, 1)
    hp = (c >= 1435); hf = (c <= -1486)
    fp = np.where(hp.any(1), hp.argmax(1), 99); ff = np.where(hf.any(1), hf.argmax(1), 99)
    pas = (fp < ff) & (fp < 99); fail = (ff < fp) & (ff < 99)
    ev[k] = dict(pass_pct=round(100 * pas.mean(), 1), fail_pct=round(100 * fail.mean(), 1), open_pct=round(100 * (~pas & ~fail).mean(), 1),
                 median_trades_to_pass=int(np.median(fp[pas]) + 1) if pas.any() else None,
                 next8_usd_mean=round(c[:, 7].mean()), next8_usd_p10=round(np.percentile(c[:, 7], 10)), next8_usd_p90=round(np.percentile(c[:, 7], 90)))
out["eval_50k_now_fixed250"] = ev
json.dump(out, open(os.path.join(H, "forward.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
