"""STATE.md compaction (ASC-115): keep STATE.md small (it is read at the start of every chat) by moving OLD dated sections, verbatim, to
docs/STATE_HISTORY.md.

    python tools/state_compact.py --dry-run          # what would move, sizes before / after (changes nothing)  [default]
    python tools/state_compact.py --apply            # do it: STATE.md shrinks, docs/STATE_HISTORY.md gets the sections on top
    python tools/state_compact.py --apply --deep     # ALSO move the oldest dated bullet items of 'Live now' / 'Recent findings' / 'Built, waiting'
    options: --budget 20000 (bytes)  --keep-days 7  --keep-min 1  --state PATH  --history PATH  --today YYYY-MM-DD

Which sections move: a "## ..." section whose heading carries a date (`## 2026-12-01 night landing`, `## NEXT (2026-11-28 ...)`),
oldest first. Which never move: the head (title + the lines before the first ##), 'Live now', 'Waiting on the owner', 'Built, waiting
for the PC', 'Next for Claude', 'Recent findings', 'Known reds', 'Pointers' and any '... rule' section (standing sections).
Rule: dated sections older than --keep-days (against the newest section date) move; if STATE.md is still over --budget, the next
oldest dated sections move too, but --keep-min (default 1) newest dated sections always stay.
If the dated sections alone cannot bring it under budget, the tool says so and lists the standing sections by size. It never moves a
standing section by itself; with --deep it moves only DATED BULLET ITEMS out of the three log-like standing sections (Live now,
Recent findings, Built waiting for the PC): a '- ' item (with its indented continuation lines) whose first date is older than
--keep-days, oldest first, only while STATE.md is still over budget. Their tables, 'Waiting on the owner', 'Next for Claude',
'Known reds', 'Pointers' and the head never move. 2026-12-07: STATE.md was 165 KB, 45 KB of it dated sections, 95 KB 'Live now' + 'Recent findings'.
Every moved line is copied byte for byte; tests/test_state_budget.py proves  kept + moved == original  (nothing lost, nothing added).
"""
from __future__ import annotations

import argparse
import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "STATE.md")
HISTORY = os.path.join(ROOT, "docs", "STATE_HISTORY.md")
BUDGET = 20_000
DATE_RX = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")
STANDING_RX = re.compile(r"(?i)^##\s*(live now|waiting on the owner|built, waiting|next for claude|recent findings|known reds|pointers)|\brule\b")
MARK = "<!-- state_compact: moved block -->"
DEEP_RX = re.compile(r"(?i)^##\s*(live now|recent findings|built, waiting)")
ITEM_DATE_WINDOW = 160                     # the item's date is looked for in its first characters ("- Money ideas (night-x 2026-11-20, ...)")


def split_sections(text: str):
    """-> (head_lines, [section_lines ...]); a section starts at a line beginning '## ' and runs to the next one. Lines keep their '\\n'."""
    lines = text.splitlines(keepends=True)
    starts = [i for i, ln in enumerate(lines) if ln.startswith("## ")]
    if not starts:
        return lines, []
    head = lines[:starts[0]]
    secs = [lines[a:b] for a, b in zip(starts, starts[1:] + [len(lines)])]
    return head, secs


def sec_date(sec):
    """the date a movable section is about, or None (standing / undated sections never move)."""
    h = sec[0]
    if STANDING_RX.search(h):
        return None
    m = DATE_RX.search(h)
    return m.group(1) if m else None


def size(lines) -> int:
    return sum(len(x.encode("utf-8")) for x in lines)


def items(sec):
    """[(first_line_index, end_index_exclusive, date or None)] of the top-level '- ' bullet items of a section (continuations = lines that
    start with whitespace; anything else, a blank line, a table row, a new bullet, ends the item)."""
    out, i = [], 1
    while i < len(sec):
        if sec[i].startswith("- "):
            j = i + 1
            while j < len(sec) and sec[j][:1] in (" ", "\t") and sec[j].strip():
                j += 1
            m = DATE_RX.search(sec[i][:ITEM_DATE_WINDOW])
            out.append((i, j, m.group(1) if m else None))
            i = j
        else:
            i += 1
    return out


def plan(text: str, budget: int = BUDGET, keep_days: int = 7, keep_min: int = 1, today: str | None = None, deep: bool = False):
    """-> dict(head, secs, move=[indexes], move_items=[(sec, a, b)], before, after, over, standing=[(bytes, title)])"""
    head, secs = split_sections(text)
    dated = [(sec_date(s), i) for i, s in enumerate(secs) if sec_date(s)]
    before = size(head) + sum(size(s) for s in secs)
    move: list = []
    if dated:
        newest = max(d for d, _ in dated)
        ref = datetime.date.fromisoformat(today or newest)
        cutoff = (ref - datetime.timedelta(days=keep_days)).isoformat()
        order = sorted(dated, key=lambda x: (x[0], -x[1]))            # oldest first (ties: later in the file first)
        newest_keep = {i for _d, i in sorted(dated, key=lambda x: (x[0], -x[1]), reverse=True)[:max(keep_min, 0)]}
        cur = before
        for d, i in order:
            if i in newest_keep:
                continue
            if d < cutoff or cur > budget:
                move.append(i)
                cur -= size(secs[i])
    after = before - sum(size(secs[i]) for i in move)
    move_items: list = []
    if deep and after > budget:
        dates = [sec_date(s) for s in secs if sec_date(s)] + [d for s in secs if DEEP_RX.search(s[0]) for _a, _b, d in items(s) if d]
        newest = max(dates) if dates else None
        if newest:
            ref = datetime.date.fromisoformat(today or newest)
            cutoff = (ref - datetime.timedelta(days=keep_days)).isoformat()
            cand = [(d, si, a, b) for si, s in enumerate(secs) if DEEP_RX.search(s[0]) for a, b, d in items(s) if d and d < cutoff]
            for d, si, a, b in sorted(cand, key=lambda x: (x[0], -x[1], -x[2])):
                if after <= budget:
                    break
                move_items.append((si, a, b))
                after -= size(secs[si][a:b])
    standing = sorted(((size(s), s[0].strip()[:70]) for i, s in enumerate(secs) if sec_date(s) is None), reverse=True)
    return {"head": head, "secs": secs, "move": sorted(move), "move_items": sorted(move_items), "before": before, "after": after, "over": max(0, after - budget),
            "standing": standing}


