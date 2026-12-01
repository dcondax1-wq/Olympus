"""DOL engine: pre-registered pick + PASS rule (DESIGN.md) over lit_results.json + atlas_results.json -> verdict.json + hub.json.
    python -X utf8 research/dol-engine-2026-12-01/verdict.py
"""
import datetime as dt
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
sys.path.insert(0, HERE)
L = json.load(open(os.path.join(HERE, "lit_results.json")))
A = json.load(open(os.path.join(HERE, "atlas_results.json")))
S = json.load(open(os.path.join(HERE, "draw_stats.json")))
import hyb as HY  # noqa: E402

H1, H2, OLD = "Jan-Jun 2026", "Jul-Nov 2026", "2021-25"
LMAP = {H1: "H1", H2: "H2", OLD: "2021-25"}
VS = HY.VARIANTS
BOTS = {"LIT": "LIT (Zlarior)", "EMA": "ATLAS EMA", "MD": "ATLAS MACD", "SR": "ATLAS S/R", "ALL": "ATLAS all 3"}


def holm(ps):
    ks = sorted(ps, key=lambda k: ps[k])
    m, run, out = len(ks), 0.0, {}
    for i, k in enumerate(ks):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = round(run, 4)
    return out


def arow(fam, rn):
    x, xs = A["money_500"][f"{fam} {rn}"], A["money_500_stress"][f"{fam} {rn}"]
    return {"fam": fam, "rn": rn, "pm": {s: x[s]["per_month"] for s in (H1, H2, OLD)}, "net": {s: x[s]["net"] for s in (H1, H2, OLD)},
            "snet": {s: xs[s]["net"] for s in (H1, H2, OLD)}, "pf": {s: x[s]["pf"] for s in (H1, H2, OLD)},
            "dd": {s: x[s]["max_dd"] for s in (H1, H2, OLD)}, "tpw": {s: x[s]["tpw"] for s in (H1, H2, OLD)},
            "tr": {s: x[s]["trades"] for s in (H1, H2, OLD)}, "p": A["p"].get(f"{fam} {rn}", 1.0)}


def lrow(v, rn):
    return {"fam": "LIT", "rn": rn, "pm": {s: v["lit"][LMAP[s]]["per_month"] for s in (H1, H2, OLD)},
            "net": {s: v["lit"][LMAP[s]]["net"] for s in (H1, H2, OLD)}, "snet": {s: v["stress"][LMAP[s]]["net"] for s in (H1, H2, OLD)},
            "pf": {s: v["lit"][LMAP[s]]["pf"] for s in (H1, H2, OLD)}, "dd": {s: v["lit"][LMAP[s]]["dd"] for s in (H1, H2, OLD)},
            "tpw": {s: v["lit"][LMAP[s]]["tpw"] for s in (H1, H2, OLD)}, "tr": {s: v["lit"][LMAP[s]]["n"] for s in (H1, H2, OLD)},
            "p": v.get("p", 1.0), "eval": {s: v["eval"][s] for s in ("H1", "H2")}}


base = {f: arow(f, "live") for f in ("EMA", "MD", "SR", "ALL")}
base["LIT"] = lrow(L["baseline"], "live")
rows = {}
for fam in ("EMA", "MD", "SR", "ALL"):
    for rn in VS:
        rows[f"{fam} {rn}"] = arow(fam, rn)
for rn in VS:
    rows[f"LIT {rn}"] = lrow(L["variants"][rn], rn)
HP = holm({k: r["p"] for k, r in rows.items()})
A25 = A.get("atlas_25k", {})
B25 = A25.get("ATLAS live")
picks = {}
for fam in BOTS:
    c = [(r["net"][H1], k) for k, r in rows.items() if r["fam"] == fam and r["net"][H1] > base[fam]["net"][H1]]
    picks[fam] = max(c)[1] if c else None
