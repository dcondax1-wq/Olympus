"""Every pre-registered test of research/quant/markets/PREREG.md on one new market, in one command (paper research only).

    python -X utf8 tools/quant/markets_run.py MCL        # after tools/quant/import_markets.py built data/MCL_*.csv
    python -X utf8 tools/quant/markets_run.py all        # every market that has data (MGC, MCL, 6E, M2K, MYM, ZN)

Runs, per market (variant names as PREREG; nothing tuned):
  (i)   LIT port      tools/quant/lit_port.py: main, stop08, stop125 (+ pit, vix off the equity indices); picked on 2026 Jan-Jun
  (ii)  ATLAS port    tools/quant/atlas_port.py: EMA / MD / SR, one k
  (iii) native        crude: research/edge_1217/xmarket.py C03 (R1-R4) and gold: C02 orb25_hv, through
                      tools/other_markets_battery.py with MFFU's round trip; bonds (ZN): tools/quant/market_rules.release_bar
                      momentum / fade through the harness verdict (n = 43)
Writes research/quant/markets/run_<DATA>.json and prints one line per variant.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from tools.quant import harness as H  # noqa: E402
from tools.quant import instruments as I  # noqa: E402

OUT = os.path.join(ROOT, "research", "quant", "markets")
MARKETS = ("MGC", "MCL", "M6E", "M2K", "MYM", "10Y")


def lit_variants(sym):
    return ["main", "stop08", "stop125"] + ([] if I.get(sym).roll_rule == "equity" else ["pit", "vix"])


def has_data(sym):
    return os.path.exists(os.path.join(H.DATA, f"{I.get(sym).data}_5m.csv"))


def line(name, r):
    p = {x["period"]: x for x in r.get("per_micro", [])}
    cells = " | ".join(f"{k[:10]} {v['trades']}tr PF {v['PF']} ${v['net$']:+,.0f}" for k, v in p.items() if k != "ALL")
    return f"{name:28s} {cells} | p {r['placebo_direction']['p']}/{r['placebo_time']['p']} DSR {r['dsr'].get('dsr')} -> " + \
           ("SURVIVOR" if r["survivor"] else "rejected")


def run(sym: str) -> dict:
    m = I.get(sym)
    res = {"sym": m.key, "data": m.data}
    if m.key != "10Y":
        from tools.quant import atlas_port as AP
        from tools.quant import lit_port as LP
        vs = lit_variants(sym)
        eng = LP.engine_trades(sym, vs)
        res["lit"] = {v: LP.score(sym, v, _eng=eng) for v in vs}
        h1 = {v: next(x for x in r["per_micro"] if x["period"] == "2026H1") for v, r in res["lit"].items()}
        pool = [v for v in vs if 2 <= h1[v]["tr_wk"] <= 4] or vs
        res["lit_pick"] = max(pool, key=lambda v: h1[v]["net$"])
        res["atlas"] = AP.run(sym)["members"]
        if m.key in ("MGC", "MCL"):
            cp = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "other_markets_battery.py"), m.key,
                                 "--comm", str(m.comm)], cwd=ROOT, capture_output=True, text=True)
            res["battery_tail"] = cp.stdout.strip().splitlines()[-40:]
    else:
        from tools.quant import market_rules as R
        res["release"] = {}
        for mode in ("momentum", "fade"):
            v = H.verdict(R.release_bar(sym, mode), sym, n_variants=43, sim_kw={"eod_mod": 600}, title=f"ZN 08:30 {mode}")
            st = v["stats"]
            res["release"][mode] = {"per_micro": [{"period": i, **r} for i, r in st.to_dict("index").items()],
                                    "placebo_direction": v["placebo_dir"], "placebo_time": v["placebo_time"], "dsr": v["dsr"],
                                    "survivor": v["survivor"], "note": "research only: MFFU does not offer Treasuries"}
    with open(os.path.join(OUT, f"run_{m.data}.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    for k in ("lit", "atlas", "release"):
        for v, r in res.get(k, {}).items():
            print(line(f"{m.key} {k} {v}", r))
    for ln in res.get("battery_tail", []):
        print("  battery:", ln)
    return res


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "all"
    todo = [k for k in MARKETS if has_data(k)] if a == "all" else [a]
    if not todo:
        sys.exit("no new-market data yet: run tools/quant/import_markets.py on the exports first (research/quant/markets/EXPORT_HOWTO.md)")
    for s in todo:
        run(s)
