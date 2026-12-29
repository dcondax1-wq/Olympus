"""S: bet size and stops for K8 at $55 and $500. 20,000 paths of 3 months (63 trading days, 5-day blocks), whole contracts, fee rounded up to the cent, $30 cap a bet.
python sizing.py HONEST_WIN_RATE NAME -> sizing_NAME.json. .642 goes_on = 52.1c mean price + the 12.1c edge of the new days; .572 cautious = 52.1c + 5.1c, March-July and the new days together"""
import csv, json, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *
HON = float(sys.argv[1]); CAP = 30.0
R = [dict(r, price=float(r["price"]), won=r["won"] == "True") for r in csv.DictReader(open(HERE + "/k8_bets.csv")) if r["live"] == "True"]; LEG = ["gold_0530_down", "gold_1700_up", "silver_1700_up"]
def tab(a, b):
    ds = sorted({r["day"] for r in R if a <= r["day"] <= b}); P = np.full((len(ds), 3), np.nan); W = np.zeros((len(ds), 3), bool)
    for r in R:
        if a <= r["day"] <= b: P[ds.index(r["day"]), LEG.index(r["leg"])] = r["price"]; W[ds.index(r["day"]), LEG.index(r["leg"])] = r["won"]
    return P, W
ALL, NEWT = tab(FIND[0], NEW[1]), tab(*NEW); allw = float(ALL[1][~np.isnan(ALL[0])].mean()); mp = float(np.nanmean(ALL[0])); EDGE = HON - mp; DAYS, PATHS = 63, 20000
def world(w, g):
    P, W = NEWT if w == "NEW repeats" else ALL; n = len(P); s = g.integers(0, n - 4, (PATHS, DAYS // 5 + 1)); ix = (s[:, :, None] + np.arange(5)).reshape(PATHS, -1)[:, :DAYS]; p, x = P[ix], W[ix].copy()
    if w != "NEW repeats":                                       # some wins become losses; gold and silver of one evening share the draw
        u = g.random((PATHS, DAYS, 2)); x &= np.stack([u[:, :, 0], u[:, :, 1], u[:, :, 1]], 2) < (HON if w == "honest" else mp) / allw
    return p, x
STOP = {"today": (.15, .25, .35, 0, 0), "none": (9, 9, 9, 0, 0), "half as wide": (.075, .125, .175, 0, 0), "evidence line": (.15, .25, 9, 1, 0), "evidence line, re-set every 2 weeks": (.15, .25, 9, 1, 1), "evidence line + floor at half the start, re-set": (.15, .25, 9, 2, 1)}
RULE = {"flat 4.5%": 0, "quarter Kelly, fixed win rate": (.25, 0), "half Kelly, fixed win rate": (.5, 0), "quarter Kelly, price + edge": (.25, 1), "half Kelly, price + edge": (.5, 1)}
ceil = lambda n, q: np.ceil(7 * n * q * (1 - q) - 1e-9) / 100
def run(B0, rule, stop, w, seed=28):
    g = np.random.default_rng(seed); p, x = world(w, g); sd, sw, st, ev, rs = STOP[stop]; K_ = RULE[rule]; Z = np.zeros(PATHS); eq = Z + B0; top = eq.copy(); base = eq.copy(); off = np.zeros(PATHS, bool); fall = Z.copy(); wk = eq.copy(); nb = Z.copy(); llr = Z.copy(); stakes = []
    for d in range(DAYS):
        if d % 5 == 0: wk = eq.copy()
        if rs and d % 10 == 0: base = np.maximum(eq, 1)
        if K_: base = top                                          # Kelly bets move with the account, so do its stops
        day0 = eq.copy(); pend, risk0 = Z.copy(), Z.copy()
        for l in range(3):
            if l == 1: eq = eq + pend; pend, risk0 = Z.copy(), Z.copy(); top = np.maximum(top, eq); fall = np.maximum(fall, top - eq)
            pr = p[:, d, l]; ok = ~np.isnan(pr) & ~off; q = np.where(ok, pr, .5); c = q + fee(q)
            if K_ == 0: s = np.maximum(1.0, np.round(base * .045 * 2) / 2)
            else: s = np.maximum(0, ((HON if not K_[1] else np.minimum(q + EDGE, .97)) - c) / (1 - c)) * K_[0] * np.maximum(eq, 0)
            s = np.minimum(s, CAP); n = np.floor(s / q + 1e-9); n = np.where(ok & (n == 0) & (s >= .5 * q), 1, np.where(ok, n, 0)); r = n * q + ceil(n, q); now = eq - risk0 - r
            hit = ok & (n > 0) & (top - now > st * base + 1e-9); off |= hit & (risk0 == 0); n = np.where(hit | (day0 - now > sd * base + 1e-9) | (wk - now > sw * base + 1e-9) | (now < 0), 0, n)
            fe = ceil(n, q); win = x[:, d, l]; pend += np.where(win, n, 0) - n * q - fe; risk0 += n * q + fe; b = n > 0; nb += b; stakes.append(float((n * q)[b].mean()) if b.any() else 0)
            if ev: llr += np.where(b, np.where(win, np.log(.6 / .536), np.log(.4 / .464)) * (1 if l == 0 else 1 / 1.58), 0)
        if ev: off |= llr <= -np.log(10)
        if ev == 2: off |= eq + pend < B0 * .5 + base * .045
        eq = eq + pend; top = np.maximum(top, eq); fall = np.maximum(fall, top - eq)
    e = (eq - B0) / 3; return dict(mean_month=round(float(e.mean()), 2), middle_month=round(float(np.median(e)), 2), bad_1in20_month=round(float(np.percentile(e, 5)), 2), down_after_3m=round(float((eq < B0).mean()), 3), switched_off=round(float(off.mean()), 3), worst_fall_middle=round(float(np.median(fall)), 2), worst_fall_1in20=round(float(np.percentile(fall, 95)), 2), bets_a_day=round(float(nb.mean() / DAYS), 2), first_bet=round(stakes[0], 2), last_bet=round(stakes[-1], 2))
if __name__ == "__main__":
    out = dict(honest_win_rate=HON, edge_over_price_cents=round(100 * EDGE, 1), all_days_win_rate=round(allw, 4), mean_price=round(mp, 4), paths=PATHS, cap=CAP)
    for B0 in (55, 500):
        for rule in RULE:
            for sn in STOP: out[f"${B0} | {rule} | {sn}"] = {w: run(B0, rule, sn, w) for w in ("NEW repeats", "honest", "no edge")}
    json.dump(out, open(HERE + f"/sizing_{sys.argv[2]}.json", "w"), indent=1)
    print({k: v for k, v in out.items() if not isinstance(v, dict)}); print(f"{'':62s} mean$/mo mid$/mo 1in20 down off | honest ... | no edge ...")
    for k, v in out.items():
        if isinstance(v, dict): print(f"{k:62s}", " | ".join(f"{x['mean_month']:8.1f} {x['middle_month']:8.1f} {x['bad_1in20_month']:7.1f} {x['down_after_3m']:.2f} {x['switched_off']:.2f} {x['worst_fall_1in20']:6.0f}" for x in v.values()))
