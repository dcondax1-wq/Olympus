"""Learned-exit verdict (DESIGN.md pick + PASS rule, Holm over 4 picks). Reads the 4 result files, writes verdict.json."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
J = lambda f: json.load(open(os.path.join(HERE, f), encoding="utf-8"))  # noqa: E731
SP_A = ("Jan-Jun 2026", "Jul-Nov 2026", "2021-25")
SP_L = ("H1", "H2", "2021-25")


def lit_card(r, tag):
    b, pk = r["baseline"], r.get("pick")
    out = {"bot": "LIT", "run": tag, "pick": pk, "live_per_month": [b["lit"][s]["per_month"] for s in SP_L]}
    if not pk:
        return out | {"p": 1.0, "gates": {"beats live Jan-Jun": False}}
    o = r["options"][pk]
    out["pick_per_month"] = [o["lit"][s]["per_month"] for s in SP_L]
    g = {"net H1 > live": o["lit"]["H1"]["net"] > b["lit"]["H1"]["net"],
         "net Jul-Nov > live": o["lit"]["H2"]["net"] > b["lit"]["H2"]["net"],
         "2021-25 not below": o["lit"]["2021-25"]["net"] >= b["lit"]["2021-25"]["net"],
         "stress H1/H2 > live": all(o["stress"][s]["net"] > b["stress"][s]["net"] for s in ("H1", "H2")),
         "50K eval net both halves > live": all(o["eval"][s]["net"] > b["eval"][s]["net"] for s in ("H1", "H2")),
         "50K 2-week fail not up": all(o["eval"][s]["f10"] <= b["eval"][s]["f10"] for s in ("H1", "H2")),
         "trades/week same": all(o["lit"][s]["tpw"] == b["lit"][s]["tpw"] for s in SP_L)}
    out["eval"] = {s: [o["eval"][s]["net"], o["eval"][s]["p10"], o["eval"][s]["f10"]] for s in ("H1", "H2")}
    out["eval_live"] = {s: [b["eval"][s]["net"], b["eval"][s]["p10"], b["eval"][s]["f10"]] for s in ("H1", "H2")}
    return out | {"p": o["p"], "gates": g}


def atlas_card(r, tag):
    L, pk = r["live"]["ALL"], r.get("pick")
    out = {"bot": "ATLAS (3 members)", "run": tag, "pick": pk, "live_per_month": [L["money"][s]["per_month"] for s in SP_A]}
    if not pk:
        return out | {"p": 1.0, "gates": {"beats live Jan-Jun": False}}
    o = r["options"][pk]
    k0, k1 = r["atlas_25k"]["ATLAS live"], r["atlas_25k"][pk]
    out["pick_per_month"] = [o["money"][s]["per_month"] for s in SP_A]
    g = {"net Jan-Jun > live": o["money"][SP_A[0]]["net"] > L["money"][SP_A[0]]["net"],
         "net Jul-Nov > live": o["money"][SP_A[1]]["net"] > L["money"][SP_A[1]]["net"],
         "2021-25 not below": o["money"][SP_A[2]]["net"] >= L["money"][SP_A[2]]["net"],
         "stress 2026 halves > live": all(o["stress"][s]["net"] > L["stress"][s]["net"] for s in SP_A[:2]),
         "25K 2-week pass not down > 2": all(k1[s]["p10"] >= k0[s]["p10"] - 2 for s in SP_A[:2]),
         "25K fail+stuck not up > 2": all(k1[s]["dead10"] <= k0[s]["dead10"] + 2 for s in SP_A[:2]),
         "trades/week same": all(o["money"][s]["tpw"] == L["money"][s]["tpw"] for s in SP_A)}
    out["25k"] = {s: [k1[s]["p10"], k1[s]["dead10"], k1[s]["fund_paid_share_3m"], k1[s]["first_pay_med_sessions"]] for s in SP_A}
    out["25k_live"] = {s: [k0[s]["p10"], k0[s]["dead10"], k0[s]["fund_paid_share_3m"], k0[s]["first_pay_med_sessions"]] for s in SP_A}
    return out | {"p": o["p"], "gates": g}


def main():
    cards = [lit_card(J("lit_results.json"), "v1"), atlas_card(J("atlas_results.json"), "v1"),
             lit_card(J("lit_results_v2.json"), "v2"), atlas_card(J("atlas_results_v2.json"), "v2")]
    order = sorted(range(len(cards)), key=lambda i: cards[i]["p"])
    m, run = len(cards), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * cards[i]["p"]))
        cards[i]["holm_p"] = round(run, 4)
    for c in cards:
        ok = all(c["gates"].values())
        c["verdict"] = "PASS" if ok and c["holm_p"] < 0.05 else "WATCH" if ok else "NO"
        print(c["run"], c["bot"], c["pick"], c["verdict"], "holm", c["holm_p"],
              [k for k, v in c["gates"].items() if not v])
    json.dump({"cards": cards}, open(os.path.join(HERE, "verdict.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
