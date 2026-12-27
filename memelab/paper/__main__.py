"""python -m memelab.paper nightly | check | state : SIMULATED MONEY ONLY."""
import json
import os
import sys

from . import desk
from .ledger import HERE, check
from .sources import Public


def main(argv):
    what = argv[0] if argv else ""
    if what == "nightly":
        s = desk.Run(Public()).nightly()
        for d in s.get("desks", []):
            print("%-16s simulated $%.2f  closed %d  open %d  missed %d  net %+.2f" % (d["id"], d["equity"], d["trades"], d["open"], d["missed"], d["net"]))
        print(s.get("skipped") or "", *("problem: " + p for p in s.get("problems", [])), sep="\n")
        sys.stdout.flush()
        os._exit(0 if s.get("ok", True) else 1)     # a source that still hangs on a side thread must not hold the run
    if what == "check":
        old = json.load(open(desk.STATE, encoding="utf-8")).get("ledger", {}) if os.path.exists(desk.STATE) else {}
        good = True
        for k in ("live", "chain"):
            ok, words = check(os.path.join(HERE, "ledger", k + ".jsonl"), old.get(k, {}).get("head"), old.get(k, {}).get("lines"))
            good &= ok
            print(k, "OK" if ok else "BROKEN", words)
        return 0 if good else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
