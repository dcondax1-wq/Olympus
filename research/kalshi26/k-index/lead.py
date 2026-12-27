"""Verdict on the one frozen lead of amendment 3: S&P hourly, future moved 0.05% in 5 minutes, model 8c over the ask, paid a minute later.
Only settle hours fetched after the freeze count as its test.   python research/kalshi26/k-index/lead.py"""
import json, os, sys
sys.argv.append("--fresh")
import model as M, study as S
sys.path.insert(0, os.environ.get("KX", "/home/user/kshare")); import kx


def main():
    seen = set(json.load(open(os.path.join(M.HERE, "data", "seen_before_amendment3.json")))); H, _ = S.load(); H = [r for r in H if r["s"] == "KXINXU"]; B = S.slow(H, ("KXINXU",)).get("F KXINXU 0.05% 8c", [])
    ct = {r["t"]: r["ct"] for r in H}; new = [x for x in B if x["bl"] == "F" and ct[x["t"]] not in seen]; rest = [x for x in B if x["d"] != "2026-11-20"]; hours = {r["ct"] for r in H if S.block(S.day(r["ct"])) == "F" and r["m"]} - seen
    bo = lambda b: [round(v, 4) for v in kx.boot([x["won"] - x["price"] - x["fee"] for x in b], [x["price"] + x["fee"] for x in b], [x["d"] for x in b])] if len({x["d"] for x in b}) > 2 else None
    o = dict(test_settle_hours=len(hours), test=S.stat(new), test_boot=bo(new), all_but_nov20=S.stat(rest), all_but_nov20_boot=bo(rest), old_blocks=S.stat([x for x in B if x["bl"] != "F"]))
    o["passed"] = bool(o["test"]["n"] and o["test"]["roi"] > 0 and o["all_but_nov20_boot"][1] > 0); json.dump(o, open(os.path.join(M.HERE, "lead.json"), "w"), indent=0, default=float); [print(k, v) for k, v in o.items()]
    for x in new: print(x["t"], x["side"], x["price"], x["won"])


if __name__ == "__main__": main()
