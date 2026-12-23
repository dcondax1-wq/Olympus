"""CG-1 (WAVE2_BRIEF 'Gate update 2026-12-23', s-gatecheck 1d262ca3) for books A and A-. -> results_cg1.json"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import combo as C, pick as PK, members as MB
H = C.H
F = json.load(open(os.path.join(C.HERE, "results_full.json")))
N = json.load(open(os.path.join(C.HERE, "results_neighbour.json")))
out = {}
for key, cap, P, pl, nb in (("A", 0.30, F["A"]["periods"], (F["placebo_direction"]["p"], F["placebo_time"]["p"]),
                             (F["A-"]["periods"][0]["net"], F["A+"]["periods"][0]["net"])),
                            ("A-", 0.20, N["periods"], (N["placebo_direction"]["p"], N["placebo_time"]["p"]), None)):
    mem, _, _ = PK.pick(cap=cap)
    bk = C.book_of(mem)
    w26 = bk[(bk["day"] >= "2026-01-01") & (bk["day"] <= H.END)]["usd"].sum()
    es = {}
    for m in mem:
        e = MB.member(m["lane"], m["id"], "ES")
        es[m["id"]] = round(float(e["usd"].sum()), 0) if e is not None and len(e) else None
    es_tot = sum(v for v in es.values() if v is not None)
    dsr1 = H.deflated_sharpe(PK.daily(bk, "2021-10-18", H.END), 1)["dsr"]
    mon = bk.groupby(bk["day"].dt.to_period("M"))["usd"].sum()
    ms = float(mon.max() / bk["usd"].sum())
    if nb is None:   # A-'s own neighbours: cap 0.10 / 0.30 (0.30 = A)
        lo, _, _ = PK.pick(cap=0.10)
        nb = (float(C.book_of(lo)[lambda t: (t["day"] >= PK.A) & (t["day"] <= PK.Z)]["usd"].sum()), F["A"]["periods"][0]["net"])
    chk = {"1_periods": all(p["net"] > 0 for p in P[:3]) and w26 > 0, "2_placebo": pl[0] <= 0.05 and pl[1] <= 0.05,
           "3_dsr_n1": dsr1 >= 0.95, "4_es_all": es_tot > 0, "5_neighbours": nb[0] > 0 and nb[1] > 0, "6_month": ms <= 0.40}
    out[key] = {"net_2026": round(float(w26), 0), "placebo": pl, "dsr_n1": dsr1, "es_all": es, "es_all_total": es_tot,
                "neighbours_2125": [round(x) for x in nb], "month_share": round(ms, 3), "checks": chk,
                "CG1": "PASS" if all(chk.values()) else "FAIL"}
json.dump(out, open(os.path.join(C.HERE, "results_cg1.json"), "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
