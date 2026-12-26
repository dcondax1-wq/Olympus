"""An account at this profit with this much room left: chance to pass, chance of a first payout, what it is worth in $ (bot's own size, followed to its end or 18 months).
Give up only when it is worth less than a fresh eval minus its price. Then: how many dead evals in a row before the next one is not worth its price. No real balance in here."""
import json, os
import numpy as np
import sim as S
LV = ["W", "Z", "O", "M10", "M25", "M50", "Y26"]; N, D = 12000, 378
out = {"ladder": [], "stop": []}
prior = {"W": .2, "Z": .2, "O": .2, "M10": .15, "M25": .15, "M50": .05, "Y26": .05}
for p, bot in (("B50", "both"), ("B25", "atlas")):
    t, s = S.load_both(1, 1) if bot == "both" else S.load(); L, n = S.pools(t, s)
    L["W"] = (S.pack(t, s, "2021-10-18", "2026-12-22", slip=5.0), 0.0, None); L["Y26"] = (L["O"][0], 1.0, None)
    I = {l: S.paths(L[l], n, N=N, D=D) for l in LV}
    m, tgt, fee = S.PLANS[p][1], S.PLANS[p][0], S.PLANS[p][7]
    fresh = {}
    for sf in (0, 1):
        for prof in ((-.75, -.5, -.25, 0, .25, .5, .75, 1.0, 1.25) if not sf else (-.5, 0, .5, 1.0)):
            for room in (.15, .25, .5, .75, 1.0):
                b = prof * m; pk = b - room * m + m                      # floor = b - room
                if pk < max(0, b) - 1e-9 or pk > m + 100 or (prof == 0 and room == 1.0 and pk != 0) or (not sf and b >= tgt):
                    continue
                r = {"plan": p, "stage": "funded" if sf else "eval", "profit": round(b), "room": round(room * m)}
                for l in ("Z", "O", "M10", "M25"):
                    x = S.go(p, L[l], I[l], S.policy(p, live=True, one_ticket=1, start_funded=sf, b0=b, pk0=pk, best0=max(b, 0) * .5))
                    r[l] = {"worth": round(float(x[:, 0].mean() + (0 if sf else fee))), "pass": round(100 * float((x[:, 5] == 1).mean())), "paid": round(100 * float((x[:, 4] > 0).mean()))}
                out["ladder"].append(r); print(p, r["stage"], r["profit"], r["room"], {l: tuple(r[l].values()) for l in ("Z", "O", "M10", "M25")}, flush=True)
    tk = {}
    for l in LV:
        x = S.go(p, L[l], I[l], S.policy(p, live=True, one_ticket=1))
        tk[l] = (float((x[:, 1] > 0).mean()), float(x[:, 0].mean()), float((x[:, 5] == 1).mean()))
    print(p, {l: [round(v, 3) for v in tk[l]] for l in LV})
    for k in range(0, 41):
        w = np.array([prior[l] * (1 - tk[l][0]) ** k for l in LV]); w /= w.sum()
        out["stop"].append({"plan": p, "dead_in_a_row": k, "next_eval_worth": round(float(sum(a * tk[l][1] for a, l in zip(w, LV)))), "spent": round(k * fee), "chance_no_edge": round(100 * float(w[0] + w[1])), "luck_if_old": round(100 * (1 - tk["O"][0]) ** k)})
    print([(x["dead_in_a_row"], x["next_eval_worth"], x["luck_if_old"], x["chance_no_edge"]) for x in out["stop"] if x["plan"] == p][::5])
json.dump(out, open(os.path.join(S.HERE, "ladder.json"), "w"), indent=1)
