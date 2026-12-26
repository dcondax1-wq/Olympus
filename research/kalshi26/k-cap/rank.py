"""Ranks every strategy by honest dollars a week. Reads claims.json (one row a strategy, written by hand after the re-check), writes ../ranking.json.
Honest = the measured edge cut in half (it was picked for looking good), one contract per $100 of bankroll (k-size's rule for an unproven edge), never
over 2% of the bankroll or a quarter of the size seen on offer. low = the low end of the 95% range, not cut. Verdicts: paper = keep betting on paper; watch = record only, $0 counted; dead = loses or
proven nothing; guard = a rule that saves money, not one that makes it."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import kx
ORDER = {"paper": 0, "watch": 1, "guard": 2, "dead": 3}


def dollars(r, bank):
    """r: price, cents (net a contract), lo / hi (net a contract, cents), week (bets a week), room (contracts on offer)"""
    if r["verdict"] == "guard" or r.get("cents") is None or not r.get("price"):
        return {"mid": 0.0, "low": 0.0, "contracts": 0}
    cost = r["price"] + kx.fee(r["price"]) * (0 if r.get("maker") else 1)
    room = (r.get("room") or 0) * .25
    e = r["cents"] / 200 if r["cents"] > 0 else r["cents"] / 100
    room = min(room, bank // 100)
    mid, n = kx.weekly(bank, e, cost, room, r["week"] or 0)
    low, _ = kx.weekly(bank, min(e, r["lo"] / 100), cost, room, r["week"] or 0)
    return {"mid": round(mid, 2), "low": round(low, 2), "contracts": n}


def main():
    rows = json.load(open(os.path.join(HERE, "claims.json"), encoding="utf-8"))
    for r in rows:
        r["perWeek"] = {str(b): dollars(r, b) for b in (100, 1000)}
        if r["verdict"] in ("watch", "dead") and r["perWeek"]["100"]["mid"] > 0:       # not shown to work: what it WOULD make is kept apart
            r["ifReal"] = r["perWeek"]
            r["perWeek"] = {b: {"mid": 0.0, "low": min(0.0, v["low"]), "contracts": v["contracts"]} for b, v in r["ifReal"].items()}
    rows.sort(key=lambda r: (ORDER[r["verdict"]], -r["perWeek"]["1000"]["mid"], -(r.get("ifReal") or r["perWeek"])["1000"]["mid"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    json.dump({"v": 1, "at": "2026-12-26", "kind": "estimate, paper only", "rule": __doc__.split("\n", 1)[1].strip().replace("\n", " "), "strategies": rows},
              open(os.path.join(HERE, "..", "ranking.json"), "w", encoding="utf-8", newline="\n"), indent=1, ensure_ascii=False)
    for r in rows:
        print(r["rank"], r["verdict"], r["id"], r["perWeek"]["100"], r["perWeek"]["1000"])


if __name__ == "__main__":
    main()