def apply_plan(p, history_text: str, stamp: str):
    """-> (new_state_text, new_history_text). History: the moved sections go in one block under the history's own intro (newest block first)."""
    move = set(p["move"])
    cut = {(si, k) for si, a, b in p["move_items"] for k in range(a, b)}
    keep = list(p["head"]) + [ln for i, s in enumerate(p["secs"]) if i not in move for k, ln in enumerate(s) if (i, k) not in cut]
    moved = [ln for i in p["move"] for ln in p["secs"][i]]
    for si in sorted({si for si, _a, _b in p["move_items"]}):         # moved bullet items: under their section's heading, document order
        moved += ["\n", f"### (items moved from '{p['secs'][si][0].strip()}')\n"]
        moved += [ln for s2, a, b in p["move_items"] if s2 == si for ln in p["secs"][si][a:b]]
    block = [f"## {stamp}: sections moved from STATE.md by tools/state_compact.py (verbatim, document order)\n", "\n", MARK + "\n"] + moved
    if moved and not moved[-1].endswith("\n"):
        block.append("\n")
    block += ["<!-- /state_compact -->\n", "\n"]
    h = history_text.splitlines(keepends=True)
    at = next((i for i, ln in enumerate(h) if ln.startswith("## ")), len(h))
    if at == len(h) and h and not h[-1].endswith("\n"):
        h[-1] += "\n"
    new_hist = "".join(h[:at] + block + h[at:])
    return "".join(keep), new_hist


def read(path: str) -> str:
    try:
        with open(path, encoding="utf-8", newline="") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def report(p, budget: int) -> str:
    out = [f"STATE.md: {p['before']:,} bytes -> {p['after']:,} bytes after the move (budget {budget:,}); {len(p['move'])} of "
           f"{sum(1 for s in p['secs'] if sec_date(s))} dated sections move" + (f" + {len(p['move_items'])} dated bullet items (--deep)" if p["move_items"] else "")]
    for si, a, b in p["move_items"]:
        out.append(f"  item  {size(p['secs'][si][a:b]):>6,} B  {p['secs'][si][a].strip()[:80]}")
    for i in p["move"]:
        out.append(f"  move  {size(p['secs'][i]):>6,} B  {p['secs'][i][0].strip()[:90]}")
    if p["over"]:
        out.append(f"STILL OVER budget by {p['over']:,} bytes: the dated sections are not enough. Standing sections (never moved automatically):")
        out += [f"  {b:>7,} B  {t}" for b, t in p["standing"][:6]]
        out.append("  -> trim those by hand (move their oldest lines to docs/STATE_HISTORY.md verbatim).")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--dry-run", action="store_true", help="show the plan, change nothing (default)")
    g.add_argument("--apply", action="store_true", help="move the sections")
    ap.add_argument("--deep", action="store_true", help="also move the oldest dated bullet items of Live now / Recent findings / Built waiting")
    ap.add_argument("--budget", type=int, default=BUDGET)
    ap.add_argument("--keep-days", type=int, default=7)
    ap.add_argument("--keep-min", type=int, default=1)
    ap.add_argument("--state", default=STATE)
    ap.add_argument("--history", default=HISTORY)
    ap.add_argument("--today", default=None, help="reference date for the keep-days cut (default: the newest section's date)")
    a = ap.parse_args(argv)
    text = read(a.state)
    if not text:
        print(f"state_compact: {a.state} is missing or empty")
        return 2
    p = plan(text, a.budget, a.keep_days, a.keep_min, a.today, a.deep)
    print(report(p, a.budget))
    if not a.apply:
        print("(dry run: nothing written; add --apply)")
        return 1 if p["over"] else 0
    if not p["move"] and not p["move_items"]:
        print("nothing to move")
        return 1 if p["over"] else 0
    stamp = a.today or datetime.date.today().isoformat()
    new_state, new_hist = apply_plan(p, read(a.history), stamp)
    write(a.history, new_hist)            # history first: if the second write fails, nothing is lost (only duplicated)
    write(a.state, new_state)
    print(f"done: {a.state} {len(new_state.encode('utf-8')):,} B; moved {len(p['move'])} section(s) + {len(p['move_items'])} item(s) to {a.history}")
    return 1 if p["over"] else 0


if __name__ == "__main__":
    sys.exit(main())
