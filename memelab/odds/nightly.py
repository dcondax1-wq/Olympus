"""python -m memelab.odds.nightly [--minutes 20] : the one bounded command for the night.

1. Draws two new random moments per chain from the day that is now old enough to have a 7 day answer, and reads what became of those coins (Solana, Base, Ethereum).
2. Rebuilds the odds from everything, the shared store included: once m-data's nightly looks are 1 and 7 days old, the price-site list and BNB chain get their 1 day and 7 day odds here.
Never a guess: what could not be read stays `unknown`. Stops at the time limit; the next night goes on from there.
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import subprocess
import sys
import time

from . import collect


def nightly_plan(plan, today):
    """Two moments per chain, born 8.6 to 9.6 days before `today` (midnight UTC): the same day always draws the same moments."""
    p = copy.deepcopy(plan)
    p["seed"] = plan["seed"] + today.toordinal()
    for c in p["cohorts"].values():
        c.update(moments=2, days_ago=[8.6, 9.6])
    return p


def one(name, today):
    with open(os.path.join(collect.HERE, "plan.json"), encoding="utf-8") as f:
        plan = json.load(f)
    now = int(dt.datetime(today.year, today.month, today.day, tzinfo=dt.timezone.utc).timestamp())
    collect.go(name, nightly_plan(plan, today), now, "_night")


def main(argv):
    if "--one" in argv:
        return one(argv[argv.index("--one") + 1], dt.datetime.now(dt.timezone.utc).date())
    minutes = float(argv[argv.index("--minutes") + 1]) if "--minutes" in argv else 20
    end = time.time() + 60 * minutes
    jobs = {n: subprocess.Popen([sys.executable, "-X", "utf8", "-m", "memelab.odds.nightly", "--one", n]) for n in ("pump", "base", "ethereum")}
    for n, j in jobs.items():                       # they talk to different nodes, so they can run side by side
        try:
            print(n, "ok" if j.wait(max(1, end - time.time())) == 0 else "stopped with an error")
        except subprocess.TimeoutExpired:
            j.terminate()
            j.wait()
            print(n, "out of time, goes on tomorrow")
    from . import report
    report.main(["--prices"])


if __name__ == "__main__":
    main(sys.argv[1:])
