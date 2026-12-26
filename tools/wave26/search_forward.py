"""s-search forward tape: the frozen 20 rules and their majority vote (K = 3) on days after 2026-12-23, equal $250 risk, costs in. Paper only, reads data/*.csv.
python -X utf8 tools/wave26/search_forward.py [first day]   (a first day before 2026-12-24 is a replay, not a forward result)"""
import json, os, sys
import numpy as np
first = sys.argv[1] if len(sys.argv) > 1 else "2026-12-24"; sys.argv = [sys.argv[0], "none"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search_engine as E, search_run as R


def main():
    import search_attack as A
    r = E.day_rows(A.mk, first, "2099-01-01")
    if not len(r): return print(f"no bars from {first} on yet: nothing to score")
    v = A.vote(A.mk, A.F, r, 3) * E.RISK; B = np.array([R.rule_row(A.mk, A.F, k, r) for k in A.top]) * E.RISK; b = B.mean(0)
    print(json.dumps({"kind": "forward" if first >= "2026-12-24" else "replay", "from": str(A.mk.days[r[0]]), "to": str(A.mk.days[r[-1]]), "days": len(r), "vote": R.per(v, (v != 0).sum()), "book of 20": R.per(b, (B != 0).sum()),
                      "read it": "judge the vote after about 485 trading days; sooner is noise"}, default=R._J))


if __name__ == "__main__":
    main()
