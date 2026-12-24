"""s-size-live: ATLAS's funded 25K sized by the REAL bot function, 4 versions of "1 micro is too big" (PREREG.md). Paper research only.

    python3 -X utf8 research/foundry/s-size-live/run.py        # writes results.json; changes nothing live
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
import run as R  # noqa: E402  (s-size/run.py: accounts, payouts, trades)
from engine import account_b as AB, second  # noqa: E402

logging.disable(logging.CRITICAL)
N, SEED, SLIP, DAYS = 2000, 24, 2.0, (18, 33, 126)
VERSIONS = {"CODED": None, "MAX20": 0.2, "MAX30": 0.3, "MAX40": 0.4}
START = {"bal": 429.18, "peak": 882.96, "best": 676.10, "days": 20, "streak": 2}
BASE = json.load(open("live_model.json", encoding="utf-8"))["lit_sizing"]
SPEC = AB.normalize({"account": "SimF25", "plan": "builder25k", "strategies": ["ema_lon_vix", "macd_sweep", "sr_nyreclaim"],
                     "stage": "funded", "funded_start": "2026-11-18", "funded_balance": 25000}, second.load_cfg())
_an = json.load(open("research/anatomy/trades_atlas.json", encoding="utf-8"))
RR = {d["entry_t"]: d.get("s_rr") for d in (dict(zip(_an["cols"], r)) for r in _an["rows"])}


@lru_cache(None)
def liveq(risk, tgt, room, cum, streak):
    st = {"room": float(room), "cum": float(cum), "locked": False, "loss_streak": streak}
    return int(AB.qty(SPEC, {"risk_pts": risk, "tgt_pts": tgt}, st, base=BASE)["qty"])


def job(a):
    split, ver, H = a
    lim = VERSIONS[ver]
    t, sess, medw = R.load(True)
    days, ss = R.day_table(t, sess, *R.SPLITS[split], medw)
    info = {int(r.Index): (float(r.risk_pts), RR.get(r.entry_t)) for r in t.itertuples() if r.bot == "atlas"}
    rng = np.random.default_rng(SEED)
    V, first, lost, got, ntr, big = R.vparams("A20"), 0, 0, [], 0, 0
    for _ in range(N):
        idx = R.block_indices(H, len(ss), rng, 5)
        g = R.Gate(); f = R.Funded(R.ES.ACCTS["B25"], V, g, "B25")
        f.bal, f.peak, f.k, f.first_k = START["bal"], START["peak"], 30, 1
        f.cyc_pnl, f.cyc_best, f.cyc_days, f.since = START["bal"], START["best"], START["days"], START["bal"]
        cash, streak = 0.0, START["streak"]
        for k, i in enumerate(idx):
            f.begin(k // 5); nt = 0
            for tr in days[i]:
                if tr[0] != "atlas" or nt >= 2:
                    continue
                tr = (tr[0], tr[1], tr[2] - SLIP, *tr[3:7], tr[7] - SLIP, tr[8])
                risk, rr = info[tr[8]]
                room = f.bal + f.dp - f.floor
                if f.stop or room < 100:
                    f.stop = True
                    break
                cost1 = tr[1] + SLIP
                q = liveq(risk, round(risk * rr, 1) if rr else None, round(room / 5) * 5, round(f.dp / 5) * 5, min(streak, 3))
                q = min(q, int((room - 1) / tr[1]))
                if q > 0 and lim is not None and cost1 > lim * room:
                    q = 0
                if q > 0:
                    ntr += 1; nt += 1; big += cost1 > 0.2 * room
                    streak = 0 if tr[2] > 0 else streak + 1
                f.book(tr, q)
            ev, x = f.end(); cash += x
            if ev is None and f.bal - min(f.peak - R.ES.ACCTS["B25"]["mll"], 100.0) < 100:
                ev = "lost"
            if ev == "lost":
                lost += 1
                break
            if ev == "grad":
                break
        first += cash > 0
        got.append(cash)
    m = float(np.mean(got))
    return f"{split}|{ver}|{H}", {"first": round(100 * first / N, 1), "lost": round(100 * lost / N, 1), "usd": round(m),
                                 "net": round(m - 63 * lost / N), "trades": round(ntr / N, 1), "too_big": round(100 * big / max(1, ntr))}


if __name__ == "__main__":
    J = [(s, v, h) for h in DAYS for s in R.SPLITS for v in VERSIONS]
    out = {}
    with Pool(4) as p:
        for k, v in p.imap(job, J):
            out[k] = v
            print(k, v, flush=True)
    avg = {v: round(np.mean([out[f"{s}|{v}|126"]["net"] for s in R.SPLITS])) for v in VERSIONS}
    ok = {v: max(out[f"{s}|{v}|18"]["lost"] for s in R.SPLITS) <= 15 for v in VERSIONS}
    out["_pick"] = {"avg_net_126": {k: int(x) for k, x in avg.items()}, "lost18_ok": ok}
    print(out["_pick"])
    with open(os.path.join(HERE, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
