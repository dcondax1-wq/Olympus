"""Check one coin now: python -m memelab.safe.check <coin address>. Reads public pages only: no wallet, no order. A low score never means safe."""
from __future__ import annotations

import re
import sys

from memelab.safe import collect, facts as F, score as S


def check(address):
    a = address.strip()
    chains = ["bsc", "ethereum", "base"] if re.fullmatch(r"0x[0-9a-fA-F]{40}", a) else ["solana"] if re.fullmatch(r"[1-9A-HJ-NP-Za-km-z]{32,44}", a) else []
    if not chains:
        return None, "That is not a coin address. Paste the long address, not the name: names can be copied."
    for chain in chains:
        look = collect.dex_look(chain, [a])[a]
        if look and look["found"]:
            f = F.facts(chain, a, look, collect.raw_facts(chain, a))
            r = S.score(f)
            if look["liq"] is not None and look["liq"] < 100:
                r["say"] = "The pool is empty. Nobody gets money out of this coin any more."
            return chain, r
    return None, "No pool found for this address. Nobody could sell it there today."


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    where, r = check(sys.argv[1])
    if where is None:
        sys.exit(r)
    print("%s: %d of 100 danger points. %s" % (where, r["score"], r["say"]))
    for x in r["reasons"]:
        print("  +%d  %s" % (x["points"], x["text"]))
    print(r["doubt"])
