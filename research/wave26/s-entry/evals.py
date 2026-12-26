"""s-entry: what the nearest variants do to passing evals and to the first payout (s-prop sim_cell, 1,000 paths). -> evals.json"""
import importlib.util
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import entry as E  # noqa: E402

SHOW = ("TODAY", "C3", "C4", "E1", "E4", "F1", "F2", "L4", "M1")


def sprop():
    if "sprop_run" not in sys.modules:
        spec = importlib.util.spec_from_file_location("sprop_run", os.path.join(E.ROOT, "research", "foundry", "s-prop", "run.py"))
        m = importlib.util.module_from_spec(spec)
        sys.modules["sprop_run"] = m
        spec.loader.exec_module(m)
    return sys.modules["sprop_run"]


def job(a):
    return sprop().sim_cell(a)


if __name__ == "__main__":
    SP, lab, one, jobs = sprop(), E.Lab("NQ", "5m"), E.Lab("NQ", "1m"), []
    for v in SHOW:
        rows = [{"day": t["day"], "entry_t": t["entry_t"], "r": t["usd"] / (t["q"] * t["risk"] * 2.0), "mae_r": None, "pts": t["risk"],
                 "exit_m": SP.et_min(t["exit_t"])} for t in E.book((one if v == "M1" else lab).trades(v))]
        for pool, start in (("all", None), ("2026", "2026-01-01")):
            if v != "M1" or pool == "2026":
                jobs.append(((v, pool), rows, SP.calendar(), start, 1000, SP.MAE_DEFAULT))
    out = {}
    with ProcessPoolExecutor(4) as ex:
        for (v, pool), r in ex.map(job, jobs):
            out.setdefault(v, {})[pool] = r
            f = r["F25"]
            print(v, pool, {a: (r[a]["p_pass"], r[a]["pass_days_med"]) for a in r if a != "F25"}, "funded 25K first payout", f["p_first_payout"],
                  f["days_to_first_payout_med"], "blown", f["p_blown_first"], "$/mo", f["owner_usd_month"], flush=True)
    json.dump(out, open(os.path.join(HERE, "evals.json"), "w"), indent=1)
