"""Skill, flow-added, money, ageing, latency from the saved scores. python stats.py <scratch> <out.json> [suffix]"""
import sys, os, json, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from math import erfc, sqrt
from wf import HS, years, cols
RATIO = 1.45 / 22.2; TAKER = 11.0

def nw(x, L=5):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; n = len(x); m = x.mean(); e = x - m; v = (e * e).sum() / n
    for l in range(1, L + 1): v += 2 * (1 - l / (L + 1)) * (e[l:] * e[:-l]).sum() / n
    t = m / sqrt(max(v, 1e-18) / n); return m, t, 0.5 * erfc(t / sqrt(2))
def rk(x): return pd.Series(x).rank().to_numpy()
def zr(x): r = rk(x); return (r - np.nanmean(r)) / np.nanstd(r)
def auc(s, y): u = y != 0; r = rk(s[u]); p = y[u] > 0; n1 = p.sum(); return float((r[p].sum() - n1 * (n1 + 1) / 2) / (n1 * (len(p) - n1)))
def holm(p):
    o = np.argsort(p); a = np.empty(len(p)); m = 0
    for i, j in enumerate(o): m = max(m, min(1, p[j] * (len(p) - i))); a[j] = m
    return a

class Lab:
    def __init__(s, S):
        s.S = S; s.D = pd.concat([pd.read_pickle(f"{S}/F_{c}.pkl") for c in ("BTCUSDT", "ETHUSDT")], ignore_index=True); D = s.D
        s.t = D.t.to_numpy(); s.yr = years(s.t); s.day = s.t // 1440; s.coin = D.coin.to_numpy(); s.eth = s.coin == "ETH"
        s.y = {h: D[f"y{h}"].to_numpy() for h in HS}; s.sg = D.sg.to_numpy(); s.s30 = D.s30.to_numpy()
        s.yz = {}                                                             # rank z of return / sigma inside coin-year
        for h in HS:
            v = np.full(len(D), np.nan)
            for y in range(2021, 2027):
                for c in (0, 1): m = (s.yr == y) & (s.eth == c); v[m] = zr(s.y[h][m] / s.sg[m])
            s.yz[h] = v
    def next_year(s, sc, k):
        r = np.full(len(s.t), np.nan)
        for e in range(6): m = s.yr == 2021 + e; r[m] = sc[e, k, m]
        return r
    def prod(s, sco, h):
        z = np.full(len(s.t), np.nan)
        for y in range(2021, 2027):
            for c in (0, 1):
                m = (s.yr == y) & (s.eth == c) & np.isfinite(sco)
                if m.any(): z[m] = zr(sco[m])
        return z * s.yz[h]
    def daily(s, v, m=None):
        m = np.isfinite(v) if m is None else m & np.isfinite(v); return pd.Series(v[m]).groupby(s.day[m]).mean()
    def skill(s, sco, h):
        p = s.prod(sco, h); d = s.daily(p); m, t, pv = nw(d); by = {str(y): {c: round(float(np.nanmean(p[(s.yr == y) & (s.eth == e)])), 4) for e, c in ((0, "BTC"), (1, "ETH"))} for y in range(2021, 2027)}
        ok = np.isfinite(sco); a = float(np.mean([auc(sco[ok & (s.eth == e)], s.y[h][ok & (s.eth == e)]) for e in (0, 1)]))
        ym = [np.mean(list(v.values())) for v in by.values()]; coins = {c: round(float(np.nanmean(p[s.eth == e])), 4) for e, c in ((0, "BTC"), (1, "ETH"))}
        return dict(ic=round(float(np.nanmean(p)), 4), t=round(t, 2), p=pv, auc=round(a, 4), years=by, years_pos=int(sum(v > 0 for v in ym)), coins=coins, slope_per_year=round(float(np.polyfit(range(6), ym, 1)[0]), 5)), d
    def trades(s, sco, h, q):
        out = []
        for e in (0, 1):
            i = np.where((s.eth == e) & np.isfinite(sco))[0]; a = np.abs(sco[i] - 0.5); w = 30 * 288
            th = pd.Series(a).rolling(w, min_periods=w).quantile(q).shift(1).to_numpy(); hit = i[a > th]; last = -1
            for r in hit:
                if s.t[r] >= last: out.append(r); last = s.t[r] + h
        r = np.array(out, int); return r, np.where(sco[r] > 0.5, 1, -1)
    def money(s, sco, h, q):
        r, sd = s.trades(sco, h, q); g = sd * s.y[h][r]; cb = RATIO * s.s30[r]; res = dict(trades=len(r), per_week=round(len(r) / 2 / (5.9 * 52.2), 1), gross_bp=round(float(g.mean()), 3), hit=round(float((g > 0).mean()), 4), mnq_cost_bp=round(float(cb.mean()), 3))
        res["breakeven_vs_mnq_cost"] = round(float(g.mean() / cb.mean()), 2)
        for nm, c in (("taker", np.full(len(r), TAKER)), ("mnqlike", cb)):
            n = g - c; d = pd.Series(n).groupby(s.day[r]).sum(); dd = d.reindex(np.arange(s.day[s.yr >= 2021].min() + 31, s.day.max() + 1)).fillna(0); m, t, p = nw(dd)
            by = {str(y): round(float(n[s.yr[r] == y].mean()), 3) for y in range(2021, 2027)}; w = n[n > 0].sum() / -n[n < 0].sum()
            res[nm] = dict(net_bp=round(float(n.mean()), 3), t=round(t, 2), p=p, pf=round(float(w), 3), years=by, coins={c: round(float(n[s.eth[r] == e].mean()), 3) for e, c in ((0, "BTC"), (1, "ETH"))})
        lat = {}
        for nm in ("s1", "s5", "z"):
            col = f"{nm}{h}" if nm == "z" else f"{nm}_{h}"
            if col in s.D: v = s.D[col].to_numpy()[r]; lat[{"s1": "+1s", "s5": "+5s", "z": "+60s"}[nm]] = round(float(np.nanmean(sd * v)), 3)
        res["gross_if_late"] = lat; n = g - cb; dd = pd.Series(n).groupby(s.day[r]).sum(); res["mnqlike"]["net_bp_without_best_3_days"] = round(float((dd.sum() - dd.nlargest(3).sum()) / len(r)), 3)
        res["same_trades_always_long_bp"] = round(float(s.y[h][r].mean()), 3); res["same_trades_fade_last_5m_bp"] = round(float((-np.sign(s.D["P_ret5"].to_numpy()[r]) * s.y[h][r]).mean()), 3); return res
    def baselines(s):
        o = {"flow_vs_same_bar_move_r": round(float(np.corrcoef(np.nan_to_num(s.D["F_imb5"]), np.nan_to_num(s.D["P_ret5"]))[0, 1]), 3)}; test = s.yr >= 2021
        for nm, c in (("last_5m_return", "P_ret5"), ("last_5m_flow", "F_imb5"), ("last_60m_return", "P_ret60"), ("last_60m_flow", "F_imb60"), ("flow5_beyond_price", None)):
            f5, r5 = (np.clip(np.nan_to_num(s.D[q].to_numpy(float)), -5, 5) for q in ("F_imb5", "P_ret5")); v = s.D[c].to_numpy(float) if c else f5 - (f5 @ r5) / (r5 @ r5) * r5   # descriptive, one slope for all years
            for h in HS: k, _ = s.skill(np.where(test, v, np.nan), h); o[f"{nm}_{h}"] = dict(ic=k["ic"], t=k["t"], years=[round(float(np.mean(list(x.values()))), 3) for x in k["years"].values()])
        return o