for k, r in rows.items():
    b = base[r["fam"]]
    why = []
    for s in (H1, H2):
        if r["net"][s] <= b["net"][s]:
            why.append(f"{s} ${r['pm'][s]:,}/mo vs live ${b['pm'][s]:,}")
        if r["snet"][s] <= b["snet"][s]:
            why.append(f"stress {s}")
    if r["fam"] != "LIT" and r["net"][OLD] < b["net"][OLD]:
        why.append(f"2021-25 ${r['pm'][OLD]:,}/mo vs ${b['pm'][OLD]:,}")
    if r["tr"] != b["tr"]:
        why.append(f"trades {r['tr']} vs {b['tr']}")
    a = A25.get(k) if r["fam"] != "LIT" else None
    if a and B25:
        for s in (H1, H2):
            if a[s]["p10"] < B25[s]["p10"] - 2:
                why.append(f"25K 2-wk pass {s} {a[s]['p10']} vs {B25[s]['p10']}")
            if a[s]["dead10"] > B25[s]["dead10"] + 2:
                why.append(f"25K fail+stuck {s} {a[s]['dead10']} vs {B25[s]['dead10']}")
    if r["fam"] == "LIT":
        for s in ("H1", "H2"):
            if r["eval"][s]["net"] <= b["eval"][s]["net"]:
                why.append(f"50K eval {s} ${r['eval'][s]['net']:,} vs ${b['eval'][s]['net']:,}")
            if r["eval"][s]["f10"] > b["eval"][s]["f10"]:
                why.append(f"50K fail {s}")
    gates = not why
    r["holm"] = HP[k]
    if HP[k] >= 0.05:
        why.append(f"Holm p {HP[k]}")
    r["pick"] = picks[r["fam"]] == k
    r["verdict"] = ("PASS" if gates and HP[k] < 0.05 else "WATCH" if gates else "NO") if r["pick"] else \
        ("NO (not the Jan-Jun pick)" if gates else "NO")
    r["why"] = why
json.dump({"picks": picks, "holm": HP, "base": base, "rows": rows}, open(os.path.join(HERE, "verdict.json"), "w"), indent=1)


# ---------------------------------------------------------------------------------------------------- hub.json
def pass_rate(fam, key):
    if fam == "LIT":
        r = rows.get(key) or {}
        ev = r.get("eval") or (L["baseline"]["eval"] if key == "LIT live" else None)
        return [ev["H1"]["p10"], ev["H2"]["p10"]] if ev else None
    a = A25.get("ATLAS live" if key.endswith(" live") else key)
    return [a[H1]["p10"], a[H2]["p10"]] if a else None


def vrow(k, r, name):
    return {"id": k.replace(" ", "_"), "name": name, "bot": BOTS[r["fam"]], "plain": HY.PLAIN.get(r["rn"], "today's exit (live)"),
            "h1_pm": r["pm"][H1], "h2_pm": r["pm"][H2], "y5_pm": r["pm"][OLD], "pf": r["pf"][H1], "pf_h2": r["pf"][H2],
            "dd": r["dd"][H1], "dd_h2": r["dd"][H2], "tpw": r["tpw"][H1], "pass_25k": pass_rate(r["fam"], k),
            "pass_account": "Builder 50K (LIT, 2-week pass % H1/H2)" if r["fam"] == "LIT" else "Builder 25K ATLAS (2-week pass % H1/H2)",
            "verdict": r.get("verdict", "LIVE"), "holm_p": r.get("holm")}


variants = [vrow(f"{f} live", base[f], "Today (live)") for f in BOTS]
variants += [vrow(k, r, r["rn"]) for k, r in rows.items()]
lvb = {}
for f in BOTS:
    fam_rows = [(r["net"][H1], k) for k, r in rows.items() if r["fam"] == f]
    bk = max(fam_rows)[1]
    lvb[BOTS[f]] = {"live": {s: base[f]["pm"][s] for s in (H1, H2, OLD)}, "best_jan_jun": bk.split(" ", 1)[1],
                    "best": {s: rows[bk]["pm"][s] for s in (H1, H2, OLD)}, "verdict": rows[bk]["verdict"],
                    "pass_rate_live": pass_rate(f, f"{f} live"), "pass_rate_best": pass_rate(f, bk)}

