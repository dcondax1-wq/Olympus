"""Render research/backlog/BACKLOG.json -> research/backlog/BACKLOG.md (stdlib only, deterministic).

    python research/backlog/render.py           # writes BACKLOG.md
    python research/backlog/render.py --check   # exit 1 if BACKLOG.md is stale (for tests / ship)

BACKLOG.md = counts by area x priority, then the P0 and P1 items as one table, then the touches_live list.
Edit BACKLOG.json, never BACKLOG.md.
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "BACKLOG.json")
OUT = os.path.join(HERE, "BACKLOG.md")
PRIOS = ["P0", "P1", "P2", "P3"]


def cell(s, n=140):
    s = " ".join(str(s).split()).replace("|", "/")
    return s if len(s) <= n else s[: n - 3] + "..."


def render(doc):
    items = doc["items"]
    by = Counter((it["area"], it["priority"]) for it in items)
    areas = sorted({it["area"] for it in items}, key=lambda a: (-sum(by[(a, p)] for p in PRIOS), a))
    st = Counter(it["status"] for it in items)
    out = ["# Olympus backlog (generated: do not edit; edit BACKLOG.json, then `python research/backlog/render.py`)", "",
           f"{len(items)} items, created {doc.get('created', '?')}. Status: " + ", ".join(f"{k} {v}" for k, v in sorted(st.items())) + ".",
           f"touches_live {sum(it['touches_live'] for it in items)} (each needs the owner's yes + a red-team), needs_owner "
           f"{sum(it['needs_owner'] for it in items)}, cloud_only {sum(it['cloud_only'] for it in items)} (nothing needed from the owner, "
           "nothing live). How it is kept: `research/backlog/README.md`. Proposed order: `research/backlog/QUEUE.md`.", "",
           "## Counts by area and priority", "", "| Area | P0 | P1 | P2 | P3 | Total |", "|---|---|---|---|---|---|"]
    for a in areas:
        row = [by[(a, p)] for p in PRIOS]
        out.append(f"| {a} | " + " | ".join(str(x) for x in row) + f" | {sum(row)} |")
    tot = [sum(by[(a, p)] for a in areas) for p in PRIOS]
    out.append("| **all** | " + " | ".join(f"**{x}**" for x in tot) + f" | **{sum(tot)}** |")
    out += ["", "## P0 and P1 items", "",
            "| Id | P | Title | Area | Concept | Effort | Live | Owner | Depends on | Done when |", "|---|---|---|---|---|---|---|---|---|---|"]
    for p in ("P0", "P1"):
        for it in items:
            if it["priority"] != p:
                continue
            out.append(f"| {it['id']} | {p} | {cell(it['title'], 110)} | {it['area']} | {it['concept']} | {it['effort']} | "
                       f"{'YES' if it['touches_live'] else '-'} | {cell(it['owner_ask'], 70) if it['needs_owner'] else '-'} | "
                       f"{', '.join(it['dependencies']) or '-'} | {cell(it['completion_criteria'], 120)} |")
    out += ["", "## Items that touch live trading (owner's explicit yes + red-team before landing)", ""]
    for it in items:
        if it["touches_live"]:
            out.append(f"- {it['id']} ({it['priority']}) {cell(it['title'], 120)}: {cell(it['owner_ask'], 140)}")
    out.append("")
    return "\n".join(out)


def main(argv):
    doc = json.load(open(SRC, encoding="utf-8"))
    txt = render(doc)
    if "--check" in argv:
        cur = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        if cur != txt:
            print("[FAIL] BACKLOG.md is stale: run python research/backlog/render.py")
            return 1
        print("[OK] BACKLOG.md current")
        return 0
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt)
    print(f"[OK] wrote {os.path.relpath(OUT)} ({len(doc['items'])} items)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
