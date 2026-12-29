"""Addendum 1: the pair NOISE + IBX, both readings of the entry bar, trades moved 1-20 sessions later, IBX cut in half. python -X utf8 pair.py"""
import inspect, pickle
from multiprocessing import Pool
import engine as E
from accts import *
from run import price, stats, span_sum

PAIR = ["NOISE", "IBX"]
ALL = {"PAIR": PAIR, "NOISE": ["NOISE"], "IBX": ["IBX"], "A (B3)": ["O5", "IBX", "OD"], "B (N3)": ["O5", "IBX", "NOISE"], "C (B2)": ["O5", "IBX"], "O5": ["O5"], "OD": ["OD"]}
SPN = ("2021-25", "2026H1", "2026H2"); N = 20000
three = lambda tr: [round(span_sum(tr, p)) for p in SPN]

# ---- reading (ii): nothing checked inside the entry bar (same source, two edits)
_src = inspect.getsource(E.fill).replace("def fill(", "def loose(").replace("if (m.L[j] <= st)", "if j > e and ((m.L[j] <= st)").replace("else (m.H[j] >= st):", "else (m.H[j] >= st)):").replace("if tg is not None and ((m.H[j] > tg)", "if j > e and tg is not None and ((m.H[j] > tg)")
assert _src.count("j > e and") == 3
exec(_src, E.__dict__)


def loose_rule(r):
    if r != "NOISE":
        out = []
        for k in m.rt:
            k = int(k)
            if m.full[k]:
                out += [dict(t, rule=r, k=k) for t in (E.loose(m, *sg) for sg in RULES[r](m, k)) if t]
        return out
    S, B = E._days(m); w0 = S.walk
    ns = dict(S.__dict__); s = inspect.getsource(w0); assert s.count("for jj in range(e0, NB - 1):") == 1
    exec(s.replace("for jj in range(e0, NB - 1):", "for jj in range(e0 + 1, NB - 1):"), ns); S.walk = ns["walk"]
    try: return run_noise(m)
    finally: S.walk = w0


def moved(r):
    """for every trade its 40 twins (1-20 full sessions later x both sides): $ after costs and before costs"""
    S, B = E._days(m); F = [int(k) for k in np.flatnonzero(m.full)]; at = {k: i for i, k in enumerate(F)}; net, gross = [], []
    for t in R[r]:
        i = at[t["k"]]; off = t["e"] - m.f[t["k"]]; n_, g_ = [], []; td = None if t["tg"] is None else abs(t["tg"] - t["ref"])
        for k in F[i + 1:i + 21]:
            e = m.f[k] + off
            for d in (1, -1):
                if r == "NOISE":
                    q = B.pos[ds(m.day[k])]; j = off - 1; en = B.O[q, j + 1] + d * T
                    w = S.walk(B, q, j, d, en - d * (t["risk"] + T), "trail", trail=S.na_trail(B, 1.0, 14, d), upd="check"); u = noise_trade(m, B, w) if w else None
                else: u = fill(m, e, d, m.O[e] - d * t["risk"], None if td is None else m.O[e] + d * td, FLAT)
                if u: n_.append(cost(m, u)); g_.append((u["px"] - u["ref"]) * u["s"] * 2)
        if n_: net.append((t["d"], np.array(n_))); gross.append(np.mean(g_))
    rng = np.random.default_rng(sum(map(ord, r))); acc = {p: np.zeros(N) for p in ("2021-25", "2026", "all")}
    for d, o in net:
        g = o[rng.integers(0, len(o), N)]; acc["2021-25" if d <= SPAN["2021-25"][1] else "2026"] += g; acc["all"] += g
    return r, acc, float(np.mean(gross)), len(net)


def near(a):
    r, kw = a; return r, kw, run_rule(m, r, **kw)


def acc_cell(a):
    pool, plan, mem, keep = a
    tk, _, D = book(m, trades(mem)); p, z = POOL[pool]; p = max(p, dn("2021-12-01"))
    x = [t for t in tk if t["rule"] == "IBX" and p <= t["d"] <= z]; cut = (1 - keep) * np.mean([t["usd"] for t in x]) if x else 0.
    c = {}
    for t in x: c[t["d"]] = c.get(t["d"], 0.) + cut
    D2 = {d: (v[0] - c.get(d, 0.), min(v[1] - c.get(d, 0.) / 2, v[0] - c.get(d, 0.), 0.), v[2]) for d, v in D.items()}
    return a, full(D2, pool, plan)


