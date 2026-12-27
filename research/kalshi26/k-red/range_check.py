"""Does the shared 'redraw whole days' range tell the truth? No-edge bets (win chance = price + fee) are made up, the 95% range is computed, and we count how often its low end is above zero (should be 2.5%).
Half of the bets of a day share one fate (like strikes of one event).  python range_check.py -> range_check.json"""
import json, os, sys
import numpy as np
sys.path.insert(0, "/home/user/kshare"); import kx
g = np.random.default_rng(26); out = {}
for price in (.5, .9, .95, .98):
    for days in (10, 25, 60, 150):
        hit = clean = 0; R = 600
        for _ in range(R):
            c = price + kx.fee(price); per = 3; d = np.repeat(np.arange(days), per); shared = g.random(days)[d]; own = g.random(days * per)
            w = np.where(g.random(days * per) < .5, shared, own) < c
            if w.all(): clean += 1; hit += 1; continue        # nothing lost: every redraw is a win, the range is above zero whatever the truth
            hit += kx.boot(w - c, np.full(len(w), c), d, B=400)[1] > 0
        out[f"{price:.2f} x {days} days"] = {"no-edge rule called proven": round(hit / R, 3), "of that because nothing lost": round(clean / R, 3)}
print(json.dumps(out, indent=0)); json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "range_check.json"), "w"), indent=0)
