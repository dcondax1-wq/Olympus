"""AEGIS fleet report: research/aegis/fleet/results*_pc.json (round 2: the PC's real start state) -> tables.md + the site file
tools/web_public/aegis/data/fleet.json (the night-12-10 JSON contract, lane "fleet", rendered by aegis/research.js). Applies the
decision rules of PREREG.md exactly as written (no tuning). Round-1 files (estimated start state) are read only to show what changed.

    python -X utf8 research/aegis/fleet/report.py
"""
from __future__ import annotations

import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
RES = os.path.join(HERE, "results_pc.json")
RES1 = os.path.join(HERE, "results.json")
TAB = os.path.join(HERE, "tables.md")
SITE = os.path.join(ROOT, "tools", "web_public", "aegis", "data", "fleet.json")
SPANS = ("H1", "H2", "REF")
SPN = {"H1": "Jan-Jun 2026", "H2": "Jul-Oct 2026", "REF": "2021-25"}
POSTHOC = {"CP500": "post-hoc: $500 per ATLAS signal filled in order (ATLAS 25K, funded, then evals by room)"}
POL = {"P0": "today: every account takes every signal", "CA300": "ATLAS signal fleet cap $300", "CA500": "ATLAS signal fleet cap $500",
       "CX300": "every signal fleet cap $300", "CX500": "every signal fleet cap $500", "N1": "ATLAS on 1 account per signal",
       "N2": "ATLAS on 2 accounts per signal", "N3": "ATLAS on 3 accounts per signal",
       "STAG": "ATLAS staggered (ATLAS 25K always, the other 4 alternate in pairs)",
       "H500": "half size on evals under $500 room", "H800": "half size on evals under $800 room"}
EVN = {"Z50": "Builder 50K eval", "Z25": "Builder 25K #2 eval", "R1": "Rapid EOD 25K eval", "R2": "Rapid EOD 25K #2 eval"}
EVS = {"Z50": "50K", "Z25": "25K #2", "R1": "Rapid", "R2": "Rapid #2"}
# the renderer's limits (aegis/researchcore.js normalize on branch night-d-ops): longer text is cut there, so it is checked here
LIM = {"title": 120, "headline": 400, "verdict": 120, "card_label": 60, "card_value": 60, "card_note": 220, "tables": 12,
       "table_title": 100, "columns": 16, "column": 40, "cell": 160, "rows": 300, "findings": 60, "finding": 500, "next": 20,
       "next_item": 300, "files": 20, "cards": 24}


def usd(x):
    return ("-$" if x < 0 else "$") + f"{abs(round(x)):,.0f}"


def key(p, fp=250, h=126):
    return f"{p}|fp{fp}|h{h}"


def policy_verdicts(rows):
    base = rows[key("P0")]
    out = {}
    for p in POL:
        if p == "P0":
            continue
        r = rows[key(p)]
        a = all(r[s]["net_mo"] >= base[s]["net_mo"] for s in SPANS)
        b = (all(r[s]["net_mo"] >= 0.95 * base[s]["net_mo"] for s in ("H1", "H2")) and r["REF"]["net_mo"] >= base["REF"]["net_mo"]
             and all(r[s]["blow_42"] <= base[s]["blow_42"] - 5.0 for s in SPANS))
        out[p] = {"yes": bool(a or b), "rule_a": bool(a), "rule_b": bool(b)}
    return out


def payout_verdict(rows):
    a, b = rows[key("P0", 250)], rows[key("P0", 500)]
    slot = all(b[s]["a25"]["slot_cash"] > a[s]["a25"]["slot_cash"] for s in ("H1", "H2"))
    net = all(b[s]["net_mo"] > a[s]["net_mo"] for s in ("H1", "H2"))
    risk = all(b[s]["a25"]["lost_before_first"] - a[s]["a25"]["lost_before_first"] < 5.0 for s in ("H1", "H2"))
    return {"yes_1600": bool(slot and net and risk), "slot_more_both": bool(slot), "net_more_both": bool(net), "risk_ok": bool(risk)}


