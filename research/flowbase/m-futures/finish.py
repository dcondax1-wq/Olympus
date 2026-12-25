"""m-futures: tests.csv (one line per test run, raw p) and rank.csv (ranking rule fixed in PREREG.md: mean t of gross bp over IDX and COM)."""
import os, pandas as pd
os.chdir(os.path.dirname(os.path.abspath(__file__)))
s, r, l = pd.read_csv("scan.csv"), pd.read_csv("rules.csv"), pd.read_csv("rules_late.csv")
A = pd.concat([s.assign(test_id="m-futures-A-" + s.group + "-" + s.signal + "-" + s.horizon_min.astype(str) + "m"), r.assign(test_id="m-futures-B-" + r.group + "-" + r.rule)])
A["effect"] = A.gross_bp.map("{:.3g} bp gross".format); A[["test_id", "family", "p", "n", "effect"]].to_csv("tests.csv", index=False)
q = A[A.p.notna()].sort_values("p").reset_index(drop=True); m = 123; ok = q.p <= (q.index + 1) * .05 / m; k = ok[ok].index.max() + 1
print("tests", len(A), "with p", len(q), "pass BH:", list(q.test_id[:k]))
P = r.pivot(index="rule", columns="group", values=["n", "gross_bp", "t", "p", "pf_gross", "pf_net", "net_bp"]); P.columns = [f"{b}_{a}" for a, b in P.columns]
P.insert(0, "family", r.drop_duplicates("rule").set_index("rule").family); P["score"] = P[["IDX_t", "COM_t"]].mean(axis=1); P = P.sort_values("score", ascending=False); P.insert(0, "rank", range(1, len(P) + 1))
P.reset_index().to_csv("rank.csv", index=False, float_format="%.4g")
f = lambda v, d=2: "n/a" if pd.isna(v) else f"{v:.{d}f}"
print("| rank | rule | family | trades idx / com | gross bp idx / com | p idx / com | PF after costs idx / com | score |\n|---|---|---|---|---|---|---|---|")
for i, x in P.iterrows(): print(f"| {x['rank']} | {i} | {x.family} | {f(x.IDX_n,0)} / {f(x.COM_n,0)} | {f(x.IDX_gross_bp,1)} / {f(x.COM_gross_bp,1)} | {f(x.IDX_p)} / {f(x.COM_p)} | {f(x.IDX_pf_net)} / {f(x.COM_pf_net)} | {f(x.score)} |")
print("net>0:", r[r.net_bp > 0][["group", "rule", "n", "net_bp", "h1_net", "h2_net"]].to_string(index=False)); print("late net>0:", l[l.net_bp > 0][["group", "rule", "n", "net_bp"]].to_string(index=False))
b = s[s.horizon_min.isin([5, 30])]
print(b[["group", "family", "horizon_min", "n", "gross_bp", "t", "after_spread_bp", "net_bp", "h1_gross", "h2_gross"]].round(2).to_string(index=False))
