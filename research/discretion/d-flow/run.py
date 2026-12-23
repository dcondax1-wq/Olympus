"""d-flow runner (paper research only). Rules frozen in PREREG.md (commit e43cfa82).

    python -X utf8 research/discretion/d-flow/run.py              # THE command: the PC's export in data/of_private (NQ + ES)
    python -X utf8 research/discretion/d-flow/run.py --synthetic  # fake files in the real layout, code test only
    python -X utf8 research/discretion/d-flow/run.py --proxy      # data/NQ_1m.csv volume-only PROXY (BVC delta), never a verdict

Grading = the foundry order-flow gauntlet (research/foundry/orderflow/run.py, loaded read-only) with n_variants = 36.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dflow as F  # noqa: E402

L = F.L
PREREG = "e43cfa82"
N_VARIANTS = 36


def _foundry_runner():
    p = os.path.join(F.ROOT, "research", "foundry", "orderflow", "run.py")
    spec = importlib.util.spec_from_file_location("foundry_of_run", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.N_VARIANTS = N_VARIANTS
    m.L.STRATS = {**m.L.STRATS, **F.STRATS}          # same module object as F.L
    orig = m.L.run_strategy
    m.L.run_strategy = lambda days, sid, val=None: F.run_strategy(days, sid, val) if sid in F.STRATS else orig(days, sid, val)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--proxy", action="store_true")
    ap.add_argument("--placebo", type=int, default=200)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    t0 = time.time()
    FR = _foundry_runner()
    H = FR._harness()
    if a.synthetic:
        tmp = tempfile.mkdtemp(prefix="dflow_synth_")
        F.write_synthetic(tmp, 60)
        days = F.load(tmp)
        tag, title = "synth", "d-flow SYNTHETIC run (code test only: random data, numbers mean nothing)"
    elif a.proxy:
        days = F.load_proxy()
        tag, title = "proxy", "d-flow PROXY on data/NQ_1m.csv (volume only, BVC delta from price): NOT order flow, never a verdict"
    else:
        days = F.load()
        tag, title = "real", "d-flow REAL run on the PC's order-flow export"
        if not days:
            print("no order-flow days in data/of_private: run `python -X utf8 tools/data_pull_private.py` first")
            return 2
    if a.proxy:
        es_days = []
    else:
        try:
            es_days = F.load(tmp if a.synthetic else F.PRIV, "ES", with_es=False)
        except Exception:  # noqa: BLE001
            es_days = []
    recs = []
    ids = [s for s in F.STRATS if not a.only or s in a.only.split(",")]
    for sid in ids:
        name = F.STRATS[sid][0]
        if a.proxy and sid in F.PROXY_NA:
            recs.append({"id": sid, "name": name, "verdict": "n/a", "why": "proxy n/a: " + F.PROXY_NA[sid], "periods": []})
            continue
        if sid == "D04" and not any(getattr(D, "has_big", False) for D in days):
            recs.append({"id": sid, "name": name, "verdict": "FAIL", "why": "not run: no big-lot columns (v1b / v1s)", "periods": []})
            continue
        if sid == "D12" and not any(getattr(D, "es", None) is not None for D in days):
            recs.append({"id": sid, "name": name, "verdict": "FAIL", "why": "not run: no ES 1-minute order flow", "periods": []})
            continue
        es_for = [] if sid == "D12" else es_days       # D12 is ES-driven: no separate ES market check
        r = FR.gauntlet(sid, days, es_for, a.placebo, H)
        if a.proxy:
            r["verdict"] = "PROXY-" + r["verdict"]
        recs.append(r)
        print(f"{sid} {r.get('all', {}).get('trades', '-')} tr  net ${r.get('all', {}).get('net', 0):,.0f}  PF {r.get('all', {}).get('pf', '-')}  {r['verdict']}", flush=True)
    out = {"lane": "d-flow", "prereg": PREREG, "mode": tag, "n_variants": N_VARIANTS,
           "data": f"{days[0].date}..{days[-1].date}, {len(days)} days" if days else "none", "strategies": recs}
    with open(os.path.join(HERE, f"results_{tag}.json"), "w") as f:
        json.dump(out, f, indent=1, default=str)
    if tag == "real":                                  # graded numbers replace the foundry's PENDING entry
        fd = os.path.join(F.ROOT, "research", "foundry", "d-flow")
        os.makedirs(fd, exist_ok=True)
        with open(os.path.join(fd, "results.json"), "w") as f:
            json.dump({**out, "variants_total": N_VARIANTS}, f, indent=1, default=str)
    write_md(os.path.join(HERE, f"RESULT_{tag.upper()}.md"), title, recs, out["data"], time.time() - t0, tag)
    print(f"done {time.time() - t0:.0f} s")
    return 0


def _p(per, prefix):
    for p in per:
        if p.get("name", "").startswith(prefix) and "trades" in p:
            return f"{p['trades']} / ${p['net']:,.0f} / {p['pf']}"
    return "-"


def write_md(path, title, recs, data, secs, tag):
    L_ = [f"# {title}", "", f"Pre-registered: PREREG.md (commit {PREREG}). Data: {data}. Variants counted: {N_VARIANTS}. "
          f"$ at $250 risk a trade, costs in ($1.90 a micro + 1 tick every fill). Run {secs:.0f} s.", ""]
    if tag == "proxy":
        L_ += ["**PROXY.** Delta = bulk volume classification from the 1-minute price change, so every 'flow' condition here is a",
               "function of price. This can neither prove nor kill an order-flow rule; it only shows the price-only shape of the idea.", ""]
    L_ += ["| id | rule | trades | /wk | PF | net $ | $/mo | max DD | win % | 2026 H1 tr / net / PF | Jul-Oct16 | FRESH Oct17-Dec17 | placebo side / time | DSR | neighbours net | verdict / why |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in recs:
        a = r.get("all")
        if not a:
            L_.append(f"| {r['id']} | {r['name']} | - | - | - | - | - | - | - | - | - | - | - | - | - | {r['verdict']}: {r['why']} |")
            continue
        per = r.get("periods", [])
        nb = ", ".join(f"${x['net']:,.0f}" for x in r.get("neighbour_results", []))
        L_.append(f"| {r['id']} | {r['name']} | {a['trades']} | {a['per_week']} | {a['pf']} | {a['net']:,.0f} | {a['usd_month']:,.0f} | "
                  f"{a['max_dd']:,.0f} | {a['win_pct']} | {_p(per, '2026H1')} | {_p(per, '2026Jul')} | {_p(per, 'FRESH')} | "
                  f"{r.get('placebo_p_side')} / {r.get('placebo_p_time')} | {r.get('dsr')} | {nb} | {r['verdict']}: {r['why']} |")
    with open(path, "w") as f:
        f.write("\n".join(L_) + "\n")


if __name__ == "__main__":
    sys.exit(main())
