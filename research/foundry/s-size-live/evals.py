"""s-size-live, part 2 (2026-12-24 ~18:30 ET): the two Builder evals' January odds with ATLAS sized by the REAL bot function
(engine/combo50k.atlas_qty: x0.5, never below 1 micro, the owner's "last bullet" up to 80% of the room, stuck under $200 of room)
vs the s-jan-start table, which skipped every trade over 20% of the room. A measurement for the Goals page: no variants, no pick,
nothing live changes. ATLAS only, 18 sessions, $2 slippage per micro.   python3 -X utf8 research/foundry/s-size-live/evals.py
"""
import json, logging, os, sys
from functools import lru_cache
from multiprocessing import Pool

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [os.path.join(ROOT, "research", "foundry", "s-size"), ROOT]
os.chdir(ROOT)
import numpy as np  # noqa: E402
import run as R  # noqa: E402
from engine import combo50k as CB  # noqa: E402

logging.disable(logging.CRITICAL)
N, H, SLIP = 2000, 18, 2.0
BASE = json.load(open("live_model.json", encoding="utf-8"))["lit_sizing"]
PLAN = {"B50": "builder50k", "B25": "builder25k"}
_an = json.load(open("research/anatomy/trades_atlas.json", encoding="utf-8"))
RR = {d["entry_t"]: d.get("s_rr") for d in (dict(zip(_an["cols"], r)) for r in _an["rows"])}


def combo(acc):
    rules = CB.load_rules(plan=PLAN[acc])
    f = rules.get("atlas_size_factor") or {}
    if float(f.get("eval", 1.0)) != 0.5:            # no switch file in the cloud: the owner's live setting (STATE 12-22: evals keep x0.5)
        f = {"eval": 0.5, "funded": 1.0}
    return {"account": "SimE", "plan": PLAN[acc], "atlas_size_factor": f, "guards": dict(rules.get("guards") or {}), "max_micros": 40}


COMBO = {a: combo(a) for a in PLAN}


@lru_cache(None)
def liveq(acc, risk, tgt, room, cum, profit, sess):
    st = {"room": float(room), "cum": float(cum), "profit": float(profit), "session": sess, "days_traded": 5}
    return int(CB.atlas_qty(COMBO[acc], {"risk_pts": risk, "tgt_pts": tgt}, st, "2026-11-20", base=BASE)["qty"])


def job(a):
    pool, name, slip, real = a
    acc, st = R.NOW[name]
    t, sess, medw = R.load(True)
    days, ss = R.day_table(t, sess, *R.JAN_POOLS[pool], medw)
    info = {int(r.Index): (float(r.risk_pts), RR.get(r.entry_t)) for r in t.itertuples() if r.bot == "atlas"}
    rng = np.random.default_rng(R.SEED + 1)
    V, pas, dead, stuck = R.vparams("LIVE"), 0, 0, 0
    for _ in range(N):
        idx = R.block_indices(H, len(ss), rng, 5)
        e = R.Eval(acc, V, R.Gate(), bal=st["bal"], peak=st["peak"], best=st["best"], days=5)
        for k, i in enumerate(idx):
            e.begin(k // 5); nt = 0
            for tr in days[i]:
                if tr[0] != "atlas" or nt >= 2:
                    continue
                tr = (tr[0], tr[1], tr[2] - slip, *tr[3:7], tr[7] - slip, tr[8])
                if real:
                    room = e.bal + e.dp - e.floor
                    risk, rr = info[tr[8]]
                    q = 0 if e.stop or room < 200 else liveq(acc, risk, round(risk * rr, 1) if rr else None, round(room / 5) * 5,
                                                             round(e.dp / 5) * 5, round(e.bal / 5) * 5, 20 + k)
                else:
                    q = e.want(tr)
                nt += q > 0
                e.book(tr, q)
            r = e.end()
            if r is None and real and e.bal - min(e.peak - e.A["mll"], 100.0) < 200:
                r = "stuck"
            if r == "pass":
                pas += 1; break
            if r == "fail":
                dead += 1; break
            if r == "stuck":
                stuck += 1; break
    return f"{pool}|{name}|slip{slip:g}|{'real' if real else 'test'}", [round(100 * x / N, 1) for x in (pas, dead, stuck)]


if __name__ == "__main__":
    print({a: (c["atlas_size_factor"], c["guards"]) for a, c in COMBO.items()})
    for room, risk in ((274, 20), (274, 40), (274, 80), (274, 105), (274, 120), (1159, 80), (1159, 200)):
        a = "B25" if room == 274 else "B50"
        print(a, "room", room, "stop", risk, "->", liveq(a, risk, risk * 2.0, room, 0, 155 if a == "B25" else 1238, 30), "micros")
    J = [(p, n, s, r) for p in R.JAN_POOLS for n in R.NOW if R.NOW[n][0] in PLAN for s, r in ((0.0, False), (2.0, False), (2.0, True))]
    with Pool(4) as p:
        out = dict(p.imap(job, J))
    for k, v in out.items():
        print(k, "pass/dead/stuck", v)
    json.dump(out, open(os.path.join(HERE, "evals.json"), "w", encoding="utf-8"), indent=1)
    # live_odds.json = what the Goals page shows (tools/money/goals_build.py hold_odds): [first payout or pass, account lost or stuck] in 100 by
    # Jan 31, from the bot's own size functions. ATLAS funded = part 1's CODED version; the Rapids' rule already skips (engine/rapid.stack_qty)
    # and come from the real RapidAtlas.size at 2,000 runs with $2 slippage (research/quant/x-team/check_18.json, '...|18|raw'; 12-24 fix: the
    # s-jan-start x0.75 row used before had no slippage and 22.5 % of the room, so it read 9.0 / 5.5 in 100). Rerun both after a sizing change.
    import importlib.util
    spec = importlib.util.spec_from_file_location("part1", os.path.join(HERE, "run.py"))
    P1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(P1)
    R.SPLITS.update(R.JAN_POOLS)
    xt = json.load(open("research/quant/x-team/check_18.json", encoding="utf-8"))
    odds = {n: {} for n in ("ATLAS funded", *R.NOW)}
    for p in R.JAN_POOLS:
        f = P1.job((p, "CODED", H))[1]
        odds["ATLAS funded"][p] = [f["first"], f["lost"]]
        for n, (acc, _) in R.NOW.items():
            if acc in PLAN:
                a = out[f"{p}|{n}|slip2|real"]
                odds[n][p] = [a[0], round(a[1] + a[2], 1)]
            else:
                a = xt[f"{p}|A|18|raw"]["each"][n]
                odds[n][p] = [a[0], a[1]]
    doc = {"made": "2026-12-24", "from": "Jan 5", "by": "Jan 31", "atlas_only": True, "odds": odds}
    json.dump(doc, open(os.path.join(HERE, "live_odds.json"), "w", encoding="utf-8"), indent=1)
    print(json.dumps(odds, indent=0))