if __name__ == "__main__":
    S, out = sys.argv[1:3]; L = Lab(S); R = {"skill": {}, "added": {}, "money": {}, "ageing": {}, "gain": {}, "baselines": L.baselines()}; day = {}
    for M in ("L", "T", "N"):
        for st in ("P", "F", "PF", "PFR"):
            f = f"{S}/sc_{M}_{st}.npz"
            if not os.path.exists(f): continue
            z = np.load(f, allow_pickle=True); sc = z["sc"]
            for k, h in enumerate(HS):
                key = f"{M}_{st}_{h}"; sco = L.next_year(sc, k); R["skill"][key], day[key] = L.skill(sco, h)
                if st == "PF":
                    for q in (0.9, 0.99): R["money"][f"{key}_{int(q * 100)}"] = L.money(sco, h, q)
                    R["ageing"][key] = {str(2020 + e): [round(float(np.nanmean(np.where(L.yr == y, L.prod(np.where(L.yr == y, sc[e, k], np.nan), h), np.nan))), 4) for y in range(2021 + e, 2027)] for e in range(6)}
                if f"w2025_{h}" in z:
                    w = z[f"w2025_{h}"]; w = w / np.abs(w).sum(); R["gain"][key] = {str(z["cols"][i]): round(float(w[i]), 3) for i in np.argsort(-np.abs(w))[:12]}
    for M in ("L", "T"):
        for a, b in (("PF", "P"), ("PFR", "PF")):
            for h in HS:
                x, y = f"{M}_{a}_{h}", f"{M}_{b}_{h}"
                if x in day and y in day: d = (day[x] - day[y]).dropna(); m, t, p = nw(d); R["added"][f"{M}_{a}-{b}_{h}"] = dict(d_ic=round(m, 4), t=round(t, 2), p=p, years={str(yy): round(float(d[years(d.index.to_numpy() * 1440) == yy].mean()), 4) for yy in range(2021, 2027)})
    for fam, get in (("skill_PF", [k for k in R["skill"] if "_PF_" in k]), ("added_PF-P", [k for k in R["added"] if "PF-P_" in k and "PFR" not in k]), ("added_PFR-PF", [k for k in R["added"] if "PFR" in k])):
        T = R["skill"] if fam == "skill_PF" else R["added"]
        if get:
            for k, a in zip(get, holm(np.array([T[k]["p"] for k in get]))): T[k]["holm"] = float(a)
    mk = [(k, c) for k in R["money"] for c in ("taker", "mnqlike")]
    if mk:
        for (k, c), a in zip(mk, holm(np.array([R["money"][k][c]["p"] for k, c in mk]))): R["money"][k][c]["holm"] = float(a)
    json.dump(R, open(out, "w"), indent=1)
    for k, v in R["skill"].items(): print(k, "IC", v["ic"], "t", v["t"], "AUC", v["auc"], "yrs", [round(float(np.mean(list(x.values()))), 3) for x in v["years"].values()], "coins", v["coins"], "slope", v["slope_per_year"])
    for k, v in R["baselines"].items(): print(k, v)
    for k, v in R["added"].items(): print(k, v["d_ic"], "t", v["t"], list(v["years"].values()))
    for k, v in R["money"].items(): print(k, v["trades"], "gross", v["gross_bp"], "hit", v["hit"], "late", v["gross_if_late"], "| mnq cost", v["mnq_cost_bp"], "net", v["mnqlike"]["net_bp"], "t", v["mnqlike"]["t"], list(v["mnqlike"]["years"].values()), "| taker net", v["taker"]["net_bp"])