def tables(rows):
    """-> every table for tables.md; "_site": False marks the ones kept off the page (the renderer shows 12 at most)."""
    T = []
    cols = ["policy"] + [f"{SPN[s]} net $/mo" for s in SPANS] + [f"{SPN[s]} blow-up in 60 d" for s in SPANS] + \
           ["worst fleet day p5, Jul-Oct", "ATLAS signals taken, Jul-Oct"]
    T.append({"title": "Fleet policies: cash to you a month after MFFU's split, minus new eval fees (6 months)",
              "columns": cols,
              "rows": [[f"{p} {({**POL, **POSTHOC})[p]}"] + [usd(rows[key(p)][s]["net_mo"]) for s in SPANS] +
                       [f"{rows[key(p)][s]['blow_42']}%" for s in SPANS] +
                       [usd(rows[key(p)]["H2"]["worst_day_p5"]), f"{rows[key(p)]['H2']['atlas_taken_pct']}%"]
                       for p in list(POL) + [x for x in POSTHOC if key(x) in rows]]})
    cols = ["policy"] + [f"{EVS[e]} eval pass / fail in 60 d" for e in EVN]
    for s in ("H2", "H1", "REF"):
        T.append({"title": f"Today's 4 evals, pass / fail within 60 days, {SPN[s]}-like market, per policy",
                  "columns": cols, "_site": s == "H2",
                  "rows": [[p] + [f"{rows[key(p)][s]['evals'][e]['pass42']}% / {rows[key(p)][s]['evals'][e]['fail42']}%" for e in EVN]
                           for p in POL]})
    r0 = rows[key("P0")]
    T.append({"title": "Today's policy: each eval's pass / fail within 30 and 60 days, median sessions to pass",
              "columns": ["eval"] + [SPN[s] for s in SPANS],
              "rows": [[EVN[e]] + [f"30 d {r0[s]['evals'][e]['pass21']}% / {r0[s]['evals'][e]['fail21']}%, 60 d {r0[s]['evals'][e]['pass42']}% / "
                                   f"{r0[s]['evals'][e]['fail42']}%, median {r0[s]['evals'][e]['med_pass']}" for s in SPANS] for e in EVN]})
    T.append({"title": "Today's policy: where the money comes from (6 months)",
              "columns": ["market", "cash $/mo", "fees $/mo", "net $/mo", "net 6 mo, worst 10%", "net 6 mo below $0", "net, month 1",
                          "net, first 2 months", "first cash (median session)", "blow-ups per 6 mo", "3+ blow-ups in 2 weeks",
                          "worst fleet day p5 / worst", "worst single signal p5"],
              "rows": [[SPN[s], usd(r["cash_mo"]), usd(r["fees_mo"]), usd(r["net_mo"]), usd(r["net_p10"]), f"{r['p_net_below_0']}%",
                        usd(r.get("net_m1", 0)), usd(r["net_2mo"]), str(r["first_cash_med"]), str(r["blow_mean"]), f"{r['blow3_10']}%",
                        f"{usd(r['worst_day_p5'])} / {usd(r['worst_day_min'])}", usd(r["worst_sig_p5"])]
                       for s in SPANS for r in [r0[s]]]})
    pr = []
    for fp, lab in ((250, "$1,350 (your rule, kept)"), (500, "$1,600 (info)"), (1000, "$2,100 (info)")):
        for h in (126, 252):
            k = key("P0", fp, h)
            if k not in rows:
                continue
            for s in SPANS:
                a = rows[k][s]["a25"]
                pr.append([lab, f"{h // 21} mo", SPN[s], f"{a['first42']}%", str(a["first_med"]), usd(a["first_amt_med"] or 0),
                           f"{a['lost_before_first']}%", usd(a["slot_cash"]), usd(a["slot_cash_p10"]), usd(rows[k][s]["net_mo"])])
    T.append({"title": "ATLAS 25K first payout: $1,350 (your rule, kept) vs $1,600 / $2,100 (info only)",
              "columns": ["first payout at", "horizon", "market", "first cash within 60 d", "median session", "median 1st payout (gross)",
                          "lost before the first payout", "ATLAS slot cash", "ATLAS slot worst 10%", "fleet net $/mo"],
              "rows": pr})
    return T


def risk_table(rows):
    r = rows[key("P0")]
    out = []
    for s in SPANS:
        k = r[s]["sig_risk"]
        out.append([SPN[s]] + [f"{usd(k[f'{st}_{w}']['mean'])} (p90 {usd(k[f'{st}_{w}']['p90'])}, {k[f'{st}_{w}']['accts']} accts)"
                               for st in ("ATLAS", "LIT") for w in ("m1", "all")])
    return {"title": "Today's policy: fleet $ at risk on ONE signal (every account that takes it stopped out)",
            "columns": ["market", "ATLAS, next month", "ATLAS, 6 months", "LIT, next month", "LIT, 6 months"], "rows": out}


STRESS_LAB = {"P0": "today", "CA300": "ATLAS fleet cap $300", "CA500": "ATLAS fleet cap $500", "CX500": "every-signal cap $500",
              "N1": "ATLAS on 1 account", "N2": "ATLAS on 2 accounts", "STAG": "ATLAS staggered", "H800": "half size evals < $800 room",
              "AF": "ATLAS only on funded accounts", "A0": "ATLAS off (reference)"}
A25_R_USD = 300.0       # today's ATLAS 25K trade: about 40% of its $752 room (engine/account_b FUNDED_ON pct 0.4)


