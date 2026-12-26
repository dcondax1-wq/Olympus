"""s-own extras: (1) every real 12 months in a row (no reshuffling), (2) what the frozen-eval bug does to the shared plan simulator.
    python -X utf8 research/wave26/s-own/extra.py -> extra.json (about 1 min, 2 processes)"""
import contextlib, io, json, os, sys
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import own  # noqa: E402
MP = own.MP


def frozen(line):
    """the plans of tools/quant/money_plan.py with an ATLAS-only 25K eval called stuck under $line (a LIT eval still trades there) (shared code today: 100, live bot: 200)."""
    with contextlib.redirect_stdout(io.StringIO()): FS = MP.setup()
    base, S, out = FS.Acct.__init__, np.array(FS._D["S"]), {}

    def init(self, *a, **k):
        base(self, *a, **k)
        if self.kind == "b25" and self.stage == "eval" and tuple(self.book) == ("ATLAS",): self.stuck = float(line)
    FS.Acct.__init__ = init
    for s in ("2021-25", "all 2026"):
        a, z = own.SP["2021-25"] if s == "2021-25" else ("2026-01-01", "2026-12-17")
        P = own.paths(np.flatnonzero((S >= a) & (S <= z)), 250, 126, 5, 9)
        for p in ("A", "B1", "B3"):
            R = [MP.run_path(FS, p, q) for q in P]; c = np.array([sum(x[1] for x in r["cash"]) for r in R]); f = np.array([sum(x[1] for x in r["fees"]) for r in R])
            out[f"{s} | {p}"] = {"payouts": round(float(c.mean())), "fees": round(float(f.mean())), "net": round(float((c - f).mean()))}
    return out


def rolling():
    S, A = own.stream("ATLAS"); S = np.array(S); ix = np.flatnonzero((S >= "2021-11-01") & (S <= "2026-12-17")); P = np.array([ix[i:i + 252] for i in range(len(ix) - 251)])
    day, ret, _ = own.index(); g = np.array([np.prod(1 + ret[i + 1:i + 253]) - 1 for i in range(len(ret) - 252)]); out = {"windows": len(P), "note": "overlapping: only about 5 separate years"}
    end = S[P[:, -1]]
    for c in own.CASH:
        for n, al in (("ATLAS always 1 micro", True), ("ATLAS 2% risk", False)):
            b, lo, k, _ = own.own(A, P, c, 100, al); x = b - c
            out[f"{c} {n}"] = {"middle": round(float(np.median(x))), "worst": round(float(x.min())), "best": round(float(x.max())), "lose_money_pct": round(100 * float((x < 0).mean())), "lose_money_pct_ending_by_2025": round(100 * float((x[end < "2026"] < 0).mean()))}
        out[f"{c} index fund"] = {"middle": round(float(np.median(g * c))), "worst": round(float(g.min() * c)), "best": round(float(g.max() * c)), "lose_money_pct": round(100 * float((g < 0).mean()))}
    return out


if __name__ == "__main__":
    with Pool(2) as p: a, b = p.map(frozen, (100, 200))
    with contextlib.redirect_stdout(io.StringIO()): r = rolling()
    C = json.load(open(os.path.join(HERE, "results.json")))["cash"]; need = {}
    for c in map(str, own.CASH):
        for n in ("ATLAS always 1 micro", "ATLAS 2% risk", "evals, 1 at a time"):
            m = lambda s, k: C[s][c][k]["after_tax_22%"]["mean"]
            need[f"{c} {n}"] = round(100 * (m("all", "index fund") - m("2021-25", n)) / (m("2026 Jul-Oct 16", n) - m("2021-25", n))) if m("2026 Jul-Oct 16", n) > m("all", "index fund") else None
    d = {"rolling": r, "plan_6_months_stuck_100": a, "plan_6_months_stuck_200": b, "how_sure_2026_goes_on_pct": need}; json.dump(d, open(os.path.join(HERE, "extra.json"), "w"), indent=1); print(json.dumps(d, indent=1))
