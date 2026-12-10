"""results.json -> tools/web_public/aegis/data/regime.json (the AEGIS site contract, NIGHT_BRIEF 12-10). Plain words, $.
    python -X utf8 research/aegis/regime/build_json.py
"""
from __future__ import annotations

import datetime as dt
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(REPO, "tools", "web_public", "aegis", "data", "regime.json")
SPN = {"H1": "Jan-Jun 2026", "H2": "Jul-Dec 3 2026", "2021-25": "2021-25"}


def usd(x, sign=True):
    x = round(float(x))
    s = f"${abs(x):,}"
    return ("+" if x > 0 else "-" if x < 0 else "") + s if sign else s


def round2():
    """Round 2 (PREREG2.md): news-day rules, ATLAS 09:30-09:35 skip, ATLAS per-year table, R01 on 5m-only LIT."""
    path = os.path.join(HERE, "results2.json")
    if not os.path.exists(path):
        return None
    r = json.load(open(path, encoding="utf-8"))
    L, A = r["lit"], r["atlas"]
    lb = L["base"]["lit"]
    dl = lambda rn, sp: L["rules"][rn]["A"]["stats"]["lit"][sp]["net"] - lb[sp]["net"]   # noqa: E731
    da = lambda m, rn, sp: A["rules"][m][rn]["stats"][sp]["net"] - A["base"][m][sp]["net"]   # noqa: E731
    names = {"EMA": "ATLAS EMA", "MD": "ATLAS MACD", "SR": "ATLAS S/R", "ATLAS": "ATLAS combined"}
    rows = [["LIT", rn, "REJECT", usd(dl(rn, "H1")), usd(dl(rn, "H2")), usd(dl(rn, "2021-25"))] for rn in ("A", "B")]
    for m in ("EMA", "MD", "SR", "ATLAS"):
        for rn in ("A", "B", "C"):
            rows.append([names[m], rn, "REJECT", usd(da(m, rn, "H1")), usd(da(m, rn, "H2")), usd(da(m, rn, "2021-25"))])
    py = A["per_year"]
    yrs = ("2021", "2022", "2023", "2024", "2025", "2026 H1", "2026 H2")
    yrows = [[names[m]] + [f"{py[m][y]['pf']} ({usd(py[m][y]['net'])})" for y in yrs] for m in ("EMA", "MD", "SR", "ATLAS")]
    ra = A["rules"]["ATLAS"]["A"]["removed_by_year"]
    q = r["r01_5m"]

    def l3(s):
        return [f"{s['lit'][sp]['n']} tr, PF {s['lit'][sp]['pf']}, {usd(s['lit'][sp]['net'])}" for sp in ("H1", "H2", "2021-25")]
    cards = [
        {"label": "News-day skip (FOMC / CPI / NFP)", "value": "REJECT",
         "note": f"ATLAS Jan-Jun {usd(da('ATLAS', 'A', 'H1'))}, Jul-Dec {usd(da('ATLAS', 'A', 'H2'))}; LIT Jan-Jun {usd(dl('A', 'H1'))}. News-day trades made money in 2026, lost in 2021-25",
         "level": "bad"},
        {"label": "Skip 30 min around the release", "value": "REJECT",
         "note": "Almost never fires: ATLAS 0 trades in 2026, LIT 1 trade in 2026 (5 in 5 years, all small losers)", "level": "bad"},
        {"label": "ATLAS skip 09:30-09:35", "value": "REJECT",
         "note": "2026: cut one +$851 S/R winner; backtest MACD never entered at 09:30-09:35 in 2026 (Dec 9 live did: autopsy question)",
         "level": "warn"},
        {"label": "ATLAS 2021-25", "value": f"{usd(A['base']['ATLAS']['2021-25']['per_month'])}/mo",
         "note": f"PF {A['base']['ATLAS']['2021-25']['pf']}, DD {usd(A['base']['ATLAS']['2021-25']['dd'])}; every member lost money; no year 2022-25 above PF 1",
         "level": "bad"},
        {"label": "LIT with 5-minute entries in 2026", "value": usd(q['base_5m']['lit']['H1']['net']),
         "note": f"Jan-Jun, vs {usd(q['base_1m']['lit']['H1']['net'])} with the 1-minute entry: the 1m entry carries most of the 2026 profit",
         "level": "info"},
    ]
    tables = [
        {"title": "Round 2 verdicts: net $ change vs live (A news day, B release +-30 min, C 09:30-09:35)",
         "columns": ["Bot", "Rule", "Verdict", "Jan-Jun", "Jul-Dec 3", "2021-25"], "rows": rows},
        {"title": "ATLAS per year, PF (net $), $500 a trade, costs in", "columns": ["Member"] + list(yrs), "rows": yrows},
        {"title": "ATLAS news-day trades removed by year (rule A, all members)", "columns": ["Year", "Trades", "Winners", "Their P&L"],
         "rows": [[y, str(v["n"]), str(v["win"]), usd(v["usd"])] for y, v in ra.items()]},
        {"title": "R01 on 5-minute-only LIT (is its 2021-25 gain regime or entry resolution?)",
         "columns": ["Version", "Jan-Jun 2026", "Jul-Dec 3 2026", "2021-25"],
         "rows": [["LIT 1m entries (live)"] + l3(q["base_1m"]), ["LIT 5m-only"] + l3(q["base_5m"]), ["5m-only + R01"] + l3(q["A"]["stats"])]},
    ]
    findings = [
        {"text": f"ATLAS news-day trades made {usd(sum(v['usd'] for y, v in ra.items() if y == '2026'))} in 2026 but lost {usd(sum(v['usd'] for y, v in ra.items() if y != '2026'))} in 2021-25; skipping them costs 2026 money and the 25K 2-week pass falls 57% -> 50% (Jan-Jun).", "kind": "evidence"},
        {"text": "ATLAS EMA on news days lost $18,442 in 2021-25 (58 trades, 2 winners) but made +$1,294 in 2026: the strongest lead tonight, still a REJECT under the bar.", "kind": "evidence"},
        {"text": "No ATLAS member made money over 2021-25 (EMA -$56,439, MACD -$9,320, S/R -$11,531 at $500 a trade); 2026 is where they were picked, so overfit vs regime cannot be split from this data.", "kind": "evidence"},
        {"text": "R01 lowers 5m-only LIT profit in Jan-Jun 2026 too, so its 2021-25 gain fits a regime effect, not entry resolution.", "kind": "evidence"},
        {"text": "With 5-minute entries LIT 2026 makes $6,398 / $1,102 instead of $33,258 / $8,290: much of the 2026-vs-2021-25 gap is the 1-minute entry, not the market.", "kind": "evidence"},
        {"text": "The calendar has CPI and NFP only from Sep 2023, so 2021-23 news days are FOMC only and the 2021-25 news test under-counts.", "kind": "evidence"},
    ]
    nxt = ["Autopsy lane: why did live MACD enter at 09:30 on Dec 9 when the backtest MACD never entered 09:30-09:35 in 2026 (09:25-09:30 candle?)",
           "Add 2021-23 CPI / NFP dates from the official BLS archive (PC fetch), then re-run rule A for ATLAS EMA only (pre-registered, forward check)."]
    files = ["research/aegis/regime/PREREG2.md", "research/aegis/regime/RESULTS2.md", "research/aegis/regime/results2.json",
             "research/aegis/regime/run_round2.py"]
    return cards, tables, findings, nxt, files


