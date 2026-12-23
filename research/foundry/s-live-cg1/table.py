"""results.json -> the tables of RESULT.md (printed as markdown)."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(os.path.join(HERE, "results.json")))
M = r["mffu"]
P4 = ["2021-10..2025-12", "2026H1", "2026Jul1-Oct16", "FRESH Oct17-Dec17"]


def pc(x):
    return "-" if x is None else f"{x:.0%}"


def money(x):
    return "-" if x is None else (f"-${-x:,.0f}" if x < 0 else f"${x:,.0f}")


rows = []
for b in ("LIT", "ATLAS"):
    s = r["bots"][b]
    per = {p["name"]: p for p in s["periods"]}
    rows.append((f"live {b}", s["cg1_failed"], per, b))
for k in ("IBX", "COMBOA", "PBIB", "PBOD"):
    v = r["passes"][k]
    per = {p["name"]: p for p in v["periods"]}
    rows.append((k, v["failed"], per, k))
print("| strategy | CG-1 | $/mo 2021-25 / 2026 H1 / Jul-Oct16 / FRESH | max DD (worst period) | trades/wk (21-25 / 2026) | funded 25K 1st payout: from $0 (all / 2026 days) / from $429 by Jan 31 | B50 / B25 eval pass (all / 2026 days) |")
print("|---|---|---|---|---|---|---|")
for nm, failed, per, k in rows:
    cg = "PASS" if not failed else "FAIL: " + ", ".join(failed)
    mo = " / ".join(money(per[p]["usd_month"]) for p in P4)
    dd = max(per[p]["max_dd"] for p in P4)
    tw = f"{per[P4[0]]['per_week']} / {per[P4[1]]['per_week']}"
    m = M[k]
    f = f"{pc(m['F25_all']['first_payout'])} / {pc(m['F25_2026']['first_payout'])} / {pc(m['NOW_all']['first_payout_jan'])} ({pc(m['NOW_2026']['first_payout_jan'])})"
    e = f"{pc(m['B50_all']['eval_pass'])} / {pc(m['B50_2026']['eval_pass'])} ; {pc(m['B25_all']['eval_pass'])} / {pc(m['B25_2026']['eval_pass'])}"
    print(f"| {nm} | {cg} | {mo} | {money(dd)} | {tw} | {f} | {e} |")
print()
print("| stream | B50 pass / blown before payout | B25 pass / blown | Rapid 25K pass / 1st payout | F25 1st payout / blown / owner $/mo | from $429: 1st payout by Jan 31 / blown | (all days ; 2026 days) |")
print("|---|---|---|---|---|---|---|")
for k in ("LIT", "ATLAS", "IBX", "COMBOA", "PBIB", "PBOD", "ATLAS+IBX", "LIT+IBX"):
    m = M[k]
    c = []
    for acc, f in (("B50", lambda x: f"{pc(x['eval_pass'])} / {pc(x['blown_before_payout'])}"),
                   ("B25", lambda x: f"{pc(x['eval_pass'])} / {pc(x['blown_before_payout'])}"),
                   ("R25", lambda x: f"{pc(x['eval_pass'])} / {pc(x['first_payout'])}"),
                   ("F25", lambda x: f"{pc(x['first_payout'])} / {pc(x['blown_before_payout'])} / {money(x['owner_usd_month'])}"),
                   ("NOW", lambda x: f"{pc(x['first_payout_jan'])} / {pc(x['blown_jan'])}")):
        c.append(f"{f(m[acc + '_all'])} ; {f(m[acc + '_2026'])}")
    print(f"| {k} | " + " | ".join(c) + " | |")
print()
print("corr (daily $, 2021-10 -> 2026-12-17):", r["corr_days"])
