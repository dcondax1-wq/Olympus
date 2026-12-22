"""s-book rule M (PREREG.md): pick members from research/foundry/leaderboard.json 'misses' using 2021-25 numbers ONLY.
    python -X utf8 research/foundry/s-book/pick.py [pf_floor]"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
P1 = "2021-10..2025-12"


def nb_net(n):
    if n.get("net_2021_25") is not None:
        return float(n["net_2021_25"])
    per = n.get("periods") or []
    return float(per[0]["net"]) if per else None


def members(pf_floor=1.15, path=None):
    d = json.load(open(path or os.path.join(ROOT, "research", "foundry", "leaderboard.json")))
    out, why = [], {}
    for x in d["misses"]:
        p = next((q for q in (x.get("periods") or []) if q["name"] == P1), None)
        if not p or p["trades"] < 50:
            why[x["id"]] = "no 2021-25 row with >= 50 trades"; continue
        if not p["net"] > 0:
            why[x["id"]] = f"2021-25 net {p['net']}"; continue
        if not float(p["pf"] or 0) >= pf_floor:   # "inf" is written as text since 12-22
            why[x["id"]] = f"2021-25 PF {p['pf']}"; continue
        nbs = [nb_net(n) for n in (x.get("neighbours") or [])]
        if any(v is None or v <= 0 for v in nbs):
            why[x["id"]] = f"neighbour 2021-25 net {nbs}"; continue
        out.append({"id": x["id"], "lane": x["lane"], "name": x["name"], "source": x.get("source"), "params": x.get("params"),
                    "p1": p, "nb_2021_25": nbs})
    return out, why


if __name__ == "__main__":
    m, _ = members(float(sys.argv[1]) if len(sys.argv) > 1 else 1.15)
    for x in m:
        print(x["id"], x["lane"], x["name"], x["p1"]["trades"], x["p1"]["pf"], x["p1"]["net"], x["nb_2021_25"])
