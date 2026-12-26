"""Lane s-es, addendum 2 (parts J, K, L). python -X utf8 research/wave26/s-es/addendum2.py <folder> -> addendum2.json"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import study as Y
from addendum import books


def gap(sets, m, p, rng, keep=lambda t: True):
    S = [Y.weeks([t for t in Y.inp(Y.own(sets[h][m], "NQ"), p) if keep(t)], "gross_r") for h in range(5)]; W = sorted(set().union(*S))
    s = np.array([[sum(x.get(w, [])) for w in W] for x in S]); n = np.array([[len(x.get(w, [])) for w in W] for x in S])
    f = lambda i: s[:, i].sum(-1) / np.maximum(n[:, i].sum(-1), 1)
    a = f(np.arange(len(W))); b = f(rng.integers(0, len(W), (Y.NBOOT, len(W)))); d = b[0] - b[1:].mean(0)
    return dict(n=n.sum(1).tolist(), offset0=round(float(a[0]), 3), shifted=round(float(a[1:].mean()), 3), shifted_90=Y.rngs(b[1:].mean(0)), gap_90=Y.rngs(d), p_gap_le_0=round(float((d <= 0).mean()), 4))


def main(S):
    J = lambda f: json.load(open(os.path.join(S, f))); rng = np.random.default_rng(28); NQ = Y.Mkt("NQ"); sets = [books(J(f"h{h}.json"), NQ) for h in range(5)]; R = {}
    R["J"] = {m: {p: gap(sets, m, p, rng) for p in ("2026", "P2", "P3", "P4")} for m in ("ATLAS",) + Y.MEM}
    mod = lambda t: NQ.mod[NQ.pos[t["entry_t"]]]
    R["K"] = {"03:00-09:25": gap(sets, "ATLAS", "2026", rng, lambda t: 180 <= mod(t) <= 565), "09:30-12:00": gap(sets, "ATLAS", "2026", rng, lambda t: 570 <= mod(t) <= 720)}
    sig = [[(t["entry_t"] + 60 * h, t["dir"]) for m in Y.MEM for t in sets[h][m] if t["day"] >= "2026-01-05"] for h in range(5)]
    base = [t for t in sets[0]["ATLAS"] if t["day"] >= "2026-01-05"]
    votes = lambda t: sum(any(d == t["dir"] and 0 <= t["entry_t"] - e <= 1800 for e, d in sig[h]) for h in range(1, 5))
    V = [(votes(t), t) for t in base]; sc = lambda L: Y.score(Y.own(L, "NQ"), "NQ")
    R["L_by_votes"] = {k: sc([t for v, t in V if v == k]) for k in range(5)}; R["L0"] = sc(base); R["L1"] = sc([t for v, t in V if v >= 2]); R["L1_out"] = sc([t for v, t in V if v < 2])
    L2 = {}
    for p in ("2026", "P2", "P3", "P4"):
        f = lambda T, r: [(t["exit_t"], r / (t["risk"] * 2) * t["usd"]) for t in Y.inp(Y.own(T, "NQ"), p)]
        a = np.array([u for _, u in sorted(f(sets[0]["ATLAS"], 250))]); b = np.array([u for _, u in sorted(sum((f(sets[h]["ATLAS"], 50) for h in range(5)), []))])
        L2[p] = dict(normal=dict(net=round(a.sum()), dd=round(Y.dd(a))), five=dict(net=round(b.sum()), dd=round(Y.dd(b))))
    R["L2"] = L2; json.dump(R, open(os.path.join(Y.HERE, "addendum2.json"), "w"), indent=1, default=float); return R


if __name__ == "__main__":
    R = main(sys.argv[1]); f = lambda s: " | ".join(f"{p}: n{v['n']} gR{v['gross_r']} PF{v['pf']} ${v['net']} dd{v['dd']}" for p, v in s.items() if p in ("P2", "P3", "P4", "2026"))
    for m, o in R["J"].items(): [print("J", m, p, v) for p, v in o.items()]
    [print("K", k, v) for k, v in R["K"].items()]; [print("votes", k, f(v)) for k, v in R["L_by_votes"].items()]
    [print(k, f(R[k])) for k in ("L0", "L1", "L1_out")]; print(R["L2"])
