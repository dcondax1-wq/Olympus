"""First source of the old-years exam: the owner's own NinjaTrader 1-minute files -> the same clean bars and the same check as clean.py.

    python -X utf8 nt.py [folder ...]    # default data/nt_hist and data/nt_hist_nq_old (EXPORT ALL / tools/data_pull_private.py put them there); writes <OLDYEARS_DATA>/root

Reads both layouts tools/nt_hist_1m.py knows, with that tool's own reader. Contracts are used from NQ 12-21 backwards for as long as each one really has its bars; the first hole ends the chain, nothing is patched over."""
import json, os, shutil, sys
import numpy as np, pandas as pd
import clean, fetch
from rules import REPO, make_root
sys.path.insert(0, os.path.join(REPO, "tools")); import nt_hist_1m as H  # noqa: E402

THERE = .80                       # a contract counts as there when 80% of the weekdays of its front window have at least 300 minutes


def label(w): return f"{w[0][:3]}{w[3].year % 100:02d}"                                              # NQZ1 -> NQZ21, the name the exporter uses


def frames(dirs):
    raws, notes = H.load_src(dirs)
    if not raws: raise SystemExit(f"STOP: no NQ contract files in {dirs}")
    tz, shift = None, 60
    if any(r["kind"] == "close_local" for r in raws.values()):                                       # a hand-made NinjaTrader export carries the PC's own clock: find it on the days we have ourselves
        late = {}
        for c, r in raws.items():
            d = r["df"]; d = d[d["local"] >= "2021-10-19"] if r["kind"] == "close_local" else d.iloc[:0]
            if len(d): late[c] = dict(kind=r["kind"], df=d)
        tz, shift, rows = H.detect_tz(late, H.da.read_bars(H.REF5), json.load(open(H.ROLLS))) if late else (None, 60, [])
        if not rows or rows[0]["exact"] < .8: raise SystemExit(f"STOP: the time zone of the export files is not clear ({rows[:2]}). NQ 12-21 is needed to find it.")
    return {c: H.to_open_utc(r, tz, shift) for c, r in raws.items()}, notes, tz


def chain(F):
    """windows from the oldest contract that is really there to NQ 03-22, no hole"""
    W = fetch.windows("NQ"); use, why = [], "all contracts are there"
    for w in reversed(W):
        f = F.get(label(w)); a, z = int(w[1].timestamp()), int(w[2].timestamp())
        d = f[(f.time >= a) & (f.time < z)] if f is not None else None; n = 0 if d is None or not len(d) else int((((d.time + 3600) // 86400).value_counts() >= 300).sum()); want = len(pd.bdate_range(pd.Timestamp(a, unit="s").date(), pd.Timestamp(z, unit="s").date()))
        if n < THERE * want: why = f"{label(w)} has {n} of about {want} sessions"; break
        use.append(w)
    return use[::-1], why


def main(dirs, out=None, own5=None, ownr=None):
    out = out or clean.OUT; root = os.path.join(out, "root"); F, notes, tz = frames(dirs); W, why = chain(F)
    print(f"FILES  {len(F)} contracts; usable without a hole: {len(W)}" + (f", {label(W[0])} to {label(W[-1])}" if W else "") + f" ({why})")
    if len(W) < 2: raise SystemExit("STOP: NinjaTrader has no old years to test here. Nothing was read, nothing is used up.")
    shutil.rmtree(root, ignore_errors=True); make_root(root); files, L = {}, []
    for w in W:
        f = F[label(w)]; f = f[(f.time >= int(w[1].timestamp())) & (f.time < int(w[2].timestamp()))]; files[label(w)] = clean.tidy(f[["time", *clean.COL, "volume"]].copy()); L.append(dict(sym="NQ", contract=w[0], start=fetch.iso(w[1]), end=fetch.iso(w[2]), switch=fetch.iso(w[3]), file=label(w)))
    return clean.finish(dict(kind=next((open(p).read().strip() for d in dirs if os.path.exists(p := os.path.join(d, "MADE_UP.txt"))), "ninjatrader"), plan="nq", bad_days=notes, chain=why, clock=tz), L, files, root, own5, ownr)


if __name__ == "__main__": main(sys.argv[1:] or [os.path.join(REPO, "data", d) for d in ("nt_hist", "nt_hist_nq_old")])
