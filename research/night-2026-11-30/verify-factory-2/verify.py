"""Skeptic re-run of factory-2 fisher_acd_cpr variant 0 (read-only use of the checkout)."""
import json, os, sys, collections, copy
import numpy as np
R = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night"
HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = "/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/night-research/factory-2/specs/fisher_acd_cpr.py"
sys.path.insert(0, os.path.join(R, "tools", "factory")); sys.path.insert(0, R)
import core as K

mod, D = K.load_spec(SPEC)
ctxs = K.contexts("NQ", "5m")
sd = {sp: K.split_dates(ctxs, sp) for sp in ("PICK", "CHECK", "REF")}
out = {}

def run(params, entry_extra=0, stop_extra=0, check=False, m=None, D0=None):
    D2 = dict(D0 or D); D2["entry_slip_ticks"] = D2["entry_slip_ticks"] + entry_extra
    old = K.STOP_SLIP_TICKS; K.STOP_SLIP_TICKS = old + stop_extra
    r = K.run_variant(m or mod, D2, params, ctxs, check_lookahead=check)
    K.STOP_SLIP_TICKS = old
    return r

def summ(tr):
    row = {}
    for sp, ds in sd.items():
        s = K.stats(tr, ds)
        row[sp] = {k: s[k] for k in ("trades", "per_week", "pf", "net", "per_month", "max_dd", "win_pct")}
    return row

def show(lbl, row):
    print(f"{lbl:38s} " + " | ".join(f"{sp} n{row[sp]['trades']} PF {row[sp]['pf']} ${row[sp]['net']:,.0f} (${row[sp]['per_month']:,.0f}/mo DD {row[sp]['max_dd']:,.0f})" for sp in ("PICK","CHECK","REF")))

P0 = {"a": 0.10, "gate": "any"}
base = run(P0, check=True)
print("counts", base["counts"])
out["base"] = summ(base["trades"]); show("base", out["base"])
tr = base["trades"]
# costs
for e, s in ((1, 1), (2, 2), (0, 2)):
    r = run(P0, e, s); out[f"cost+{e}/{s}"] = summ(r["trades"]); show(f"entry+{e} exit+{s} ticks", out[f"cost+{e}/{s}"])
# fixed-qty cost add (qty unchanged): subtract k ticks each side * qty * $0.5
for k in (1, 2):
    t2 = [dict(t, usd=t["usd"] - 2 * k * 0.5 * t["qty"]) for t in tr]
    out[f"fixedqty+{k}"] = summ(t2); show(f"same qty, +{k} tick each side", out[f"fixedqty+{k}"])
# per year / month / long-short / outliers
yr = collections.defaultdict(float); mo = collections.defaultdict(float)
for t in tr: yr[t["date"][:4]] += t["usd"]; mo[t["date"][:7]] += t["usd"]
out["by_year"] = {k: round(v) for k, v in sorted(yr.items())}; print("by year", out["by_year"])
for sp, ds in sd.items():
    s = set(ds); ts = [t for t in tr if t["date"] in s]
    ms = [v for k, v in mo.items() if any(t["date"][:7] == k for t in ts)]
    usd = sorted([t["usd"] for t in ts], reverse=True)
    net = sum(usd)
    lo = [t["usd"] for t in ts if t["dir"] == 1]; sh = [t["usd"] for t in ts if t["dir"] == -1]
    o = {"net": round(net), "top1": round(usd[0]), "top3": round(sum(usd[:3])), "top5": round(sum(usd[:5])),
         "net_minus_top3": round(net - sum(usd[:3])), "net_minus_top5": round(net - sum(usd[:5])),
         "long_n_net": [len(lo), round(sum(lo))], "short_n_net": [len(sh), round(sum(sh))],
         "months_pos": f"{sum(1 for v in ms if v > 0)}/{len(ms)}",
         "kinds": dict(collections.Counter(t["kind"] for t in ts)), "avg_qty": round(np.mean([t["qty"] for t in ts]), 1),
         "avg_risk_pts": round(np.mean([t["risk_pts"] for t in ts]), 1)}
    # t-stat
    a = np.array([t["usd"] for t in ts]); o["t_stat"] = round(float(a.mean() / a.std(ddof=1) * np.sqrt(len(a))), 2)
    out["outliers_" + sp] = o; print(sp, o)
# 2026 months
print("2026 months", {k: round(v) for k, v in sorted(mo.items()) if k >= "2026"})
out["months_2026"] = {k: round(v) for k, v in sorted(mo.items()) if k >= "2026"}
# A neighbourhood (sensitivity only, not a pick)
out["a_grid"] = {}
for a in (0.0, 0.05, 0.08, 0.09, 0.10, 0.11, 0.12, 0.15, 0.20):
    r = run({"a": a, "gate": "any"}); row = summ(r["trades"]); out["a_grid"][a] = row; show(f"a={a}", row)
# no pivot-range gate (to see what the CPR side adds): monkeypatch band to infinite

import types
src = open(SPEC).read().replace("c[i] > hi_b", "True").replace("c[i] < lo_b", "True")
m3 = types.ModuleType("acd_nopivot"); exec(compile(src, "acd_nopivot", "exec"), m3.__dict__)
r = run(P0, m=m3); out["no_pivot_gate"] = summ(r["trades"]); show("a=0.10 no pivot gate", out["no_pivot_gate"])
# entry window shifted / exit at 15:00 (time sensitivity)
for fb in ("15:00", "14:00"):
    r = run(P0, D0=dict(D, flat_by=fb)); row = summ(r["trades"]); out["flat_" + fb] = row; show(f"flat by {fb}", row)
json.dump(out, open(os.path.join(HERE, "verify.json"), "w"), indent=1, default=str)