def stress_tables(rows, X, W):
    R = X["rows"]
    T = []
    out = []
    for p in STRESS_LAB:
        r = R[key(p)]["STRESS"]
        good = (R.get(key(p), {}).get("H1") or rows.get(key(p), {}).get("H1"), R.get(key(p), {}).get("H2") or rows.get(key(p), {}).get("H2"))
        e = r["evals"]
        out.append([f"{p} {STRESS_LAB[p]}", usd(r["net_mo"]), usd(r["net_p10"]), str(r["blow_mean"]), f"{r['blow_42']}%",
                    f"{e['Z50']['pass42']} / {e['Z50']['fail42']}%", f"{e['Z25']['pass42']} / {e['Z25']['fail42']}%",
                    f"{e['R1']['pass42']} / {e['R1']['fail42']}%", f"{e['R2']['pass42']} / {e['R2']['fail42']}%",
                    f"{r['a25']['lost_before_first']}%",
                    (f"{usd(good[0]['net_mo'])} / {usd(good[1]['net_mo'])}" if good[0] and good[1] else "-")])
    T.append({"title": "STRESS: ATLAS trades like 2021-25 from tomorrow, LIT like Jul-Oct 2026 (6 months, 1,000 paths)",
              "columns": ["policy", "net $/mo", "net 6 mo, worst 10%", "blow-ups per 6 mo", "blow-up in 60 d", "50K pass / fail 60 d",
                          "25K #2 pass / fail", "Rapid pass / fail", "Rapid #2 pass / fail", "ATLAS 25K lost before 1st payout",
                          "Jan-Jun / Jul-Oct 2026 $/mo"],
              "rows": out})
    ew = X["early_warning"]
    er = []
    for k in ("N20", "N40", "N20_fa10", "N40_fa10"):
        e = ew[k]
        er.append([f"last {e['N']} ATLAS trades sum < {e['threshold_R']}R", e["how"],
                   usd(e["threshold_R"] * A25_R_USD), f"{e['jul_oct_2026']['alarm_6mo_pct']}%", f"{e['jan_jun_2026']['alarm_6mo_pct']}%",
                   f"{e['y2021_25']['alarm_6mo_pct']}%", f"{e['y2021_25']['median_trades']} trades / {e['y2021_25']['median_sessions']} sessions"])
    T.append({"title": "Early-warning line on ATLAS (size-free R per trade; $ at today's ~$300 ATLAS 25K trade)",
              "columns": ["line", "how it was set", "$ on the ATLAS 25K", "false alarm in 6 mo, Jul-Oct-like", "false alarm, Jan-Jun-like",
                          "alarm in 6 mo, 2021-25-like", "median wait to the alarm, 2021-25"],
              "rows": er})
    if W:
        wr = []
        for p in ("W20", "W40"):
            r = W["rows"][key(p)]
            wr.append([p + (" (20-trade line)" if p == "W20" else " (40-trade line)")] +
                      [f"{usd(r[s]['net_mo'])} (today {usd((rows[key('P0')].get(s) or R[key('P0')].get(s))['net_mo'])})" for s in ("H1", "H2", "REF", "STRESS")] +
                      [f"{r['STRESS']['blow_mean']} (today {R[key('P0')]['STRESS']['blow_mean']})", f"{r['H2'].get('alarm', {}).get('pct', 0)}%"])
        T.append({"title": "Post-hoc candidate: today's fleet until the line fires, then ATLAS on 1 account (net $/mo)",
                  "columns": ["rule", "Jan-Jun-like", "Jul-Oct-like", "2021-25-like", "STRESS", "STRESS blow-ups per 6 mo",
                              "fires by mistake, Jul-Oct-like"],
                  "rows": wr})
    return T


def hol_table(Hd):
    R = Hd["rows"]
    out = []
    for s in SPANS:
        b, a, w = R["base"][s], R["A"][s], R["B"][s]
        out.append([SPN[s], f"{usd(b['net_m1'])} ({b['cash_m1_any']}% get a payout)", f"{usd(a['net_m1'])} ({a['cash_m1_any']}%)",
                    f"{usd(w['net_m1'])} ({w['cash_m1_any']}%)", f"{usd(b['net_mo'])} / {usd(a['net_mo'])} / {usd(w['net_mo'])}",
                    f"{b['blow_42']} / {a['blow_42']} / {w['blow_42']}%"])
    return {"title": "Month 1 (Dec 10 - Jan 8): cash minus fees with the holiday calendar, today's policy",
            "columns": ["market", "no calendar (21 sessions)", "CME calendar (20 sessions)", "calendar + 2021-25 holiday weeks",
                        "6-mo net $/mo: none / cal / weak", "blow-up in 60 d: none / cal / weak"], "rows": out}


def oos_dpr(rows):
    at = (rows[key("P0")]["H2"].get("sig_risk") or {}).get("ATLAS_m1") or {}
    return max(0.0, float(at.get("mean") or 0) - A25_R_USD)


def oos_table(E, dpr):
    o = E["oos"]
    out = []
    for nm in ("W40", "W20"):
        L = E["lines"][nm]
        t1, t2 = L["T1"], L["T2"]
        imp = -t1["r_after_alarm"] * dpr
        whole = -(o["sum_R"] + sum(x["real_r"] for x in E["t2_extra"])) * dpr
        out.append([f"last {L['N']} trades < {L['threshold_R']}R", f"{o['n']} + {len(E['t2_extra'])} live",
                    f"PF {o['pf']}, {o['sum_R']:+.1f}R", f"{t1['min_sum_R']:+.2f}R ({t1['gap_to_line_R']:.1f}R above)",
                    f"{'yes' if t1['fired'] else 'no'} / {'yes' if t2['fired'] else 'no'}", t1["outcome"],
                    usd(imp), usd(whole)])
    return {"title": "Early-warning line, out of sample: ATLAS Oct 17 - Dec 3 (research twin) + Dec 9 live",
            "columns": ["line", "window trades", "window result", "lowest sum in window", "fired? twin / + live", "outcome",
                        "$ impact of the switch", "ATLAS on 1 account all window"], "rows": out}


