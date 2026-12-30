"""tools/vault_map.py: the map of the private vault that the second brain draws (renaissance/second-brain.html). A made-up vault, nothing real.
Run: python -X utf8 -m tests.test_vault_map"""
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import vault_map as VM  # noqa: E402

BAD = []


def check(name, ok, got=""):
    print(("ok   " if ok else "BAD  ") + name + ("" if ok else f"  {got!r}"))
    if not ok:
        BAD.append(name)


def main():
    with tempfile.TemporaryDirectory() as v:
        def wr(p, t):
            p = os.path.join(v, p)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w", encoding="utf-8").write(t)
        wr("ZEUS Brain/ZEUS Home.md", "# ZEUS Home\n\nAll of it. [[Garden plan]] and [[Claude/Claude Home|Claude]] and [[Nobody]] and [[Garden plan|again]]\n")
        wr("Garden plan.md", "---\ndate: 2026-03-04\n---\n# Garden plan\n\nBeans <b>first</b>.\n")
        wr("Claude/Claude Home.md", "# Claude Home\n\n![[Garden plan]] [[Claude Home]]\n")
        wr("Journal/2026-12-30.md", "A day. [[ZEUS Home]]\n")
        wr("Video library/Online business/A film.md", "---\npublished: 2023-05-06\n---\n# A film\n\nWhat they say. [[ZEUS Home]]\n")
        wr("Lonely.md", "")
        wr("Claude/Log/2026-12-29.md", "# Log\n")
        wr(".obsidian/app.md", "settings [[ZEUS Home]]")
        wr("Notes/tree.png", "png")
        d = VM.build(v)
        N = d["n"]
        at = {n[5]: i for i, n in enumerate(N)}
        check("every note once, no settings, no pictures", sorted(at) == ["Claude/Claude Home.md", "Claude/Log/2026-12-29.md", "Garden plan.md", "Journal/2026-12-30.md", "Lonely.md", "Video library/Online business/A film.md", "ZEUS Brain/ZEUS Home.md"], sorted(at))
        E = {frozenset(d["e"][i:i + 2]) for i in range(0, len(d["e"]), 2)}
        check("links: each pair once, nothing to itself, nothing to a note that is not there", len(E) == len(d["e"]) // 2 and all(len(x) == 2 for x in E) and len(E) == 5, d["e"])
        check("the number of links of a note", N[at["ZEUS Brain/ZEUS Home.md"]][2] == 4 and N[at["Lonely.md"]][2] == 0, N)
        check("dates from the name or the top of the note", N[at["Journal/2026-12-30.md"]][3] == "2026-12-30" and N[at["Garden plan.md"]][3] == "2026-03-04", N)
        check("every folder belongs to one of the seven areas", len(d["a"]) == 7 and all(0 <= g[1] < 7 for g in d["g"]) and all(0 <= n[1] < len(d["g"]) for n in N), d["g"])
        area = {p: d["a"][d["g"][N[i][1]][1]] for p, i in at.items()}
        check("videos are Videos, Claude is Claude", area["Video library/Online business/A film.md"] == "Videos" and area["Claude/Log/2026-12-29.md"] == "Claude" and area["Claude/Claude Home.md"] == "Core", area)
        VM.write(v, d)
        f = os.path.join(v, VM.REL)
        check("written inside the vault, out of Obsidian's sight", VM.REL == ".olympus/map.json" and json.load(open(f, encoding="utf-8"))["n"] == json.loads(json.dumps(N)), VM.REL)
        check("the map itself is never a note", len(VM.build(v)["n"]) == len(N))
        try:
            VM.write(os.path.join(ROOT, "data"), d)
            check("never into the public repo", False)
        except Exception:  # noqa: BLE001
            check("never into the public repo", not os.path.exists(os.path.join(ROOT, "data", ".olympus")))
    print(f"{'ALL GOOD' if not BAD else str(len(BAD)) + ' BAD'}")
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
