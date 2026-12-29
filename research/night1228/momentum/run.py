"""python -X utf8 research/night1228/momentum/run.py   -> reruns the whole lane (under two minutes, needs numpy pandas numba scipy) and writes results.json"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); go = lambda *f: [subprocess.Popen([sys.executable, "-X", "utf8", os.path.join(HERE, x)], cwd=HERE) for x in f]
def wait(ps):
    if any(p.wait() for p in ps): sys.exit("a step failed")
wait(go("check.py")); wait(go("tables.py", "attack.py", "null.py")); wait(go("follow.py", "picks.py")); wait(go("follow2.py", "twins.py"))
J = lambda n: json.load(open(os.path.join(HERE, n + ".json")))
json.dump(dict(costs="1 MNQ, $1.90 a round trip, entry 4 ticks worse, stop / signal exit 2, 15:55 exit 1; worst 8 / 4 / 2", tables=J("tables"), attacks=J("attacks"), null_test=J("null"), addendum1=J("follow"), addendum2=J("follow2"), picks=J("picks"), addendum4=J("twins")), open(os.path.join(HERE, "results.json"), "w"), indent=1)
for n in ("tables", "attacks", "null", "follow", "follow2", "picks", "twins"): os.remove(os.path.join(HERE, n + ".json"))
print("results.json written")
