"""Reads the answers the owner copied from the video page (PREREG_VIDEOS.md). python -X utf8 intake.py ANSWERS.txt [field]   Private: prints here, writes nothing."""
import re, sys
from watch import FIELDS
EMPTY = re.compile(r"^\W*(not said|missing from the answer|none|n/?a)?\W*$", re.I)


def read(t):
    out = []
    for b in re.split(r"(?m)^### ", t)[1:]:
        m = re.match(r"(.+) \| ([\w-]{11}) \| (\S+)[^\n]*\n", b); p = re.split(rf"(?m)^({'|'.join(FIELDS)}): ", b[m.end():])
        out.append(dict(title=m[1], id=m[2], model=m[3], a={k: v.strip() for k, v in zip(p[1::2], p[2::2])}))
    return out


if __name__ == "__main__":
    V = read(open(sys.argv[1], encoding="utf8").read()); print(len(V), "videos")
    for k in sys.argv[2:] or FIELDS:
        S = [v for v in V if not EMPTY.match(v["a"].get(k, ""))]; print(f"\n## {k}: said in {len(S)} of {len(V)}")
        if len(sys.argv) > 2: print(*(f"- {v['id']} {v['title'][:50]}: {v['a'][k]}" for v in S), sep="\n")