from engine import dol_map as DM  # noqa: E402
import draws as DW  # noqa: E402
M = DW.dmap()
n = len(M.t)
m = M.at(n)
Sm = DW.build_samples()
mdl = DM.walk_forward(Sm["X"], Sm["y"], Sm["rt"], [DM.month_key(int(M.tc[-1]) + 86400 * 2)])
mdl = list(mdl.values())[0]
risk = 2.0 * m["atr"]
DM.draw_probs(m, risk, mdl)
un = sorted((x for x in m["pools"] if not x["swept"]), key=lambda x: x["dist_pts"])
up = [x for x in un if x["side"] > 0][:12]
dn = [x for x in un if x["side"] < 0][:12]
bd = DM.best_draw(m, risk, min_r=0.5, max_r=10)
import pandas as pd  # noqa: E402
asof = pd.Timestamp(int(m["asof"]), unit="s", tz="UTC").tz_convert("America/New_York")
# how much the structure features add over distance alone: fit on rows resolved before 2026, score 2026 rows
cut = DM.month_start("2026-01")
tr, te = Sm["rt"] < cut, Sm["rt"] >= cut
yte = Sm["y"][te].astype(float)
full = DM.DrawModel.fit(Sm["X"][tr], Sm["y"][tr]).predict(Sm["X"][te])
dist = DM.DrawModel.fit(Sm["X"][tr][:, :3], Sm["y"][tr]).predict(Sm["X"][te][:, :3])
S["auc_2026_full"], S["auc_2026_distance_only"] = round(DW.auc(yte, full), 4), round(DW.auc(yte, dist), 4)
S["brier_2026_full"] = round(float(((full - yte) ** 2).mean()), 4)
S["brier_2026_distance_only"] = round(float(((dist - yte) ** 2).mean()), 4)
print("2026 AUC full / distance only", S["auc_2026_full"], S["auc_2026_distance_only"], "Brier", S["brier_2026_full"], S["brier_2026_distance_only"])
latest = {"asof": asof.strftime("%Y-%m-%d %H:%M ET"), "price": round(m["price"], 2), "atr_5m": round(m["atr"], 2),
          "risk_used_pts": round(risk, 2), "htf": m["htf"],
          "prob_means": "chance the level is touched before a 2 x ATR move the other way and before 16:00 ET",
          "market_wants_rule": "pool with the highest prob x distance (in 2 x ATR units)",
          "market_wants": ({"type": bd["kind"], "side": "above" if bd["side"] > 0 else "below", "price": round(bd["level"], 2),
                            "prob": round(bd["prob"], 3)} if bd else None),
          "pools": [{"type": x["kind"], "side": "above" if x["side"] > 0 else "below", "price": round(x["level"], 2),
                     "dist_pts": round(x["dist_pts"], 2), "prob": round(x["prob"], 3), "tier": x["tier"], "clear": x["clear"],
                     "htf_aligned": x["htf_align"] > 0} for x in dn[::-1] + up]}
keep = ("type", "hit_rate", "pred", "avg_R", "n")
hub = {"v": 1, "asof": dt.datetime.now().isoformat(timespec="seconds"), "data_last_bar": latest["asof"],
       "verdict": "NO: 0 of 60 hybrid exits beat today's exits on both 2026 halves" if not any(
           r["verdict"] in ("PASS", "WATCH") for r in rows.values()) else "see variants",
       "variants": variants, "live_vs_best": lvb,
       "model": {k: S[k] for k in ("auc", "brier", "brier_base", "base_rate", "first_model", "oos_rows")} | {
           k: S[k] for k in ("auc_2026_full", "auc_2026_distance_only", "brier_2026_full", "brier_2026_distance_only")} | {
           "calibration": S["calibration"]},
       "draw_stats": {"by_pool_type": [{k: r[k] for k in keep} for r in S["by_pool_type"]],
                      "by_clear": [{k: r[k] for k in keep} for r in S["by_clear"]],
                      "by_tier": [{k: r[k] for k in keep} for r in S["by_tier"]]},
       "latest_map": latest}
fp = os.path.join(HERE, "hub.json")
json.dump(hub, open(fp, "w"), separators=(",", ":"))
print("hub.json", os.path.getsize(fp), "bytes")
print("picks", picks)
for k, r in rows.items():
    a = A25.get(k)
    e = f" | 25K 2wk {a[H1]['p10']}/{a[H2]['p10']} dead {a[H1]['dead10']}/{a[H2]['dead10']}" if a else ""
    if r["fam"] == "LIT":
        e = f" | 50K eval ${r['eval']['H1']['net']:,}/{r['eval']['H2']['net']:,} pass {r['eval']['H1']['p10']}/{r['eval']['H2']['p10']}"
    b = base[r["fam"]]
    print(f"{k:13s} {r['pm'][H1]:>6,} ({b['pm'][H1]:,}) {r['pm'][H2]:>6,} ({b['pm'][H2]:,}) {r['pm'][OLD]:>6,} ({b['pm'][OLD]:,}) "
          f"PF {r['pf'][H1]}/{r['pf'][H2]} DD {r['dd'][H1]}/{r['dd'][H2]} p {r['p']} holm {r['holm']} {r['verdict']}{e}")
if B25:
    print("25K live", {s: (B25[s]["p10"], B25[s]["dead10"], B25[s]["fund_paid_share_3m"]) for s in B25})
print("LIT live eval", {s: (L["baseline"]["eval"][s]["net"], L["baseline"]["eval"][s]["p10"], L["baseline"]["eval"][s]["f10"]) for s in ("H1", "H2")})
print("min raw p", min(r["p"] for r in rows.values()), "min holm", min(HP.values()))
print("verdicts", {k: r["verdict"] for k, r in rows.items() if r["verdict"] != "NO"})
print("latest", json.dumps({k: latest[k] for k in ("asof", "price", "htf", "market_wants")}))
