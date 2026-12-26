"""s-decay: the ATLAS pulse (tools/strategy_pulse.py). Seconds, no network.   python -X utf8 tests/test_w26_s-decay.py"""
import json, os, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import strategy_pulse as SP  # noqa: E402

ref, bad, n = SP.load_ref(), [], 0


def ok(name, cond):
    global n
    n += 1
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        bad.append(name)


M = ref["model"]
# the array version equals a plain loop written from the definition
rng = np.random.default_rng(1)
r = rng.choice([-1.02, 0.0, 1.9, 6.5], size=300, p=[.62, .15, .15, .08])
s, plain = 0.0, []
for x in r:
    up = np.log(M["w1"] / M["w0"]) if x > SP.WIN else np.log((1 - M["w1"]) / (1 - M["w0"]))
    s = max(0.0, s - up); plain.append(s)
ok("win CUSUM = plain loop", np.allclose(SP.stat("CUSUM_WIN", r, r * 0, M)[0], plain))
c = np.r_[0, np.cumsum(r)]
ok("drawdown = plain", np.allclose(SP.stat("DD", r, r * 0, M)[0], [max(c[:i + 2]) - c[i + 1] for i in range(300)]))
ok("rolling 20 = plain", np.allclose(SP.stat("ROLL20", r, r * 0, M)[0][19:], [-r[i - 19:i + 1].mean() for i in range(19, 300)]))
for name in SP.NAMES:                                       # no look-ahead: later trades never change an earlier reading
    a, b = SP.stat(name, r, r > 1, M)[0], SP.stat(name, r[:150], (r > 1)[:150], M)[0]
    ok(f"no look-ahead {name}", np.allclose(a[:150], b, equal_nan=True))
ok("line lets at most 10 in 100 over", (np.arange(100.) > SP.line(np.arange(100.)[:, None], .10)).sum() == 10)
# the answer
bad13 = SP.read([-1.0] * 13, ref)
ok("13 straight losers ring", bad13["light"] == "RED" and bad13["losers_to_red"] == 0)
k = SP.read([2.0], ref)["losers_to_red"]
ok("'rings after k losers' is exact", SP.read([2.0] + [-1.0] * k, ref)["light"] == "RED" and SP.read([2.0] + [-1.0] * (k - 1), ref)["light"] != "RED")
ok("a good run stays green", SP.read([-1, 2, -1, 6, -1, 0, 2], ref)["light"] == "GREEN")
ok("buy gate: last 40 under 0R = STOP", SP.read([9.0] + [-0.1] * 40, ref)["buy_gate_on_atlas"] == "STOP" and SP.read([0.1] * 40, ref)["buy_gate_on_atlas"] == "OK" and SP.read([1.0] * 39, ref)["buy_gate_on_atlas"] is None)
ok("slow line: quiet on today's trades, rings on a long dead run", not SP.read([x[3] for x in ref["history"]["rows"]], ref)["slow"]["gone"] and SP.read([-1.0] * 40, ref)["slow"]["gone"])
ok("restart: winners prove it, losers and an empty list do not", SP.again([2.0] * 12, ref)["works_again"] and not SP.again([-1.0] * 30, ref)["works_again"] and not SP.again([], ref)["works_again"])
ok("empty list is calm", SP.read([], ref)["light"] == "GREEN")
rows = [{"day": "d", "entry_t": e, "exit_t": x} for e, x in ((1, 5), (3, 4), (6, 7), (8, 9))]
ok("one at a time, 2 a day", [x["entry_t"] for x in SP.one_at_a_time(rows)] == [1, 6])
out = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "strategy_pulse.py"), "--stored", "--json"], capture_output=True, text=True, encoding="utf-8")
j = json.loads(out.stdout)
ok("command answers", out.returncode == 0 and j["light"] in ("GREEN", "AMBER", "RED") and j["trades"] == len(ref["history"]["rows"]))
import tempfile
with tempfile.TemporaryDirectory() as td:
    q = os.path.join(td, "t.json")
    rw = [{"day": f"d{i}", "entry_t": 10000 * i, "r": 1.0} for i in range(1, 8)]
    json.dump({"trades": [{"bot": "ATLAS", "src": "live", "day": x["day"], "t": x["entry_t"] + 60, "r": 0.6} for x in rw for _ in (1, 2)]}, open(q, "w"))
    f = SP.fills(rw, q)
ok("a 0.4R leak in the fills is seen, copies count once", f["leak"] and f["matched"] == 7 and f["middle_gap_r"] == -0.4)
ok("no trades file = no fills line", SP.fills(rw, "/nope.json") is None)
src = open(os.path.join(ROOT, "tools", "strategy_pulse.py"), encoding="utf-8").read()
ok("read only: opens nothing for writing", not any(x in src for x in ('"w"', "'w'", '"a"', "os.replace", "os.remove", "requests", "urllib")))
ok("no account or $ in the answer", not any(x in out.stdout.lower() for x in ("acct", "account_id", "zlarior", "$")))
print(f"{n - len(bad)}/{n}")
sys.exit(1 if bad else 0)
