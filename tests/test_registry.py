"""Experiment registry tests (ASC-032): the committed experiments.jsonl validates; bad rows and duplicate ids are rejected;
a factory run (on synthetic sessions, no data needed) appends exactly one valid row through `run.py --registry`.

    python -X utf8 -m tests.test_registry        # ~3 s
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "factory"))
sys.path.insert(0, ROOT)
import core as K  # noqa: E402
import run as RUN  # noqa: E402

REG = RUN.registry_module()
FAILS = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def committed():
    errs = REG.validate_file()
    rows = REG.load()
    check(not errs, f"experiments.jsonl validates ({len(rows)} rows, {len(errs)} problems{': ' + errs[0] if errs else ''})")
    ids = [r["id"] for r in rows]
    check(len(ids) == len(set(ids)), "ids unique")
    q = [r for r in rows if r["id"].startswith("2026-12-07-quant-") and r["level"] == "variant"]
    check(len(q) == 66 and not any(r["verdict"] == "PASS" for r in q), f"12-07 quant round: 66 variant rows, 0 PASS (got {len(q)})")
    by = {r["id"]: r for r in rows}
    check(by.get("2026-12-07-orbres-orb-grid", {}).get("n_variants") == 47, "ORB grid row: 47 variants")
    check(by.get("2026-12-07-orbres-atlas-members", {}).get("n_variants") == 15, "ATLAS member angles row: 15 variants")
    check(by.get("2026-12-07-trident-orderflow-spec", {}).get("verdict") == "PRE-REGISTERED", "TRIDENT row: PRE-REGISTERED")
    check(all(r["costs"]["comm_rt_usd"] > 0 for r in rows), "costs in on every row")
    sm = REG.summary(rows)
    check(sum(f["variants_counted"] for f in sm["families"].values()) >= 66 + 47 + 15, f"multiple-testing count {sum(f['variants_counted'] for f in sm['families'].values())} variants")


def bad_rows():
    good = dict(REG.load()[0])
    for what, change in (("comm 0", {"costs": {**good["costs"], "comm_rt_usd": 0}}),
                         ("Yahoo data", {"data": {**good["data"], "source": "Yahoo NQ=F"}}),
                         ("touches_live", {"touches_live": True}),
                         ("verdict", {"verdict": "MAYBE"}),
                         ("id/date", {"id": "2026-12-08-x"}),
                         ("report path", {"report": "research/nope/NOPE.md"}),
                         ("n_variants 0", {"n_variants": 0})):
        check(bool(REG.validate_row({**good, **change})), f"rejected: {what}")


def synthetic_sessions(sym, tf):
    """60 sessions of 78 5m bars across PICK / CHECK / REF (deterministic random walk)."""
    rng = np.random.default_rng(4)
    dates = [f"2026-0{m}-{d:02d}" for m in (2, 3) for d in range(2, 12)] + \
            [f"2026-0{m}-{d:02d}" for m in (8, 9) for d in range(2, 12)] + [f"2024-0{m}-{d:02d}" for m in (4, 5) for d in range(2, 12)]
    out = []
    for k, d in enumerate(sorted(dates)):
        n = 78
        c = 20000 + np.cumsum(rng.normal(0, 8, n))
        o = np.r_[c[0] - 2, c[:-1]]
        h, l_ = np.maximum(o, c) + rng.uniform(0, 6, n), np.minimum(o, c) - rng.uniform(0, 6, n)
        mod = np.array([570 + 5 * i for i in range(n)])
        out.append((d, {"t": np.arange(n) * 300 + 1_700_000_000 + k * 86400, "o": o, "h": h, "l": l_, "c": c, "v": np.ones(n) * 100,
                        "mod": mod, "smod": K.smod(mod), "date": d, "dow": k % 5}))
    return out


def factory_run():
    tmp = tempfile.mkdtemp(prefix="reg_")
    saved = (K.sessions, K._vix, RUN.OUT_DIR)
    try:
        K.sessions, K._vix, RUN.OUT_DIR = synthetic_sessions, (lambda: {}), os.path.join(tmp, "factory")
        reg = os.path.join(tmp, "experiments.jsonl")
        shutil.copy(REG.DEFAULT, reg)
        n0 = len(REG.load(reg))
        spec = os.path.join(ROOT, "tools", "factory", "specs", "orb_breakout.py")
        rc = RUN.main([spec, "--placebo", "20", "--registry", reg])
        rows = REG.load(reg)
        check(rc == 0 and len(rows) == n0 + 1, f"factory run appends exactly one row ({n0} -> {len(rows)})")
        new = rows[-1]
        check(not REG.validate_row(new, check_paths=False) and new["family"] == "factory" and new["level"] == "variant",
              f"the new row is valid: {new['id']} verdict {new['verdict']}")
        check(set(new.get("metrics", {})) >= {"PICK", "CHECK", "REF"}, "row carries PICK / CHECK / REF metrics")
        RUN.main([spec, "--placebo", "20", "--registry", reg])
        check(len(REG.load(reg)) == n0 + 1, "same spec + same day again: duplicate id rejected, nothing appended")
        try:
            REG.append(new, reg, check_paths=False)
            check(False, "append() raises on a duplicate id")
        except ValueError as e:
            check("duplicate" in str(e), "append() raises on a duplicate id")
        check(not REG.validate_file(reg, check_paths=False), "temp registry still validates")
    finally:
        K.sessions, K._vix, RUN.OUT_DIR = saved
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    committed()
    bad_rows()
    factory_run()
    print(f"\n{'ALL OK' if not FAILS else f'{len(FAILS)} FAILED'}")
    sys.exit(1 if FAILS else 0)
