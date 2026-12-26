"""The bot's real ATLAS size functions against the fast copies in sim.py, on random account states and real trades."""
import json, os, sys, logging
import numpy as np
import sim as S
logging.disable(logging.CRITICAL)
sys.dont_write_bytecode = True
sys.path[:0] = [os.path.join(S.ROOT, "research/foundry/s-size-live"), os.path.join(S.ROOT, "research/foundry/s-size"), S.ROOT]
os.chdir(S.ROOT)
import importlib.util
def mod(n, p):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
EV = mod("sl_evals", "research/foundry/s-size-live/evals.py"); FU = mod("sl_run", "research/foundry/s-size-live/run.py")
from engine import combo50k as CB
t, _ = S.load(); t = t[t.tgt_pts.notna()]
rng = np.random.default_rng(3); bad = {}
for name, plan in (("eval 50K", "B50"), ("eval 25K", "B25"), ("funded 25K", "F25"), ("funded 50K", "F50")):
    P = S.PLANS["B50" if "50" in plan else "B25"]; miss = []; n = 1500
    for _ in range(n):
        r = t.iloc[rng.integers(len(t))]; risk, tgt = float(r.risk_pts), round(float(r.tgt_pts), 1)
        room = round(rng.uniform(100, P[1] * 1.6) / 5) * 5; cum = float(rng.choice([0, 0, -100, -250, 200])); streak = int(rng.integers(0, 4))
        prof = round(rng.uniform(-.5, .95) * P[0] / 5) * 5
        if name.startswith("eval"):
            real = EV.liveq(plan, risk, tgt, room, cum, prof, 25) if room >= 200 else 0
            mine = S.bot_eval(risk, tgt, float(room), cum, float(prof), P[0], P[3], P[4])
        elif plan == "F25":
            real = FU.liveq(risk, tgt, room, cum, streak); mine = S.bot_funded(risk, tgt, float(room), cum, streak, .2, 50., 750., 1000., P[3], P[4], True)
        else:
            st = {"room": float(room), "cum": cum, "locked": False, "loss_streak": streak}
            real = int(CB.atlas_qty(EV.COMBO["B50"], {"risk_pts": risk, "tgt_pts": tgt}, st, "2026-11-20", base=EV.BASE, stage="funded", funded={"start": "2026-11-20", "balance": 50000})["qty"])
            mine = S.bot_funded(risk, tgt, float(room), cum, streak, .6, 100., 1500., 2000., P[3], P[4], False)
        if real != mine:
            miss.append((risk, tgt, room, cum, streak, prof, real, mine))
    bad[name] = len(miss); print(name, "same size in", n - len(miss), "of", n, miss[:6])
from engine import rapid as RP
miss = 0
for _ in range(1500):
    r = t.iloc[rng.integers(len(t))]; room = float(rng.uniform(100, 1600)); cum = float(rng.choice([0, -100, -250, 200])); cap = float(rng.choice([187.5, 250]))
    a = RP.stack_qty(float(r.risk_pts), room, cum, 20, 500.0, cap, 2.5); a = a[0] if isinstance(a, tuple) else a
    miss += int(a) != int(max(0, min(20, np.floor(min(cap, .3 * room, 500 + cum) / ((r.risk_pts + 2.5) * 2 + 1.9) + 1e-9))))
bad["Rapid 25K"] = miss; print("Rapid 25K same size in", 1500 - miss, "of 1500")
json.dump({"tried": 1500, "different": bad}, open(os.path.join(S.HERE, "parity.json"), "w"))
