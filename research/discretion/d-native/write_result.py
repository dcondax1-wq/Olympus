"""Build the tables part of RESULT.md from results.json + mffu.json (the top 'answer' section is written by hand above the marker)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results.json")))
M = json.load(open(os.path.join(HERE, "mffu.json"))) if os.path.exists(os.path.join(HERE, "mffu.json")) else {}
FAM = {"orb": "Opening-range breakout", "ib_break": "IB break with the gap (IBX)", "opening_drive": "Opening drive",
       "trend_pullback": "Trend-day EMA20 pullback", "value_reversion": "Mean reversion to value", "gap": "Gap reversal / gap fill",
       "sweep_reversal": "Liquidity sweep reversal (ICT / LIT style)", "raschke": "Raschke patterns", "overnight": "Overnight range plays"}


def m(x):
    return "-" if x is None else f"${x:,.0f}"


def row(r):
    p = r["periods"]
    e = r["extras"]
    failed = [k for k, v in r["cg1"].items() if not v["ok"]]
    ev = M.get(f"{r['version']}_{r['mode']}")
    evs = "-"
    if ev:
        a = ev["all"]
        evs = (f"50K {a['B50']['p_pass']:.0%} ({a['B50']['pass_days_med']:.0f} d), 25K {a['B25']['p_pass']:.0%}, "
               f"Rapid {a['R25']['p_pass']:.0%}; 1st payout 50K {a['B50']['p_first_payout']:.0%}")
    aw = f"{m(e['avg_win'])} / {m(e['avg_loss'])}"
    return (f"| {r['version']} {r['mode']} | {p[0]['per_week']:.1f} | {p[0]['pf']} | {m(p[0]['net'])} / {m(p[1]['net'])} / "
            f"{m(p[2]['net'])} / {m(p[3]['net'])} | {m(p[0]['usd_month'])} | {m(e['max_dd'])} | {e['win_pct']}% | {aw} | "
            f"{e['avg_micros']} | **{r['cg1_passed']}/6** {'PASS' if r['cg1_pass'] else '(' + ', '.join(failed) + ')'} | {evs} |")


def main():
    L = ["## Every version, template vs native (NQ 5m, $1.90 + 1 tick a fill; nets = 2021-25 / 2026 H1 / Jul1-Oct16 / FRESH Oct17-Dec17)", ""]
    hdr = ("| version | trades/wk | PF 21-25 | net $ | $/month 21-25 | max DD (all) | win % | avg win / avg loss | avg micros | CG-1 | "
           "MFFU eval pass (all years, bootstrap) |\n|---|---|---|---|---|---|---|---|---|---|---|")
    seen = set()
    for fam in FAM:
        rs = [r for r in R if r["family"] == fam]
        if not rs:
            continue
        L += [f"### {FAM[fam]}", "", hdr]
        for r in rs:
            key = (r["mode"], tuple(round(p["net"]) for p in r["periods"]), r["extras"]["trades"])
            if r["mode"] == "template" and key in seen:
                L.append(f"| {r['version']} template | = the template twin above (same trigger) | | | | | | | | | |")
                continue
            seen.add(key)
            L.append(row(r))
        L.append("")
    L += ["CG-1 rule names: periods (net > 0 in 2021-25, 26H1, Jul-Oct and all 2026), placebo (side and time p <= 0.05), sharpe "
          "(DSR n=1 >= 0.95), es (ES net > 0), neighbours (both > 0 in 2021-25), month_share (best month <= 40%). Every number: "
          "results.json; every trade: trades/<version>_<mode>.csv.gz; MFFU detail incl. 2026-only pools: mffu.json."]
    body = "\n".join(L) + "\n"
    p = os.path.join(HERE, "RESULT.md")
    top = open(p, encoding="utf-8").read().split("<!-- tables -->")[0] if os.path.exists(p) else ""
    open(p, "w", encoding="utf-8").write(top + "<!-- tables -->\n" + body)


if __name__ == "__main__":
    main()
