"""results.json -> RESULT_TABLE.md (every variant x account x period, January from today, fleet)."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(H, "results.json")))
R, S = d["results"], list(d["results"])
L = ["# s-size full table (PREREG 7c0cea16). Each cell: 2026 Jan-Jun / 2026 Jul-Dec / 2021-25. Costs + fees in, open losses count.", "",
     "pass = eval pass % in 60 sessions (median sessions); blow = eval blown or stuck %; lost = funded accounts lost per 6-month slot;",
     "1st pay = first payout % in the slot (median sessions); pay/fee = owner $ paid per $ of fees; $/mo = owner $ a month after fees.",
     "Walk = the real history in order: trades/week, PF, max DD $.", ""]
names = {"B50": "Builder 50K eval (LIT+ATLAS)", "B25": "Builder 25K eval (LIT+ATLAS)", "R25": "Rapid EOD 25K eval", "F25": "Builder 25K funded from $0 (ATLAS)"}
f = lambda c, k: " / ".join(str(R[s]["cells"][c][k]) for s in S)
for acc, nm in names.items():
    L += [f"## {nm}", "", "| variant | pass | days | blow % | lost/slot | 1st pay % | days to pay | pay/fee | $/mo | walk tr/wk, PF, DD | Holm p | card |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for v in ["LIVE", "A10", "A20", "A30", "B", "C1", "C2"]:
        c = f"{v}|{acc}"
        w = " / ".join(f"{R[s]['walk'][c]['trades_week']}, {R[s]['walk'][c]['pf']}, {R[s]['walk'][c]['max_dd']}" for s in S)
        vd = d["verdict"].get(c)
        hp = "" if not vd else f"{vd['holm_p']:.2g}"
        L.append(f"| {v} | {f(c,'pass_pct')} | {f(c,'days_pass')} | {f(c,'blow_pct')} | {f(c,'funded_lost_per_slot')} | {f(c,'first_payout_pct')} | "
                 f"{f(c,'days_first_payout')} | {f(c,'pay_per_fee')} | {f(c,'usd_month')} | {w} | {hp} | {'YES' if vd and vd['card'] else ''} |")
    L.append("")
L += ["## Fleet cap D (5 slots on one day path: B50, B25, R25, R25, F25)", "", "| variant | $/mo | funded lost/slot | eval deaths/slot | pay/fee | Holm p |", "|---|---|---|---|---|---|"]
for v in ["LIVE", "D500", "D1000", "D1500"]:
    g = lambda k: " / ".join(str(R[s]["fleet"][v][k]) for s in S)
    vd = d["verdict"].get(f"{v}|FLEET")
    L.append(f"| {v} | {g('usd_month')} | {g('funded_lost_per_slot')} | {g('eval_deaths_per_slot')} | {g('pay_per_fee')} | {'' if not vd else round(vd['holm_p'],3)} |")
L += ["", "## January from today's balances (18 sessions from Jan 5). Each cell: 2026 pool / 2021-25 pool", "",
      "| variant | Zlarior B50 pass / blown | Zlarior 25K #2 pass / blown | Rapid pass / blown | Rapid #2 pass / blown | ATLAS funded 1st payout / blown / $ to you |", "|---|---|---|---|---|---|"]
J = d["jan"]
for v in ["LIVE", "A10", "A20", "A30", "B", "C1", "C2"]:
    cells = []
    for n in ["Zlarior B50", "Zlarior 25K #2", "Rapid EOD 25K", "Rapid EOD 25K #2"]:
        cells.append(" / ".join(f"{J[p][f'{v}|{n}']['p_pass']:.0%}, {J[p][f'{v}|{n}']['p_blown']:.0%}" for p in J))
    a = " / ".join(f"{J[p][f'{v}|ATLAS funded']['p_first_payout']:.0%}, {J[p][f'{v}|ATLAS funded']['p_blown']:.0%}, ${J[p][f'{v}|ATLAS funded']['owner_usd']}" for p in J)
    L.append(f"| {v} | " + " | ".join(cells) + f" | {a} |")
open(os.path.join(H, "RESULT_TABLE.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