def changed_table(rows1, rows, X1, X, W1, W):
    g1, g2 = rows1[key("P0")], rows[key("P0")]
    out = []
    for s in ("H2", "H1", "REF"):
        out.append([f"today's fleet net $/mo, {SPN[s]}", usd(g1[s]["net_mo"]), usd(g2[s]["net_mo"]), usd(g2[s]["net_mo"] - g1[s]["net_mo"])])
    for s in ("H2", "H1", "REF"):
        out.append([f"blow-up in 60 d, {SPN[s]}", f"{g1[s]['blow_42']}%", f"{g2[s]['blow_42']}%", f"{g2[s]['blow_42'] - g1[s]['blow_42']:+.1f} pts"])
    for e, s in [(e, "H2") for e in EVN] + [("Z25", "H1")]:
        a, b = g1[s]["evals"][e], g2[s]["evals"][e]
        out.append([f"{EVN[e]} pass / fail 60 d, {SPN[s][:7]}", f"{a['pass42']} / {a['fail42']}%", f"{b['pass42']} / {b['fail42']}%",
                    f"{b['pass42'] - a['pass42']:+.1f} / {b['fail42'] - a['fail42']:+.1f} pts"])
    a, b = g1["H2"]["a25"], g2["H2"]["a25"]
    out.append(["ATLAS 25K first payout, median session (Jul-Oct)", str(a["first_med"]), str(b["first_med"]),
                f"{(b['first_med'] or 0) - (a['first_med'] or 0):+.0f}"])
    out.append(["worst fleet day p5, Jul-Oct", usd(g1["H2"]["worst_day_p5"]), usd(g2["H2"]["worst_day_p5"]),
                usd(g2["H2"]["worst_day_p5"] - g1["H2"]["worst_day_p5"])])
    pv1 = sum(1 for v in policy_verdicts(rows1).values() if v["yes"])
    pv2 = sum(1 for v in policy_verdicts(rows).values() if v["yes"])
    out.append(["fleet policies passing the rules", f"{pv1} of {len(POL) - 1}", f"{pv2} of {len(POL) - 1}", "same" if pv1 == pv2 else "CHANGED"])
    s1, s2 = X1["rows"][key("P0")]["STRESS"], X["rows"][key("P0")]["STRESS"]
    out.append(["STRESS today's fleet net $/mo", usd(s1["net_mo"]), usd(s2["net_mo"]), usd(s2["net_mo"] - s1["net_mo"])])
    n1, n2 = X1["rows"][key("N1")]["STRESS"], X["rows"][key("N1")]["STRESS"]
    out.append(["STRESS ATLAS on 1 account net $/mo", usd(n1["net_mo"]), usd(n2["net_mo"]), usd(n2["net_mo"] - n1["net_mo"])])
    if W1 and W:
        w1, w2 = W1["rows"][key("W40")], W["rows"][key("W40")]
        out.append(["W40 switch, STRESS net $/mo", usd(w1["STRESS"]["net_mo"]), usd(w2["STRESS"]["net_mo"]),
                    usd(w2["STRESS"]["net_mo"] - w1["STRESS"]["net_mo"])])
    pa1 = rows1[key("P0", 500)]["H2"]["net_mo"] - g1["H2"]["net_mo"]
    pa2 = rows[key("P0", 500)]["H2"]["net_mo"] - g2["H2"]["net_mo"]
    out.append(["$1,600 vs $1,350 first payout, fleet $/mo Jul-Oct", usd(pa1), usd(pa2), usd(pa2 - pa1)])
    return {"title": "What changed: round 1 (estimated floors) vs round 2 (the PC's real numbers), same paths",
            "columns": ["number", "round 1 (estimates)", "round 2 (PC feed)", "change"], "rows": out}


def md(T):
    out = []
    for t in T:
        out.append(f"### {t['title']}\n")
        out.append("| " + " | ".join(t["columns"]) + " |")
        out.append("|" + "---|" * len(t["columns"]))
        for r in t["rows"]:
            out.append("| " + " | ".join(str(x) for x in r) + " |")
        out.append("")
    return "\n".join(out)


START_LINE = ("Start state from the PC's status feed (Dec 9-10 ET): 50K eval $51,565, floor $50,079 and ATLAS 25K +$635, floor $24,883 "
              "(both from NinjaTrader); 25K #2 $25,454, floor $24,914 (room $540, was estimated $572); Rapid $25,256, floor $24,376 "
              "(room $880, est. $887); Rapid #2 $24,892, floor $24,012 (room $880, est. $892). ATLAS 25K payout cycle: best day $514 "
              "(Nov 20; the bot booked +$676 on Dec 2, NinjaTrader paid -$1), so its first $250 opens at $1,350 (the 50% best-day rule is met from $1,028).")


