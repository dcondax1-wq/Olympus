"""V6b: a champion has first won his conference and before that reached the playoffs. python scan_stage.py stage.jsonl out.json
Set = YES on the easier stage + NO on the harder one (pays at least $1); and YES 'the East wins it all' + NO on every East team (pays at least as many dollars as teams)."""
import json
import sys
from collections import Counter, defaultdict

import structlib as s

CHAIN = [("KXSB", "KXNFLAFCCHAMP KXNFLNFCCHAMP"), ("KXNFLAFCCHAMP", "KXNFLPLAYOFF"), ("KXNFLNFCCHAMP", "KXNFLPLAYOFF")]
CHAIN += [("KXNFL" + c + d, "KXNFLPLAYOFF") for c in ("AFC", "NFC") for d in ("EAST", "WEST", "NORTH", "SOUTH")]
CHAIN += [("KXNFL1SEED", " ".join("KXNFL" + c + d for c in ("AFC", "NFC") for d in ("EAST", "WEST", "NORTH", "SOUTH"))),
          ("KXNCAAF", "KXNCAAFFINALIST"), ("KXNCAAFFINALIST", "KXNCAAFSF"), ("KXNCAAFSF", "KXNCAAFQF"),
          ("KXNBA", "KXNBAEAST KXNBAWEST"), ("KXNBAEAST", "KXNBAECFQUAL"), ("KXNBAWEST", "KXNBAWCFQUAL"), ("KXNBAEAST", "KXNBAPLAYOFF"), ("KXNBAWEST", "KXNBAPLAYOFF"),
          ("KXNBAECFQUAL", "KXNBAPLAYOFF"), ("KXNBAWCFQUAL", "KXNBAPLAYOFF"), ("KXNBAEAST1SEED", "KXNBAPLAYOFF"), ("KXNBAWEST1SEED", "KXNBAPLAYOFF"),
          ("KXNHL", "KXNHLEAST KXNHLWEST"), ("KXNHLEAST", "KXNHLPLAYOFF"), ("KXNHLWEST", "KXNHLPLAYOFF"), ("KXNHLPRES", "KXNHLPLAYOFF"),
          ("KXMLB", "KXMLBAL KXMLBNL"), ("KXMLBAL", "KXMLBPLAYOFFS"), ("KXMLBNL", "KXMLBPLAYOFFS"), ("KXUCL", "KXUCLFINALIST")]
GROUP = [("KXNBACONF", "East", "KXNBAEAST", "KXNBA"), ("KXNBACONF", "West", "KXNBAWEST", "KXNBA"), ("KXMLBCHAMPLEAGUE", "American", "KXMLBAL", "KXMLB"), ("KXMLBCHAMPLEAGUE", "National", "KXMLBNL", "KXMLB")]


def run(M):
    by, n, out = defaultdict(lambda: defaultdict(dict)), Counter(), []
    for m in M:
        sr, code, team = m["ticker"].split("-")[0], m["event_ticker"].split("-")[1] if "-" in m["event_ticker"] else "", m["ticker"].rsplit("-", 1)[1]
        by[sr][code][team] = m
    up = defaultdict(set)
    for a, bs in CHAIN:
        up[a] |= set(bs.split())
    for a in list(up):                                                   # every later stage too, not only the next one
        todo = list(up[a])
        while todo:
            for c in up.get(todo.pop(), ()):
                if c not in up[a]:
                    up[a].add(c)
                    todo.append(c)
    close = lambda c: "".join(ch for ch in c if ch.isdigit())[:2]           # season code: the year
    for a, bs in up.items():
        for b in bs:
            for ca, A in by[a].items():
                for cb, B in by[b].items():
                    if close(ca) != close(cb):
                        continue
                    for t in A.keys() & B.keys():
                        if (A[t].get("yes_sub_title") or "")[:5] != (B[t].get("yes_sub_title") or "")[:5]:
                            n["same code, other name"] += 1
                            continue
                        ba, ab = s.quote(A[t])[0], s.quote(B[t])[1]
                        n["pairs"] += 1
                        if ba and ab:
                            n["pairs quoted"] += 1
                            ed = ba - ab - s.fee1(ba) - s.fee1(ab)
                            n["within 1c"] += -.01 < ed <= 0
                            out.append((round(ed, 4), a, b, t, ba, ab, A[t]["ticker"], B[t]["ticker"]))
    for g, word, conf, champ in GROUP:
        for cg, G in by[g].items():
            for cc, C in by[champ].items():
                if close(cg) != close(cc):
                    continue
                teams = set().union(*(x.keys() for c, x in by[conf].items() if close(c) == close(cc)))
                w = [m for m in G.values() if word.lower() in (m.get("yes_sub_title") or m.get("title") or "").lower()]
                b = [s.quote(C[t])[0] or 0 for t in teams if t in C]
                if w and b:
                    a = s.quote(w[0])[1]
                    if a:
                        n["conference sums"] += 1
                        out.append((round(sum(x - s.fee1(x) for x in b) - a - s.fee1(a), 4), g, champ, word, round(sum(b), 3), a, w[0]["ticker"], ""))
    return n, sorted(out, reverse=True)


if __name__ == "__main__":
    n, out = run([json.loads(x) for x in open(sys.argv[1])])
    json.dump({"counts": dict(n), "gaps": [x for x in out if x[0] > 0], "closest": out[:15]}, open(sys.argv[2], "w"), indent=1)
    print(dict(n))
    for x in out[:15]:
        print(x)
