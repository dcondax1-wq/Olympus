"""ONE stop line for the paper clock, chosen before Monday's first bet: how often does each line kill a rule that works, and how fast does it catch one that does not?
14 bets a week (alternating: gold alone in the morning, gold + silver together in the afternoon, which agree with correlation 0.58), price 53.6c, fee 1.7c. 20,000 simulated years."""
import json, os
import numpy as np
P, FEE, PHI, WEEKS, N = .536, .0174, .58, 52, 20000
def paths(w, seed=26):
    r = np.random.default_rng(seed); d = 5 * WEEKS; a = r.random((N, d)) < w; u = r.random((N, d)); same = r.random((N, d)) < PHI
    g = u < w; s = np.where(same, u, r.random((N, d))) < w
    x = np.stack([a, g, s], 2).reshape(N, -1)[:, :14 * WEEKS]; return x
def first(hit):
    f = hit.argmax(1); return np.where(hit.any(1), f + 1, 10 ** 9)
def lines(x):
    n = np.arange(1, x.shape[1] + 1); won = x.cumsum(1); rate = won / n
    # the evidence line: odds of a 60% rule against "the price is right"; the two afternoon bets count as 1.27, not 2
    share = np.where(n % 3 == 1, 1, 1 / (1 + PHI)); llr = (np.where(x, np.log(.6 / P), np.log(.4 / (1 - P))) * share).cumsum(1)
    se = np.sqrt(rate * (1 - rate) / (n / (1 + PHI * 2 / 3))); low = rate - 1.96 * se - P - FEE
    return {"under 58% won, read from bet 60 on": first((n >= 60) & (rate < .58)), "low end under zero, read once at bet 155": np.where(low[:, 154] < 0, 155, 10 ** 9),
            "evidence line, 10 to 1 against": first(llr <= -np.log(10)), "evidence line, 20 to 1 against": first(llr <= -np.log(20))}
out = {}
for name, w in (("no edge (53.6%)", P), ("weak (57%)", .57), ("works (59.3%)", .593), ("as tested (65%)", .65)):
    x = paths(w); pnl = (x - P - FEE).cumsum(1); out[name] = {}
    for k, f in lines(x).items():
        i = np.minimum(f, x.shape[1]) - 1; h = f < 10 ** 9
        out[name][k] = dict(by155=round(100 * float((f <= 155).mean()), 1), year=round(100 * float(h.mean()), 1), median_bets=int(np.median(f[h])) if h.any() else None, dollars_1_contract=round(float(pnl[np.arange(N), i].mean()), 2))
        print(f"{name:18s} {k:42s}", out[name][k])
n = np.array([30, 60, 100, 155, 200, 300, 500]); per = -(np.log(.4 / (1 - P))) / (np.log(.6 / P) - np.log(.4 / (1 - P))); eff = (1 + 2 / (1 + PHI)) / 3
out["stop_at_wins"] = {int(k): int(np.floor(per * k - np.log(10) / eff / (np.log(.6 / P) - np.log(.4 / (1 - P))))) for k in n}; print(out["stop_at_wins"])
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stopline.json"), "w"), indent=1)