def stress_line(D):
    R = D["X"]["rows"]
    g = lambda p: R[key(p)]["STRESS"]
    return (f"STRESS (ATLAS like 2021-25 from tomorrow, LIT like Jul-Oct): today's fleet {usd(g('P0')['net_mo'])}/mo, "
            f"{g('P0')['blow_mean']} blow-ups per 6 months, the ATLAS 25K lost before its first payout {g('P0')['a25']['lost_before_first']}%. "
            f"ATLAS on 1 account: {usd(g('N1')['net_mo'])}/mo, {g('N1')['blow_mean']} blow-ups; only on funded: {usd(g('AF')['net_mo'])}/mo; "
            f"off: {usd(g('A0')['net_mo'])}/mo. In a Jul-Oct-like market those switches cost "
            f"{usd(D['rows'][key('P0')]['H2']['net_mo'] - D['rows'][key('N1')]['H2']['net_mo'])} (1 account) to "
            f"{usd(D['rows'][key('P0')]['H2']['net_mo'] - R[key('A0')]['H2']['net_mo'])} (off) a month.")


def warn_line(D):
    e = D["X"]["early_warning"]["N40_fa10"]
    e2 = D["X"]["early_warning"]["N20"]
    return (f"Early warning: the last 40 ATLAS trades summing below {e['threshold_R']}R (about {usd(e['threshold_R'] * A25_R_USD)} on the "
            f"ATLAS 25K) fires in {e['y2021_25']['alarm_6mo_pct']}% of 2021-25-like half-years (median ~{e['y2021_25']['median_sessions']:.0f} "
            f"sessions) and by mistake in {e['jul_oct_2026']['alarm_6mo_pct']}% of Jul-Oct-like ones. Set after seeing Jan-Jun (post-hoc); "
            f"the pre-registered 5th-percentile line misfires in {e2['jul_oct_2026']['alarm_6mo_pct']}%.")


def switch_line(D):
    w = D["W"]["rows"][key("W40")] if D.get("W") else None
    if not w:
        return None
    return (f"Post-hoc switch 'ATLAS to 1 account when the 40-trade line fires': {usd(w['STRESS']['net_mo'])}/mo in the stress vs "
            f"{usd(D['X']['rows'][key('P0')]['STRESS']['net_mo'])} today; {usd(w['H2']['net_mo'])} vs {usd(D['rows'][key('P0')]['H2']['net_mo'])} "
            "Jul-Oct-like (it rarely fires there). A candidate, not a rule: it needs a pre-registered re-test.")


def oos_line(E, dpr):
    o, L = E["oos"], E["lines"]["W40"]
    t1, t2 = L["T1"], L["T2"]
    whole = -(o["sum_R"] + sum(x["real_r"] for x in E["t2_extra"])) * dpr
    return (f"Out of sample (pre-registered, addendum B3): ATLAS Oct 17 - Dec 3 re-made by its own research code = {o['n']} trades, "
            f"{o['sum_R']:+.1f}R, PF {o['pf']} (a good market). The 40-trade line never fired: lowest sum {t1['min_sum_R']:+.1f}R, "
            f"{t1['gap_to_line_R']:.1f}R (~{usd(t1['gap_to_line_R'] * A25_R_USD)} on the ATLAS 25K) above the line; with the Dec 9 live losses "
            f"last value {t2['last_sum_R']:+.1f}R. Outcome: {t1['outcome']}; $ impact of the switch $0. ATLAS on 1 account for the whole "
            f"window would have cost about {usd(-whole)} at today's sizes.")


def agree_line(E):
    rows = [r for r in E["live_vs_twin"] if r.get("twin")]
    txt = "; ".join(f"{r['et'][5:10]} {r['twin']['member']} live {('%+.2fR' % r['real_r']) if r.get('real_r') is not None else '+$' + str(int(r.get('usd', 0)))}"
                    f" vs twin {r['twin']['r']:+.2f}R" for r in rows)
    ov = E["overlap"]
    return (f"Twin vs live: every live ATLAS fill the cloud can see before Dec 4 has the same signal in the twin ({txt}). Overlap check "
            f"Jul 1 - Oct 16: twin {ov['twin_n']} trades vs the sim's {ov['sim_n']}, {ov['matched']} matched, {ov['twin_sum_R']:+.1f}R vs "
            f"{ov['sim_sum_R']:+.1f}R. Dec 9's two losses (-1.02R each) are after the bars end (Dec 3).")