def round3():
    """Round 3 (PREREG3.md): robustness scorecard, descriptive only."""
    path = os.path.join(HERE, "scorecard.json")
    if not os.path.exists(path):
        return None
    r = json.load(open(path, encoding="utf-8"))
    NM = {"LIT": "LIT", "EMA": "ATLAS EMA London", "MD": "ATLAS MACD", "SR": "ATLAS S/R", "ATLAS": "ATLAS (3 together)"}
    M = ("LIT", "EMA", "MD", "SR", "ATLAS")
    P, S, D, N, Ds, Co = r["per_year"], r["streak"], r["dd"], r["next_month"], r["dsr"], r["costs"]
    VAR = {"LIT": "1,255-6,409", "EMA": "180,928-373,704", "MD": "73,728-221,184", "SR": "184,320-201,600", "ATLAS": "-"}
    c3 = lambda c: f"{c['n']} tr, PF {c['pf']}, {usd(c['net'])}"  # noqa: E731
    nm3 = lambda x: f"{usd(x['p10'])} / {usd(x['p50'])} / {usd(x['p90'])}"  # noqa: E731
    rows = []
    for m in M:
        yrs = {y: P[m][y]["net"] for y in ("2022", "2023", "2024", "2025")}
        wy = min(yrs, key=yrs.get)
        dsr = Ds.get(m, {}).get("H1 (picked on)")
        rows.append([NM[m], c3(P[m]["2026"]), c3(P[m]["2021-25"]), f"{wy} {usd(yrs[wy])}",
                     f"{S[m]['2026']['n']} ({usd(S[m]['2026']['usd'])}) / {S[m]['2021-25']['n']} ({usd(S[m]['2021-25']['usd'])})",
                     f"{usd(D[m]['2026']['max_dd'])} / {usd(D[m]['2021-25']['max_dd'])}", VAR[m],
                     (f"{dsr['n_star']} (PSR Jul-Dec {Ds[m]['Jul-Dec 3 2026']['dsr']['1']}, 2021-25 {Ds[m]['2021-25']['dsr']['1']})" if dsr else "-"),
                     nm3(N[m]["2026"]), nm3(N[m]["blend"])])
    ys = ("2021", "2022", "2023", "2024", "2025", "2026 H1", "2026 H2")
    yrows = [[NM[m]] + [f"{P[m][y]['pf']} ({usd(P[m][y]['net'])}, {P[m][y]['n']})" for y in ys] for m in M]
    Mo = r["months_2026"]
    mrows = [[k] + [usd(Mo[m][k]["net"]) for m in M] for k in Mo["LIT"]]
    crows = [[NM[m], f"{Co[m]['2021-25']['n']}", f"{Co[m]['2021-25']['med_stop']} / {Co[m]['2026']['med_stop']}",
              usd(Co[m]["2021-25"]["gross"]), usd(-Co[m]["2021-25"]["comm"] - Co[m]["2021-25"]["slip"]), usd(Co[m]["2021-25"]["net"]),
              usd(Co[m]["2021-25"]["net_lit_costs"]), usd(Co[m]["2026"]["net"])] for m in ("EMA", "MD", "SR", "ATLAS")]
    B = Co["ATLAS_2021_25_by_vix"]
    C26 = r["concentration"]["ATLAS"]["2026"]["vix"]
    vrows = [[b, str(v["n"]), str(v["med_stop"]), usd(v["gross"]), usd(-v["costs"]), usd(v["net"]),
              (f"{C26[b]['n']} tr, {usd(C26[b]['net'])}" if b in C26 else "-")] for b, v in B.items() if b != "n/a"]
    nrows = [[NM[m]] + [f"{nm3(N[m][s])} ({N[m][s]['p_neg']}%)" for s in ("2026", "2021-25", "blend")] for m in M]
    rs = r["resolution"]
    res_rows = [["LIT", "1m entries", "1m entries", "5m only", "big: 5m-only LIT Jan-Jun 2026 +$6,398 vs +$33,258"],
                ["ATLAS EMA London", "5m", "5m", "5m", "none"],
                ["ATLAS S/R", "5m", "5m", "5m", "none"],
                ["ATLAS MACD", "5m signals, 1m exit path", "5m signals, 1m exit path", "5m", f"none: 2026 on 5m only = same trades and $ ({usd(rs['MD_5m_only']['2026 H1']['net'])} Jan-Jun, {usd(rs['MD_5m_only']['2026 H2']['net'])} Jul-Dec)"]]
    A6, A25 = Co["ATLAS"]["2026"], Co["ATLAS"]["2021-25"]
    cards = [
        {"label": "Scorecard: ATLAS 2021-25 before costs", "value": usd(A25["gross"]),
         "note": f"After commission and ATLAS's slippage (12 ticks in, 10 out): {usd(A25['net'])}; with LIT's cost rule {usd(A25['net_lit_costs'])}. Round 4 measured +4.9 ticks per entry over 9 signals, not +11; stops unmeasured.",
         "level": "warn"},
        {"label": "Scorecard: calm days (VIX < 15), ATLAS 2021-25", "value": usd(B["VIX <15"]["net"]),
         "note": f"{B['VIX <15']['n']} trades, {usd(B['VIX <15']['gross'])} before costs; small stops (median {B['VIX <15']['med_stop']} pts) make the same ticks cost more. 2026 had {C26.get('VIX <15', {}).get('n', 0)} such trades.",
         "level": "warn"},
        {"label": "Scorecard: luck check on Jan-Jun (estimate)", "value": "Not enough alone",
         "note": "Deflated Sharpe: the Jan-Jun result survives at most " + ", ".join(f"{Ds[m]['H1 (picked on)']['n_star']} ({NM[m].replace('ATLAS ', '')})" for m in ("LIT", "EMA", "MD", "SR")) + " independent tries; thousands were made. Jul-Dec 2026 is the real evidence.",
         "level": "warn"},
        {"label": "Scorecard: next month, middle case", "value": f"LIT {usd(N['LIT']['2026']['p50'])}",
         "note": f"ATLAS {usd(N['ATLAS']['2026']['p50'])} at $500 a trade (2026 alone); with the bad years blended in: LIT {usd(N['LIT']['blend']['p50'])}, ATLAS {usd(N['ATLAS']['blend']['p50'])}",
         "level": "info"},
    ]
    tables = [
        {"title": "Scorecard: every live member (LIT at LIT size, ATLAS at $500 a trade, after costs)",
         "columns": ["Member", "2026", "2021-25", "Worst year", "Losing streak 2026 / 2021-25", "Max DD 2026 / 2021-25",
                     "Variants tried", "Survives N tries (DSR 95%, estimate)", "Next month P10/P50/P90 (2026)", "Next month (blend)"],
         "rows": rows},
        {"title": "Scorecard: PF (net $, trades) by year", "columns": ["Member"] + list(ys), "rows": yrows},
        {"title": "Scorecard: 2026 month by month (net $)", "columns": ["Month"] + [NM[m] for m in M], "rows": mrows},
        {"title": "Scorecard: ATLAS 2021-25 before and after costs ($500 a trade)",
         "columns": ["Member", "Trades", "Median stop pts 2021-25 / 2026", "Before costs", "Costs", "Net", "Net at LIT's cost rule", "2026 net"],
         "rows": crows},
        {"title": "Scorecard: ATLAS 2021-25 by VIX band (prior close; Athena session table)",
         "columns": ["VIX band", "Trades", "Median stop pts", "Before costs", "Costs", "Net", "2026 (net)"], "rows": vrows},
        {"title": "Scorecard: next month (21 sessions), P10 / P50 / P90 $ (chance of a losing month)",
         "columns": ["Member", "From 2026 alone", "From 2021-25 alone", "Blend 50/50"], "rows": nrows},
        {"title": "Scorecard: bars used (live / 2026 backtest / 2021-25 backtest)",
         "columns": ["Member", "Live", "2026 backtest", "2021-25 backtest", "Effect"], "rows": res_rows},
    ]
    cw = r["concentration"]["ATLAS"]["2021-25"]
    findings = [
        {"text": f"All four members made money in 2026 (LIT {usd(P['LIT']['2026']['net'])}, EMA {usd(P['EMA']['2026']['net'])}, MACD {usd(P['MD']['2026']['net'])}, S/R {usd(P['SR']['2026']['net'])}) and lost in 2021-25 (LIT {usd(P['LIT']['2021-25']['net'])}, EMA {usd(P['EMA']['2021-25']['net'])}, MACD {usd(P['MD']['2021-25']['net'])}, S/R {usd(P['SR']['2021-25']['net'])}).", "kind": "evidence"},
        {"text": f"ATLAS's 2021-25 loss is mostly costs: {usd(A25['gross'])} before costs, {usd(-A25['comm'])} commission, {usd(-A25['slip'])} slippage. Median stop {A25['med_stop']} pts (9 micros) vs {A6['med_stop']} pts (5 micros) in 2026, so the same ticks cost about twice the share of the risk.", "kind": "evidence"},
        {"text": f"Where the ATLAS 2021-25 loss sits: 2024 {cw['year']['2024']['share']}%, 2022 {cw['year']['2022']['share']}%, 2023 {cw['year']['2023']['share']}%; VIX under 15 {cw['vix']['VIX <15']['share']}%; Fridays {cw['weekday']['Fri']['share']}% (Wednesdays made money in every member); worst 5 of 51 months {cw['months']['worst10pct_share_of_loss']}%.", "kind": "evidence"},
        {"text": "ATLAS has no LIT-type resolution gap: EMA and S/R are 5m everywhere, and MACD's 2026 replay on 5m only gives the identical trades (0 of 2,638 setups differ). LIT's 2021-25 line is 5m-only entries, a different execution than live.", "kind": "evidence"},
        {"text": "Picking S/R variants on Jan-Jun did not beat chance in the stored grid (PBO estimate 0.5, rank correlation with Jul-Oct 0.02); MACD's ranking held better (PBO 0.33, the live MACD variant is top-decile in every period).", "kind": "math"},
        {"text": "The deflated-Sharpe and PBO numbers are estimates: they assume pure-noise tries and use correlated grids, so the true number of independent tries is unknown.", "kind": "hypothesis"},
        {"text": "ATLAS's 12-tick entry / 10-tick stop slippage came from 3 real fills (round 4: mean +4.9 ticks over 9 signals; stops still unmeasured); the 2021-25 ATLAS result swings from " + usd(A25["net"]) + " to " + usd(A25["net_lit_costs"]) + " on it.", "kind": "unverified"},
    ]
    nxt = ["Measure ATLAS's real entry and stop slippage on every routed fill (the single number that decides whether ATLAS's history is break-even or a big loss).",
           "Re-run this scorecard monthly with the new month added (python -X utf8 research/aegis/regime/run_scorecard.py) and compare the month to the P10-P90 range."]
    files = ["research/aegis/regime/PREREG3.md", "research/aegis/regime/SCORECARD.md", "research/aegis/regime/scorecard.json",
             "research/aegis/regime/run_scorecard.py"]
    return cards, tables, findings, nxt, files


