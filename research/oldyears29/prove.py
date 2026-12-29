"""Dry run before the real file is read for any rule: python -X utf8 prove.py   (made-up markets, plus our own bars for the roll gap)"""
import json, os, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import load
import numpy as np, pandas as pd, fake, fetch, clean
from rules import make_root, REPO
PY = [sys.executable, "-X", "utf8", "-W", "ignore"]


def parquet(world, seed, p):
    """the made-up contracts strung together the way the outside file is: only the front month, no gap taken out, from June 2016"""
    F = fake.contracts("NQ", world, seed); W = fetch.windows("NQ"); L = []; import contracts; CH = {contracts.monday(e): contracts.file_change(e) for e in contracts.expiries(2016, 2021)}; at = lambda w: CH.get(int(w[3].timestamp()), int(w[3].timestamp()))      # like the real file: Thursday evening up to 2021
    for i, w in enumerate(W):
        f = F[fetch.key(w)]; t = f.ts_event.to_numpy() // 10 ** 9; a = at(W[i - 1]) if i else 0; z = at(w); q = (t >= max(a, 1464559200)) & (t < z); L.append(pd.DataFrame(dict(ts=pd.to_datetime(t[q], unit="s", utc=True), **{c: f[c].to_numpy()[q] / 1e9 for c in clean.COL}, volume=f.volume.to_numpy()[q].astype(float))))
    pd.concat(L).to_parquet(p, index=False)


def world(a):
    name, seed, tmp = a; d = os.path.join(tmp, f"{name}{seed}"); os.makedirs(d); parquet(name, seed, f"{d}/x.parquet"); r = subprocess.run(PY + ["load.py", f"{d}/x.parquet", d, f"made-up {name}"], capture_output=True, text=True, cwd=HERE); os.remove(f"{d}/x.parquet"); e = subprocess.run(PY + ["run.py", d], capture_output=True, text=True, cwd=HERE)
    if e.returncode: return name, seed, r.stdout[-700:] + r.stderr[-900:], e.stderr[-900:], None
    J = json.load(open(f"{d}/private/RESULT.json")); return name, seed, r.stdout.splitlines()[-1], J["days"], {k: v["verdict"] for k, v in J["rules"].items()}


def gaps(tmp):
    """our own bars: the jump over the break against the gap we know, and the trades both give"""
    raw = clean.unadjust(f"{REPO}/data/NQ_5m.csv", f"{REPO}/data/NQ_rolls.json"); own = [r for r in json.load(open(f"{REPO}/data/NQ_rolls.json"))["rolls"] if str(r["switch_et"])[11:16] == "18:00"]; mine = [dict(r, gap=load.jump(raw, r["switch_t"]) or 0.0) for r in own]; diff = [round(m["gap"] - r["gap"], 2) for m, r in zip(mine, own)]; R = []
    for n, g in (("true", own), ("jump", mine)):
        d = os.path.join(tmp, n); make_root(d); st = np.array([r["switch_t"] for r in g]); later = np.r_[np.cumsum([r["gap"] for r in g][::-1])[::-1], 0.0]; x = raw.copy(); x[clean.COL] = x[clean.COL].to_numpy() + later[np.searchsorted(st, x.time.to_numpy(), side="right")][:, None]; x.to_csv(f"{d}/data/NQ_5m.csv", index=False); json.dump(dict(rolls=g), open(f"{d}/data/NQ_rolls.json", "w")); shutil.copyfile(f"{REPO}/data/news/events.csv", f"{d}/data/news/events.csv")
        c = "import sys,json;sys.path.insert(0,%r);from rules import *;T_=Rules(sys.argv[1],ref=266.).all();print(json.dumps({r:[[t['t_in'],t['side'],round(usd(t),2)] for t in T_[r]] for r in ALL}))" % load.LANE; p = subprocess.run(PY + ["-c", c, d], capture_output=True, text=True); R.append(json.loads(p.stdout.splitlines()[-1]))
    out = {}
    for r in R[0]: A, B = ({(t, s): u for t, s, u in q[r]} for q in R); out[r] = (len(A), len(A.keys() & B.keys()), round(sum(A.values())), round(sum(B.values())))
    return diff, out


if __name__ == "__main__":
    tmp = tempfile.mkdtemp(prefix="oy29_", dir=os.environ.get("OLDYEARS_TMP"))
    try:
        with ThreadPoolExecutor(3) as p: g = p.submit(gaps, tmp); w = list(p.map(world, [(n, s, tmp) for n, s in (("null", 21), ("edge", 22))])); g = g.result()
        for x in w: print(*x, sep="\n   ")
        print("ROLL GAP, jump minus true, points:", g[0]); [print("  ", r, v) for r, v in g[1].items()]
    finally: shutil.rmtree(tmp, ignore_errors=True)
