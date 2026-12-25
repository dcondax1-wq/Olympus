"""Writes findings.jsonl from results.json / control.json / power.json (no hand-typed statistics where a file has them)."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); J = lambda f: json.load(open(f"{H}/{f}"))
R = {r["id"]: r for r in J("results.json")["rules"]}; C, P = J("control.json"), J("power.json"); out = []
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
    if k.startswith("REAL"): g, s, v, so = "B", "waiting", "has a real but small effect in crypto, 2020-2026", "First in line when NQ's tick year arrives. Rule stays frozen; no money on it from one year"
    elif i in ("S07P", "S08P", "S09P"): g, s, v, so = "C", "waiting", "shows nothing we can use in crypto; it is not the real rule", "Says little about the real rule, which needs 5-10 book levels"
    elif k.startswith("WEAK +"): g, s, v, so = "C", "waiting", "is mostly the price move itself, flow adds little" if not flow else "leans the right way in crypto but misses a check", "Second in line on NQ"
    elif k.startswith("WEAK -"): g, s, v, so = "C", "waiting", "leans the wrong way in crypto", "Expect nothing on NQ; do not flip it either"
    elif i == "D09": g, s, v, so = "C", "waiting", "just misses in the main session but repeats in two others", "Second in line on NQ"
    else: g, s, v, so = "C", "waiting", "shows no usable effect in crypto over seven years", "Low priority: a good NQ year for it is more likely luck"
    add(REG[i], f"{SHORT[i]} {v}", g, s, p["n"], f"{p['g']:+.3f} R a trade before, {p['net']:+.3f} R after NQ-sized costs, PF {p['pf']}, side p {r['side']['p']:.4f}; flow adds {c.get('adds', float('nan')):+.3f} R over price", so)
F = P["FAMILY of 5 (one unit each, R a day, one market)"]
mx = max(v["gross"]["chance_one_year_shows_it_pct"] for k, v in P.items() if "trades_a_year" in v["gross"])
add("mind", "One NQ tick year cannot prove any single one of these rules if its effect is as small as in crypto", "B", "kept", None, f"best rule: {mx}% chance to show in one year; the five together {F['gross']['chance_one_year_shows_it_pct']}% before costs", "Judge the five as one pre-registered basket and keep collecting ticks; never fund on one year", "Avoids paying eval fees for luck")
add("tape", "Go-with-the-flow rules have a mechanism in crypto, stand-in-front-of-the-flow rules do not", "B", "kept", None, "5 of 5 rules that pass are continuation; 0 of 7 fades pass", "Start NQ reading from 'who is pushing', not from 'who is trapped'")
add("tape", "The flow edge shrinks to nearly nothing after costs in 2025-26 for following big trades (S10) and big vs small lots (D04)", "B", "kept", None, f"after costs: S10 {C['S10']['eras_g_net']['2025-26'][1]:+.3f} R, D04 {C['D04']['eras_g_net']['2025-26'][1]:+.3f} R", "Weigh the newest NQ months most")
add("fills", "The small flow edges survive entering one minute late, so our 1-5 second speed is not what limits them", "B", "kept", None, f"US session, before costs: D03 {C['D03']['late_g_us']:+.3f}, D08 {C['D08']['late_g_us']:+.3f}, S05 {C['S05']['late_g_us']:+.3f} R", "Work on costs and size, not on speed, for this family")
add("data", "Binance publishes every futures trade with the aggressor side since 2020, free; two days (2022-09-12/13) are duplicated in the files", "B", "kept", None, "about 89 GB for BTC and ETH", "Use it as a method lab; skip repeated trade ids", src="https://data.binance.vision")
open(f"{H}/findings.jsonl", "w").write("".join(json.dumps(o) + "\n" for o in out)); print(len(out)); [print(o["id"], o["grade"], o["claim"], "|", o["effect"]) for o in out]
