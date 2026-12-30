#!/usr/bin/env python3
"""Is JARVIS slower than the last good build? The same made-up records every time: how long the engine needs until its first answer, how long one search in 10,000 notes takes, how much memory it holds.
    python3 tools/jarvis_speed.py            measure, compare with docs/os/speed.json, one line each; ends with 1 when something got slower
    python3 tools/jarvis_speed.py --save     measure and keep it as the new baseline for this kind of computer
One run that is far slower than the others is not believed: it is measured again, and the report says so (J699)."""
import json, os, pathlib, platform, statistics, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parent.parent; BASE = ROOT / "docs/os/speed.json"
WHAT = {"start": ("First answer after the start", "ms", .30, 250), "search": ("One search in 10,000 notes", "ms", .35, 4), "memory": ("Memory it holds", "MB", .25, 25)}      # words, unit, how much more is a regression: as a share, and at least this much
ODD, MOST = 1.6, 4                                       # a run this many times the middle one is odd; so many repeats at most
ONE = r"""
import json, os, resource, sys, time; t0 = time.perf_counter(); sys.path.insert(0, sys.argv[1])
from core import server, store, tools
tools.load(); server.say("jarvis", "what is due today"); start = (time.perf_counter() - t0) * 1000
W = "garden bench kitchen tile invoice hinge walnut porch lamp ledger".split()
with store.db() as c:
    now = time.time(); N = [(f"note_{i:08d}", json.dumps({"title": f"Note {i}", "text": f"{W[i % 10]} {W[i // 10 % 10]} number {i}"})) for i in range(10000)]
    c.executemany("INSERT INTO records VALUES(?,'note',NULL,'real','','','jarvis',?,?,1,NULL,'[]',?)", [(a, now, now, d) for a, d in N]); c.executemany("INSERT INTO words VALUES(?,?)", [(a, "note " + d) for a, d in N])
store.find("note", "walnut porch number 57", limit=5); T = []
for i in range(25): a = time.perf_counter(); store.find("note", f"{W[i % 10]} number {i * 37}", limit=20); T.append((time.perf_counter() - a) * 1000)
m = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024 if sys.platform == "darwin" else 1024); print(json.dumps({"start": start, "search": sorted(T)[12], "memory": m}))
"""


def one():
    """one whole run in a process and a home of its own"""
    with tempfile.TemporaryDirectory(prefix="speed-") as h:
        r = subprocess.run([sys.executable, "-X", "utf8", "-W", "ignore", "-c", ONE, str(ROOT)], env={**os.environ, "OLYMPUS_HOME": h, "OLYMPUS_TEST": "1"}, capture_output=True, text=True, timeout=180)
        if r.returncode: raise SystemExit("The measuring itself broke: " + (r.stderr.strip().splitlines() or ["no reason given"])[-1])
        return json.loads(r.stdout.strip().splitlines()[-1])


def measure(run=one, n=3):
    """n runs -> {"values": the middle of each, "runs": how many, "again": what was measured again and why}"""
    R, again = [run() for _ in range(n)], []; mid = lambda k: statistics.median(x[k] for x in R)
    for _ in range(MOST):
        odd = next(((i, k) for i, x in enumerate(R) for k in WHAT if x[k] > mid(k) * ODD and x[k] - mid(k) > WHAT[k][3]), None)
        if odd is None: break
        i, k = odd; again.append(f"{WHAT[k][0]}: one run took {fmt(k, R[i][k])}, the others about {fmt(k, mid(k))}. Measured again."); R[i] = run()
    return {"values": {k: round(mid(k), 2) for k in WHAT}, "runs": n + len(again), "again": again}


fmt = lambda k, v: f"{v:,.{0 if v >= 100 else 1}f} {WHAT[k][1]}"
def compare(base, now):
    """-> one row for each number: {"key", "what", "was", "now", "share", "state"}; state = same | slower | faster | first"""
    out = []
    for k, (what, unit, share, least) in WHAT.items():
        a, b = (base or {}).get(k), now[k]; d = b - a if a else 0; s = d / a if a else 0
        out.append({"key": k, "what": what, "was": a, "now": b, "share": round(s, 3), "state": "first" if not a else ("bigger" if unit == "MB" else "slower") if s > share and d > least else ("smaller" if unit == "MB" else "faster") if s < -share and -d > least else "same"})
    return out
bad = lambda rows: [r for r in rows if r["state"] in ("slower", "bigger")]
def lines(rows, again=()):
    L = [f"{r['what']}: {fmt(r['key'], r['now'])}" + (f", was {fmt(r['key'], r['was'])} ({r['share'] * 100:+.0f}%) {r['state'].upper() if r in bad(rows) else r['state']}" if r["was"] else ", the first time on this kind of computer") for r in rows]
    return L + [f"  {x}" for x in again] + ["", f"{len(bad(rows))} got worse." if bad(rows) else "Nothing got slower."]


def machine(): return f"{platform.system()} {platform.machine()}, {os.cpu_count()} processors"
def revision(): return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
def saved(path=BASE): return json.loads(path.read_text()) if path.exists() else {}
def save(m, path=BASE):
    d = saved(path); d[machine()] = {**m["values"], "runs": m["runs"], "build": revision(), "day": time.strftime("%Y-%m-%d")}; path.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n"); return d[machine()]


def main(argv, run=one, path=BASE):
    m = measure(run); base = saved(path).get(machine()); rows = compare(base, m["values"]); print(f"This build ({revision()}), {m['runs']} runs on {machine()}" + (f"; compared with {base['build']} of {base['day']}" if base else "")); print("\n".join(lines(rows, m["again"])))
    if "--save" in argv or not base: save(m, path); print("Kept as the baseline.")
    return 1 if bad(rows) and "--save" not in argv else 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