def envelope(D, rows, T, V, PV):
    P0 = rows[key("P0")]
    a, b = rows[key("P0", 250)], rows[key("P0", 500)]
    h8 = rows[key("H800")]
    n1 = rows[key("N1")]
    rk = P0["H2"].get("sig_risk") or {}
    at = (rk.get("ATLAS_m1") or {})
    lt = (rk.get("LIT_m1") or {})
    Hd, E, X = D["Hd"], D["E"], D["X"]
    hA, hB, h0 = Hd["rows"]["A"]["H2"], Hd["rows"]["B"]["H2"], Hd["rows"]["base"]["H2"]
    yes = [p for p, v in V.items() if v["yes"]]
    dpr = oos_dpr(rows)
    e40 = X["early_warning"]["N40_fa10"]
    L40 = E["lines"]["W40"]["T1"]
    head = (f"With the PC's real balances and floors your 5 accounts make about {usd(P0['H2']['net_mo'])} a month in cash in a Jul-Oct-like "
            f"market. Every fleet cap still cuts cash more than blow-ups, so keep today's sizing. Month 1 over the holidays: about "
            f"{usd(hA['net_m1'])}, or {usd(hB['net_m1'])} if the holiday weeks trade like 2021-25. The ATLAS warning line stayed quiet out of sample.")
    verdict = f"KEEP TODAY'S FLEET ({len(yes)} of {len(V)} caps pass) / FIRST PAYOUT STAYS $1,350 (your rule)"
    cards = [
        {"label": "Fleet cash, today's policy (Jul-Oct-like)", "value": usd(P0["H2"]["net_mo"]) + "/mo",
         "note": f"real PC floors; cash after split minus new eval fees, 6-month average; worst 10% of paths {usd(P0['H2']['net_p10'])} over 6 months",
         "level": "ok" if P0["H2"]["net_mo"] > 0 else "bad"},
        {"label": "Same, Jan-Jun-like / 2021-25-like", "value": f"{usd(P0['H1']['net_mo'])} / {usd(P0['REF']['net_mo'])} a month",
         "note": "2021-25 LIT is 5m-only entries; that market loses the fees", "level": "warn"},
        {"label": "Month 1 with the holidays (Dec 10 - Jan 8)", "value": f"{usd(hA['net_m1'])} / {usd(hB['net_m1'])}",
         "note": (f"Jul-Oct-like, cash minus fees: CME calendar (Dec 25 + Jan 1 shut, Dec 24 half) / plus 2021-25-like holiday weeks; "
                  f"without the calendar {usd(h0['net_m1'])}"), "level": "warn"},
        {"label": "Worst fleet day (1 in 20 paths, Jul-Oct-like)", "value": usd(P0["H2"]["worst_day_p5"]),
         "note": f"one signal alone: {usd(P0['H2']['worst_sig_p5'])}; the accounts move together", "level": "warn"},
        {"label": "An account blows up within 60 days", "value": f"{P0['H2']['blow_42']}% (Jul-Oct) / {P0['REF']['blow_42']}% (2021-25)",
         "note": "eval fail, stuck under the room line, or funded account lost; re-bought at your price", "level": "warn"},
        {"label": "Fleet caps / fewer accounts per signal", "value": "NO" if not yes else "YES: " + ", ".join(yes),
         "note": f"{len(V)} rules re-tested on the real floors; every cap cuts cash more than it cuts blow-ups in 2026-like markets",
         "level": "info" if not yes else "ok"},
        {"label": "ATLAS first payout", "value": "$1,350 (your rule)",
         "note": (f"$1,600 would add only {usd(b['H2']['net_mo'] - a['H2']['net_mo'])} a month (Jul-Oct-like): not worth a change"),
         "level": "info"},
        {"label": "If ATLAS trades like 2021-25 from tomorrow", "value": f"{usd(X['rows'][key('P0')]['STRESS']['net_mo'])}/mo, "
         f"{X['rows'][key('P0')]['STRESS']['blow_mean']} blow-ups / 6 mo",
         "note": f"ATLAS on 1 account then: {usd(X['rows'][key('N1')]['STRESS']['net_mo'])}/mo, {X['rows'][key('N1')]['STRESS']['blow_mean']} blow-ups",
         "level": "bad"},
        {"label": "Early-warning line (ATLAS)", "value": f"last 40 trades < {e40['threshold_R']}R",
         "note": (f"~{usd(e40['threshold_R'] * A25_R_USD)} on the ATLAS 25K; catches 2021-25 in {e40['y2021_25']['alarm_6mo_pct']}%, "
                  f"false alarm {e40['jul_oct_2026']['alarm_6mo_pct']}% (post-hoc line)"), "level": "info"},
        {"label": "Warning line, out of sample (Oct 17 - Dec 9)", "value": f"quiet: lowest {L40['min_sum_R']:+.1f}R",
         "note": (f"{E['oos']['n']} ATLAS trades, {E['oos']['sum_R']:+.1f}R, PF {E['oos']['pf']}: a good market, so quiet is right; "
                  f"switch impact $0"), "level": "ok"},
    ]
    F = [
        {"kind": "evidence", "text": START_LINE},
        {"kind": "evidence", "text": f"Today's fleet on those numbers (1,000 paths x 6 months, every account on the same market days): cash after "
         f"MFFU's split minus new eval fees = {usd(P0['H2']['net_mo'])}/mo Jul-Oct-like, {usd(P0['H1']['net_mo'])}/mo Jan-Jun-like, "
         f"{usd(P0['REF']['net_mo'])}/mo 2021-25-like. Round 1 (estimated floors): {usd(D['R1']['H2']['net_mo'])} / {usd(D['R1']['H1']['net_mo'])} / "
         f"{usd(D['R1']['REF']['net_mo'])}: the real floors change little (table 'What changed')."},
        {"kind": "evidence", "text": f"One ATLAS signal puts about {usd(at.get('mean') or 0)} of the fleet at risk next month (1 in 10: "
         f"{usd(at.get('p90') or 0)}, on {at.get('accts')} accounts); one LIT signal {usd(lt.get('mean') or 0)} (1 in 10: {usd(lt.get('p90') or 0)}). "
         f"Worst fleet day (1 path in 20): {usd(P0['H2']['worst_day_p5'])}."},
        {"kind": "evidence", "text": "Fleet caps per signal ($300 / $500, ATLAS only or every signal), ATLAS on 1 / 2 / 3 accounts, staggering: "
         f"each loses {usd(min(P0['H2']['net_mo'] - rows[key(p)]['H2']['net_mo'] for p in ('CA300','CA500','CX300','CX500','N1','N2','N3','STAG')))}"
         f" to {usd(max(P0['H2']['net_mo'] - rows[key(p)]['H2']['net_mo'] for p in ('CA300','CA500','CX300','CX500','N1','N2','N3','STAG')))} a month "
         f"Jul-Oct-like. Nearest miss, half size on evals under $800 room: {usd(h8['H1']['net_mo'])} / {usd(h8['H2']['net_mo'])} / "
         f"{usd(h8['REF']['net_mo'])} a month, blow-ups in 60 days {P0['H2']['blow_42']} -> {h8['H2']['blow_42']}% Jul-Oct-like: under the "
         "5-point bar written before the run, so NO."},
        {"kind": "evidence", "text": (f"Holidays, month 1 (Dec 10 - Jan 8, Jul-Oct-like, cash minus fees): {usd(h0['net_m1'])} without a calendar; "
         f"{usd(hA['net_m1'])} with the bot's CME calendar (Dec 25 and Jan 1 shut, Dec 24 entries to 13:00); {usd(hB['net_m1'])} if the "
         f"Dec 15 - Jan 5 sessions also trade like that window did in 2021-25 (ATLAS PF 0.51 there). A payout in month 1: "
         f"{h0['cash_m1_any']}% / {hA['cash_m1_any']}% / {hB['cash_m1_any']}% of paths. The truth is likely between the last two.")},
        {"kind": "math", "text": f"ATLAS first payout: your rule stays ($250 at $1,350). $1,600 would change the fleet by "
         f"{usd(b['H1']['net_mo'] - a['H1']['net_mo'])} / {usd(b['H2']['net_mo'] - a['H2']['net_mo'])} a month (Jan-Jun / Jul-Oct-like) and "
         f"move the first cash from session {a['H2']['a25']['first_med']:.0f} to {b['H2']['a25']['first_med']:.0f}: not worth a change. MFFU pays only "
         "5 sim payouts (the bot stops at 4)."},
        {"kind": "math", "text": "Sim profit is not cash: only payouts after the 80% (Builder) / 90% (Rapid) split count, above the $1,100 / $2,100 "
         "buffers, $250 / $500 made since the last payout, the 50% best-day rule, 4 Builder payouts at most; dead accounts re-bought at "
         "your prices ($91.80 / $63 / $97.20)."},
        {"kind": "evidence", "text": stress_line(D)},
        {"kind": "math", "text": warn_line(D)},
        {"kind": "evidence", "text": oos_line(E, dpr)},
        {"kind": "evidence", "text": agree_line(E)},
        {"kind": "hypothesis", "text": f"In a 2021-25-like market ATLAS on 1 account loses {usd(n1['REF']['net_mo'])}/mo vs {usd(P0['REF']['net_mo'])} "
         "today: a cap is worth having as a switch for a bad market (the warning line), not as a permanent rule. Untested beyond this window."},
        {"kind": "unverified", "text": "The 25K #2 / Rapid peaks come from the PC's day-by-day P&L (last 8 traded days); for the 50K that record reads "
         "$34 above NinjaTrader's own peak, so these floors can be off by a few tens of $. A 6th account (Rapid EOD 50K, $50,000, no trades yet) "
         "shows on the PC and is not in this simulation. Dec 24 trades still open at 13:10 are booked at 0 points (real exit unknown)."},
    ]
    sw = switch_line(D)
    if sw:
        F.insert(9, {"kind": "hypothesis", "text": sw})
    nxt = ["Put the 40-trade ATLAS line on the PC's health post (observe only: one line a day with the current sum, no action), and re-test "
           "the 'ATLAS to 1 account when it fires' switch pre-registered on Dec 2026 - Feb 2027 trades.",
           "Shadow the AEGIS reservation check on the PC in observe-only mode (log ALLOW/REDUCE/BLOCK per order, change nothing) for 2 weeks.",
           "Add the Rapid EOD 50K (#6) to the fleet model once it trades, and read real floors for every account from NinjaTrader instead of the "
           "day-by-day P&L."]
    return {"v": 1, "lane": "fleet", "title": "AEGIS fleet: exposure, prop economics, payouts",
            "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "status": "done", "headline": head, "verdict": verdict,
            "cards": cards, "tables": T, "findings": F, "next": nxt,
            "files": ["research/aegis/fleet/FLEET.md", "research/aegis/fleet/PREREG.md", "research/aegis/fleet/tables.md",
                      "research/aegis/fleet/results_pc.json", "research/aegis/fleet/results_stress_pc.json",
                      "research/aegis/fleet/results_warn_pc.json", "research/aegis/fleet/results_hol_pc.json",
                      "research/aegis/fleet/ew_oos.json", "research/aegis/fleet/fleet_sim.py", "research/aegis/fleet/ew_oos.py",
                      "research/aegis/fleet/aegis_reserve.py", "tests/test_aegis_reserve.py"]}


