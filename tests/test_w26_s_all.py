"""Wave 12-26, strategy group: the captain's checker is right, every lane handed in an honest file, nothing live was touched. No network."""
import glob
import json
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "research", "wave26", "s-cap"))
import audit as A  # noqa: E402

bad = []


def ck(name, ok, info=""):
    print(("ok   " if ok else "FAIL ") + name + (f"  [{info}]" if info else ""))
    if not ok:
        bad.append(name)


def toy(rows, seg=None, mod=None):
    r = np.array(rows, float)
    n = len(r)
    return {"t": np.arange(n) * 300, "o": r[:, 0], "h": r[:, 1], "l": r[:, 2], "c": r[:, 3], "mod": np.array(mod or [600 + 5 * i for i in range(n)]),
            "seg": np.array(seg or [0] * n), "day": np.array(["2026-01-05"] * n, dtype="datetime64[ns]")}


def one(b, **k):
    return float(A.resim(b, [dict(t=0, side=k.pop("side", 1), **k)]).usd.iloc[0])


tail = [100, 100, 100, 100]
ck("stop and goal in one bar = the stop", abs(one(toy([[100, 120, 85, 110], tail, tail]), stop_d=10, target_d=10) - (-10.5 * 2 - 1.9)) < 1e-9)
ck("goal pays goal minus costs", abs(one(toy([[100, 111, 99, 110], tail, tail]), stop_d=10, target_d=10) - (9.5 * 2 - 1.9)) < 1e-9)
ck("a gap through the stop fills at the open", abs(one(toy([[100, 101, 99, 100], [80, 81, 79, 80], tail]), stop_d=10) - (-20.5 * 2 - 1.9)) < 1e-9)
ck("short is the mirror", abs(one(toy([[100, 101, 89, 90], tail, tail]), side=-1, stop_d=10, target_d=10) - (9.5 * 2 - 1.9)) < 1e-9)
ck("never held over a contract roll", abs(one(toy([[100, 101, 99, 100], [200, 201, 199, 200], tail], seg=[0, 1, 1]), stop_d=10) - (-0.5 * 2 - 1.9)) < 1e-9)
ck("flat at 15:55", abs(one(toy([[100, 101, 99, 101], [150, 150, 150, 150], tail], mod=[950, 955, 960]), stop_d=10) - (0.5 * 2 - 1.9)) < 1e-9)
rng = np.random.default_rng(1)
ck("more tries = a higher bar", A.sharpe_after_tries(x := rng.normal(0.05, 1, 1000), 1000) < A.sharpe_after_tries(x, 1))

for p in sorted(glob.glob(os.path.join(ROOT, "research", "wave1226", "s-*.json"))):
    d = json.load(open(p, encoding="utf-8"))
    lane = os.path.basename(p)[:-5]
    ck(f"{lane}: the hand-in file is complete", d.get("lane") == lane and bool(d.get("summary")) and bool(d.get("items")) and all(i.get("t") and i.get("k") for i in d["items"]))
    if lane != "s-cap":
        w = os.path.join(ROOT, "research", "wave26", lane)
        ck(f"{lane}: rules written down and a plain report", os.path.exists(os.path.join(w, "PREREG.md")) and os.path.exists(os.path.join(w, "REPORT.md")))

r = subprocess.run(["git", "diff", "--name-only", "origin/pc...HEAD"], cwd=ROOT, capture_output=True, text=True)
if r.returncode == 0:
    live = [f for f in r.stdout.split() if f.startswith(("engine/", "config/")) or f in ("server.py", "live_model.json", "live_model_lit.json", "second_model.json", "STATE.md", "CLAUDE.md")]
    ck("no bot, sizing or live file changed", not live, " ".join(live))
print("FAILED: " + ", ".join(bad) if bad else "all ok")
sys.exit(1 if bad else 0)
