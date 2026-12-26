"""Stop buying: how much the answer moves with the starting guess about the market. Uses what ladder.py's runs give for one eval of each plan."""
import json, os
import numpy as np
import sim as S
LV = ["W", "Z", "O", "M10", "M25", "M50", "Y26"]
G = {"used in the report": (.2, .2, .2, .15, .15, .05, .05), "gloomy": (.35, .30, .20, .10, .05, 0, 0), "all levels equal": (1 / 7,) * 7, "mostly like 2021-25": (.10, .15, .50, .15, .10, 0, 0), "hopeful": (.05, .10, .20, .20, .25, .10, .10)}
out = []
for p, bot in (("B50", "both"), ("B25", "atlas")):
    t, s = S.load_both(1, 1) if bot == "both" else S.load(); L, n = S.pools(t, s)
    L["W"] = (S.pack(t, s, "2021-10-18", "2026-12-22", slip=5.0), 0.0, None); L["Y26"] = (L["O"][0], 1.0, None)
    tk = []
    for l in LV:
        x = S.go(p, L[l], S.paths(L[l], n, N=30000, D=378), S.policy(p, live=True, one_ticket=1)); tk.append(((x[:, 1] > 0).mean(), x[:, 0].mean()))
    tk = np.array(tk)
    for g, w0 in G.items():
        ev = []
        for k in range(0, 101):
            w = np.array(w0) * (1 - tk[:, 0]) ** k; ev.append(float((w / w.sum()) @ tk[:, 1]))
        r = {"plan": p, "guess": g, "first_eval_worth": round(ev[0]), "stop_after_dead": next((k for k, v in enumerate(ev) if v <= 0), None), "worth_after_10": round(ev[10]), "worth_after_20": round(ev[20])}
        out.append(r); print(r)
json.dump(out, open(os.path.join(S.HERE, "guess.json"), "w"), indent=1)
