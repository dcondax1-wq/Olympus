"""Merge a CG-1 column into research/foundry/LEADERBOARD.md (no row dropped) and add the full CG-1 table:
waves 1-2 from night-1223-s-gatecheck rescore.json (128), tonight from ./rescore.json.

    python -X utf8 research/foundry/s-gate-rescore/build_board.py
"""
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
BOARD = os.path.join(ROOT, "research", "foundry", "LEADERBOARD.md")
MARK = "<!-- CG-1 (s-gate-rescore) -->"
REDTEAM = ("**Red team 12-26** (`research/wave26/s-redteam/`): the 5 passes are about 3 ideas. Only the opening-range break with the gap keeps its grade, and it was the best of 300 cells, so it is a candidate, not a proven edge. Taking only trades that fit $250, its 2026 is +$1,001, not +$6,518. The book of four in whole micros: $52,550 / $10,070.")   # wave 12-26, kept when the board is rebuilt


def gatecheck_rows():
    txt = subprocess.run(["git", "-C", ROOT, "show", "origin/night-1223-s-gatecheck:research/foundry/s-gatecheck/rescore.json"],
                         capture_output=True, text=True).stdout
    return json.loads(txt)["rows"]


def money(x):
    return "?" if x is None else f"${x:,.0f}"


def y26(r):
    v = [p.get("net") for p in (r.get("periods") or [])[1:4] if isinstance(p, dict) and p.get("net") is not None]
    return sum(v) if v else None


def cg(r):
    return "**PASS**" if r["pass"] else f"fail {len(r['failed'])} ({', '.join(r['failed'])})"


def main():
    w12, w4 = gatecheck_rows(), json.load(open(os.path.join(HERE, "rescore.json")))["rows"]
    by = {}
    for r in w12:                                     # same name + lane can repeat (e.g. Power of Three 5m and 1m): key on net too
        by.setdefault((r["name"], r["lane"]), []).append(r)
    src = open(BOARD, encoding="utf-8").read()
    if MARK in src:                                   # re-run: start from the original part
        src = src.split(MARK)[0].rstrip() + "\n"
    out, fresh = [], "CG-1 (12-23)" not in src         # the column is added once: a second run used to add it again
    for line in src.split("\n"):
        if not fresh:
            pass
        elif line.startswith("| # | strategy | lane |") and "CG-1" not in line:
            line = line + " CG-1 (12-23) |"
        elif line.startswith("|---|") and out and "CG-1 (12-23)" in out[-1]:
            line = line + "---|"
        elif re.match(r"^\| \d+ \| ", line) and out:
            cells = [c.strip() for c in line.strip("|").split("|")]
            c = by.get((cells[1], cells[2])) or []
            r = next((x for x in c if money(x.get("net_2125")) == cells[3]), c[0] if len(c) == 1 else None)
            line = line + f" {cg(r) if r else 'not in re-score'} |"
        out.append(line)
    allrows = [dict(r, wave="1-2") for r in w12] + [dict(r, wave="4 (12-23)") for r in w4]
    allrows.sort(key=lambda r: (len(r["failed"]), -(r.get("net_2125") or -1e12)))
    n_pass = sum(r["pass"] for r in allrows)
    out += ["", MARK, "",
            "## CG-1 verdict, every strategy (the research verdict since 2026-12-23; the rules above were blind)", "",
            f"CG-1 = research/foundry/s-gatecheck/GATE_PREREG.md (six rules: periods net > 0, raw placebos <= 0.05, DSR(n=1) >= 0.95, "
            f"ES net > 0, both neighbours > 0, best month <= 40%). False pass ~0.7% per strategy. "
            f"**{len(allrows)} strategies scored, {n_pass} pass**: waves 1-2 {sum(r['pass'] for r in w12)} of {len(w12)} "
            f"(s-gatecheck), tonight {sum(r['pass'] for r in w4)} of {len(w4)} (s-gate-rescore). A pass = forward paper tracking, "
            "never a live change. $ at the lane's sizing ($250 risk a trade for the new lanes).", "",
            REDTEAM, "",
            "| # | strategy | lane | wave | /wk | 2021-25 net | 2026 net (H1+Jul-Oct+fresh) | CG-1 |", "|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(allrows, 1):
        out.append(f"| {i} | {r['name']} | {r['lane']} | {r['wave']} | {r.get('per_week') or '?'} | {money(r.get('net_2125'))} | "
                   f"{money(y26(r))} | {cg(r)} |")
    open(BOARD, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(len(allrows), "rows,", n_pass, "pass")


if __name__ == "__main__":
    main()
