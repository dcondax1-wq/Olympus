"""Red team of the Monday bot (12-26): python -X utf8 research/wave26/rt-bot-monday/attack.py [names]. Simulation only, nothing real."""
import os, sys, time, json, contextlib, io, tempfile, multiprocessing as mp
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.insert(0, ROOT)
from tools import rehearse_monday as M
from tools.rehearse_monday import F, at, reboot, die, setk, KEYS, ACCT

def swap(mod, name, new):
    """replace mod.name for the day"""
    def setup(d):
        import importlib
        m = importlib.import_module(mod); real = getattr(m, name); setattr(m, name, new(real, d))
        u = getattr(d, "undo", lambda: None); d.undo = lambda: (setattr(m, name, real), u())
    return setup

def boom(*a, **k): raise ValueError("a damaged row")
def one(key, fn):                       # fn(bot, g, ...) raises for one account only
    return swap("engine.keepalive", fn, lambda real, d: lambda *a, **k: boom() if any(isinstance(x, dict) and x.get("key") == key for x in a) else real(*a, **k))
def state(txt):
    def f(d):
        from engine import keepalive as K
        open(os.path.join(d.rig.data, K.STATE_FILE), "w").write(txt)
    return f
def badled(d): d.bot.day_pnl_routed = boom
def hurt(d):
    from engine import keepalive as K
    p = os.path.join(d.rig.data, K.STATE_FILE); st = json.load(open(p)); st["acc"]["lit"] = None; json.dump(st, open(p, "w"))
def late8(*f, **k): return {"start": at(8), "until": at(15, 30), "faults": list(f), **k}
S = {
 # strategies while trading is off
 "ctrl_no_pause": late8(pause=None),
 "guards_raise": late8(F(0, badled)),                                       # the bot's own day P&L cannot be computed
 "guards_cfg": late8(F(0, setup=swap("engine.guards", "config", lambda r, d: boom))),
 "floor_raise": late8(F(0, setup=swap("engine.guards", "floor_problem", lambda r, d: boom))),
 "calendar_raise": late8(F(0, setup=swap("engine.guards", "calendar", lambda r, d: boom))),
 # the keep-alive
 "facts_one": {"start": at(15, 20), "faults": [F(0, setup=one("atlas", "_facts"))]},
 "gate_one": {"start": at(15, 20), "faults": [F(0, setup=one("atlas", "_gate"))]},
 "stood_one": {"start": at(15, 20), "faults": [F(0, setup=one("atlas", "_stood_down"))]},
 "funded_one": {"start": at(15, 20), "faults": [F(0, setup=one("atlas", "_funded"))]},
 "others_one": {"start": at(15, 20), "faults": [F(0, setup=one("atlas", "_others_side"))]},
 "damaged_row": {"start": at(15, 20), "faults": [F(at(15, 25), die), F(at(15, 25, 30), lambda d: hurt(d)), F(at(15, 27), reboot)]},
 "no_switches": {"start": at(15, 20), "faults": [F(0, setup=lambda d: d.body.update(keepalive={}))]},
 "remember_all": {"start": at(15, 20), "faults": [F(0, setup=one("atlas", "_plan_id"))]},
 "state_lost_mid": {"start": at(15, 20), "faults": [F(at(15, 36), die), F(at(15, 37), state('{"v":1,"acc":{"at')), F(at(15, 38), reboot)]},
 "state_lost_open": {"start": at(15, 20), "faults": [F(at(15, 34), die), F(at(15, 34, 40), state("")), F(at(15, 36), reboot)]},
 "state_lost_done": {"start": at(15, 20), "faults": [F(at(15, 45), die), F(at(15, 45, 40), state("")), F(at(15, 46), reboot)]},
}
def run(n):
    t = time.time()
    try: r = M.Day(n, **S[n]).run()
    except Exception as e: return n, f"RIG {e.__class__.__name__}: {e}"
    return n, {"secs": round(time.time() - t), "alive": [k for k in KEYS if r["rows"][k]["filled"]], "fills": {k: r["rows"][k]["fills"] for k in KEYS},
      "strategy": len(r["strategy_entries"]), "sample": [str(x)[:150] for x in r["strategy_entries"][:3]], "told": [k for k in KEYS if r["rows"][k]["told"]], "open": r["open_end"], "work": r["working_end"], "hedges": len(r["hedges"]), "err": r["errors"][:2], "log": [x for x in r["log"] if x[1] == "error"][:2]}
if __name__ == "__main__":
    names = sys.argv[1:] or list(S)
    with mp.get_context("spawn").Pool(4) as p:
        for n, r in p.imap_unordered(run, names): print(n, json.dumps(r, default=str), flush=True)