if __name__ == "__main__":
    OUT = {}
    KW = [("IBX", k) for k in NEAR["IBX"]] + [("NOISE", k) for k in (dict(vm=.75), dict(vm=1.25), dict(start=(10, 30)), dict(maxn=1), dict(maxn=2), dict(exit="fixed"), dict(lb=21))]
    CE = [(po, pl, mem, kp) for pl in PLAN for po in ("2021-25", "2025-26", "2026", "all") for mem, kp in ((("NOISE",), 1.), (("NOISE", "IBX"), 1.), (("NOISE", "IBX"), .5), (("NOISE", "IBX"), 0.))]
    with Pool(4) as p:
        mv = p.map_async(moved, ["NOISE", "IBX", "O5", "OD"], chunksize=1); nr = p.map_async(near, KW, chunksize=1); ac = p.map_async(acc_cell, CE, chunksize=1)
        mv, nr, ac = mv.get(), nr.get(), ac.get()
    print("== entry bar: (i) stop / target live inside it, (ii) not before the next bar;  2021-25 / 2026 H1 / 2026 H2 $")
    L = {r: loose_rule(r) for r in ("NOISE", "IBX", "O5", "OD")}
    for b, mem in ALL.items():
        i, ii = three([t for r in mem for t in price(m, R[r])]), three([t for r in mem for t in price(m, L[r])]); n = sum(u["x"] == u["e"] and u["why"] == "STOP" for r in mem for u in R[r])
        OUT.setdefault("entry_bar", {})[b] = dict(inside=i, next_bar=ii, stopped_in_entry_bar=n); print(f"  {b:8s} (i) {i}  (ii) {ii}   stopped inside the entry bar: {n}")
    print("== the pair"); tk, sk, _ = book(m, trades(PAIR)); s = stats(m, tk); OUT["pair"] = s; OUT["pair_skipped"] = sk; print("  skipped", sk)
    for q in s: print("  ", q, s[q])
    base = [t for r in PAIR for t in price(m, R[r])]; ES = Mkt("ES")
    V = {"worst fills": [t for r in PAIR for t in price(m, R[r], WORST)], "without best 10": sorted(base, key=lambda t: t["usd"])[:-10], "one bar late": [t for r in PAIR for t in price(m, run_rule(m, r, late=1))],
         "ES 1 MES": [dict(t, usd=cost(ES, t, (2, 1))) for r in PAIR for t in run_rule(ES, r)]}
    for k, v in V.items(): OUT.setdefault("attacks", {})[k] = three(v); print(f"   {k:16s} {three(v)}")
    for r, kw, tr in nr:
        o = "IBX" if r == "NOISE" else "NOISE"; v = three(price(m, tr) + price(m, R[o])); OUT.setdefault("near", []).append([r, str(kw), v]); print(f"   {r:5s} {str(kw):20s} {v}")
    print(f"== moved 1-20 sessions later, random side ({N} draws)"); A = {r: a for r, a, _, _ in mv}
    for r, _, g, n in mv: print(f"   {r}: average before costs {g:+.2f} $ a trade ({n} trades)"); OUT.setdefault("moved_gross", {})[r] = g
    for b, mem in ALL.items():
        o = {}
        for q in ("2021-25", "2026", "all"):
            x = sum(A[r][q] for r in mem); re = sum(span_sum(price(m, R[r]), q) for r in mem); o[q] = dict(real=re, twins=float(x.mean()), p=float(((x >= re).sum() + 1) / (N + 1)))
        OUT.setdefault("moved", {})[b] = o; print(f"   {b:8s} " + "  ".join(f"{q}: real {o[q]['real']:+,.0f} twins {o[q]['twins']:+,.0f} p {o[q]['p']:.4f}" for q in o))
    print("== accounts: pass (days) / first payout / $ a month after fees")
    for a, r in ac:
        nm = "NOISE alone" if len(a[2]) == 1 else f"pair, IBX at {a[3]:.0%}"; OUT.setdefault("accounts", {})[f"{a[1]}|{a[0]}|{nm}"] = r
        print(f"   {a[1]} {a[0]:8s} {nm:18s} {r['passed']:.0f}% ({r['days_pass']}d) / {r['first_pay']:.0f}% / {r['net_mo']:+.0f}")
    json.dump(OUT, open(os.path.join(HERE, "stage7.json"), "w"), indent=1, default=float)
