"""Docs a new helper can trust (lane q-docs, 2026-12-26). Reads files only: no network, no browser, a few seconds.

    python -X utf8 -m tests.test_w26_q_docs            check
    python -X utf8 -m tests.test_w26_q_docs --fix      rewrite the line numbers at the top of docs/CLAUDE_REFERENCE.md, then check

a. docs/INDEX.md lists every page of docs/ exactly once, each with a mark, and every link in it opens a file
b. a command (python file, -m module, --flag) or .bat named in a LIVE page, a repo skill or the README exists
c. docs/BAT_FILES.md: the menu numbers are the ones engine/trade_home.py really uses; the two counts are right
d. docs/CLAUDE_REFERENCE.md: the line numbers at its top point at the right headings
e. a skill that names files which were not copied here says so; no skill hard-codes a folder that is not this checkout
f. an old plan with steps (go live, tonight, launch) opens with an OLD line
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
RESULTS = []
REF = "docs/CLAUDE_REFERENCE.md"
# the parts of the reference worth a jump, by the first words of their heading
PARTS = [("One chat: where each thing lives", "One chat / where each thing ships"), ("Hard rules (never break)", "Hard rules"),
         ("Live strategy (locked", "Live strategy LIT"), ("Second strategies", "Second strategies ATLAS/BLITZ"),
         ("Trade pictures", "Trade pictures"), ("AI watch", "AI watch"), ("Previous strategy (shadow)", "Previous strategy (shadow)"),
         ("Rejected ideas: summary", "Rejected ideas summary (full list: `docs/TESTED_AND_REJECTED.md`)"), ("Key commands", "Key commands"),
         ("Infrastructure", "Infrastructure"), ("OLYMPUS apps and tools", "OLYMPUS apps and tools"),
         ("Night 2026-11-22/23 modules", "Alerts, payouts, fleet, rules modules"), ("Open work", "Open work"),
         ("The full brief", "Full old brief")]
OLD_PLANS = ("GO_LIVE_TONIGHT", "TONIGHT_EVAL", "TONIGHT_2026-12-03", "LAUNCH_DAY", "PLAN_SUNDAY", "KALSHI_MONDAY", "KALSHI_GO_LIVE",
             "BLITZ_GO_LIVE", "MOVE_TO_MAIN_PC", "ONE_TIME_SETUP", "NQ_BOT_BACK", "CHATGPT_WEEKEND_PROMPT")


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:900]))


def rd(p):
    with open(os.path.join(ROOT, *p.split("/")), encoding="utf-8") as f:
        return f.read()


def tracked():
    r = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return [f for f in r.stdout.split("\n") if f and os.path.exists(os.path.join(ROOT, f))]


def index_rows():
    return re.findall(r"^\| \[([^\]]+)\]\(([^)]+)\) \| \*\*(live|ref|made|old)\*\* \| (.+) \|$", rd("docs/INDEX.md"), re.M)


def part_a(files):
    pages = sorted(f[5:] for f in files if f.startswith("docs/") and f.endswith(".md") and not f.startswith("docs/shots/")
                   and f != "docs/INDEX.md")
    rows = [r[1] for r in index_rows()]
    check("a. every page of docs/ is in docs/INDEX.md", not set(pages) - set(rows), sorted(set(pages) - set(rows)))
    check("a. no page is listed twice", len(rows) == len(set(rows)), sorted({r for r in rows if rows.count(r) > 1}))
    bad = []
    for src in ("docs/INDEX.md", "README.md"):
        for link in re.findall(r"\]\(([^)#]+)[^)]*\)", rd(src)):
            if not link.startswith("http") and not os.path.exists(os.path.join(ROOT, os.path.dirname(src), link)):
                bad.append(f"{src}: {link}")
    check("a. every link of the index and the README opens a file", not bad, bad)


def command_errors(name, text, have):
    bats = {os.path.basename(f) for f in have if f.endswith(".bat")}
    bad = []
    for n, line in enumerate(text.split("\n"), 1):
        for m in re.finditer(r"python3?(?: -X utf8| -u)* (?:-m ([\w.]+)|([\w/\\.-]+\.py))((?: --?[\w-]+| [\w./<>]+)*)", line):
            p = m[1].strip(".").replace(".", "/") if m[1] else m[2].replace("\\", "/")
            if m[1] and p.split("/")[0] not in ("engine", "tests", "tools", "agency", "research", "deepfield", "kalshilab"):
                continue                                                  # pip, http.server, a python of another project
            if p.endswith("_") or "<" in line[m.start():m.end()] and "tests/test_" in p:
                continue                                                  # tests.test_<x>: a pattern, not a file
            cand = [p] if m[2] else [p + ".py", p + "/__main__.py"]
            hit = next((c for c in cand if c in have), None)
            if not hit:
                bad.append(f"{name}:{n} {p}")
                continue
            code = rd(hit) + (rd("engine/account_cli.py") if hit == "engine/accounts.py" else "")
            bad += [f"{name}:{n} {hit} {fl}" for fl in re.findall(r"(?<=\s)(--[\w-]+)", m[3]) if fl != "--help" and fl not in code]
        for b in re.findall(r"(?<![\w*{])([A-Z][A-Z_]{3,}\.bat)\b", line):
            if b not in bats:
                bad.append(f"{name}:{n} {b}")
    return bad


def part_b(files):
    have = set(files)
    live = ["docs/" + r[1] for r in index_rows() if r[2] == "live" and "WAVE_" not in r[1] and "TESTED_AND" not in r[1]]
    skills = [f for f in files if f.startswith(".claude/skills/") and f.endswith("SKILL.md")]
    bad = []
    for f in live + skills + ["README.md", "docs/INDEX.md"]:
        bad += command_errors(f, rd(f), have)
    check(f"b. every command and .bat in {len(live)} live pages, {len(skills)} skills and the README exists", not bad, bad)
    probe = command_errors("x", "python tools/ship.py --nope\npython -m engine.not_here\nNO_SUCH.bat", have)
    check("b. the check sees a wrong flag, a missing module and a missing .bat", len(probe) == 3, probe)


def part_c(files):
    from engine import trade_home as th
    doc = rd("docs/BAT_FILES.md")
    more = {os.path.basename(f): n for n, _t, f in th.MORE_TOOLS}
    main = {os.path.basename(v[1]): k for k, v in reversed(list(th.ACTIONS.items()))}
    bad = []
    for name, menu in re.findall(r"^\| `([A-Z_]+\.bat)`.*\| ([^|]+) \|$", doc, re.M):
        for n in re.findall(r"M -> (\d+)", menu):
            if more.get(name) != n:
                bad.append(f"{name}: doc M {n}, menu {more.get(name)}")
        if name in more and "M -> " not in menu and name not in main:
            bad.append(f"{name}: M {more[name]} is not in the doc")
    check("c. docs/BAT_FILES.md gives the menu numbers engine/trade_home.py uses", not bad, bad)
    num = {n: os.path.basename(f) for n, _t, f in th.MORE_TOOLS}
    far = []
    for f in files:
        if not (f.startswith("docs/") and f.endswith(".md")) or "STATE_HISTORY" in f or "BAT_FILES" in f:
            continue
        for i, line in enumerate(rd(f).split("\n"), 1):
            for m in re.finditer(r"([A-Z][A-Z_]{3,}\.bat)`?[*]{0,2} ?\((?:TRADE.?HOME|menu)?[ ,>-]*M(?: ?(?:->|>))? ?[*]{0,2}(\d{1,2})\b", line):
                if num.get(m[2], "") != m[1]:
                    far.append(f"{f}:{i} {m[1]} M {m[2]} is {num.get(m[2])}")
    check("c. 'menu M -> number' next to a .bat is right in every docs page", not far, far)
    n = len([f for f in os.listdir(os.path.join(ROOT, "tools", "bat")) if f.endswith(".bat")])
    top = len([f for f in os.listdir(ROOT) if f.endswith(".bat")])
    check("c. its two counts are right", f"of the folder ({top})" in doc and f"In tools\\bat\\ ({n})" in doc, (top, n))


def contents(text):
    """The contents block of the reference with today's line numbers (same number of lines, so writing it moves nothing)."""
    lines = text.split("\n")
    at = {}
    for i, ln in enumerate(lines, 1):
        for head, _label in PARTS:
            if head not in at and ln.startswith("## " + head):
                at[head] = i
    items = [f"{label} L{at[h]}" if h in at else f"{label} (gone)" for h, label in PARTS]
    return ["> " + " | ".join(items[0:5]), "> " + " | ".join(items[5:9]), "> " + " | ".join(items[9:])], at


