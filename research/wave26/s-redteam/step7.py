"""step 7: the book of four, overlap removed, mechanism of the opening-range rule, what the forward days say about ATLAS, LIT"""
import json, pickle
import step1_rules as S
from step1_rules import *
rng = np.random.default_rng(77); out = {}
W = lambda x, a, z: [t for t in x if dn(a) <= t["d"] <= dn(z)]
def boot(tr, a, z, key="usd", B=10000, block=5):
    D = {int(m.days[k]): 0.0 for k in m.rt if dn(a) <= m.days[k] <= dn(z)}
    for t in tr:
        if t["d"] in D: D[t["d"]] += t[key]
    v = np.array(list(D.values())); n = len(v); st = rng.integers(0, n, (B, n // block + 1)); ix = ((st[:, :, None] + np.arange(block)).reshape(B, -1)[:, :n]) % n
    b = v[ix].mean(1) * 21; return {"mo": round(float(v.mean() * 21)), "lo": round(float(np.quantile(b, .05))), "hi": round(float(np.quantile(b, .95))), "p_le_0": round(float((b <= 0).mean()), 3)}
# ---- Williams breakout, held to the first profitable cash open (written rule: s-volbreak PREREG)
def wvb(m, k_=0.5, slip=1):
    o = []; rt = m.rt
    for a in range(1, len(rt)):
        k, p = int(rt[a]), int(rt[a - 1]); R = m.rh[p] - m.rl[p]; op = m.ro[k]; up, dn_ = op + k_ * R, op - k_ * R
        if R <= 0 or m.M[m.first[k]] != 570: continue
        for i in m.idx(k, 570, 955):
            u, d = m.H[i] >= up, m.L[i] <= dn_
            if u and d: break
            if not (u or d): continue
            s = 1 if u else -1; lv = up if u else dn_; ref = max(lv, m.O[i]) if u else min(lv, m.O[i]); st = op - s * TICK
            ex = next((int(m.first[int(rt[q])]) for q in range(a + 1, min(a + 11, len(rt))) if (m.O[m.first[int(rt[q])]] - lv) * s > 0 or q == a + 10), None)
            if ex is None: break
            px = None
            for j in range(i, ex):
                if j > i and m.S[j] != m.S[i]: px = m.C[j - 1]; break
                if (m.L[j] <= st if s == 1 else m.H[j] >= st): px = st if j == i else (min(st, m.O[j]) if s == 1 else max(st, m.O[j])); break
            px = m.O[ex] if px is None else px
            risk = abs(ref - st); one = ((px - ref) * s - 2 * slip * TICK) * 2 - FEE; q = 250 / (risk * 2)
            o.append({"d": int(m.D[i]), "e": int(i), "s": s, "usd1": one, "usd": one * min(40, max(1, int(q))), "risk": risk}); break
    return o
T = {k: run(m, signals(m, f)) for k, f in S.R.items()}
po = [{**t, "usd": t["usd1"] * min(40, 250 / (t["risk"] * 2))} for t in T["C5_PO3"] if t["risk"] <= 125]
wv = wvb(m); out["WVB"] = table(wv); print("WVB", {k: (v["n"], v["net"], v["pf"]) for k, v in out["WVB"].items()})
book = T["C7_O5"] + po + T["ACDC"] + wv; intr = T["C7_O5"] + po + T["ACDC"]
for nm, b in (("book of four", book), ("without the overnight one", intr)):
    b = sorted(b, key=lambda t: (t["d"], t["e"])); out[nm] = {"t": table(b), "2026": boot(b, "2026-01-01", "2026-12-17"), "A": boot(b, "2021-10-18", "2025-12-31"), "drop2026": [drop(b, n, "2026-01-01", "2026-12-17") for n in (1, 3, 5)]}
    print(nm, {k: (v["n"], v["net"], v["pf"], v["dd"]) for k, v in out[nm]["t"].items()}, out[nm]["2026"], out[nm]["drop2026"])
# ---- pass C2 with the trades it shares with C1 taken out
X = {(t["d"], t["s"]) for t in T["C1_IBX"]}
c2 = [t for t in T["C2_IB1214"] if (t["d"], t["s"]) not in X]; out["C2 without C1"] = table(c2); print("C2 without C1's days", {k: (v["n"], v["net"], v["pf"]) for k, v in out["C2 without C1"].items()})
# ---- opening range: does the gap matter, does the break matter?
def sub(fn): return run(m, signals(m, fn))
nd = S.nd
def always(m, k):                       # with the gap at 10:30, no break needed, same stop idea
    p = m.prev.get(k); f = m.first[k]
    if p is None or m.M[f] != 570 or int(m.days[k]) in nd: return []
    adr = m.adr[20][m.pos[k]]; ib = m.idx(k, 570, 630)
    if len(ib) < 12 or not np.isfinite(adr): return []
    g = (m.ro[k] - m.rc[p]) / adr
    if abs(g) < .1: return []
    s = 1 if g > 0 else -1; c = m.C[ib[-1]]; h = (m.H[ib].max() - m.L[ib].min()) / 2
    return [(k, int(ib[-1]), s, c - s * h, c + s * 2 * h)]
def side(which):
    def f(m, k):
        p = m.prev.get(k)
        if p is None or int(m.days[k]) in nd or not np.isfinite(m.adr[20][m.pos[k]]): return []
        g = (m.ro[k] - m.rc[p]) / m.adr[20][m.pos[k]]; z = ib_ext(m, k, False)
        if which == "against": return [x for x in z if g * x[2] <= -0.10][:1]
        return [x for x in z if abs(g) < 0.10][:1]
    return f
ibx = T["C1_IBX"]
var = {"break with the gap (the rule)": ibx, "break against the gap": sub(side("against")), "break, no gap": sub(side("none")), "with the gap at 10:30, no break": sub(always),
       "the rule, news days only": [t for t in sub(lambda m, k: ib_ext(m, k)[:1]) if t["d"] in nd], "longs": [t for t in ibx if t["s"] == 1], "shorts": [t for t in ibx if t["s"] == -1]}
for nm, x in var.items():
    out["IBX " + nm] = {"t": table(x), "A": boot(x, "2021-10-18", "2025-12-31"), "2026": boot(x, "2026-01-01", "2026-12-17")}; print("IBX", nm, {k: (v["n"], v["net"], v["pf"]) for k, v in table(x).items() if k in ("A", "2026")}, out["IBX " + nm]["A"], out["IBX " + nm]["2026"])
# random time: same side and stop size, same minute, another day within 20 sessions
base = [t for t in ibx if t["d"] <= dn("2026-12-17")]; act = sum(t["usd"] for t in base); opt = []
for t in base:
    k0 = int(np.flatnonzero(m.days == t["d"])[0]); p0 = m.pos[k0]; mm = int(m.M[t["e"]]); r = []
    for off in list(range(-20, 0)) + list(range(1, 21)):
        if 0 <= p0 + off < len(m.rt):
            k = int(m.rt[p0 + off]); j = m.idx(k, mm - 5, mm)
            if len(j) and j[-1] + 1 < len(m.T):
                o_ = m.O[j[-1] + 1]; f = fill(m, (k, int(j[-1]), t["s"], o_ - t["s"] * t["risk"], o_ + 2 * t["s"] * t["risk"]))
                if f: r.append(f["usd"])
    opt.append(r or [0.0])
tot = np.zeros(4000)
for r in opt: tot += np.array(r)[rng.integers(0, len(r), 4000)]
out["IBX random day p"] = round(float((1 + (tot >= act).sum()) / 4001), 4); print("IBX same trade on a random nearby day: middle", round(float(np.median(tot))), "actual", round(act), "p", out["IBX random day p"])
# neighbours
import rt
nb = {}
def ibv(gapmin, end, mult, stopf):
    def f(m, k):
        p = m.prev.get(k); fi = m.first[k]
        if p is None or m.M[fi] != 570 or int(m.days[k]) in nd: return []
        adr = m.adr[20][m.pos[k]]; ib = m.idx(k, 570, end)
        if len(ib) < (end - 570) // 5 or not np.isfinite(adr) or len(m.idx(k, 570, 960)) < 20: return []
        g = (m.ro[k] - m.rc[p]) / adr
        if abs(g) < gapmin: return []
        s = 1 if g > 0 else -1; hi, lo = m.H[ib].max(), m.L[ib].min(); st = (hi - stopf * (hi - lo)) if s == 1 else (lo + stopf * (hi - lo))
        for i in m.idx(k, end, 901):
            c = m.C[i]
            if (c > hi) if s == 1 else (c < lo): return [(k, int(i), s, st, c + s * mult * abs(c - st))]
        return []
    return f
for g in (.05, .1, .15, .2):
    for e in (600, 615, 630, 645, 660):
        for mu in (1.5, 2, 3):
            for sf in (.35, .5, .75, 1.0):
                t = table(sub(ibv(g, e, mu, sf))); nb[f"{g}|{e}|{mu}|{sf}"] = (t["A"]["net"], t["2026"]["net"], t["B2"]["net"])
v = np.array(list(nb.values())); out["IBX neighbours"] = {"n": len(v), "A_pos": int((v[:, 0] > 0).sum()), "2026_pos": int((v[:, 1] > 0).sum()), "both": int(((v[:, 0] > 0) & (v[:, 1] > 0)).sum()), "A_median": float(np.median(v[:, 0])), "2026_median": float(np.median(v[:, 1])),
      "rank_of_rule_A": int((v[:, 0] > nb["0.1|630|2|0.5"][0]).sum()) + 1, "rank_2026": int((v[:, 1] > nb["0.1|630|2|0.5"][1]).sum()) + 1}; print(out["IBX neighbours"])
# ---- ATLAS forward days: which world do they come from?
A = pickle.load(open(os.path.join(CACHE, "X.pkl"), "rb")); us = lambda q: q["usd"] * min(40, max(1, int(250 / (q["risk"] * 2))))
F = np.array([us(q) for q in A if q["day"] >= "2026-10-26"]); old = np.array([us(q) for q in A if q["day"] <= "2025-12-31"]); h1 = np.array([us(q) for q in A if "2026-01-01" <= q["day"] <= "2026-06-30"])
s_old, s_h1 = rng.choice(old, (20000, len(F))).sum(1), rng.choice(h1, (20000, len(F))).sum(1)
out["ATLAS forward"] = {"n": len(F), "net": round(F.sum()), "chance_if_2021_25_world": round(float((s_old >= F.sum()).mean()), 3), "chance_this_low_if_H1_world": round(float((s_h1 <= F.sum()).mean()), 3), "mean_each": [round(float(x.mean()), 1) for x in (old, h1, F)]}
mu, sd = old.mean(), old.std(); out["ATLAS forward"]["trades_needed_2021_25_edge"] = int((1.645 + 0.84) ** 2 * (sd / mu) ** 2); fm, fs = F.mean(), F.std(); out["ATLAS forward"]["trades_needed_forward_edge"] = int((2.485 * fs / fm) ** 2); print("ATLAS forward", out["ATLAS forward"])
# ---- LIT
L = [q for q in pickle.load(open(os.path.join(CACHE, "L.pkl"), "rb")) if q["bot"] == "lit"]; lt = [{"d": dn(q["day"]), "usd": us(q)} for q in L]
out["LIT"] = {"t": table(lt), "after 10-16": boot(lt, "2026-10-17", "2026-12-21"), "2021-25": boot(lt, "2021-10-18", "2025-12-31"), "drop_2026": [drop(lt, n, "2026-01-01", "2026-12-21") for n in (1, 3, 5, 10)]}
print("LIT", {k: (v["n"], v["net"], v["mo"], v["pf"]) for k, v in out["LIT"]["t"].items()}, out["LIT"]["after 10-16"], out["LIT"]["2021-25"], out["LIT"]["drop_2026"])
json.dump(out, open("step7.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
