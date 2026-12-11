"""WAVE 1211 atlas-shield part (c): fleet effect with the AEGIS fleet sim (DESIGN.md). Run AFTER shield.py (needs flags.csv,
switch_days.csv).    python -X utf8 research/wave1211/atlas-shield/fleet_shield.py [--n 1000] [--jobs 4]  -> fleet.json
fleet_sim.py is imported unchanged; only its loaded trade lists are filtered (shielded ATLAS trades removed).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "research", "aegis", "fleet"))
import fleet_sim as FS  # noqa: E402

# OFF_SW1 = ATLAS fully off on SW1-on days: comparison only, NOT pre-registered (is it the shield or just the line?)
STREAMS = ("base", "SH", "SW1", "SW2", "SW3", "OFF_SW1")
SPANS = ("H1", "H2", "REF", "STRESS")


def keep_fn(stream):
    fl = pd.read_csv(os.path.join(HERE, "flags.csv"))
    sh = {(m, int(e)): bool(s) for m, e, s in zip(fl.member, fl.entry_t, fl.SH)}
    sw = pd.read_csv(os.path.join(HERE, "switch_days.csv"))
    st = {c: dict(zip(sw.day.astype(str), sw[c].astype(bool))) for c in ("SW1", "SW2", "SW3")}

    def keep(t):
        if t["strat"] != "ATLAS" or stream == "base":
            return True
        k = (t["src"], int(t["entry_t"]))
        if k not in sh:
            raise KeyError(k)
        if stream == "SH":
            return not sh[k]
        if stream == "OFF_SW1":
            return not st["SW1"].get(t["day"], False)
        return not (st[stream].get(t["day"], False) and sh[k])
    return keep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    FS.START["src"] = "pc"
    D = FS.load()
    base0 = [list(x) for x in D["base"]]
    news0 = [dict(x) for x in D["news"]]
    out, t0 = {}, time.time()
    for s in STREAMS:
        kf = keep_fn(s)
        D["base"][:] = [[t for t in ts if kf(t)] for ts in base0]
        D["news"][:] = [{k: v for k, v in nm.items() if kf(v)} for nm in news0]
        nat = sum(1 for ts in D["base"] for t in ts if t["strat"] == "ATLAS")
        G = [("P0", 250.0, sp, a.n, 126, None, "pc") for sp in SPANS]
        with Pool(a.jobs) as pool:                       # fork: workers see the filtered lists
            for (pol, fp, span, h), res in pool.imap_unordered(FS.job, G):
                e = res["evals"]
                out.setdefault(s, {"atlas_trades": nat})[span] = {
                    k: res[k] for k in ("net_mo", "cash_mo", "fees_mo", "net_p10", "blow_mean", "blow_42", "worst_day_p5") if k in res}
                out[s][span]["evals42"] = {sl: {"pass": e[sl]["pass42"], "fail": e[sl]["fail42"]} for sl in e}
                print(f"{s:7s} {span:6s} net ${res['net_mo']}/mo p10 ${res['net_p10']} blow/6mo {res['blow_mean']} blow42 {res['blow_42']}% "
                      f"[{time.time() - t0:.0f}s]", flush=True)
    json.dump({"n": a.n, "start": "pc", "policy": "P0", "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "note": "OFF_SW1 is a comparison only (not pre-registered)", "rows": out},
              open(os.path.join(HERE, "fleet.json"), "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
