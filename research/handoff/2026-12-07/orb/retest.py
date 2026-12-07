"""Honest re-test of Drive-T (2026-12-07). Paper / research only.

Protocol (fixed in PREREG below BEFORE any check-period number was printed by this script):
  PICK  = 2026 Jan-Jun only (H1-26).  CHECK = 2026 Jul-Dec 3 (H2-26) and 2021-25, untouched.
  Stage 1 (base, 12 variants): thr {0.10,0.15,0.20,0.25} x stop k {0.4,0.6,0.8}; pick the best H1 net $ with >= 1.5 trades/wk.
  Stage 2 (management, 36 variants) on the stage-1 base: skip {none, a, b.25, b.35, b.50, ab.35} x BE {none, 1R, 1.5R}
          x pyramid {no, yes}; pick the best H1 net $ with >= 1.5 trades/wk.
  Stage 3 (size, 2 variants): tier 2x on drives >= 0.3 ATR, on/off, by H1 net $ / H1 max DD.
  Path B: stage 2 + 3 on the textbook base (0.15 / 0.6) as well, since that base came from build1.
  Deflation: (i) selection-null: the whole pick pipeline re-run on 200 random-direction placebos (same days, same
  management) -> p of the real H1 pick; (ii) deflated Sharpe ratio (Bailey & Lopez de Prado) of the full-history
  result for N = 50 (this run) and N = 450 (all Drive-family variants tried 12-04..12-07).
Output: retest_out.json + printed tables.  python retest.py   (~2-4 min)
"""
from __future__ import annotations

import itertools
import json
import math
import os
import random
import sys
from statistics import NormalDist

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drivelib as d  # noqa: E402

PREREG = __doc__
ND = NormalDist()
MIN_TPW = 1.5
BASE_GRID = [dict(thr=t, k=k) for t in (0.10, 0.15, 0.20, 0.25) for k in (0.4, 0.6, 0.8)]
SKIPS = [(None, None), ("a", None), ("b", 0.25), ("b", 0.35), ("b", 0.50), ("ab", 0.35)]
MGMT = [dict(skip=s, retr=r, be=b, pyr=p) for (s, r), b, p in itertools.product(SKIPS, (None, 1.0, 1.5), (False, True))]


def key(r):
    return json.dumps({k: v for k, v in r.items() if v not in (None, False)}, sort_keys=True)


def pick(cands, side_fn=None, per="H1-26"):
    a, b = d.PERIODS[per]
    best = None
    for r in cands:
        tr = d.drive(r, side_fn=side_fn, day_from=a, day_to=b)
        s = d.stats(tr, per)
        if s["tpw"] < MIN_TPW: continue
        if best is None or s["net"] > best[1]["net"]: best = (r, s)
    return best


def pipeline(base_fixed=None, side_fn=None):
    if base_fixed is None:
        b1 = pick(BASE_GRID, side_fn)
        base = b1[0] if b1 else dict(thr=0.15, k=0.6)
    else:
        base = dict(base_fixed)
    b2 = pick([dict(base, **m) for m in MGMT], side_fn)
    r2 = b2[0] if b2 else base
    b3 = pick([dict(r2, tier=False), dict(r2, tier=True)], side_fn)
    return base, r2, b3[0] if b3 else r2


def dsr(x, n_trials, var_sr):
    """Deflated Sharpe ratio (per-trade SR). x = trade $ list."""
    n = len(x); m = sum(x) / n
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    sr = m / sd
    sk = sum(((v - m) / sd) ** 3 for v in x) / n
    ku = sum(((v - m) / sd) ** 4 for v in x) / n
    g = 0.5772156649
    sr0 = math.sqrt(var_sr) * ((1 - g) * ND.inv_cdf(1 - 1 / n_trials) + g * ND.inv_cdf(1 - 1 / (n_trials * math.e)))
    z = (sr - sr0) * math.sqrt(n - 1) / math.sqrt(max(1e-9, 1 - sk * sr + (ku - 1) / 4 * sr * sr))
    psr0 = (sr) * math.sqrt(n - 1) / math.sqrt(max(1e-9, 1 - sk * sr + (ku - 1) / 4 * sr * sr))
    return dict(sr=sr, sr0=sr0, dsr=ND.cdf(z), psr=ND.cdf(psr0), skew=sk, kurt=ku)


def row(name, r):
    tr = d.drive(r)
    out = {"name": name, "rules": r}
    for p in ("H1-26", "H2-26", "2021-25", "all"):
        out[p] = d.stats(tr, p)
    return out, tr


def show(o):
    print(f"{o['name']:34s} " + " | ".join(f"{p}: n{o[p]['n']} PF {o[p]['pf']:.2f} ${o[p]['net']:,.0f} ${o[p]['mo']:,.0f}/mo DD {o[p]['dd']:,.0f}"
                                         for p in ("H1-26", "H2-26", "2021-25")))


