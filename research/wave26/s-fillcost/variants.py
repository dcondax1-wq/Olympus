"""s-fillcost part B: 6 pre-registered ways to win fill cost back (goal nearer, stop-entries). -> variants.json
    python -X utf8 research/wave26/s-fillcost/variants.py     # under a minute"""
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "research", "wave26", "s-entry"))
import entry as E  # noqa: E402

T = E.TICK
PER = [("2021-25", "2021-10-18", "2025-12-31"), ("2026 Jan-Jun", "2026-01-01", "2026-06-30"), ("2026 Jul-Dec", "2026-07-01", "2026-12-22"), ("unseen Nov 21-Dec 22", "2026-11-21", "2026-12-22")]
VARS = ("G2", "G4", "G8", "S4", "S8", "S12")
BEYOND = 3                                                # a stop order fills this many ticks past its trigger


class Lab(E.Lab):
    def one(self, v, s, slip):
        """-> trade dict or None. v = BASE, G<k>, S<k>"""
        P, dr = self.P, s["dir"]
        i = P.at(s["entry_t"])
        if i >= len(P.t) or P.day[i] != s["day"] or 930 <= P.mod[i] < 1080:
            return None
        o, near = P.o[i] * dr, 0
        plan, e = o + T, o + slip * T
        if v[0] == "S":
            trig = o + int(v[1:]) * T
            z = min(E.day_end(P, i, 930), P.at(P.t[i] + 300))
            O, H, L, _ = P.ds(i, z, dr)
            hit = None
            for k in range(len(O)):
                if H[k] >= trig:
                    hit = k
                    break
                if L[k] <= s["stop"] * dr:
                    return None                           # stopped out before it ever triggered: order pulled
            if hit is None:
                return None
            i, plan = i + hit, max(trig, O[hit])
            e = plan + BEYOND * T
        elif v[0] == "G":
            near = int(v[1:]) * T
        stop = s["stop"] * dr
        risk = plan - stop
        if risk < 6 - 1e-9 or risk > 80 + 1e-9:
            return None
        if s["mem"] == "SR":
            tgt = plan + 2 * risk
        else:
            dist = s["vix"] * dr - plan
            if dist < 1.5 * risk - 1e-6:
                return None
            tgt = plan + min(dist, 8 * risk)
        pts, xt, kind = E.manage(P, i, dr, e, plan, stop, tgt - near, s["mem"], self.S["beo"], False)
        q = max(1, math.floor(E.RISK / (risk * 2)))
        return {"day": s["day"], "mem": s["mem"], "entry_t": int(P.t[i]), "exit_t": xt, "usd": q * (pts * 2 - E.COMM), "q": q, "kind": kind}

    def run(self, v, slip):
        out = []
        for n, s in enumerate(self.sig):
            t = self.one(v, s, slip)
            if t:
                out.append({**t, "n": n})
        return out


def side(tf):
    lab = Lab("NQ", tf)
    keep = (lambda d: d < "2026-01-01") if tf == "5m" else (lambda d: d >= "2026-01-01")
    R = {("BASE", k): lab.run("BASE", k) for k in (1, 4, 8)}
    assert [round(t["usd"], 2) for t in R[("BASE", 1)]] == [round(t["usd"], 2) for t in lab.trades("TODAY", 1)]
    for v in VARS:
        for k in ((4, 8) if v[0] == "G" else (0,)):
            R[(v, k)] = lab.run(v, k)
    return {k: [t for t in x if keep(t["day"])] for k, x in R.items()}


def main():
    with ProcessPoolExecutor(2) as ex:
        A, B = ex.map(side, ("5m", "1m"))
    R = {k: A[k] + B[k] for k in A}
    tab = lambda rows: {n: E.stats(E.book(rows), a, z) for n, a, z in PER}
    res = {"prereg": "PREREG.md", "base": {f"{k}t": tab(R[("BASE", k)]) for k in (1, 4, 8)}, "variants": {}}
    for v in VARS:
        r = res["variants"][v] = {}
        for k in (8, 4):
            w = R[(v, k if v[0] == "G" else 0)]
            r[f"vs_{k}t"] = tab(w)
            r[f"beats_{k}t"] = {n: r[f"vs_{k}t"][n]["net"] > res["base"][f"{k}t"][n]["net"] for n, _, _ in PER}
        w = R[(v, 8 if v[0] == "G" else 0)]
        r["boot"] = E.paired(E.book(w), E.book(R[("BASE", 8)]), PER[0][1], PER[2][2])
        got, miss = {t["n"] for t in A[(v, 8 if v[0] == "G" else 0)]}, {}
        for n, a, z in PER:
            src, use = (A, A) if n == "2021-25" else (B, B)
            have = {t["n"] for t in use[(v, 8 if v[0] == "G" else 0)]}
            m = [t["usd"] for t in src[("BASE", 8)] if a <= t["day"] <= z and t["n"] not in have]
            miss[n] = {"skipped": len(m), "worth_usd": round(sum(m)), "winners": sum(x > 0 for x in m)}
        r["skipped"] = miss
    hp = E.holm({v: res["variants"][v]["boot"]["p"] for v in VARS})
    for v in VARS:
        r = res["variants"][v]
        r["holm"] = hp[v]
        r["pass"] = hp[v] < 0.05 and all(r[f"beats_{k}t"][n] for k in (8, 4) for n, _, _ in PER[:3])
    json.dump(res, open(os.path.join(HERE, "variants.json"), "w"), indent=1, default=lambda x: x.item())
    for k, x in res["base"].items():
        print("BASE", k, {n: (q["trades"], q["net"], q["month"], q["pf"], q["dd"]) for n, q in x.items()})
    for v, r in res["variants"].items():
        print(v, {n: (q["trades"], q["net"], q["month"], q["pf"], q["dd"]) for n, q in r["vs_8t"].items()}, r["beats_8t"], r["beats_4t"], r["boot"], r["holm"], r["pass"], r["skipped"])


if __name__ == "__main__":
    main()
