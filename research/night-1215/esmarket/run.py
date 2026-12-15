"""night-1215 esmarket: ES as a second market for the same LIT / ATLAS rules (pre-registered: DESIGN.md here).
Reuses tools/e3_es_sessions.py + tools/lit_more.py unchanged, sessions extended to the last data day (2026-12-03).

  python -X utf8 research/night-1215/esmarket/run.py members NQ|ES   # ATLAS members to Dec 3 (own process: module globals)
  python -X utf8 research/night-1215/esmarket/run.py all             # -> results.json + printed table
"""
from __future__ import annotations
import collections, inspect, json, os, pickle, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
os.makedirs(os.path.join(ROOT, "research", "runs", "_cache"), exist_ok=True)
from engine import lit  # noqa
from engine.data import load  # noqa
from tools import lit_final as F  # noqa
_M = lit.Market(bars=load("NQ", "5m"))
_new = sorted({str(d) for d, _s, _e in _M.days if str(d) > F.SESS[-1]})
F.SESS.extend(_new)                                     # in place: lit_more.SESS / e3.SESS are the same list
END = F.SESS[-1]
from tools import lit_more as L  # noqa
from tools import e3_es_sessions as E  # noqa
assert L.SESS[-1] == END and E.SESS[-1] == END
SP = {"H1": ("2026-01-01", "2026-06-30"), "H2": ("2026-07-01", "2026-12-31"), "2025": ("2025-04-14", "2025-12-31"),
      "2026": ("2026-01-01", "2026-12-31")}
E.SPANS.update(SP); L.SPAN.update(SP)
STRESS = {"NQ": 0.5, "ES": 0.5 * L.ES_X}               # +1 tick a side = 2 ticks a round trip, MNQ-equivalent points


def members(sym):
    src = inspect.getsource(E.members).replace('"2026-10-16"', f'"{END}"')
    src = src.replace("e3_members_{sym}.pkl", "night1215_members_{sym}.pkl")
    ns = dict(E.__dict__)
    exec(compile(src, "members", "exec"), ns)
    ns["members"](sym)


def load_members(sym):
    p = os.path.join(E.CACHE, f"night1215_members_{sym}.pkl")
    if not os.path.exists(p):
        import subprocess
        subprocess.run([sys.executable, "-X", "utf8", __file__, "members", sym], check=True)
    return pickle.load(open(p, "rb"))


def stress(U, on=True):
    return [dict(u, pts=u["pts"] - STRESS[u["inst"]], w1=u["w1"] - STRESS[u["inst"]]) for u in U] if on else U


def atlas_merge(Uq, Ue, per_market):
    """C2 (per_market False): one book, one position at a time, max 2 a day in total.
       C3 (per_market True): one position per market, max 2 a day per market."""
    allu = sorted(Uq + Ue, key=lambda u: (u["entry_t"], u["inst"], u["src"]))
    out, nday, busy = [], collections.Counter(), {}
    for u in allu:
        key = (u["day"], u["inst"]) if per_market else u["day"]
        bk = u["inst"] if per_market else "all"
        if nday[key] >= 2 or u["entry_t"] < busy.get(bk, -1):
            continue
        nday[key] += 1; busy[bk] = u["exit_t"]; out.append(u)
    return out


def money(U, kind):
    return L.money_trades(U) if kind == "lit" else E.usd_trades(U)


def score(U, kind, plan, spans=("H1", "H2", "2025")):
    T = money(U, kind)
    o = {}
    for sp in spans:
        s = E.stats(T, sp)
        if s.get("n"):
            s.update(E.evals(U, sp, plan, kind == "lit"))
        Ts = money(stress(U), kind)
        s["net_stress"] = E.stats(Ts, sp).get("net")
        o[sp] = s
    return o


def daily(U, kind):
    d = collections.defaultdict(float)
    for t in money(U, kind):
        d[t["day"]] += t["pnl"]
    return d


