"""The bot's real LIT size function (engine/sizing.lit_qty, two_week and funded) against the fast copy in sim.py, on random account states and real trades."""
import json, os, sys, logging
import numpy as np
import sim as S
logging.disable(logging.CRITICAL); sys.dont_write_bytecode = True
sys.path.insert(0, S.ROOT)
from engine import sizing as Z
CFG = json.load(open(os.path.join(S.ROOT, "live_model_lit.json"), encoding="utf-8"))["lit_sizing"]
t, _ = S.load("lit"); t = t[t.tgt_pts.notna()]
rng = np.random.default_rng(4); P = S.PLANS["B50"]; out = {}
for name in ("eval", "funded"):
    bad = []
    for _ in range(3000):
        r = t.iloc[rng.integers(len(t))]; risk, tgt = float(r.risk_pts), float(r.tgt_pts)
        room = float(round(rng.uniform(200, 3000) / 5) * 5); cum = float(rng.choice([0, 0, -100, -400, 200])); prof = float(round(rng.uniform(-1500, 2800) / 5) * 5)
        base = int(r.qty_base) if r.qty_base > 0 else 1
        tr = {"risk_pts": risk, "tgt_pts": tgt}
        wk = 0.5 if name == "funded" and rng.random() < .3 else 1.0
        if name == "eval":
            real = Z.lit_qty(base, tr, CFG, room=room, state={"profit": prof, "cum": cum, "room": room, "session": 10, "days_traded": 5}, learning=None)["qty"]
            mine = S.bot_eval(risk, tgt, room, cum, prof, P[0], P[3], P[4], True)
        else:
            real = Z.lit_qty(base, {**tr, "size_mult": wk, "wk_m": wk}, {**CFG, "mode": "funded"}, room=room, state={"room": room, "cum": cum, "locked": False}, learning=None)["qty"]
            mine = S.bot_funded(risk, tgt, room, cum, 0, .6, 100., 1500., 2000., P[3], P[4], False, wk)
        if int(real) != int(mine):
            bad.append((risk, tgt, room, cum, prof, wk, int(real), int(mine)))
    out[name] = len(bad); print(name, "same size in", 3000 - len(bad), "of 3000", bad[:8])
json.dump({"tried": 3000, "different": out}, open(os.path.join(S.HERE, "parity_lit.json"), "w"))
