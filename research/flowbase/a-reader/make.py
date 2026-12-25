"""Build the exam. AREAD_SEED=<secret> python make.py <pcdays> <secret_dir> <packs_dir>
packs_dir/{flow,price,guide}/rNN/part{1,2,3}.txt = the same cases (price = without the flow columns); secret_dir/key.json = the outcomes."""
import hashlib, json, os, sys
import numpy as np
from common import *
from crypto import draw, rng

NQ_SLOTS = [600, 630, 660, 690, 720, 750, 780, 810, 840, 870]        # minutes of the New York day; the bar before has just closed


ROLL = {"2026-09-11", "2026-09-14"}                                    # the recorder changed contract inside 09-11: prices jump about 299 points


def nq_cases(pcdays):
    S = {s: D for s, D in load_nq(pcdays).items() if s not in ROLL}; r = rng("nq"); C = []
    for s, D in S.items():
        got = []
        for t in r.permutation(NQ_SLOTS):
            if all(abs(t - x) >= 60 for x, _ in got):
                i = int(np.nonzero((D["B"]["mod"] == t).to_numpy())[0][0]); R = risk(D, i); o = outcome(D, i, R)
                if o:
                    got.append((t, dict(mkt="NQ", day=s, slot=int(t), i=i, **o)))
            if len(got) == 4:
                break
        C += [(n, c) for n, (_, c) in enumerate(got)]
    keep = [c for n, c in C if n < 3]; more = [c for n, c in C if n == 3]
    need = 300 - len(keep)
    if need < 0:
        keep = [keep[j] for j in sorted(r.choice(len(keep), 300, replace=False))]; need = 0
    assert need <= len(more), (len(keep), len(more), len(S))
    keep += [more[j] for j in r.choice(len(more), need, replace=False)]
    return S, sorted(keep, key=lambda c: (c["day"], c["slot"]))


def cr_cases(sec, kind, slots, per):
    r = rng("cr" + kind); C = []
    for sym, day, k in draw():
        fn = os.path.join(sec, "crypto", f"{sym}_{day}.npz")
        if k != kind or not os.path.exists(fn):
            continue
        D = load_crypto(fn); n = 0
        for i in r.permutation(slots):
            if (D["B"]["vol"].iloc[i - NBAR:i + 1] <= 0).any():
                continue                                     # exchange outage
            o = outcome(D, int(i), risk(D, int(i))) if risk(D, int(i)) > 0 else None
            if o:
                C.append((dict(mkt="CR", sym=sym, day=day, slot=int(i), i=int(i), **o), D)); n += 1
            if n == per:
                break
    return C


if __name__ == "__main__":
    pc, sec, packs = sys.argv[1:4]
    S, nq = nq_cases(pc)
    cr = cr_cases(sec, "exam", range(48, 241), 1)
    tr = cr_cases(sec, "train", range(48, 241, 24), 9)
    print("NQ sessions", len(S), "NQ cases", len(nq), "on", len({c["day"] for c in nq}), "days; crypto", len(cr), "; training rows", len(tr))
    print("biggest overnight gaps (contract change check):", sorted(((round(D["gap"]), s) for s, D in S.items()), reverse=True)[:4])
    json.dump([dict(y=c["y"], g=c["g"], day=c["day"], **view(D, c["i"], 1)["feats"]) for c, D in tr], open(os.path.join(sec, "train.json"), "w"))
    cr.sort(key=lambda x: x[0]["day"])
    r = rng("packs"); key = {}
    for p in range(20):
        rows = [(c, S[c["day"]]) for c in nq[p::20]] + cr[p::20]
        assert len({c["day"] for c, _ in rows}) >= len(rows) - 1
        nnq = sum(c["mkt"] == "NQ" for c, _ in rows)
        flip = [np.r_[np.ones(n // 2 + (p % 2) * (n % 2)), -np.ones(n - n // 2 - (p % 2) * (n % 2))].astype(int) for n in (nnq, len(rows) - nnq)]
        mm = np.concatenate([r.permutation(f) for f in flip]); T = {"flow": [], "price": []}
        for n, j in enumerate(r.permutation(len(rows))):
            c, D = rows[j]; m = int(mm[j]); V = view(D, c["i"], m); name = f"c{n + 1:02d}"
            y = c["y"] if m > 0 else 1 - c["y"]
            key[f"r{p + 1:02d}/{name}"] = {**c, "m": m, "y": y, "g": m * c["g"], "R": V["R"], "px": float(D["B"].o.iloc[c["i"]]), "feats": V["feats"]}
            for a in T:
                T[a].append(text(name, V, a == "flow"))
        for arm in ("flow", "price", "guide"):
            d = os.path.join(packs, arm, f"r{p + 1:02d}"); os.makedirs(d, exist_ok=True)
            t = T["price" if arm == "price" else "flow"]
            for q in range(3):
                open(os.path.join(d, f"part{q + 1}.txt"), "w").write("\n".join(t[q * 10:q * 10 + 10]))
    s = json.dumps(key, sort_keys=True); open(os.path.join(sec, "key.json"), "w").write(s)
    print("cases", len(key), "key sha256", hashlib.sha256(s.encode()).hexdigest(), "seed sha256", hashlib.sha256(os.environ["AREAD_SEED"].encode()).hexdigest())
    print("flipped", sum(k["m"] < 0 for k in key.values()), "timeouts", sum(k["timeout"] for k in key.values()))
