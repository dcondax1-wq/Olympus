"""s-allfive part 2 (PREREG2.md): the two Builder evals sized by the bot's own function, five "too big for the room" rules. -> realsize.json
    python -X utf8 research/wave26/s-allfive/realsize.py        # 3 processes. Reads engine code, changes nothing."""
import copy
import importlib.util
import json
import os
import sys
from multiprocessing import Pool

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
_s = importlib.util.spec_from_file_location("sizelive_evals", os.path.join(ROOT, "research", "foundry", "s-size-live", "evals.py"))
E = importlib.util.module_from_spec(_s)
sys.modules["sizelive_evals"] = E
_s.loader.exec_module(E)
import numpy as np  # noqa: E402

R, SLIP, N = E.R, 2.0, int(os.environ.get("PATHS", "2000"))
VERS = {"CODED": (None, None), "SKIP30": (0.3, None), "SKIP40": (0.4, None), "SKIP50": (0.5, None), "ROOM30": (None, 0.3), "BOTH30": (0.3, 0.3)}
NAMES = ("Zlarior B50", "Zlarior 25K #2")
ORIG = copy.deepcopy(E.BASE)


def base(room_f):
    b = copy.deepcopy(ORIG)
    if room_f:
        b["two_week"]["room_f"] = room_f
    E.BASE = b
    E.liveq.cache_clear()


def walk(acc, st, days, idx, info, skip, V, H):
    """one path -> 'pass' / 'fail' / 'stuck' / None and the session number"""
    e = R.Eval(acc, V, R.Gate(), bal=st["bal"], peak=st["peak"], best=st["best"], days=5)
    for k, i in enumerate(idx[:H]):
        e.begin(k // 5)
        nt = 0
        for tr in days[i]:
            if tr[0] != "atlas" or nt >= 2:
                continue
            tr = (tr[0], tr[1], tr[2] - SLIP, *tr[3:7], tr[7] - SLIP, tr[8])
            room = e.bal + e.dp - e.floor
            risk, rr = info[tr[8]]
            q = 0 if e.stop or room < 200 else E.liveq(acc, risk, round(risk * rr, 1) if rr else None, round(room / 5) * 5, round(e.dp / 5) * 5, round(e.bal / 5) * 5, 20 + k)
            if q and skip and tr[1] + SLIP > skip * room:
                q = 0
            nt += q > 0
            e.book(tr, q)
        r = e.end()
        if r is None and e.bal - min(e.peak - e.A["mll"], 100.0) < 200:
            r = "stuck"
        if r:
            return r, k
    return None, H


def world(split):
    t, sess, medw = R.load(True)
    days, ss = R.day_table(t, sess, *R.SPLITS[split], medw)
    return days, len(ss), {int(r.Index): (float(r.risk_pts), E.RR.get(r.entry_t)) for r in t.itertuples() if r.bot == "atlas"}


def job(a):
    split, name, ver = a
    days, n, info = world(split)
    acc, st = R.NOW[name]
    skip, rf = VERS[ver]
    base(rf)
    V, rng = R.vparams("LIVE"), np.random.default_rng(R.SEED + 1)
    out = [walk(acc, st, days, R.block_indices(63, n, rng, 5), info, skip, V, 63) for _ in range(N)]
    row = {}
    for H in (18, 63):
        p = sum(r == "pass" and k < H for r, k in out)
        d = sum(r in ("fail", "stuck") and k < H for r, k in out)
        row[H] = {"pass": round(100 * p / N, 1), "lost": round(100 * d / N, 1), "open": round(100 * (N - p - d) / N, 1)}
    return a, row


def main():
    J = [(s, n, v) for s in R.SPLITS for n in NAMES for v in VERS]
    with Pool(3) as p:
        out = {"|".join(k): v for k, v in p.imap_unordered(job, J)}
    win = {}
    for n in NAMES:
        for v in list(VERS)[1:]:
            c = [(out[f"{s}|{n}|{v}"][63], out[f"{s}|{n}|CODED"][63]) for s in R.SPLITS]
            win[f"{n}|{v}"] = all(x["lost"] < b["lost"] and x["pass"] >= b["pass"] - 1 for x, b in c)
    json.dump({"prereg": "PREREG2.md", "paths": N, "rows": out, "win": win}, open(os.path.join(HERE, "realsize.json"), "w"), indent=1)
    for H in (18, 63):
        for n in NAMES:
            for v in VERS:
                print(H, n, v, [(out[f"{s}|{n}|{v}"][H]["pass"], out[f"{s}|{n}|{v}"][H]["lost"]) for s in R.SPLITS], win.get(f"{n}|{v}"))


if __name__ == "__main__":
    main()