def round4():
    """Round 4 (PREREG4.md): ATLAS real entry slippage, cost cases, small-stop rule."""
    path = os.path.join(HERE, "results4.json")
    if not os.path.exists(path):
        return None
    r = json.load(open(path, encoding="utf-8"))
    FS, C, RU = r["fill_stats"], r["cases"], r["rule"]
    ps, pf = FS["per_signal"], FS["per_fill"]
    H1, H2, OLD = "Jan-Jun 2026", "Jul-Dec 3 2026", "2021-25"
    HON = "measured mean (honest)"
    fill_rows = [[x["minute"], {"EMA": "EMA", "MD": "MACD", "SR": "S/R"}[x["member"]] + (" buy" if x["dir"] > 0 else " sell"),
                  x["account"], str(x["micros"]), f"{x['ticks']:+g}"] for x in r["fills"]]
    order = ["current (12 in / 10 out)", "measured P90 (stress)", "honest high (95% band)", HON, "measured median", "LIT rule (1 in / 2 out)"]
    lab = {"current (12 in / 10 out)": "Today (12 in / 10 out)", "measured P90 (stress)": "Measured P90 (stress)",
           "honest high (95% band)": "Honest band top", HON: "Measured mean (HONEST)", "measured median": "Measured median",
           "LIT rule (1 in / 2 out)": "LIT's rule = band bottom"}
    case_rows = []
    for c in order:
        a = C[c]["ATLAS"]
        case_rows.append([lab[c], f"+{C[c]['extra_ticks'][0]:g} / +{C[c]['extra_ticks'][1]:g}", usd(a[H1]["net"]), usd(a[H2]["net"]),
                          f"{usd(a[OLD]['net'])} (PF {a[OLD]['pf']}, {usd(a[OLD]['per_month'])}/mo)", usd(a[OLD]["max_dd"])])
    b = RU["base"][HON]
    rule_rows = [["Today", usd(b[H1]["net"]), usd(b[H2]["net"]), usd(b[OLD]["net"]), f"{b[H2]['tpw']:.2f}", f"{b[H1]['p10']}%", "-"]]
    for v, o in RU["variants"].items():
        h = o[HON]
        rule_rows.append([v, usd(h[H1]["net"]), usd(h[H2]["net"]), usd(h[OLD]["net"]), f"{h[H2]['tpw']:.2f}", f"{h[H1]['p10']}%",
                          "REJECT (pick)" if v == RU["pick"] else "REJECT"])
    hc, cc = C[HON]["ATLAS"], C["current (12 in / 10 out)"]["ATLAS"]
    cards = [
        {"label": "ATLAS real entry slippage", "value": f"+{ps['mean']:g} ticks",
         "note": f"Mean of {ps['n']} signals ({pf['n']} account fills, Nov 6 - Dec 2): median +{ps['median']:g}, P90 +{ps['p90']:g}; Nov 6-20 averaged +{FS['nov6_20_signals']['mean']:g}, Nov 27 - Dec 2 {FS['nov27_dec2_signals']['mean']:g}. Model today: +11. Stop exits: none measured.",
         "level": "warn"},
        {"label": "ATLAS 2021-25 at honest costs", "value": usd(hc[OLD]["net"]),
         "note": f"PF {hc[OLD]['pf']}, about break-even (today's cost model: {usd(cc[OLD]['net'])}); 2026 {usd(hc['2026']['net'])}. Band {usd(C['honest high (95% band)']['ATLAS'][OLD]['net'])} to {usd(C['LIT rule (1 in / 2 out)']['ATLAS'][OLD]['net'])}.",
         "level": "info"},
        {"label": "ATLAS small-stop rule", "value": "REJECT",
         "note": f"Skip / half size under 15-30 pts: none beats today on Jan-Jun 2026 (2026's small-stop trades won); helps 2021-25 only. Holm 1.0.",
         "level": "bad"},
    ]
    tables = [
        {"title": "ATLAS live entry fills (ticks worse than the backtest's fill, which already pays 1 tick)",
         "columns": ["ET minute", "Member", "Account", "Micros", "Ticks"], "rows": fill_rows},
        {"title": "ATLAS ($500 a trade) under each cost case (extra ticks: entry / stop exit)",
         "columns": ["Case", "Extra ticks", "Jan-Jun 2026", "Jul-Dec 3 2026", "2021-25", "2021-25 max DD"], "rows": case_rows},
        {"title": "ATLAS small-stop rule at honest costs (pick on Jan-Jun 2026)",
         "columns": ["Variant", "Jan-Jun 2026", "Jul-Dec 3 2026", "2021-25", "Trades/wk Jul-Dec", "50K 2-wk pass Jan-Jun", "Verdict"],
         "rows": rule_rows},
    ]
    findings = [
        {"text": f"ATLAS's 2021-25 result depends on one number, the entry slippage: {usd(cc[OLD]['net'])} at today's +11 ticks, {usd(hc[OLD]['net'])} at the measured +{ps['mean']:g}, {usd(C['LIT rule (1 in / 2 out)']['ATLAS'][OLD]['net'])} at LIT's rule; it breaks even near +5.7 ticks.", "kind": "math"},
        {"text": "The 4 Nov 6-20 fills on ATLAS's own account were 9-21 ticks worse; the 11 fills since Nov 27 (Rapid and the combo Builder accounts) were 22 ticks better to 3 worse. Why is not recorded in the cloud.", "kind": "evidence"},
        {"text": "No ATLAS exit fill price exists in the cloud: the ledger books stop exits at the model's prices (Nov 6 / Nov 18 P&Ls match the model within a cent).", "kind": "evidence"},
        {"text": "Small-stop ATLAS trades made money in 2026 (+$6,310 on 7 trades under 15 pts in Jan-Jun) and lost in 2021-25 (-$11,453 on 197), so a stop-size rule cannot pass the Jan-Jun pick.", "kind": "evidence"},
        {"text": "Whether the Nov 27 - Dec 2 fills mean ATLAS's slippage really fell (for example fast entry) or were luck cannot be told from 9 signals.", "kind": "hypothesis"},
    ]
    nxt = ["Pull the PC's NinjaTrader exit prices (logs/exec_audit/orders.jsonl) and log ATLAS stop fills; costs.py keeps 10 ticks until about 10 are measured.",
           "Re-measure ATLAS entries after 20 more signals, split by account (ATLAS's own vs combo / Rapid) before touching engine/costs.py."]
    files = ["research/aegis/regime/PREREG4.md", "research/aegis/regime/RESULTS4.md", "research/aegis/regime/results4.json",
             "research/aegis/regime/run_round4.py"]
    return cards, tables, findings, nxt, files


