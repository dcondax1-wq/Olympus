"""Atomic Edge round 2 assembly: NEMESIS (stress) + MORPHEUS (regimes) + ORACLE (calibrated P), one ledger, BH within the round
and across both rounds, the verdicts, the public file and the registry rows.

    python -X utf8 research/atomic/nemesis.py        # ~8 min: LIT + ATLAS stress, neighbourhoods (writes nemesis_results.json)
    python -X utf8 research/atomic/round2.py         # ~3 min: regimes, oracle, BH, round2_results.json, public nemesis.json
RESEARCH ONLY.
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research"))
from atomic import atomic as A  # noqa: E402
from atomic import morpheus as MO  # noqa: E402
from atomic import oracle as OR  # noqa: E402

NEM = os.path.join(HERE, "nemesis_results.json")
OUT = os.path.join(HERE, "round2_results.json")
R1 = os.path.join(HERE, "results.json")
REG = os.path.join(HERE, "atomic_registry.json")
PUB = os.path.join(ROOT, "tools", "web_public", "omega", "data", "nemesis.json")
PERIODS = ("2021-25", "2026H1", "2026H2")
PLABEL = {"2021-25": "2021-25", "2026H1": "2026 Jan-Jun", "2026H2": "2026 Jul-Dec"}
MDE_R = 0.10                      # round 1's smallest effect worth trading, in R (PREREG mde_r)


def jf(x, nd=2):
    if x is None:
        return None
    x = float(x)
    return None if not math.isfinite(x) else round(x, nd)


def usd(x):
    return "n/a" if x is None else ("-$" if x < 0 else "$") + f"{abs(x):,.0f}"


def scen_rows(B):
    rows = []
    order = ["base", "slip+1", "slip+2", "delay1", "delay2", "comm x1.5"]
    sc = B["scenarios"]
    names = [k for k in order if k in sc] + [k for k in sc if k not in order]
    for nm in names:
        for p in PERIODS:
            m = sc[nm][p]
            rows.append({"name": nm, "period": p, **{k: m[k] for k in ("net_usd", "pf", "max_dd_usd", "per_month_usd", "trades_wk", "n")}})
    for nm, q in B["missed"].items():
        for i, pc in enumerate(("p5", "p50", "p95")):
            for p in PERIODS:
                m = q[p]
                rows.append({"name": f"{nm} {pc}", "period": p, **{k: m[k][i] for k in ("net_usd", "pf", "max_dd_usd", "per_month_usd", "trades_wk", "n")}})
    return rows


def plateau_text(bot, B, extra=()):
    c = B["cloud"]
    nb = B["neighbourhood"]
    live = nb[0]
    worst = {}
    for p in ("2026H1", "2026H2"):
        lv = live[p]["net_usd"]
        drops = sorted(((v[p]["net_usd"] - lv, v["variant"]) for v in nb[1:]), key=lambda x: x[0])[:2]
        worst[p] = drops
    s = (f"{len(nb) - 1} one-at-a-time changes (-20/-10/+10/+20%) and {B['n_cloud']} random joint changes. "
         f"Joint changes still making money: {c['2026H1']['share_profitable']:.0%} in 2026 Jan-Jun, "
         f"{c['2026H2']['share_profitable']:.0%} in Jul-Dec, {c['2021-25']['share_profitable']:.0%} in 2021-25. "
         f"The live setting beats {c['2026H2']['live_pct']:.0f}% of its neighbours in Jul-Dec "
         f"(neighbours' median {usd(c['2026H2']['p50'])} vs live {usd(c['2026H2']['live'])}). "
         f"Most sensitive in Jul-Dec: {worst['2026H2'][0][1]} ({usd(worst['2026H2'][0][0])}), {worst['2026H2'][1][1]} ({usd(worst['2026H2'][1][0])}).")
    return s + "".join(" " + e for e in extra)


def main():
    t0 = time.time()
    nem = json.load(open(NEM, encoding="utf-8"))
    L = A.Ledger()
    for b in ("LIT", "ATLAS"):
        L.tried(nem[b]["n_variants"] + nem[b]["n_cloud"] + 2)          # neighbourhood + cloud + 2 delays
    for b in ("ATLAS_SR", "ATLAS_MD"):
        if b in nem:
            L.tried(len(nem[b]["neighbourhood"]))
    mo = MO.run(L, nem)
    print(f"morpheus {time.time() - t0:.0f}s", flush=True)
    orc, rows = OR.run(L)
    orc_sens, _ = OR.run(None, rows=rows, lam=10.0)
    print(f"oracle {time.time() - t0:.0f}s", flush=True)
    tests = L.finish()
    r1 = json.load(open(R1, encoding="utf-8"))["tests"]
    allp = [np.nan if t.get("p") is None else t["p"] for t in r1] + [np.nan if t.get("p") is None else t["p"] for t in tests]
    qa = A.bh(allp)[len(r1):]
    for t, q in zip(tests, qa):
        t["q_bh_all_rounds"] = None if np.isnan(q) else float(q)
    # regime verdicts: discovery 2026 Jan-Jun, check Jul-Dec, 2021-25 same sign; q across both rounds
    risk = {}
    for b in ("LIT", "ATLAS"):
        T = nem[b]["trades"]
        rr = [abs(t["usd"] / t["r"]) for t in T if t.get("r") and abs(t["r"]) > 0.05]
        risk[b] = float(np.median(rr))
    regv = []
    for b in ("LIT", "ATLAS"):
        for name in sorted({t["test"].split(".", 2)[2] for t in tests if t["exp"] == "MORPHEUS" and t["test"].startswith(f"MORPHEUS.{b}.")}):
            R = {t["period"]: {**t, "q_bh": t["q_bh_all_rounds"]} for t in tests if t["test"] == f"MORPHEUS.{b}.{name}"}
            v = A.verdict({A.DISC: R["2026H1"], A.CHECK: R["2026H2"], A.LONG: R["2021-25"]}, MDE_R * risk[b])
            regv.append({"bot": b, "contrast": name, "verdict": v, "mde_usd": jf(MDE_R * risk[b], 0),
                         **{p: {"n_in": R[p].get("n_t"), "n_out": R[p].get("n_c"), "usd_per_trade": jf(R[p].get("effect"), 0),
                                "lo": jf(R[p].get("lo"), 0), "hi": jf(R[p].get("hi"), 0), "p": jf(R[p].get("p"), 4),
                                "q_all": jf(R[p].get("q_bh_all_rounds"), 4)} for p in PERIODS}})
    ev = orc.get("eval", {})
    o_ok = bool(ev) and (ev.get("2026H2", {}).get("logloss_gain", {}).get("effect") or 0) > 0 and \
        (ev["2026H2"]["logloss_gain"].get("p") or 1) <= 0.10
    orc["verdict"] = "VALIDATED" if o_ok else "INCONCLUSIVE"
    res = {"v": 1, "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "configs_tried": L.configs, "n_tests": len(tests),
           "n_tests_all_rounds": int(np.sum(~np.isnan(np.array(allp, float)))), "risk_median_usd": {k: jf(v, 0) for k, v in risk.items()},
           "nemesis": {b: {k: v for k, v in nem[b].items() if k != "trades"} for b in ("LIT", "ATLAS")},
           "nemesis_members": {b: nem[b] for b in ("ATLAS_SR", "ATLAS_MD") if b in nem},
           "morpheus": {k: v for k, v in mo.items() if k != "tests"}, "regime_verdicts": regv,
           "oracle": orc, "oracle_sensitivity_lam10": orc_sens, "tests": tests, "runtime_s": round(time.time() - t0, 1)}
    json.dump(res, open(OUT, "w", encoding="utf-8"), separators=(",", ":"))
    public(res, nem)
    registry(res)
    md_tables(res, nem)
    print(f"done {time.time() - t0:.0f}s: {L.configs} configs, {len(tests)} tests", flush=True)
    return res


VERDICT = {   # plain English, written after reading the numbers (ROUND2.md has the full story)
    "LIT": ("Robust to costs and missed fills in 2026, fragile in time and in two parameters. 2026 Jan-Jun {h1} and Jul-Dec {h2} "
            "at base; +2 ticks a side still {h1s2} / {h2s2}; 20% of fills missed still {h1m20} / {h2m20} (median). Entering 2 bars "
            "late cuts Jul-Dec to {h2d2}. 2021-25 is flat at real costs ({lg}). The setting sits near the top of its neighbourhood "
            "(displacement 0.8 is a peak, a breakeven below 1R a cliff), so expect less live than the backtest."),
    "ATLAS": ("Robust on everything tested. 2026 Jan-Jun {h1} and Jul-Dec {h2} at base; +2 ticks a side {h1s2} / {h2s2}; 20% "
              "missed {h1m20} / {h2m20} (median); 2 bars late {h1d2} / {h2d2} (replica); 2021-25 {lg} at base, about flat at "
              "+2 ticks ({lgs2}). Every joint change of the exits still made money in both 2026 halves. The thin edge is "
              "2021-25, where costs decide it."),
}


def bot_verdict(b, B):
    sc, mi = B["scenarios"], B["missed"]
    d2 = "delay2" if "delay2" in sc else "delay2 (replica)"
    f = {"h1": usd(sc["base"]["2026H1"]["net_usd"]), "h2": usd(sc["base"]["2026H2"]["net_usd"]),
         "h1s2": usd(sc["slip+2"]["2026H1"]["net_usd"]), "h2s2": usd(sc["slip+2"]["2026H2"]["net_usd"]),
         "h1m20": usd(mi["miss20"]["2026H1"]["net_usd"][1]), "h2m20": usd(mi["miss20"]["2026H2"]["net_usd"][1]),
         "h1d2": usd(sc[d2]["2026H1"]["net_usd"]), "h2d2": usd(sc[d2]["2026H2"]["net_usd"]),
         "lg": usd(sc["base"]["2021-25"]["net_usd"]), "lgs2": usd(sc["slip+2"]["2021-25"]["net_usd"])}
    return VERDICT[b].format(**f)


def public(res, nem):
    bots = []
    for b in ("LIT", "ATLAS"):
        B = nem[b]
        extra = []
        if b == "ATLAS":
            extra.append("The joint cloud varies the exits (target distance, breakeven, 15-minute check); each member's entry "
                         "settings were varied through its own generator.")
            for mk in ("ATLAS_SR", "ATLAS_MD"):
                if mk in nem:
                    nb = nem[mk]["neighbourhood"]
                    h2 = [v["2026H2"]["net_usd"] for v in nb[1:]]
                    extra.append(f"Member {mk.split('_')[1]} entries, {len(nb) - 1} changes: Jul-Dec net {usd(min(h2))} to {usd(max(h2))} "
                                 f"(live {usd(nb[0]['2026H2']['net_usd'])}), {sum(x > 0 for x in h2)}/{len(h2)} positive.")
        bots.append({"bot": b, "scenarios": scen_rows(B), "plateau": plateau_text(b, B, extra), "verdict": bot_verdict(b, B),
                     "neighbourhood": [{"variant": v["variant"], **{p: v[p]["net_usd"] for p in PERIODS}} for v in B["neighbourhood"]],
                     "cloud": B["cloud"],
                     "overfit": {"pbo_2026": B["pbo_cloud_2026"]["pbo"], "pbo_all": B["pbo_cloud_all"]["pbo"],
                                 "dsr_2026": B["dsr_2026"]["neighbourhood_default_var"]["dsr"], "dsr_2026_n1000": B["dsr_2026"]["n1000"]["dsr"],
                                 "dsr_all": B["dsr_all"]["neighbourhood_default_var"]["dsr"]}})
    mo = res["morpheus"]
    regimes = [{"bot": r["bot"], "contrast": r["contrast"], "verdict": r["verdict"],
                **{p: {"usd_per_trade": r[p]["usd_per_trade"], "n_in": r[p]["n_in"], "n_out": r[p]["n_out"], "q_all": r[p]["q_all"]}
                   for p in PERIODS}} for r in res["regime_verdicts"]]
    o = res["oracle"]
    ev = o.get("eval", {})
    pub = {"v": 1, "built": res["built"],
           "rule": ("Stress tests of the two live bots on futures data (NQ1! 5m + 1m), costs in ($1.90 a micro round trip + the "
                    "backtest's 1 tick), 2021-25 / 2026 Jan-Jun / 2026 Jul-Dec. Slippage and commission restated per trade; late "
                    "entries re-simulated; missed fills = 200 seeded random drops (5/50/95 pct, each metric its own pct). "
                    "Research only, nothing live changed."),
           "bots": bots,
           "regimes": regimes,
           "regime_fit": {"hmm_states": mo["fit"]["K"], "state_range_pct": mo["fit"]["state_mean_range_pct"],
                          "stay": {p: mo["stability"][p]["hmm"]["stay"] for p in PERIODS},
                          "vol_tercile_stay": {p: mo["stability"][p]["vol_tercile"]["stay"] for p in PERIODS}},
           "oracle": {"verdict": o["verdict"], "features": o.get("chosen"), "base_rate": o.get("base_rate_disc"),
                      **{p: {k: ev.get(p, {}).get(k) for k in ("n", "brier_model", "brier_base", "logloss_model", "logloss_base")}
                         for p in PERIODS}}}
    s = json.dumps(pub, separators=(",", ":"))
    assert len(s.encode()) < 40_000, f"nemesis.json {len(s)} bytes > 40 KB"
    for bad in ("BLITZ", "Zlarior", "MFFU", "@"):
        assert bad not in s, bad
    assert not re.search(r"\d{7,}", s.replace(res["built"], "")), "a long number (an id?) in the public file"
    os.makedirs(os.path.dirname(PUB), exist_ok=True)
    open(PUB, "w", encoding="utf-8").write(s)
    print(f"public {len(s)} bytes", flush=True)


def registry(res):
    reg = json.load(open(REG, encoding="utf-8"))
    rows = []
    for b in ("LIT", "ATLAS"):
        B = res["nemesis"][b]
        rows.append({"id": f"NEMESIS.{b}", "component": f"{b} stress test (costs, late entries, missed fills, parameter neighbourhood)",
                     "verdict": "ROBUST-2026" if B["cloud"]["2026H2"]["share_profitable"] >= 0.9 else "FRAGILE",
                     "base_net_usd": {p: B["scenarios"]["base"][p]["net_usd"] for p in PERIODS},
                     "slip2_net_usd": {p: B["scenarios"]["slip+2"][p]["net_usd"] for p in PERIODS},
                     "cloud_share_profitable": {p: B["cloud"][p]["share_profitable"] for p in PERIODS},
                     "pbo_cloud": {"2026": B["pbo_cloud_2026"]["pbo"], "all": B["pbo_cloud_all"]["pbo"]},
                     "dsr_2026": B["dsr_2026"]["neighbourhood_default_var"]["dsr"]})
    for r in res["regime_verdicts"]:
        rows.append({"id": f"MORPHEUS.{r['bot']}.{r['contrast']}", "component": f"{r['bot']} by regime: {r['contrast']}",
                     "verdict": r["verdict"], **{p: r[p] for p in PERIODS}})
    o = res["oracle"]
    rows.append({"id": "ORACLE", "component": "Calibrated P(target before stop) for LIT setups", "verdict": o["verdict"],
                 "features": o.get("chosen"), "eval": {p: {k: v for k, v in e.items() if k != "reliability"} for p, e in o.get("eval", {}).items()}})
    reg["round2"] = {"built": res["built"], "configs_tried": res["configs_tried"], "n_tests": res["n_tests"],
                     "n_tests_all_rounds": res["n_tests_all_rounds"], "rows": rows}
    json.dump(reg, open(REG, "w", encoding="utf-8"), indent=1)


MD_PATH = os.path.join(HERE, "ROUND2.md")
BEGIN = "<!-- AUTO:BEGIN (research/atomic/round2.py writes everything below; edit above) -->"
END = "<!-- AUTO:END -->"


def _n(x, nd=0):
    return "-" if x is None else (f"{x:,.{nd}f}")


def md_tables(res, nem):
    L = []
    w = L.append
    w("## A. NEMESIS: every scenario (net $ at the real $1.90 commission + the backtest's own 1 tick)\n")
    for b in ("LIT", "ATLAS"):
        B = nem[b]
        size = "LIT's standard backtest size ($800 risk up to a 20-pt stop, weekly-stop multiplier)" if b == "LIT" else "a fixed $250 a trade"
        w(f"### {b} ({size})\n")
        w("| scenario | period | trades | net $ | PF | max DD $ | $/month | trades/wk |")
        w("|---|---|---:|---:|---:|---:|---:|---:|")
        for r in scen_rows(B):
            w(f"| {r['name']} | {PLABEL[r['period']]} | {_n(r['n'])} | {_n(r['net_usd'])} | {_n(r['pf'], 2)} | {_n(r['max_dd_usd'])} | "
              f"{_n(r['per_month_usd'])} | {_n(r['trades_wk'], 2)} |")
        w("")
        if b == "ATLAS":
            w("Replica agreement (the replay re-walks each stored entry / stop / target on the kit 5m bars):\n")
            w("| period | book trades | replayed | same exit kind | corr of $ |")
            w("|---|---:|---:|---:|---:|")
            for p in PERIODS:
                a = B["replica_agreement"][p]
                w(f"| {PLABEL[p]} | {a['n_book']} | {a['n_replica']} | {a['same_exit_kind']} | {a['corr_usd']} |")
            w("")
        w(f"Parameter neighbourhood ({b}), net $ per period:\n")
        w("| variant | 2021-25 | 2026 Jan-Jun | 2026 Jul-Dec |")
        w("|---|---:|---:|---:|")
        for v in B["neighbourhood"]:
            w(f"| {v['variant']} | {_n(v['2021-25']['net_usd'])} | {_n(v['2026H1']['net_usd'])} | {_n(v['2026H2']['net_usd'])} |")
        w("")
        c = B["cloud"]
        w(f"Random joint changes ({B['n_cloud']} configs, every parameter x U(0.8, 1.2) at once):\n")
        w("| period | share profitable | p5 $ | median $ | p95 $ | live $ | live percentile |")
        w("|---|---:|---:|---:|---:|---:|---:|")
        for p in PERIODS:
            w(f"| {PLABEL[p]} | {c[p]['share_profitable']:.1%} | {_n(c[p]['p5'])} | {_n(c[p]['p50'])} | {_n(c[p]['p95'])} | {_n(c[p]['live'])} | {c[p]['live_pct']} |")
        w("")
        w("Overfitting statistics (CSCV PBO: Bailey, Borwein, Lopez de Prado & Zhu 2017; DSR: Bailey & Lopez de Prado 2014):\n")
        w("| set | span | PBO | IS-best median OOS rank | IS-best loses OOS |")
        w("|---|---|---:|---:|---:|")
        for nm, k in (("one-at-a-time", "pbo"), ("joint cloud", "pbo_cloud")):
            for sp, kk in (("2021-11..2026-12", "_all"), ("2026 only", "_2026")):
                q = B[k + kk]
                w(f"| {nm} (N={q.get('N')}) | {sp} (S={q.get('S')}) | {q.get('pbo')} | {q.get('median_oos_rank_of_is_best')} | {q.get('share_is_best_loses_oos')} |")
        w("")
        w("| DSR on the live daily P&L | annual SR | N variants | DSR (var 1/T) | DSR (neighbourhood var) | DSR if N = 1000 |")
        w("|---|---:|---:|---:|---:|---:|")
        for sp, k in (("2021-11..2026-12", "dsr_all"), ("2026 only", "dsr_2026")):
            d = B[k]
            w(f"| {sp} | {d['neighbourhood_default_var']['sr_annual']} | {d['neighbourhood_default_var']['n_variants']} | "
              f"{d['neighbourhood_default_var']['dsr']} | {d['neighbourhood_empirical_var']['dsr']} | {d['n1000']['dsr']} |")
        w("")
    for mk in ("ATLAS_SR", "ATLAS_MD"):
        if mk not in nem:
            continue
        M = nem[mk]
        w(f"### ATLAS member {M['member']}: entry-side neighbourhood (its own generator, $250 a trade, data to {M['data_last_day']})\n")
        rp = M["neighbourhood"][0].get("repro")
        if rp:
            w(f"Live variant reproduces the stored rows: {rp['matched']} of {rp['stored']} matched (to 2026-10-16).\n")
        w("| variant | 2021-25 | 2026 Jan-Jun | 2026 Jul-Dec |")
        w("|---|---:|---:|---:|")
        for v in M["neighbourhood"]:
            w(f"| {v['variant']} | {_n(v['2021-25']['net_usd'])} | {_n(v['2026H1']['net_usd'])} | {_n(v['2026H2']['net_usd'])} |")
        w(f"\n{M['note']}\n")
    mo = res["morpheus"]
    w("## B. MORPHEUS: regimes\n")
    f = mo["fit"]
    w(f"HMM fitted on {f['n_fit_days']} days of 2026 Jan-Jun: BIC {f['bic']} -> {f['K']} states; mean day range {f['state_mean_range_pct']} % "
      f"of price, mean day return {f['state_mean_ret_pct']} %; fitted transition matrix {f['A_fit']}.\n")
    w("| period | label | stay same next day | mean run (days) | share of days per state |")
    w("|---|---|---:|---:|---|")
    for p in PERIODS:
        for k in ("vol_tercile", "trend_tercile", "hmm"):
            t = mo["stability"][p][k]
            w(f"| {PLABEL[p]} | {k} | {t['stay']} | {t['mean_run_days']} | {t['share']} |")
    w("")
    w("Tests (difference in mean $ per trade, regime vs the rest; day-block bootstrap; q = BH across both rounds):\n")
    w("| bot | contrast | verdict | 2021-25 $ (n in/out, p, q) | 2026 Jan-Jun | 2026 Jul-Dec |")
    w("|---|---|---|---|---|---|")
    for r in res["regime_verdicts"]:
        cell = lambda x: f"{_n(x['usd_per_trade'])} ({x['n_in']}/{x['n_out']}, p {x['p']}, q {x['q_all']})"
        w(f"| {r['bot']} | {r['contrast']} | {r['verdict']} | {cell(r['2021-25'])} | {cell(r['2026H1'])} | {cell(r['2026H2'])} |")
    w("")
    for b in ("LIT", "ATLAS"):
        w(f"{b}: mean $ per trade by volatility tercile (v0 low .. v2 high) x trend tercile (t0 weak .. t2 strong), n in brackets:\n")
        w("| period | " + " | ".join(f"v{a}t{c}" for a in range(3) for c in range(3)) + " |")
        w("|---|" + "---:|" * 9)
        for p in PERIODS:
            g = mo["bots"][b][p]["grid"]
            w(f"| {PLABEL[p]} | " + " | ".join(f"{_n(g[f'v{a}t{c}']['mean_usd'])} ({g[f'v{a}t{c}']['n']})" for a in range(3) for c in range(3)) + " |")
        w("")
    o = res["oracle"]
    w("## C. ORACLE: P(target before stop) for LIT setups\n")
    w(f"Rows (setups that end at the target or the stop, no breakeven / 15-min check): {o['n']}. Jan-Jun base rate {o['base_rate_disc']}. "
      f"Forward selection on Jan-Jun (blocked 5-fold CV log loss, base {o['cv_logloss_base']}): {o['path']} -> features {o['chosen']}, "
      f"standardised coefficients {o.get('coef_std')}; {o['configs_tried']} feature sets tried. Verdict: {o['verdict']}.\n")
    for lab, oo in (("pre-registered (ridge 0.01)", o), ("post-hoc sensitivity (ridge 10)", res["oracle_sensitivity_lam10"])):
        w(f"{lab}:\n")
        w("| period | n | base rate | Brier model | Brier base | Brier skill | log loss model | log loss base | gain (nats, CI, p) |")
        w("|---|---:|---:|---:|---:|---:|---:|---:|---|")
        for p in ("2026H1", "2026H2", "2021-25"):
            e = oo.get("eval", {}).get(p)
            if not e:
                continue
            g = e["logloss_gain"]
            w(f"| {PLABEL[p]} | {e['n']} | {e['base_rate']} | {e['brier_model']} | {e['brier_base']} | {e['brier_skill']} | {e['logloss_model']} | "
              f"{e['logloss_base']} | {g['effect']} [{g['lo']}, {g['hi']}], p {g['p']} |")
        w("")
    w("Reliability (pre-registered model; quantile bins of the forecast):\n")
    w("| period | bin | n | mean forecast | observed |")
    w("|---|---|---:|---:|---:|")
    for p in ("2026H1", "2026H2", "2021-25"):
        for bn in o.get("eval", {}).get(p, {}).get("reliability", []):
            w(f"| {PLABEL[p]} | {bn['p_lo']}-{bn['p_hi']} | {bn['n']} | {bn['pred']} | {bn['obs']} |")
    w("")
    w(f"## D. Test ledger ({res['n_tests']} round-2 tests; BH within round 2 and across both rounds = {res['n_tests_all_rounds']} p-values; "
      f"{res['configs_tried']} configurations evaluated in round 2)\n")
    w("| test | period | unit | effect | 95% CI | p | q (round 2) | q (both rounds) |")
    w("|---|---|---|---:|---|---:|---:|---:|")
    for t in res["tests"]:
        w(f"| {t['test']} | {PLABEL.get(t['period'], t['period'])} | {t['unit']} | {_n(t.get('effect'), 3)} | [{_n(t.get('lo'), 3)}, {_n(t.get('hi'), 3)}] | "
          f"{_n(t.get('p'), 4)} | {_n(t.get('q_bh'), 3)} | {_n(t.get('q_bh_all_rounds'), 3)} |")
    w("")
    txt = open(MD_PATH, encoding="utf-8").read() if os.path.exists(MD_PATH) else BEGIN + "\n" + END + "\n"
    head = txt.split(BEGIN)[0]
    open(MD_PATH, "w", encoding="utf-8").write(head + BEGIN + "\n\n" + "\n".join(L) + "\n" + END + "\n")


if __name__ == "__main__":
    main()