def main():
    res = {"prereg": PREREG, "rows": []}
    # --- real picks
    baseA, mgA, finA = pipeline()
    baseB, mgB, finB = pipeline(base_fixed=dict(thr=0.15, k=0.6))
    print("PATH A picks:", key(baseA), "|", key(mgA), "|", key(finA))
    print("PATH B picks:", key(mgB), "|", key(finB))
    named = [("Drive-T base (0.15/0.6)", dict(thr=0.15, k=0.6)),
             ("S3 as published (all-period pick)", dict(thr=0.15, k=0.6, skip="ab", retr=0.35, be=1.0, pyr=True)),
             ("A1 base picked on H1", baseA), ("A2 +mgmt picked on H1", mgA), ("A3 +size picked on H1", finA),
             ("B2 textbook base + mgmt on H1", mgB), ("B3 + size on H1", finB)]
    trades = {}
    for nm, r in named:
        o, tr = row(nm, r); res["rows"].append(o); show(o); trades[nm] = tr
    # --- whole menu on full history (variance of SR across trials, for the DSR)
    srs = []
    for r in BASE_GRID + [dict(thr=0.15, k=0.6, **m) for m in MGMT]:
        x = [t["usd"] for t in d.drive(r)]
        m = sum(x) / len(x); sd = math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1)); srs.append(m / sd)
    msr = sum(srs) / len(srs); var_sr = sum((s - msr) ** 2 for s in srs) / (len(srs) - 1)
    res["menu_sr"] = dict(mean=msr, var=var_sr, n=len(srs), max=max(srs), min=min(srs))
    print(f"menu per-trade SR over full history: mean {msr:.3f} sd {math.sqrt(var_sr):.3f} max {max(srs):.3f} (n {len(srs)})")
    res["dsr"] = {}
    for nm in ("Drive-T base (0.15/0.6)", "S3 as published (all-period pick)", "A3 +size picked on H1", "B3 + size on H1"):
        x = [t["usd"] for t in trades[nm]]
        res["dsr"][nm] = {str(N): dsr(x, N, var_sr) for N in (50, 450)}
        xs = [t["usd"] for t in trades[nm] if t["day"] < "2026-01-01" or t["day"] >= "2026-07-01"]
        res["dsr"][nm]["checks_only_N1"] = dict(psr=dsr(xs, 2, var_sr)["psr"], n=len(xs))
        print(nm, {k: (round(v["dsr"], 3), round(v["sr"], 3), round(v["sr0"], 3)) for k, v in res["dsr"][nm].items() if k != "checks_only_N1"},
              "PSR(checks only, SR>0)", round(res["dsr"][nm]["checks_only_N1"]["psr"], 3))
    # --- selection null: same pick pipeline on random-direction placebos (path A and path B)
    nP = int(os.environ.get("NPLACEBO", "200"))
    realA = d.stats(d.drive(finA, day_from="2026-01-01", day_to="2026-06-30"), "H1-26")["net"]
    realB = d.stats(d.drive(finB, day_from="2026-01-01", day_to="2026-06-30"), "H1-26")["net"]
    nullA, nullB, chkA = [], [], []
    for sd in range(nP):
        rng = random.Random(1000 + sd); flips = {}

        def sf(lab, s, flips=flips, rng=rng):
            if lab not in flips: flips[lab] = rng.choice((-1, 1))
            return flips[lab]
        _, _, fa = pipeline(side_fn=sf)
        nullA.append(d.stats(d.drive(fa, side_fn=sf, day_from="2026-01-01", day_to="2026-06-30"), "H1-26")["net"])
        _, _, fb = pipeline(base_fixed=dict(thr=0.15, k=0.6), side_fn=sf)
        nullB.append(d.stats(d.drive(fb, side_fn=sf, day_from="2026-01-01", day_to="2026-06-30"), "H1-26")["net"])
        if sd % 50 == 49: print("placebo", sd + 1, flush=True)
    pA = (1 + sum(v >= realA for v in nullA)) / (nP + 1); pB = (1 + sum(v >= realB for v in nullB)) / (nP + 1)
    res["selection_null"] = dict(n=nP, realA=realA, realB=realB, pA=pA, pB=pB,
                                 nullA_p50=sorted(nullA)[nP // 2], nullA_p95=sorted(nullA)[int(nP * .95)],
                                 nullB_p50=sorted(nullB)[nP // 2], nullB_p95=sorted(nullB)[int(nP * .95)])
    print("selection null:", res["selection_null"])
    json.dump(res, open(os.path.join(HERE, "retest_out.json"), "w"), indent=1, default=str)
    for nm in ("A3 +size picked on H1", "B3 + size on H1", "S3 as published (all-period pick)", "Drive-T base (0.15/0.6)"):
        fn = nm.split(" ")[0].lower().replace("drive-t", "base")
        with open(os.path.join(HERE, f"trades_{fn}.csv"), "w") as f:
            f.write("t_in,t_out,side,pnl_usd,stop_pts,mae_usd\n")
            for t in trades[nm]:
                f.write(f"{t['t_in']},{t['t_out']},{'long' if t['side'] > 0 else 'short'},{t['usd']:.2f},{t['stop_pts']:.2f},{t['mae_usd']:.2f}\n")


if __name__ == "__main__":
    main()