def main():
    r = json.load(open(os.path.join(HERE, "results.json"), encoding="utf-8"))
    b = r["base"]
    R = r["rules"]

    def lit(s, sp):
        return s["lit"][sp]

    def row(nm, s, sp, md):
        x = lit(s, sp)
        ev = s["eval"].get(sp, {}).get("p10") if sp in s["eval"] else x.get("p10")
        return [SPN[sp], nm if md is None else f"{nm} ({md})", f"{x['tpw']:.2f}", f"{x['pf']:.2f}", usd(x["net"]),
                usd(x["per_month"]), usd(x["dd"]), f"{ev:.1f}%"]

    cols = ["Period", "Version", "Trades/week", "PF", "Net $", "$/month", "Max DD $", "50K pass in 2 wks"]

    def rule_table(nm, title):
        rows = []
        for sp in ("H1", "H2", "2021-25"):
            rows.append(row("live LIT", b, sp, None))
            rows.append(row(nm, R[nm]["A"]["stats"], sp, "next setup may trade"))
            rows.append(row(nm, R[nm]["B"]["stats"], sp, "skip only"))
        return {"title": title + " (2021-25 pass % = live-size path; no eval model there)", "columns": cols, "rows": rows}

    rem_rows = []
    for nm in ("R01", "R02", "R03"):
        for sp in ("H1", "H2", "2021-25"):
            c = R[nm]["B"]["changes"][sp]
            if c["removed"]:
                rem_rows.append([nm, SPN[sp], str(c["removed"]), f"{c['removed_win']} / {c['removed_loss']}", usd(c["removed_usd"])])

    r01, r02, r03 = (R[k]["A"]["stats"]["lit"] for k in ("R01", "R02", "R03"))
    d = lambda s, sp: s[sp]["net"] - b["lit"][sp]["net"]   # noqa: E731
    of = [x for x in r["facts"] if x["day"] in set(r["meta"]["of_sessions"])]
    ofc = [x for x in of if x["R03"].get("pattern") is not None]
    pat = sum(1 for x in ofc if x["R03"]["pattern"])
    rm3 = R["R03"]["B"]["changes"]["H2"]

    out = {
        "v": 1, "lane": "regime", "title": "LIT + ATLAS filter tests",
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "status": "done",
        "headline": "None of tonight's filters makes more money in 2026: LIT R01-R03, news-day skips and the ATLAS 09:30 skip are all rejected (R03 has too little data). Live bots stay as they are.",
        "verdict": "REJECT (R01, R02, news-day A/B, ATLAS 09:30 skip) / INSUFFICIENT DATA (R03)",
        "cards": [
            {"label": "R01 target too far", "value": "REJECT",
             "note": f"Jan-Jun {usd(d(r01, 'H1'))}, Jul-Dec {usd(d(r01, 'H2'))}, {r01['H2']['tpw']:.1f} trades/wk; it does fix 2021-25 ({usd(d(r01, '2021-25'))})",
             "level": "bad"},
            {"label": "R02 against a clean 2h move", "value": "REJECT",
             "note": f"Fired 2 times in {r['meta']['trades']} trades, both full-target winners; Jul-Dec {usd(d(r02, 'H2'))}, 2021-25 {usd(d(r02, '2021-25'))}",
             "level": "bad"},
            {"label": "R03 order-flow exhaustion", "value": "NOT ENOUGH DATA",
             "note": f"{len(ofc)} checkable trades on 53 order-flow days, pattern {pat} of {len(ofc)}; removing them cost {usd(rm3['removed_usd'], False)}",
             "level": "warn"},
            {"label": "Live LIT (base)", "value": f"{usd(b['lit']['H1']['per_month'])}/mo",
             "note": f"Jan-Jun PF {b['lit']['H1']['pf']}; Jul-Dec 3 {usd(b['lit']['H2']['per_month'])}/mo PF {b['lit']['H2']['pf']}; 2021-25 {usd(b['lit']['2021-25']['per_month'])}/mo",
             "level": "info"},
            {"label": "Change to the live bot", "value": "None", "note": "Paper research only; nothing for the owner to approve", "level": "ok"},
        ],
        "tables": [
            {"title": "Verdicts (net $ change vs live LIT, next setup may trade)",
             "columns": ["Rule", "Verdict", "Jan-Jun", "Jul-Dec 3", "2021-25", "Trades/week Jul-Dec"],
             "rows": [["R01 target feasibility", "REJECT", usd(d(r01, "H1")), usd(d(r01, "H2")), usd(d(r01, "2021-25")), f"{r01['H2']['tpw']:.2f}"],
                      ["R02 efficiency regime", "REJECT", usd(d(r02, "H1")), usd(d(r02, "H2")), usd(d(r02, "2021-25")), f"{r02['H2']['tpw']:.2f}"],
                      ["R03 sweep exhaustion", "NOT ENOUGH DATA", usd(d(r03, "H1")), usd(d(r03, "H2")), usd(d(r03, "2021-25")), f"{r03['H2']['tpw']:.2f}"],
                      ["live LIT", "-", usd(b["lit"]["H1"]["net"]), usd(b["lit"]["H2"]["net"]), usd(b["lit"]["2021-25"]["net"]), f"{b['lit']['H2']['tpw']:.2f}"]]},
            rule_table("R01", "R01: skip when the target is > 1.5x the usual move left in the day"),
            rule_table("R02", "R02: skip when fighting a clean 2-hour move"),
            {"title": "Trades the filters removed (live size)", "columns": ["Rule", "Period", "Removed", "Winners / losers", "Their P&L"],
             "rows": rem_rows},
            {"title": "R03 order-flow sample (53 days, Sep 27 - Nov 26)", "columns": ["What", "Count"],
             "rows": [["LIT trades on order-flow days", str(len(of))],
                      ["not checkable (under 10 earlier order-flow days)", str(len(of) - len(ofc))],
                      ["checkable", str(len(ofc))],
                      ["heavy sweep flow", str(sum(1 for x in ofc if x['R03']['c1_heavy']))],
                      ["level reclaimed", str(sum(1 for x in ofc if x['R03']['c2_reclaimed']))],
                      ["flow faded 50%+", str(sum(1 for x in ofc if x['R03']['c3_fading']))],
                      ["all three (trade allowed)", str(pat)]]},
        ],
        "findings": [
            {"text": "R01 removes the far-target trades (median target 445 pts vs 240). They hit the target far less often (9% vs 22% Jan-Jun), but in 2026 they still made money (+$2,615 Jan-Jun, +$433 Jul-Dec), so skipping them loses money.", "kind": "evidence"},
            {"text": "The same R01 trades lost money in every year 2021-2025 (-$4,877 in total): removing them turns 2021-25 from -$4,338 to +$1,067 and cuts the worst drawdown from -$22,222 to -$19,217.", "kind": "evidence"},
            {"text": "R01 drops LIT to 1.8 trades a week in Jul-Dec (owner rule 2-4) and the 50K 2-week pass from 42.9% to 36.1% in Jan-Jun.", "kind": "evidence"},
            {"text": "At a LIT signal the 2 hours before are almost never a clean one-way move (median efficiency 0.12, 90th percentile 0.30), so R02 fires twice in 641 trades, and both times it removed a full-target winner.", "kind": "evidence"},
            {"text": "Order-flow bars are stamped at the bar OPEN and line up with the TradingView bars (91% of closes within 1 point).", "kind": "evidence"},
            {"text": "9 trades cannot show a real effect; the exhaustion pattern appeared in 1 of 10 checkable LIT setups, so as a keep-only rule it would leave far under 2 trades a week.", "kind": "math"},
            {"text": "Why the order-flow volume is about a quarter of the TradingView volume was not checked.", "kind": "unverified"},
        ],
        "next": [
            "Run R03 again when the PC's full order-flow year reaches the cloud (pre-registered, nothing to change).",
            "Record every LIT signal with its F, ER and flow facts in the R04 shadow log, so these rules can be checked forward on live signals without trading them.",
        ],
        "files": ["research/aegis/regime/PREREG.md", "research/aegis/regime/RESULTS.md", "research/aegis/regime/results.json",
                  "research/aegis/regime/run_regime.py"],
    }
    for rr in (round2(), round3(), round4()):
        if rr:
            for k, v in zip(("cards", "tables", "findings", "next", "files"), rr):
                out[k] = out[k] + v if k != "cards" else out[k][:-1] + v + out[k][-1:]
    if os.path.exists(os.path.join(HERE, "scorecard.json")):
        out["title"] = "LIT + ATLAS filter tests and robustness scorecard"
        out["headline"] = ("Tonight's filters are all rejected (live bots unchanged). Scorecard: all four live members made money in 2026 "
                           "and lost in 2021-25; ATLAS's 2021-25 loss is mostly its slippage cost on small-stop, calm (VIX < 15) days.")
        out["verdict"] = out["verdict"] + " / SCORECARD: descriptive, nothing to adopt"
    if os.path.exists(os.path.join(HERE, "results4.json")):
        out["headline"] = ("Tonight's filters are all rejected (live bots unchanged). ATLAS's real entry slippage measures about +5 ticks "
                           "(9 signals), not +11: at that cost ATLAS 2021-25 is about break-even instead of a big loss; the small-stop rule is rejected.")
        out["verdict"] = out["verdict"] + " / ATLAS small-stop rule: REJECT"
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    s = json.dumps(out, indent=1, ensure_ascii=False)
    assert len(s.encode()) < 200_000
    open(OUT, "w", encoding="utf-8").write(s + "\n")
    print(OUT, len(s), "bytes")


if __name__ == "__main__":
    main()
