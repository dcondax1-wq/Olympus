"""Tracked result files that tests rewrite (day-hygiene 2026-11-28): tools/ship.py refuses to push a change to one of them unless it was
meant (LE_SHIP_RESULTS=1). Why: test_datafeed / test_rehearsal_blitz runs overwrote research/orderflow/battery_results.json (51 real days
-> tick_days 0) and research/scalp/blitz_rehearsal.json, and helpers committed the damage.

    python -X utf8 tools/results_guard.py [--base origin/pc]     exit 1 + the file names when the range changes a guarded file
"""
from __future__ import annotations
try:  # no black console flashes from its git children on Windows (engine/nowindow.py, night-noflash 2026-12-05)
    import os as _nw_os, sys as _nw_sys
    _nw_d = _nw_os.path.dirname(_nw_os.path.abspath(__file__))
    while not _nw_os.path.isfile(_nw_os.path.join(_nw_d, "engine", "nowindow.py")) and _nw_os.path.dirname(_nw_d) != _nw_d:
        _nw_d = _nw_os.path.dirname(_nw_d)
    if _nw_d not in _nw_sys.path:
        _nw_sys.path.append(_nw_d)
    import engine.nowindow  # noqa: F401
except Exception:  # noqa: BLE001
    pass

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GUARDED = ("research/orderflow/battery_results.json", "research/scalp/blitz_rehearsal.json")
ALLOW_ENV = "LE_SHIP_RESULTS"


def changed(base: str, head: str = "HEAD", cwd: str = ROOT) -> list:
    """Guarded files the commits base..head change, plus any guarded file changed in the working tree. [] when git cannot tell."""
    out = set()
    for args in (["git", "diff", "--name-only", f"{base}..{head}", "--", *GUARDED], ["git", "diff", "--name-only", "HEAD", "--", *GUARDED]):
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
        if r.returncode == 0:
            out.update(x.strip() for x in r.stdout.splitlines() if x.strip())
    return sorted(out)


def problem(base: str, env=None, cwd: str = ROOT) -> str | None:
    e = os.environ if env is None else env
    if str(e.get(ALLOW_ENV, "")).strip() == "1":
        return None
    ch = changed(base, cwd=cwd)
    if not ch:
        return None
    return ("[STOP] a test-written result file changed: " + ", ".join(ch) + ". Restore it (git checkout <base> -- <file>) or, if the new "
            f"results are meant, ship with {ALLOW_ENV}=1. Nothing pushed")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    base = argv[argv.index("--base") + 1] if "--base" in argv else "origin/pc"
    p = problem(base)
    print(p or "results guard: no tracked result file changed")
    return 1 if p else 0


if __name__ == "__main__":
    sys.exit(main())
