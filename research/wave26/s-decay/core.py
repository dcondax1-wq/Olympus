"""s-decay: detectors, paths, calibration (PREREG.md). Pure numpy; the data comes from the x-team trade table. Paper research only."""
import importlib.util, json, os, sys
import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from tools import strategy_pulse as SP  # noqa: E402

SLIP = 2.0
POOLS = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-22"), "2026": ("2026-01-01", "2026-12-22"), "OLD": ("2021-10-18", "2025-12-31"),
         "OLD_A": ("2021-10-18", "2023-12-31"), "OLD_B": ("2024-01-01", "2025-12-31"), "ALL": ("2021-10-18", "2026-12-22")}


def xteam():
    if "xteam_run" not in sys.modules:
        s = importlib.util.spec_from_file_location("xteam_run", os.path.join(ROOT, "research", "quant", "x-team", "run.py"))
        m = importlib.util.module_from_spec(s); sys.modules["xteam_run"] = m; s.loader.exec_module(m)
        m.SPLITS.update({k: v for k, v in POOLS.items() if k not in m.SPLITS})
    return sys.modules["xteam_run"]


def member_of():
    import pandas as pd
    t = pd.read_csv(os.path.join(ROOT, "research", "quant", "edge", "trades_all.csv.gz"))
    t = t[t.bot == "ATLAS"]
    return dict(zip(t.entry_t.astype(int), t.member))


def pool(name, member=None):
    """-> list of sessions; a session = list of (R, touched +1R); plus the dates"""
    X = xteam()
    days, ns, info = X.table(name, True)
    t, sess, _ = X.R.load(True)
    a, z = X.SPLITS[name]
    dates = [d for d in sess if a <= d <= z]
    touch = {int(i): int(v) for i, v in zip(t.index, t.touch1)}
    mem = member_of() if member else None
    out = [[((x[2] - SLIP) / x[1], touch[x[8]], x[8]) for x in d if mem is None or mem.get(info[x[8]][2]) == member] for d in days]
    assert len(out) == len(dates) == ns
    return out, dates


def blocks(n, H, rng, weights=None, block=5):
    """5-session circular blocks -> session indexes"""
    nb = -(-H // block)
    st = rng.integers(0, n, nb) if weights is None else rng.choice(n, nb, p=weights)
    return ((st[:, None] + np.arange(block)) % n).ravel()[:H]


def tilt(P, target, block=5):
    """block weights e^(theta x block R) that bring the mean R a trade to `target`"""
    n = len(P)
    s = np.array([sum(r for j in range(block) for r, *_ in P[(i + j) % n]) for i in range(n)])
    c = np.array([sum(len(P[(i + j) % n]) for j in range(block)) for i in range(n)])
    lo, hi = -3.0, 3.0
    for _ in range(80):
        th = (lo + hi) / 2
        w = np.exp(np.clip(th * s, -50, 50)); w /= w.sum()
        if (w * s).sum() / (w * c).sum() > target:
            hi = th
        else:
            lo = th
    return w


def paths(world, H, n, seed, pools, change=0):
    """-> R, TOUCH, SESSION matrices (nan / -1 padded). world: GOOD pool name, 'HALF', 'DEAD', 'BAD'; change = sessions of pools['good'] first"""
    rng = np.random.default_rng(seed)
    good, old = pools["good"], pools["old"]
    w = tilt(old, -0.2) if world == "BAD" else None
    rows = []
    for _ in range(n):
        seq = []
        if change:
            seq += [good[i] for i in blocks(len(good), change, rng)]
        m = H - len(seq)
        if world == "GOOD":
            seq += [good[i] for i in blocks(len(good), m, rng)]
        elif world == "HALF":
            for b in range(-(-m // 5)):
                src = good if rng.random() < .5 else old
                seq += [src[i] for i in blocks(len(src), 5, rng)]
            seq = seq[:H]
        else:
            seq += [old[i] for i in blocks(len(old), m, rng, w)]
        rows.append([(r, t, k) for k, d in enumerate(seq) for r, t, *_ in d])
    T = max(map(len, rows))
    R = np.full((n, T), np.nan); U = np.zeros((n, T)); S = np.full((n, T), 10 ** 6)
    for i, x in enumerate(rows):
        if x:
            a = np.array(x, float); R[i, :len(x)] = a[:, 0]; U[i, :len(x)] = a[:, 1]; S[i, :len(x)] = a[:, 2]
    return R, U, S


def ring(stat, S, thr):
    """session of the first alarm (10**6 = never)"""
    hit = stat > thr
    j = hit.argmax(1)
    return np.where(hit.any(1), S[np.arange(len(S)), j], 10 ** 6).astype(int)
