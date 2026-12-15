"""Order flow ROUND 3, cloud run (night-1215-ofnew). Rules pre-registered in DESIGN3.md (commit d4a14f97).
    python -X utf8 research/night-1215/ofnew/run3.py [days_dir] [nq_5m_csv]      # -> results3.json + tables
Paper research only.
"""
from __future__ import annotations

import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from engine import of_new as O  # noqa: E402
from engine import of_new2 as T2  # noqa: E402
import run as R1  # noqa: E402

TICK = O.TICK
DRAWS, SEED = 2000, 1217


def hold(A, e):
    """-> (flow_with: bool, hold_R: float) for a trade with R >= 2, or None when not measurable."""
    T, D = A["t"], A["delta"]
    et, xt, d, R = int(e["entry_t"]), int(e["exit_t"]), int(e["dir"]), float(e["R"])
    k = int(np.searchsorted(T + 300, et, side="right"))
    if k < 25 or T[k - 1] + 300 < et - 900:
        return None
    off = O.align(A, e)
    if off is None:
        return None
    E = float(e["entry"]) - off
    risk = abs(float(e["entry"]) - float(e["stop"]))
    P = E + d * R * risk
    typ6 = float(np.median(np.abs(np.convolve(D[k - 24:k], np.ones(6), "valid"))))
    i0 = int(np.searchsorted(T, et, side="left"))
    ix = int(np.searchsorted(T + 300, xt, side="right"))           # bars closed at / before the stored exit
    if ix <= i0 or typ6 <= 0:
        return None
    cvd = float(D[i0:ix].sum())
    flow_with = cvd * d >= 2 * typ6
    g0 = O.globex_start(xt)
    end = g0 + 22 * 3600                                            # 16:00 ET
    j = int(np.searchsorted(T, xt, side="left"))
    out = P
    while j < len(T) and int(T[j]) + 300 <= end:
        if j >= 1 and int(T[j]) - int(T[j - 1]) > 3600:            # a gap: stop at the previous close
            break
        c = float(A["c"][j])
        d6 = float(D[max(0, j - 5):j + 1].sum())
        out = c
        if d6 * d < 0 or c * d <= (P - d * risk) * d or A["hm"][j] >= 1555:
            break
        j += 1
    return flow_with, R + (out - P) * d / risk


def grade_h(rows, bot):
    m = [x for x in rows if x["strat"] == bot and x.get("H") is not None]
    flow = [x for x in m if x["H"][0]]
    diff = sum(x["H"][1] - x["R"] for x in flow)
    rng = random.Random(SEED)
    hits = 0
    if flow:
        for _ in range(DRAWS):
            pick = rng.sample(m, len(flow))
            if sum(x["H"][1] - x["R"] for x in pick) >= diff - 1e-12:
                hits += 1
    hv = {nm: round(sum(x["H"][1] - x["R"] for x in flow if a <= x["day"] <= b), 2) for nm, a, b in O.HALVES}
    return {"bot": bot, "winners_measured": len(m), "held": len(flow), "adds_R": round(diff, 2), "adds_usd": round(diff * T2.USD[bot]),
            "p": round((hits + 1) / (DRAWS + 1), 4) if flow else None, "halves_adds_R": hv,
            "all_winners_held_adds_R": round(sum(x["H"][1] - x["R"] for x in m), 2)}


def grade_s(rows, feat):
    m = [x for x in rows if x["strat"] == "ATLAS" and x.get("f", {}).get(feat) is not None and x["hm"] >= 930]
    sk = [x for x in m if not x["f"][feat]]
    diff = -sum(x["R"] for x in sk)
    rng = random.Random(SEED)
    hits = 0
    if sk:
        for _ in range(DRAWS):
            if -sum(x["R"] for x in rng.sample(m, len(sk))) >= diff - 1e-12:
                hits += 1
    return {"measured_ny": len(m), "skipped": len(sk), "adds_R": round(diff, 2), "adds_usd": round(diff * 250),
            "p": round((hits + 1) / (DRAWS + 1), 4) if sk else None}


def scored(A, entries):
    T2.prep(A)
    t0, t1 = int(A["t"][0]), int(A["t"][-1])
    out = []
    for e in entries:
        x = dict(e)
        x["hm"] = int(O.dt.datetime.fromtimestamp(int(e["entry_t"]), O._et()).strftime("%H%M"))
        if not (t0 + 86400 <= int(e["entry_t"]) <= t1 + 600):
            out.append(x)
            continue
        x["f"] = O.features(A, e)
        if float(e["R"]) >= 2 and e.get("exit_t"):
            x["H"] = hold(A, e)
        out.append(x)
    return out


def block(rows, label):
    r = {"label": label, "H1L": grade_h(rows, "LIT"), "H1A": grade_h(rows, "ATLAS"), "S1": grade_s(rows, "EX"), "S2": grade_s(rows, "VA")}
    r["holm"] = O.holm({k: r[k]["p"] for k in ("H1L", "H1A", "S1", "S2")})
    print(f"\n## {label}")
    for k in ("H1L", "H1A", "S1", "S2"):
        print(k, json.dumps(r[k]), "holm", r["holm"].get(k))
    return r


def main(argv=None) -> int:
    argv = argv or sys.argv
    days_dir = argv[1] if len(argv) > 1 else os.path.join(ROOT, "data", "pc_days")
    nq = argv[2] if len(argv) > 2 else os.path.join(ROOT, "data", "NQ_5m.csv")
    E = O.load_entries(T2.LEDGER2)
    old = [e for e in O.load_entries(os.path.join(HERE, "entries2_2021_25.json")) if e["day"] < "2025-11-01"]
    A = O.load_real(days_dir)
    b = pd.read_csv(nq)
    P = O.proxy_from_bars(b.time.values, b.open.values, b.high.values, b.low.values, b.close.values, b.volume.values)
    out = {"design": "DESIGN3.md (d4a14f97)"}
    out["real_insample"] = block([x for x in scored(A, E) if "f" in x], "real flow, cloud days (IN-SAMPLE SMOKE)")
    pn = scored(P, E)
    out["proxy_2021_25"] = block(scored(P, old), "PROXY 2021-10..2025-10")
    out["proxy_h1"] = block([x for x in pn if x["day"] <= "2026-06-30"], "PROXY 2025-11..2026-06")
    out["proxy_h2"] = block([x for x in pn if x["day"] >= "2026-07-01"], "PROXY 2026-07..12")
    out["proxy_lead"] = {k: bool(all(out[s][k]["adds_R"] > 0 for s in ("proxy_2021_25", "proxy_h1", "proxy_h2"))
                                 and (out["proxy_2021_25"][k]["p"] or 1) < 0.10) for k in ("H1L", "H1A", "S1", "S2")}
    print("\nproxy LEAD:", out["proxy_lead"])
    with open(os.path.join(HERE, "results3.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, default=str)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
