"""s-allfive, AFTER THE FACT: the same accounts when the bot always takes at least 1 micro (as the funded lane does today). -> always1.json"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import attack as A  # noqa: E402
import five as F  # noqa: E402


def job(a):
    cap, w = a
    F.CAP = cap
    return a, F.summary(A.job(("room", w, 0.4, 0, 400, None))[1])


if __name__ == "__main__":
    out = {}
    with ProcessPoolExecutor(1) as ex:
        for (cap, w), r in ex.map(job, [(c, w) for c in (99.0, 0.6, 0.3) for w in F.WORLDS]):
            out.setdefault({99.0: "always 1 micro", 0.6: "skip over 60%", 0.3: "skip over 30%"}[cap], {})[w] = r
    json.dump(out, open(os.path.join(HERE, "always1.json"), "w"), indent=1)
    for k, x in out.items():
        print(k, {w: (q["score"], q["score_p50"], q["lost_mean"], q["two_in_a_month"], q["any_payout"], q["passed_mean"]) for w, q in x.items()})
