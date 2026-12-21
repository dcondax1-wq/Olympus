"""Foundry ORDER FLOW lane runner (paper research only). Rules frozen in PREREG.md (commit 336b1732b).

    python -X utf8 research/foundry/orderflow/run.py              # THE command: the PC's export in data/of_private (NQ + ES)
    python -X utf8 research/foundry/orderflow/run.py --smoke      # cloud's 110 real 5-minute days (in-sample smoke, never a verdict)
    python -X utf8 research/foundry/orderflow/run.py --synthetic  # fake data, code test only

Writes results[_smoke|_synth].json (WAVE_BRIEF schema) and RESULT_REAL.md / RESULT_SMOKE.md / RESULT_SYNTH.md.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "quant"))
sys.path.insert(0, ROOT)
import of_lab as L  # noqa: E402

N_VARIANTS = 33
PREREG = "336b1732b"


def _harness():
    try:
        import harness as H
        return H
    except Exception:  # noqa: BLE001
        return None


def gauntlet(sid, days, es_days, n_placebo, H):
    name, fn, pname, main, nb, src, needs_book = L.STRATS[sid]
    has_book = any(D.book for D in days)
    rec = {"id": sid, "name": name, "source": src, "family": "orderflow", "params": {pname: main},
           "neighbours": [{pname: v} for v in nb], "variants": 3}
    if needs_book and not has_book:
        rec.update({"verdict": "FAIL", "why": "not run: needs the order book (bk1), none in this data", "periods": []})
        return rec
    tr = L.run_strategy(days, sid)
    per = L.periods(days, tr)
    rec["periods"] = per
    rec["data"] = f"{days[0].root} {days[0].date}..{days[-1].date}, {len(days)} days, step {days[0].step}m" if days else "none"
    nbr = []
    for v in nb:
        t2 = L.run_strategy(days, sid, v)
        nbr.append({pname: v, **L.pstats(t2, "all", len(days))})
    rec["neighbour_results"] = nbr
    rec["neighbours"] = [{"params": {pname: x[pname]}, "net_2021_25": None, "net_of_year": x["net"], "pf_of_year": x["pf"],
                          "trades": x["trades"], "note": "2021-25 n/a: no order flow; net_of_year is the gate"} for x in nbr]
    if es_days:
        te = L.run_strategy(es_days, sid)
        rec["es"] = L.pstats(te, f"ES {es_days[0].date}..{es_days[-1].date}", len(es_days))
        rec["es"].update({"net_2021_25": None, "net_of_year": rec["es"]["net"]})
    else:
        rec["es"] = {"note": "ES order flow not recorded", "net_2021_25": None, "net_of_year": None}
    pd_ = L.placebo(days, tr, "direction", n_placebo) if len(tr) else {"p": 1.0}
    pt_ = L.placebo(days, tr, "time", n_placebo, seed=11) if len(tr) else {"p": 1.0}
    rec["placebo_p_side"], rec["placebo_p_time"] = pd_["p"], pt_["p"]
    dly = L.daily_series(days, tr)
    dsr = H.deflated_sharpe(dly, N_VARIANTS) if H is not None else {"dsr": float("nan")}
    rec["dsr"] = None if not np.isfinite(dsr.get("dsr", np.nan)) else dsr["dsr"]
    rec["dsr_detail"] = dsr
    raw = L.month_share(tr)
    rec["month_share_raw"] = raw                              # best month / total net; > 1 when other months lose
    rec["month_share_max"] = None if raw is None else round(min(1.0, max(0.0, raw)), 3)
    rec["role"] = "standalone"
    e50 = L.eval_odds(days, tr, 3000.0, 2000.0, 1000.0)
    e25 = L.eval_odds(days, tr, 1500.0, 1000.0, 600.0)
    rec["eval"] = {"p50k": e50["pass_pct"], "days50k": e50["days_med"], "p25k": e25["pass_pct"], "days25k": e25["days_med"],
                   "note": "$250 a trade, closed-trade P&L, rolling start on every used day; 50K $91.80, 25K $63"}
    try:
        rec["corr_live"] = H.corr_with_current(dly) if H is not None else None
    except Exception as e:  # noqa: BLE001
        rec["corr_live"] = {"error": str(e)[:80]}
    allp = L.pstats(tr, "all", len(days))
    rec["all"] = allp
    # ---- the verdict (main set only)
    why = []
    gated = [p for p in per if "trades" in p and (p["name"].startswith("OF-") or p["days"] >= 20)]
    for p in gated:
        if not (p["net"] > 0 and p["pf"] >= 1.15):
            why.append(f"{p['name'].split(' ')[0]} net ${p['net']:,.0f} PF {p['pf']}")
    if not (pd_["p"] < 0.05 and pt_["p"] < 0.05):
        why.append(f"placebo side p {pd_['p']} / time p {pt_['p']}")
    if rec["dsr"] is None or rec["dsr"] < 0.95:
        why.append(f"DSR {rec['dsr']}")
    if "net" in rec["es"]:
        if rec["es"]["net"] <= 0:
            why.append(f"ES net ${rec['es']['net']:,.0f}")
    else:
        why.append("ES not recorded")
    if any(x["net"] <= 0 for x in nbr):
        why.append("neighbour net <= 0 (" + ", ".join(f"{x[pname]}: ${x['net']:,.0f}" for x in nbr) + ")")
    ms = rec["month_share_raw"]
    if ms is None or ms > 0.40:
        why.append(f"month share {ms}")
    if not (2.0 <= allp["per_week"] <= 4.0):
        why.append(f"{allp['per_week']} trades/week")
    rec["verdict"] = "SURVIVOR" if not why else "FAIL"
    rec["why"] = "passes every gate" if not why else "; ".join(why)
    return rec


def write_md(path, title, recs, note, n_days, t_run):
    L_ = [f"# {title}", "", note, "",
          f"Pre-registered: PREREG.md (commit {PREREG}). Variants counted: {N_VARIANTS} (11 strategies x main + 2 neighbours). "
          f"$ at $250 risk a trade, costs in ($1.90 a micro + 1 tick every fill). 2021-25: n/a (no order flow exists). Run {t_run:.0f} s.", "",
          "| id | strategy | trades | /wk | PF | net $ | $/mo | max DD | win % | OF-A net / PF | OF-B net / PF | placebo side / time | DSR | neighbours net | ES net | 50K pass % / days | verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in recs:
        if not r.get("periods"):
            L_.append(f"| {r['id']} | {r['name']} | - | - | - | - | - | - | - | - | - | - | - | - | - | - | not run ({r['why']}) |")
            continue
        a = r["all"]; pa, pb = r["periods"][0], r["periods"][1]
        nb = " / ".join(f"${x['net']:,.0f}" for x in r["neighbour_results"])
        es = f"${r['es']['net']:,.0f}" if "net" in r["es"] else "n/a"
        ev = r["eval"]
        L_.append(f"| {r['id']} | {r['name']} | {a['trades']} | {a['per_week']} | {a['pf']} | {a['net']:,.0f} | {a['usd_month']:,.0f} | "
                  f"{a['max_dd']:,.0f} | {a['win_pct']} | {pa['net']:,.0f} / {pa['pf']} | {pb['net']:,.0f} / {pb['pf']} | "
                  f"{r['placebo_p_side']} / {r['placebo_p_time']} | {r['dsr']} | {nb} | {es} | {ev['p50k']} / {ev['days50k']} | "
                  f"**{r['verdict']}**: {r['why']} |")
    L_ += ["", "H.PERIODS windows (only those with >= 20 order-flow days gate the verdict):", "",
           "| id | " + " | ".join(p["name"] for p in recs[0]["periods"][2:5]) + " |" if recs and recs[0].get("periods") else "",
           "|---|---|---|---|" if recs and recs[0].get("periods") else ""]
    for r in recs:
        if r.get("periods"):
            L_.append(f"| {r['id']} | " + " | ".join(f"{p['days']} d, {p['trades']} tr, ${p['net']:,.0f}, PF {p['pf']}" for p in r["periods"][2:5]) + " |")
    open(path, "w", encoding="utf-8").write("\n".join(L_) + "\n")


def clean(o):
    """JSON-safe: NaN / inf -> None, numpy scalars -> Python."""
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return float(o) if np.isfinite(o) else None
    if isinstance(o, np.integer):
        return int(o)
    return o


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--data", default=L.PRIV)
    ap.add_argument("--placebo", type=int, default=200)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    t0 = time.time()
    H = _harness()
    if a.synthetic:
        tmp = tempfile.mkdtemp(prefix="ofsyn_")
        L.write_synthetic(tmp, "NQ", 60); L.write_synthetic(tmp, "ES", 60)
        days, es = L.load_real("NQ", tmp), L.load_real("ES", tmp)
        tag, title = "synth", "Order-flow lane: SYNTHETIC code test (numbers mean nothing)"
        note = "Fake m1 / fp1 / bk1 files in the export layout, written and read back through the real loaders. Code test only."
    elif a.smoke:
        days, es = L.load_smoke(), []
        tag, title = "smoke", "Order-flow lane: IN-SAMPLE SMOKE on the cloud's 5-minute days (never a verdict)"
        note = ("The cloud's real order-flow days are 5-MINUTE summaries (data/pc_days, 2026-07-23..12-11), already seen by earlier lanes. "
                "Same rules on 5-minute rows (minute windows -> bar counts); book strategies S06-S09 cannot run; no ES. "
                "This proves the code on real flow; it is NOT the pre-registered test and NOT a verdict.")
    else:
        days, es = L.load_real("NQ", a.data), L.load_real("ES", a.data)
        tag, title = "real", "Order-flow lane: the PC's order-flow year (THE pre-registered test)"
        note = f"data/of_private: NQ {len(days)} used days" + (f", ES {len(es)} days" if es else ", ES not recorded") + "."
    if not days:
        print("no order-flow days found in", a.data, "- pull them first: python -X utf8 tools/data_pull_private.py")
        return 2
    ids = [s for s in L.STRATS if not a.only or s in a.only.split(",")]
    recs = []
    for sid in ids:
        r = gauntlet(sid, days, es, a.placebo, H)
        recs.append(r)
        al = r.get("all", {})
        print(f"{sid} {r['name'][:40]:40} tr {al.get('trades', '-'):>4} PF {al.get('pf', '-')} net {al.get('net', '-')} -> {r['verdict']}: {r['why'][:110]}", flush=True)
    out = os.path.join(HERE, "results.json" if tag == "real" else f"results_{tag}.json")
    payload = clean({"lane": "orderflow", "mode": tag, "prereg": PREREG, "variants_total": N_VARIANTS, "days": len(days),
               "first": days[0].date, "last": days[-1].date, "es_days": len(es), "strategies": recs,
                     "status": "FINAL (pre-registered test)" if tag == "real" else "PENDING: the pre-registered test runs on data/of_private"})
    json.dump(payload, open(out, "w"), indent=1, default=str)
    main_out = os.path.join(HERE, "results.json")
    if tag == "smoke" and (not os.path.exists(main_out) or json.load(open(main_out)).get("mode") != "real"):
        json.dump(payload, open(main_out, "w"), indent=1, default=str)     # placeholder until the real run overwrites it
    write_md(os.path.join(HERE, f"RESULT_{tag.upper()}.md"), title, recs, note, len(days), time.time() - t0)
    print(f"wrote {out} ({time.time() - t0:.0f} s); survivors: {[r['id'] for r in recs if r['verdict'] == 'SURVIVOR'] or 0}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