def part_d(fix=False):
    text = rd(REF)
    lines = text.split("\n")
    want, at = contents(text)
    k = next(i for i, ln in enumerate(lines) if ln.startswith("> **Contents (line numbers"))
    if fix and lines[k + 1:k + 4] != want:
        lines[k + 1:k + 4] = want
        with open(os.path.join(ROOT, *REF.split("/")), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines))
        print("fixed the line numbers at the top of " + REF)
    check("d. every part named at the top of the reference still has its heading", len(at) == len(PARTS),
          [h for h, _ in PARTS if h not in at])
    check("d. its line numbers are right (else: python -X utf8 -m tests.test_w26_q_docs --fix)", lines[k + 1:k + 4] == want,
          (lines[k + 1:k + 4], want))


def part_e(files):
    bad, hard = [], []
    for f in files:
        if not (f.startswith(".claude/skills/") and f.endswith("SKILL.md")):
            continue
        t, d = rd(f), os.path.dirname(os.path.join(ROOT, f))
        gone = [p for p in re.findall(r"(?:\.\./\.\./)?(?:reference|shared)/[\w-]+\.md|\.\./\.\./CONNECTORS\.md", t)
                if not os.path.exists(os.path.join(d, p))]
        if gone and "In this repo only this page was copied" not in t:
            bad.append((f, gone[:2]))
        if re.search(r"cd /home/user/olympus\b", t):
            hard.append(f)
    check("e. a skill that names files we do not have says so and names the full one", not bad, bad)
    check("e. no skill changes into a folder that does not exist (/home/user/olympus)", not hard, hard)