def overlap(A, B, ka, kb, span):
    a, z = SP[span]
    ss = [s for s in L.SESS if a <= s <= z]
    da = collections.defaultdict(list); db = collections.defaultdict(list)
    for u in A:
        if a <= u["day"] <= z: da[u["day"]].append(u)
    for u in B:
        if a <= u["day"] <= z: db[u["day"]].append(u)
    both = [d for d in ss if da[d] and db[d]]
    same = sum(1 for d in both if da[d][0]["dir"] == db[d][0]["dir"])
    near = sum(1 for d in both if any(abs(x["entry_t"] - y["entry_t"]) <= 3600 for x in da[d] for y in db[d]))
    pa, pb = daily(A, ka), daily(B, kb)
    x = np.array([pa.get(d, 0.0) for d in ss]); y = np.array([pb.get(d, 0.0) for d in ss])
    r = float(np.corrcoef(x, y)[0, 1]) if x.std() and y.std() else None
    rng = np.random.default_rng(7)
    null = [abs(float(np.corrcoef(x, rng.permutation(y))[0, 1])) for _ in range(500)] if r is not None else [0]
    return {"days_a": sum(1 for d in ss if da[d]), "days_b": sum(1 for d in ss if db[d]), "both_days": len(both),
            "same_dir_pct": round(100.0 * same / len(both), 1) if both else None,
            "within_60min_pct": round(100.0 * near / len(both), 1) if both else None,
            "both_lose": int(((x < 0) & (y < 0)).sum()), "both_win": int(((x > 0) & (y > 0)).sum()),
            "corr": None if r is None else round(r, 3), "corr_null95": round(float(np.percentile(null, 95)), 3)}


def all_main():
    print("sessions to", END, "added", len(_new), flush=True)
    LS = {"nq_lit": E.lit_units("nq", {}), "es_lit": E.lit_units("es", E.scaled())}
    Mq, Me = load_members("NQ"), load_members("ES")
    AS = {"nq_atlas": E.atlas_units("NQ", Mq), "es_atlas": E.atlas_units("ES", Me)}
    res = {"end": END, "streams": {}, "combos": {}, "overlap": {}}
    for nm, U in LS.items():
        res["streams"][nm] = score(U, "lit", "50k")
    for nm, U in AS.items():
        res["streams"][nm] = score(U, "usd", "25k")
    res["n_by_member_es_2026"] = dict(collections.Counter(u["src"] for u in AS["es_atlas"] if u["day"] >= "2026"))
    # combos
    res["combos"]["C1_lit_nq_es_50k"] = score(L.merge([LS["nq_lit"], LS["es_lit"]], max_day=2, per_src_day=1), "lit", "50k")
    res["combos"]["C2_atlas_one_book_25k"] = score(atlas_merge(AS["nq_atlas"], AS["es_atlas"], False), "usd", "25k")
    res["combos"]["C3_atlas_per_market_25k"] = score(atlas_merge(AS["nq_atlas"], AS["es_atlas"], True), "usd", "25k")
    for sp in ("2026", "H1", "H2", "2025"):
        res["overlap"][sp] = {"lit_nq_vs_lit_es": overlap(LS["nq_lit"], LS["es_lit"], "lit", "lit", sp),
                              "atlas_nq_vs_atlas_es": overlap(AS["nq_atlas"], AS["es_atlas"], "usd", "usd", sp),
                              "lit_nq_vs_atlas_es": overlap(LS["nq_lit"], AS["es_atlas"], "lit", "usd", sp),
                              "lit_nq_vs_atlas_nq": overlap(LS["nq_lit"], AS["nq_atlas"], "lit", "usd", sp)}
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1, default=float)
    for grp in ("streams", "combos"):
        for nm, o in res[grp].items():
            print(f"{nm:26s}", " | ".join(
                f"{sp} n{o[sp].get('n')} {o[sp].get('tpw')}/wk PF {o[sp].get('pf')} ${o[sp].get('net')} (${o[sp].get('per_month')}/mo) "
                f"st ${o[sp].get('net_stress')} DD {o[sp].get('dd')} 2wk {o[sp].get('p10')}/{o[sp].get('f10')} med {o[sp].get('pass_med')}"
                for sp in ("H1", "H2", "2025")), flush=True)
    for sp, d in res["overlap"].items():
        for k, v in d.items():
            print(sp, k, v)


if __name__ == "__main__":
    if sys.argv[1] == "members":
        members(sys.argv[2])
    else:
        all_main()