def check_limits(env):
    """The renderer cuts longer text: fail here instead (aegis/researchcore.js normalize)."""
    bad = []
    for k in ("title", "headline", "verdict"):
        if len(env[k]) > LIM[k]:
            bad.append(f"{k} {len(env[k])}")
    if len(env["cards"]) > LIM["cards"]:
        bad.append("cards count")
    for c in env["cards"]:
        for f in ("label", "value", "note"):
            if len(c[f]) > LIM["card_" + f]:
                bad.append(f"card {f} {len(c[f])}: {c[f][:40]}")
        if c["level"] not in ("ok", "warn", "bad", "info"):
            bad.append("card level")
    if len(env["tables"]) > LIM["tables"]:
        bad.append(f"tables {len(env['tables'])}")
    for t in env["tables"]:
        if len(t["title"]) > LIM["table_title"]:
            bad.append(f"table title {len(t['title'])}: {t['title'][:40]}")
        if len(t["columns"]) > LIM["columns"]:
            bad.append("columns count")
        for c in t["columns"]:
            if len(c) > LIM["column"]:
                bad.append(f"column {len(c)}: {c}")
        if len(t["rows"]) > LIM["rows"]:
            bad.append("rows count")
        for r in t["rows"]:
            if len(r) != len(t["columns"]):
                bad.append(f"row width in {t['title'][:30]}")
            for x in r:
                if not isinstance(x, str) or len(x) > LIM["cell"]:
                    bad.append(f"cell {str(x)[:40]}")
    for f in env["findings"]:
        if len(f["text"]) > LIM["finding"]:
            bad.append(f"finding {len(f['text'])}: {f['text'][:40]}")
        if f["kind"] not in ("evidence", "math", "hypothesis", "unverified"):
            bad.append("finding kind")
    for x in env["next"]:
        if len(x) > LIM["next_item"]:
            bad.append(f"next {len(x)}")
    if len(env["files"]) > LIM["files"]:
        bad.append("files count")
    return bad


