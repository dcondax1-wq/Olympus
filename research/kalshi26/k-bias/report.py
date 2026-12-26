"""results.json + words.json -> REPORT.md.  Every number comes from the files."""
import json
from common import HERE
R = json.load(open(f"{HERE}/results.json")); W = json.load(open(f"{HERE}/words.json")); B = json.load(open(f"{HERE}/bets.json"))
g = lambda s: "no bets" if not s.get("n") else f"{s['cents']:+.1f}c ({s['per1']*100:+.0f}% per $1, {s['lo']*100:+.0f}% to {s['hi']*100:+.0f}%), n {s['n']}, {s['events']} events, t {s['t']}"
npick, ncheck = sum(R["pick_markets"].values()), sum(R["check_markets"].values())
L = ["# k-bias: which Kalshi questions are badly priced?", "", f"Written by `report.py`, {R['at']}. Paper study. Rules set first in `PREREG.md`. Profit is after the real ask, the next hour's price if worse, and the fee.", "",
     "## In plain words",
     f"- Prices read: {npick} older markets to pick from, {ncheck} newer ones to check ({R['bets'][0]} + {R['bets'][1]} possible bets).",
     f"- {R['defined']} price / time / kind cells exist, {R['counted']} had enough bets to count. The luck bar for that many looks is t {R['bar']}. **{len(R['carried'])} passed, {len(R['survive'])} held on the newer part.**",
     f"- With made-up results and no edge at all, the best of these cells still reaches t {R['placebo']['best_t_middle']} in a normal run and {R['placebo']['best_t_95']} in 1 of 20.",
     f"- {R['pick_positive']} of {R['counted']} cells made money on the older part, {R['same_sign']} of those did again on the newer part (10+ bets).", "",
     "## Best cells, older part and then the newer part", "| Bet | Older (pick) | Newer (check, read once) | |", "|---|---|---|---|"]
for x in R["cells"][:12]: L.append(f"| {x['cell'].replace(' | ', ', ')} | {g(x['pick'])} | {g(x['check'])} | {'holds' if x['survives'] else 'passed the bar, failed the check' if x['pick']['carried'] else 'luck range'} |")
try:
    T = json.load(open(f"{HERE}/third.json"))
    L += ["", "## The one near miss, read a third time", "Film review scores (KXRT): buy NO in the first hour with a real book. It was noticed after both parts were read, so only new data counts: older films, none seen before.", "", "| Side | Older films (closed before Nov 5) |", "|---|---|",
          f"| NO | {g(T['no'])} |", f"| YES | {g(T['yes'])} |", "", "It holds." if T["no"].get("lo", -1) > 0 else "It does not hold: the range includes a loss. Dropped."]
except FileNotFoundError: pass
L += ["", "## The word's own record", f"{sum(v['words'] for v in W['said'].values()):,} listed words in {sum(v['events'] for v in W['said'].values()):,} speeches and broadcasts (results only, no prices needed).", "", "| Said in earlier events of the same series | Times | Said again |", "|---|---|---|"]
L += [f"| {r['past'].replace(' of earlier events', '')} | {r['n']:,} | {r['said']*100:.0f}% |" for r in W["record"]]
L += ["", "And betting on that record at the real price:", "", "| Bet | Older | Newer |", "|---|---|---|"]
wr = [x for x in R["cells"] if x["cell"].startswith("word record")]
L += [f"| {x['cell'].replace(' | ', ', ')} | {g(x['pick'])} | {g(x['check'])} |" for x in wr] or ["| no cell reached 40 bets | | |"]
L += ["", "## Price against what happened (first quote of each market)", "| Kind | Price band | Older: price / happened | Newer: price / happened |", "|---|---|---|---|"]
for k in sorted(set(R["calibration_pick"]) | set(R["calibration_check"])):
    a, b = ({z["band"]: z for z in R[c].get(k, [])} for c in ("calibration_pick", "calibration_check")); h = lambda z: "-" if not z else f"{z['price']*100:.0f}% / {z['happened']*100:.0f}% (n {z['n']}, {z['events']} events)"
    for bd in ("0-10c", "10-25c", "25-50c", "50-75c", "75-90c", "90-100c"):
        if bd in a or bd in b: L.append(f"| {k} | {bd} | {h(a.get(bd))} | {h(b.get(bd))} |")
L += ["", "## Buying every \"say\" market blindly", "| Side | Older | Newer |", "|---|---|---|"] + [f"| {s.upper()} | {g(R['blind']['pick'][s])} | {g(R['blind']['check'][s])} |" for s in ("yes", "no")]
L += ["", "## What this cannot tell", f"- The older \"say\" prices are a random sample, not all: one request buys one market and ten lanes share two requests a second. {len({r['event'] for r in B['rows']})} events stand behind the best cell.",
      "- Hourly quotes show the best price, not how many contracts were on offer there.", "- Blind quotes at several times of one market are the same bet again: that is why whole events, not bets, are the unit of luck.",
      "- Earnings calls, politics, companies and science have too few priced markets here to judge.", "", "## Run it again", "`python listing.py; python candles.py; python candles.py say; python hist.py 420; python words.py; python study.py pick; python study.py check; python third.py fetch; python third.py read; python report.py`"]
open(f"{HERE}/REPORT.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
