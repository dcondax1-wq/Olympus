"""Writes findings.jsonl from results.json / control.json / power.json (no hand-typed statistics where a file has them)."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); J = lambda f: json.load(open(f"{H}/{f}"))
R = {r["id"]: r for r in J("results.json")["rules"]}; C, P = J("control.json"), J("power.json"); B = J("sibling.json"); out = []
REG = dict(S01="tape", S02="tape", S03="levels", S04="levels", S05="tape", S06="book", S07P="book", S08P="book", S09P="book", S10="tape", S11="levels", D01="tape", D02="tape", D03="tape", D04="tape",
           D05="clock", D06="tape", D07="tape", D08="tape", D09="levels", D10="tape", D11="levels", D12="cross")
SHORT = dict(S01="Fading a new high that cumulative delta does not confirm (S01)", S02="Fading absorption at the session extreme (S02)", S03="Following three stacked imbalances (S03)",
             S04="Fading an exhaustion print at the extreme (S04)", S05="Buying a breakout that cumulative delta confirms (S05)", S06="Order book imbalance burst, 5-minute hold (S06)",
             S07P="Rough depth-imbalance stand-in for S07 (+-1% depth)", S08P="Best-level stand-in for pulled offers (S08)", S09P="Best-level stand-in for a wall that holds (S09)", S10="Following the biggest trades (S10)",
             S11="Fading a failed first-hour breakout with trapped traders (S11)", D01="30-minute order imbalance continues (D01)", D02="Fading price that moved less than the flow says (D02)",
             D03="Toxic flow (VPIN) continues (D03)", D04="Following big lots against small lots (D04)", D05="First half hour predicts the last, flow confirmed (D05)", D06="Long one-sided runs of minutes continue (D06)",
             D07="Fading a price shock with balanced flow (D07)", D08="A price shock with one-sided flow continues (D08)", D09="Buying the pullback to a moving point of control (D09)", D10="Burst of trading activity continues 10 minutes (D10)",
             D11="Fading P / b profile bars at a 60-minute extreme (D11)", D12="The bigger market leads the smaller at 5-10 minutes (D12)")
def add(region, claim, grade, status, n, eff, so, money=None, src="research/flowbase/m-crypto/RESULT.md", market="crypto"):
    assert len(claim) < 180, claim
    out.append({"id": f"m-crypto-{len(out) + 1:02d}", "region": region, "claim": claim, "grade": grade, "status": status, "market": market, "n": n, "effect": eff, "so_what": so, "money": money, "source": src, "asof": "2026-12-25"})
for i, r in R.items():
    k, c, p = r["class"], C.get(i, {}), r["primary"]; flow = c.get("p", 1) < .05
    if k.startswith("REAL"): g, s, v, so = "B", "waiting", "makes a little in crypto at NQ-sized costs, but flow is not shown to be the reason", "Runs frozen on NQ's tick year like the rest; no head start, compare it with the same setup without flow"
    elif i in ("S07P", "S08P", "S09P"): g, s, v, so = "C", "waiting", "shows nothing we can use in crypto; it is not the real rule", "Says little about the real rule, which needs 5-10 book levels"
    elif k.startswith("WEAK +"): g, s, v, so = "C", "waiting", "leans the right way in crypto but misses a check", "No head start on NQ"
    elif k.startswith("WEAK -"): g, s, v, so = "C", "waiting", "leans the wrong way in crypto", "Expect nothing on NQ; do not flip it either"
    elif i == "D09": g, s, v, so = "C", "waiting", "just misses in the main session but repeats in two others", "No head start on NQ"
    elif i == "S06": g, s, v, so = "C", "waiting", "shows no usable effect in the ten months of crypto quotes that exist", "Low priority: a good NQ year for it is more likely luck"
    else: g, s, v, so = "C", "waiting", "shows no usable effect in crypto over seven years", "Low priority: a good NQ year for it is more likely luck"
    add(REG[i], f"{SHORT[i]} {v}", g, s, p["n"], f"{p['g']:+.3f} R a trade before, {p['net']:+.3f} R after NQ-sized costs, PF {p['pf']}, side p {r['side']['p']:.4f}" + (f"; flow adds {B[i]['A'][0]:+.3f} R over the same setup without flow (p {B[i]['A'][3]:.2f})" if i in B else ""), so)
F = P["FAMILY of 5 (one unit each, R a day, one market)"]
mx = max(v["gross"]["chance_one_year_shows_it_pct"] for k, v in P.items() if "trades_a_year" in v["gross"])
add("mind", "One NQ tick year cannot prove any single one of these rules if its effect is as small as in crypto", "B", "kept", None, f"best rule: {mx}% chance to show in one year; the five together {F['gross']['chance_one_year_shows_it_pct']}% before costs", "Keep collecting ticks; never put account money on one good year", "Avoids paying eval fees for luck")
add("tape", "Buy / sell flow is not shown to add anything to the same price setup without it, in any of the six best rules", "B", "kept", sum(sum(v["n"]) for v in B.values()), "0 of 6 rules pass; " + ", ".join(f"{k} {v['A'][0]:+.3f} R (p {v['A'][3]:.2f})" for k, v in B.items()), "Always test a flow rule against its own setup with the flow line removed", "Saves building and paying for flow filters that only repeat the price")
add("tape", "Fading heavy flow (divergence, absorption, exhaustion, trapped traders) never worked in crypto over seven years", "B", "kept", None, "0 of 7 fade rules pass; all lose after costs", "Do not take a fade because the footprint 'shows absorption'")
add("tape", "One-sided price shocks (D08) lost money after costs in the main session in 2025 and 2026", "B", "kept", None, f"2025 {R['D08']['years']['2025']['net']:+.3f} R, 2026 {R['D08']['years']['2026']['net']:+.3f} R after NQ-sized costs", "A seven-year average can hide a dead edge: read the newest years first")
add("mind", "Heavy-volume minutes that close with the trend continue as well without big-lot flow as with it (S10)", "B", "kept", sum(B["S10"]["n"]), f"without {B['S10']['g'][1]:+.3f} R, with {B['S10']['g'][0]:+.3f} R before costs", "Volume and price carry it; no order flow feed needed to study this on NQ bars")
add("fills", "These small edges survive entering one minute late, so our 1-5 second speed is not what limits them", "B", "kept", None, f"US session, before costs: D03 {C['D03']['late_g_us']:+.3f}, D08 {C['D08']['late_g_us']:+.3f}, S05 {C['S05']['late_g_us']:+.3f} R", "Work on costs and size, not on speed, for this family")
add("data", "Binance publishes every futures trade with the aggressor side since 2020, free; but its monthly files miss or repeat whole days", "B", "kept", None, "about 89 GB for BTC and ETH", "Use it as a method lab; skip repeated trade ids, rebuild missing days from the daily files", src="https://data.binance.vision")
open(f"{H}/findings.jsonl", "w").write("".join(json.dumps(o) + "\n" for o in out)); print(len(out)); [print(o["id"], o["grade"], o["claim"], "|", o["effect"]) for o in out]
