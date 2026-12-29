"""Stage 5: size without an edge, luck bar by shelf size, parity with the red team's own code, ATLAS / LIT overlap, how long proof takes. python -X utf8 extra.py"""
import importlib.util, pickle, sys
from multiprocessing import Pool
from accts import *
from run import IDS, price, stats, sharpe
OUT = {}


def size_cell(a):
    b, plan, pool, sz, e = a
    _, _, D = book(m, trades(BOOKS[b]), size=sz)
    return a, full(D, pool, plan, e)


def luck_cell(cp):
    import real_core as rc
    return cp, rc.luck(cp, 400)


if __name__ == "__main__":
    J = [(b, "50K", pool, sz, e) for b in ("B3", "N3") for pool in ("2021-25", "2025-26") for sz in (1, 2, 3, 4) for e in (1., .5, 0.)]
    with Pool(4) as p:
        sz = p.map(size_cell, J, chunksize=2); lk = p.map(luck_cell, (1, 2, 4, 8))
    print("== Builder 50K by size: pass / first payout / $ a month after fees; as tested | half | no edge")
    for b in ("B3", "N3"):
        for pool in ("2021-25", "2025-26"):
            for s in (1, 2, 3, 4):
                v = [r for a, r in sz if a[:4] == (b, "50K", pool, s)]
                print(f"  {b} {pool} {s} MNQ: " + " | ".join(f"{r['passed']:.0f}/{r['first_pay']:.0f}/{r['net_mo']:+.0f}" for r in v))
                OUT.setdefault("size", {})[f"{b}|{pool}|{s}"] = v
    print("== luck bar by shelf size (no-edge rules, same walk): as good as ours in 2021-25 / 2026 / total / both")
    for cp, r in lk: print(f"  {16 * cp:4d} rules: luck averages {r['mean_old']:+,.0f} / {r['mean_26']:+,.0f};  {r['p_old']:.1%} / {r['p_26']:.1%} / {r['p_total']:.1%} / {r['p_both']:.1%}"); OUT.setdefault("luck", {})[16 * cp] = r

    print("== parity with wave26/s-redteam/rt.py (its own reader, calendar, signals)")
    sp = importlib.util.spec_from_file_location("rt", os.path.join(ROOT, "research/wave26/s-redteam/rt.py")); rt = importlib.util.module_from_spec(sp)
    had = os.path.isdir(os.path.join(ROOT, "research/wave26/s-redteam/cache")); sp.loader.exec_module(rt)
    if not had: os.rmdir(rt.CACHE)
    q = rt.Mkt()
    for r, fn in (("OD", rt.open_drive), ("O5", rt.o5), ("PO3", rt.po3), ("ACDA", lambda m_, k: rt.acd(m_, k, "A")), ("ACDC", lambda m_, k: rt.acd(m_, k, "C"))):
        T2 = rt.run(q, rt.signals(q, fn)); A = {(int(q.T[t["e"]]), t["s"]): t for t in T2}; B = {(int(m.T[t["e"]]), t["s"]): t for t in R[r]}; c = set(A) & set(B)
        near = sum(abs((A[k]["usd1"] + FEE) / 2 + .5 - (B[k]["px"] - B[k]["ref"]) * B[k]["s"]) < 0.01 for k in c if B[k]["why"] != "TIME"); nt = sum(B[k]["why"] != "TIME" for k in c)
        only = [k for k in A if k not in B]; hd = sum(not m.full[np.searchsorted(m.day, m.D[m.tix[k[0]]])] for k in only)
        print(f"  {r}: theirs {len(A)}, ours {len(B)}, same {len(c)}; theirs only {len(only)} ({hd} on half days); stop / target exits equal {near}/{nt}")
        OUT.setdefault("parity", {})[r] = [len(A), len(B), len(c)]

    print("== book tables (one account, middle fills)")
    for b in ("B2", "B3", "NOISE", "N3", "B3+NOISE"):
        for c, cn in ((MID, "mid"), (WORST, "worst")):
            tk, sk, D = book(m, trades(BOOKS[b]), c); s = stats(m, tk); OUT.setdefault("tables", {})[f"{b}|{cn}"] = s
            if cn == "mid":
                for p in ("2021-25", "2026H1", "2026H2", "2026", "all"): print(f"  {b:9s} {p:8s} {s[p]}")
            else: print(f"  {b:9s} worst fills  2021-25 {s['2021-25']['net']:+,} PF {s['2021-25']['pf']}  2026 {s['2026']['net']:+,} PF {s['2026']['pf']} dd {s['all']['dd']:,}")
        x = np.array([t["usd"] for t in tk]); mu, sd = x.mean(), x.std(); wk = len(x) / m.full.sum() * 5
        need = {k: round((2 * sd / (mu * k)) ** 2) for k in (1., .5)}
        OUT.setdefault("proof", {})[b] = dict(mean=mu, sd=sd, trades_needed=need, months={k: round(v / wk / 4.35, 1) for k, v in need.items()})
        print(f"     a trade {mu:+.0f} $, swing {sd:.0f}; 2-sigma proof needs {need} trades = {OUT['proof'][b]['months']} months;  worst open + closed day {min(v[1] for v in D.values()):,.0f}")

    print("== ATLAS and LIT (stored trades, 1 micro, 8 ticks in): reference, daily correlation, opposite positions at once")
    dd, vb = daily(m, price(m, trades(PICK))); _, vn = daily(m, price(m, trades(BOOKS["N3"])))
    for nm in ("atlas", "lit"):
        J_ = json.load(open(os.path.join(ROOT, "research/anatomy", f"trades_{nm}.json"))); X = [dict(zip(J_["cols"], r)) for r in J_["rows"]]
        tr = []
        for x in X:
            if not x.get("risk_pts"): continue
            tr.append(dict(d=dn(x["day"]), x=int(x["exit_t"]), usd=float(x["r"]) * float(x["risk_pts"]) * 2 - 7 * .5, s=int(np.sign(float(x["dir"]))) if not isinstance(x["dir"], str) else (1 if x["dir"].lower().startswith(("l", "b")) else -1), a=int(x["entry_t"]), z=int(x["exit_t"])))
        s = stats(m, tr); _, va = daily(m, tr); last = max(t["d"] for t in tr); qd = (dd <= last)
        op = lambda bk: sum(any(t["s"] != u["s"] and t["a"] < m.T[u["x"]] and m.T[u["e"]] < t["z"] for u in R_[bk].get(t["d"], [])) for t in tr)
        R_ = {}
        for bk in ("B3", "N3", "B2"):
            g = {}; [g.setdefault(u["d"], []).append(u) for u in trades(BOOKS[bk])]; R_[bk] = g
        OUT.setdefault("ref", {})[nm] = dict(stats=s, last=ds(last), corr_b3=float(np.corrcoef(va[qd], vb[qd])[0, 1]), corr_n3=float(np.corrcoef(va[qd], vn[qd])[0, 1]), opp_b3=op("B3"), opp_n3=op("N3"), opp_b2=op("B2"), n=len(tr))
        print(f"  {nm} to {ds(last)}: 2021-25 {s['2021-25']['net']:+,} ({s['2021-25']['mo']:+}/mo, {s['2021-25']['wk']}/wk)  2026 {s['2026']['net']:+,}; daily corr with B3 {OUT['ref'][nm]['corr_b3']:.2f}, N3 {OUT['ref'][nm]['corr_n3']:.2f}; opposite at once: B3 {op('B3')}, N3 {op('N3')}, B2 {op('B2')} of {len(tr)} trades")
    json.dump(OUT, open(os.path.join(HERE, "stage5.json"), "w"), indent=1, default=float)