def part_f():
    bad = [n for n in OLD_PLANS if "**OLD" not in "\n".join(rd(f"docs/{n}.md").split("\n")[:5])]
    check("f. old plans with steps open with an OLD line", not bad, bad)
    marks = {r[0]: r[2] for r in index_rows()}
    check("f. and the index marks them old", all(marks.get(n) == "old" for n in OLD_PLANS), [n for n in OLD_PLANS if marks.get(n) != "old"])


def part_g():
    """The numbers the two rule pages quote = the live file."""
    m = json.loads(rd("live_model_lit.json"))
    lit, room = m["lit"], m["lit_sizing"]["two_week"]["room_f"]
    pb, ref = rd("docs/PLAYBOOK.md"), rd(REF)
    want = [(pb, f"**{lit['cisd1m']} one-minute"), (pb, f"or {lit['cisd1m']} minutes without the 1m"), (pb, f"for **{lit['wait'] * 5} minutes**"),
            (pb, f"capped at {room:.0%} of the room"), (pb, f"body of **{lit['disp']} ATR"), (pb, f"under {lit['min_stop']:g} or over {lit['max_stop']:g} points"),
            (ref, f"then a 1m CISD within {lit['cisd1m']} bars"), (ref, f"capped at **{room:.0%} of the eval room**")]
    bad = [w for t, w in want if w not in t]
    check("g. the playbook and the reference quote the live settings (entry wait, body size, stop range, room)", not bad, bad)


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    files = tracked()
    part_a(files)
    part_b(files)
    part_c(files)
    part_d("--fix" in argv)
    part_e(files)
    part_f()
    part_g()
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
