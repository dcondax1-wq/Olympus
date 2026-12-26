"""s-own: own money vs evals vs index fund. python -X utf8 tests/test_w26_s-own.py   (no network, a few seconds)"""
import importlib.util, json, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "research", "wave26", "s-own"); sys.path.insert(0, ROOT); os.chdir(ROOT)
sp = importlib.util.spec_from_file_location("own", os.path.join(D, "own.py")); own = importlib.util.module_from_spec(sp); sp.loader.exec_module(own)
R = json.load(open(os.path.join(D, "results.json")))


def test_own_equals_a_plain_loop():
    """the fast vector account = a slow account written from the rules, one path at a time."""
    rng = np.random.default_rng(1); A = np.zeros((60, 2, 3)); k = rng.random((60, 2)) < .6; stop = rng.uniform(20, 200, (60, 2)); pnl = np.where(rng.random((60, 2)) < .4, 2 * stop, -stop)
    A[..., 0], A[..., 1], A[..., 2] = np.where(k, stop, 0), np.where(k, pnl, 0), np.where(k, np.minimum(pnl, -stop / 2), 0); P = own.paths(np.arange(60), 40, 252, 5, 3)
    for cash, m, al in ((1000, 100, False), (1000, 500, True), (5000, 100, True), (10000, 100, False)):
        b, lo, out, tk = own.own(A, P, cash, m, al)
        for i, seq in enumerate(P):
            x = low = float(cash); dead = False; n = 0
            for si in seq:
                for l, p, w in A[si]:
                    if l <= 0 or dead: continue
                    q = 1 if al else int(.02 * x // l) or int(l <= .05 * x)
                    q = min(q, int(x // m))
                    if q > 0: low = min(low, x + q * w); x += q * p; n += 1
                    dead = dead or x < max(150, m)
            assert abs(x - b[i]) < 1e-6 and abs(low - lo[i]) < 1e-6 and dead == out[i] and n == tk[i], (cash, m, al, i)


def test_blocks_stay_in_the_period():
    ix = np.arange(100, 143); P = own.paths(ix, 500, 252, 21, 1)
    assert P.shape == (500, 252) and P.min() >= 100 and P.max() <= 142 and (np.diff(P[:, :21], axis=1) == 1).all()


def test_index_is_the_level():
    day, ret, real = own.index()
    assert abs(np.prod(1 + ret) - real[-1] / real[0]) < 1e-9 and 15000 < real[0] < 16500 and abs(ret).max() < .15


def test_verdicts_match_the_numbers():
    C = R["cash"]
    for k, v in R["verdict"].items():
        c, rest = k.split(": ", 1); a, b = rest.split(" beats ")
        w = [C[s][c][a]["after_tax_" + t][m] > C[s][c][b]["after_tax_" + t][m] for s in ("all", "2021-25") for t in own.TAX for m in ("mean", "p10")]
        assert (v == "YES") == all(w), k


def test_evals_are_replaced_not_frozen():
    """the bug of Addendum C: a stuck eval must be bought again."""
    assert R["evals_detail"]["2021-25"]["10000, 1 at a time"]["bought"] > 5


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok", n)
