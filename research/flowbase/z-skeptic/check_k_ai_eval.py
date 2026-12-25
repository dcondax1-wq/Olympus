"""Own rebuild of k-ai-31/-32: eval pass rate by risk, edge and time limit.  python -X utf8 check_k_ai_eval.py
Builder 25K shape: +$1,500 target, $1,000 end-of-day trailing floor that stops at +$100. Trades: the blind chart test's R, mean removed."""
import csv, os, numpy as np
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
x = np.array([float(r["R"]) for r in csv.DictReader(open(os.path.join(R, "research/quant/x-blind/graded.csv"))) if r["R"]]); x -= x.mean()
rng = np.random.default_rng(41); M = 8000
def go(mu, risk, days):
    b = np.zeros(M); fl = np.full(M, -1000.); s = np.zeros(M, int)
    P = (rng.choice(x, (M, days))+mu)*risk
    for k in range(days):
        o = s == 0; b[o] += P[o, k]; s[o & (b >= 1500)] = 1; s[o & (b <= fl) & (s == 0)] = 2; fl = np.maximum(fl, np.minimum(b-1000, 100))
    return f"{(s==1).mean()*100:.0f}% / {(s==2).mean()*100:.0f}%"
print("pass / blown at risk $50, $100, $150, $250, $400")
for days in (250, 60):
    for mu in (0, .1, .2, .5): print(days, "days, edge", mu, "R:", "  ".join(go(mu, r, days) for r in (50, 100, 150, 250, 400)))
