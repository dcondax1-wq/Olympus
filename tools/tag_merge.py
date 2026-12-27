#!/usr/bin/env python3
"""After a `git merge` stopped on conflicts: settle the ones that are ONLY version tags, keep the highest tag, leave the rest.

    python tools/tag_merge.py            settle what it can in every conflicted file, `git add` the files that end clean, list the rest
    python tools/tag_merge.py --dry      only say what it would do
    python tools/tag_merge.py --union F  also: F is a plain list (one entry a line): keep both sides' lines, ours first, no doubles

A conflict block counts as "only tags" when both sides are the same text once every `?v=<tag>`, worker cache name
(le-public-vN, jarvis-vN, kalshi-..., le-shell-next-vN) is masked. Each tag then gets the higher number of the two sides.
A block where one side only ADDED lines around otherwise equal lines is settled too (the added lines stay). Anything else stays
in conflict for a person. Afterwards run bump_versions --apply / --check as always. Never commits.
"""
from __future__ import annotations
import re
import subprocess
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))
try:
    import engine  # noqa: E402,F401  (engine/__init__ installs engine.nowindow: git never opens a console on the PC)
except ImportError:
    pass

TAG = re.compile(r"(\?v=)([A-Za-z0-9_.-]+)|\b(le-public-v|le-shell-next-v|jarvis-v|kalshi-)([A-Za-z0-9_.]+)")
OPEN, MID, CLOSE, BASE = "<<<<<<<", "=======", ">>>>>>>", "|||||||"


def num(tag: str) -> tuple:
    m = re.search(r"(\d+)(?!.*\d)", tag)
    return (int(m.group(1)) if m else -1, tag)


def mask(line: str) -> str:
    return TAG.sub(lambda m: (m.group(1) or m.group(3)) + "#", line)


def higher(a: str, b: str) -> str:
    """two lines equal under mask -> the line with, tag by tag, the higher of the two"""
    ta, tb = [m for m in TAG.finditer(a)], [m for m in TAG.finditer(b)]
    if len(ta) != len(tb):
        return b
    out, pos = [], 0
    for x, y in zip(ta, tb):
        tx, ty = x.group(2) or x.group(4), y.group(2) or y.group(4)
        out += [a[pos:x.start()], x.group(1) or x.group(3), tx if num(tx) >= num(ty) else ty]
        pos = x.end()
    return "".join(out) + a[pos:]


def settle(ours: list, theirs: list) -> list | None:
    """the merged lines, or None when a person has to look"""
    ma, mb = [mask(x) for x in ours], [mask(x) for x in theirs]
    if ma == mb:
        return [higher(a, b) for a, b in zip(ours, theirs)]
    if len(ours) == len(theirs):
        return None
    big, small, mbig, msmall = (ours, theirs, ma, mb) if len(ours) > len(theirs) else (theirs, ours, mb, ma)
    if not small:
        return None                                        # one side deleted or changed what the other kept: a person decides
    out, j = [], 0                                         # small must be a subsequence of big (big only added lines)
    for i, x in enumerate(big):
        if j < len(small) and mbig[i] == msmall[j]:
            out.append(higher(x, small[j])); j += 1
        else:
            out.append(x)
    return out if j == len(small) else None


def blocks(lines: list):
    """yields ('text', [lines]) and ('conflict', ours, theirs, raw)"""
    buf, i = [], 0
    while i < len(lines):
        if lines[i].startswith(OPEN):
            j = next((k for k in range(i, len(lines)) if lines[k].startswith(CLOSE)), None)
            m = next((k for k in range(i, j or i) if lines[k].rstrip("\n") == MID), None)
            if j is None or m is None:
                buf.append(lines[i]); i += 1; continue
            b = next((k for k in range(i, m) if lines[k].startswith(BASE)), m)
            if buf:
                yield ("text", buf); buf = []
            yield ("conflict", lines[i + 1:b], lines[m + 1:j], lines[i:j + 1])
            i = j + 1
        else:
            buf.append(lines[i]); i += 1
    if buf:
        yield ("text", buf)


def merge_text(text: str, union: bool = False) -> tuple:
    """(new text, settled, left)"""
    out, ok, left = [], 0, 0
    for b in blocks(text.splitlines(keepends=True)):
        if b[0] == "text":
            out += b[1]; continue
        r = settle(b[1], b[2])
        if r is None and union:
            r = b[1] + [x for x in b[2] if x not in b[1]]
        if r is None:
            out += b[3]; left += 1
        else:
            out += r; ok += 1
    return "".join(out), ok, left


def main(argv: list) -> int:
    root = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip() or ".")
    dry = "--dry" in argv
    union = {argv[i + 1] for i, a in enumerate(argv) if a == "--union" and i + 1 < len(argv)}
    names = subprocess.run(["git", "diff", "--name-only", "--diff-filter=U", "-z"], capture_output=True, text=True, cwd=root).stdout.split("\0")
    rest = 0
    for n in [x for x in names if x]:
        p = root / n
        try:
            t = p.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            print(f"LEFT  {n}  (not text, or deleted on one side)"); rest += 1; continue
        if OPEN not in t:
            print(f"LEFT  {n}  (no markers: deleted or renamed on one side)"); rest += 1; continue
        new, ok, left = merge_text(t, n in union)
        if not dry and ok:
            p.write_bytes(new.encode("utf-8"))
            if not left:
                subprocess.run(["git", "add", "--", n], cwd=root)
        print(f"{'OK   ' if not left else 'LEFT '} {n}  {ok} settled" + (f", {left} for a person" if left else ""))
        rest += bool(left)
    print(f"{rest} file(s) left for a person")
    return 1 if rest else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