def main():
    D = json.load(open(RES, encoding="utf-8"))
    rows = D["rows"]
    rows1 = json.load(open(RES1, encoding="utf-8"))["rows"]
    T = tables(rows)
    T.insert(1, risk_table(rows))
    X = json.load(open(os.path.join(HERE, "results_stress_pc.json"), encoding="utf-8"))
    X1 = json.load(open(os.path.join(HERE, "results_stress.json"), encoding="utf-8"))
    W = json.load(open(os.path.join(HERE, "results_warn_pc.json"), encoding="utf-8"))
    W1 = json.load(open(os.path.join(HERE, "results_warn.json"), encoding="utf-8"))
    Hd = json.load(open(os.path.join(HERE, "results_hol_pc.json"), encoding="utf-8"))
    E = json.load(open(os.path.join(HERE, "ew_oos.json"), encoding="utf-8"))
    T += stress_tables(rows, X, W)
    T.append(hol_table(Hd))
    T.append(oos_table(E, oos_dpr(rows)))
    T.append(changed_table(rows1, rows, X1, X, W1, W))
    D.update(X=X, W=W, Hd=Hd, E=E, R1=rows1[key("P0")])
    V = policy_verdicts(rows)
    PV = payout_verdict(rows)
    open(TAB, "w", encoding="utf-8").write(
        f"# AEGIS fleet tables, round 2 (report.py from results_pc.json: the PC's real start state; n = {D['n']} paths a market)\n\n" +
        md(T) + "\n### Decision rules (PREREG.md) applied\n\n" +
        "\n".join(f"- {p}: {'YES' if v['yes'] else 'NO'} (rule a {v['rule_a']}, rule b {v['rule_b']})" for p, v in V.items()) +
        f"\n- payout $1,600 by the written rule: {'YES' if PV['yes_1600'] else 'NO'} ({PV}); the owner's rule ($1,350) stands\n")
    site_T = [{k: v for k, v in t.items() if k != "_site"} for t in T if t.get("_site", True)]
    env = envelope(D, rows, site_T, V, PV)
    bad = check_limits(env)
    assert not bad, bad
    os.makedirs(os.path.dirname(SITE), exist_ok=True)
    txt = json.dumps(env, indent=1)
    assert len(txt.encode()) < 200_000, len(txt)
    open(SITE, "w", encoding="utf-8").write(txt + "\n")
    print(json.dumps({"verdicts": {p: v["yes"] for p, v in V.items()}, "payout_rule": PV, "tables_site": len(site_T), "bytes": len(txt)}, indent=1))
    return D, rows, T, V, PV


if __name__ == "__main__":
    main()
