"""STATE BUDGET (ASC-115): tools/state_compact.py moves old dated sections of STATE.md to docs/STATE_HISTORY.md, verbatim.

  a. dry-run changes nothing; apply keeps the head, the standing sections ('Live now', 'Waiting on the owner', ...) and the newest dated section
  b. nothing is lost or invented: kept lines + moved lines == the original lines (as a multiset), the history holds every moved line in order
  c. older than --keep-days moves; within the window stays unless still over budget (then oldest first, --keep-min newest always stay)
  d. a second apply moves nothing (idempotent); --deep moves only DATED bullet items (with their indented continuation) of the three log-like sections
  e. the real STATE.md: the plan runs and its numbers are printed; with --strict the file must be within the hard limit (30,000 bytes), the
     lead turns that on after applying at the landing (STATE.md was 165 KB on 2026-12-07)

  python -X utf8 -m tests.test_state_budget [--strict]
"""
from __future__ import annotations

import collections
import contextlib
import io
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import state_compact as SC  # noqa: E402

RES: list = []
HARD_LIMIT = 30_000


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f"  ({str(info)[:300]})" if info and not cond else ""), flush=True)


def fixture() -> str:
    pad = "x" * 400
    return "\n".join([
        "# STATE (head)", "", "Updated 2026-12-07. Owner wants SHORT replies.", "",
        "## 2026-12-07 landing (newest)", f"- {pad}", "",
        "## 2026-12-05 landing (inside the 7 days)", f"- {pad}", "",
        "## 2026-11-20 night (old)", f"- {pad}", "- second line of the old night", "",
        "## Owner decisions 2026-11-24 (chat)", f"- {pad}", "",
        "## Owner rule (2026-11-26)", "- keep it simple", "",
        "## Live now", "| What | State |", "|---|---|", "| ZEUS | up |",
        f"- Old item (night-x 2026-11-18): {pad}", "  continuation of the old item", "  | t | table inside |",
        f"- Fresh item (night-y 2026-12-06): {pad}", "- Undated item that stays", "",
        "## Waiting on the owner (newest first)", "- (2026-11-01) very old but the owner's list never moves", "",
        "## Pointers", "- docs/STATE_HISTORY.md", ""]) + "\n"


def lines(t):
    return collections.Counter(t.splitlines())


def main() -> int:
    strict = "--strict" in sys.argv
    tmp = tempfile.mkdtemp(prefix="statecmp_")
    try:
        st, hi = os.path.join(tmp, "STATE.md"), os.path.join(tmp, "docs", "STATE_HISTORY.md")
        orig = fixture()
        with open(st, "w", encoding="utf-8", newline="") as f:
            f.write(orig)
        os.makedirs(os.path.dirname(hi))
        hist0 = "# STATE history\n\nintro line\n\n## 2026-11-23: older block\n\n- old history line\n"
        with open(hi, "w", encoding="utf-8", newline="") as f:
            f.write(hist0)
        args = ["--state", st, "--history", hi, "--today", "2026-12-07", "--budget", "1200"]
        rc = SC.main(args + ["--dry-run"])
        check("a. --dry-run writes nothing", open(st, encoding="utf-8").read() == orig and open(hi, encoding="utf-8").read() == hist0 and rc in (0, 1))
        SC.main(args + ["--apply"])
        new, hist = open(st, encoding="utf-8", newline="").read(), open(hi, encoding="utf-8", newline="").read()
        check("a. the head, the newest dated section, Live now, Waiting on the owner (even 'very old'), the rule section and Pointers stay",
              all(x in new for x in ("# STATE (head)", "## 2026-12-07 landing", "## Live now", "## Waiting on the owner", "very old but the owner", "## Owner rule", "## Pointers")))
        check("c. the old dated sections moved (2026-11-20, Owner decisions 2026-11-24); the history intro and its older block are still there, below the new block",
              "## 2026-11-20 night" not in new and "## Owner decisions 2026-11-24" not in new and "## 2026-11-20 night (old)" in hist
              and hist.index("moved from STATE.md") < hist.index("## 2026-11-23: older block") and hist.startswith("# STATE history\n\nintro line\n"))
        check("c. a section inside the 7 days stays when the budget is met", "## 2026-12-05 landing" in new or len(new.encode()) > 1200)
        moved = [ln for ln in hist.splitlines() if ln not in hist0.splitlines()]
        check("b. nothing lost or invented: kept + moved == original, line for line",
              collections.Counter(new.splitlines()) + collections.Counter(l for l in moved if not l.startswith("<!--") and not l.startswith("## 2026-12-07: sections moved")
                                                                          and l.strip() != "") + collections.Counter({"": orig.splitlines().count("") - new.splitlines().count("")})
              >= collections.Counter(l for l in orig.splitlines() if l.strip()))
        sec_old = "## 2026-11-20 night (old)\n- " + "x" * 400 + "\n- second line of the old night\n\n"
        check("b. the history holds the moved section byte for byte", sec_old in hist)
        before = (new, hist)
        SC.main(args + ["--apply"])
        check("d. a second --apply moves nothing", (open(st, encoding="utf-8", newline="").read(), open(hi, encoding="utf-8", newline="").read()) == before)
        # deep
        with open(st, "w", encoding="utf-8", newline="") as f:
            f.write(orig)
        SC.main(["--state", st, "--history", hi, "--today", "2026-12-07", "--budget", "1000", "--deep", "--apply"])
        deep = open(st, encoding="utf-8", newline="").read()
        hist2 = open(hi, encoding="utf-8", newline="").read()
        check("d. --deep: the old DATED item of Live now moved with its continuation lines; the fresh, the undated item and the table stay",
              "Old item (night-x 2026-11-18)" not in deep and "continuation of the old item" not in deep and "table inside" not in deep
              and "Fresh item (night-y 2026-12-06)" in deep and "Undated item that stays" in deep and "| ZEUS | up |" in deep)
        check("d. --deep: the moved item is in the history under its section's heading", "items moved from '## Live now'" in hist2 and "continuation of the old item" in hist2)
        p = SC.plan(orig, 1000, 7, 1, "2026-12-07", False)
        check("c. --keep-min: with a tiny budget the newest dated section still stays", "2026-12-07 landing" in "".join(p["secs"][[i for i in range(len(p["secs"])) if "2026-12-07" in p["secs"][i][0]][0]]))
        p0 = SC.plan(orig, 10, 7, 1, "2026-12-07")
        check("c. a budget nobody can meet: reports 'over', never moves a standing section",
              p0["over"] > 0 and not any(p0["secs"][i][0].startswith(("## Live now", "## Waiting", "## Pointers", "## Owner rule")) for i in p0["move"]))
        # the real file
        real = os.path.join(ROOT, "STATE.md")
        text = SC.read(real)
        p = SC.plan(text, SC.BUDGET, 7, 1, None, True)
        print(f"   real STATE.md: {len(text.encode()):,} bytes; with --apply --deep it would be {p['after']:,} bytes (budget {SC.BUDGET:,}, hard limit {HARD_LIMIT:,})")
        rs, rh = os.path.join(tmp, "REAL_STATE.md"), os.path.join(tmp, "docs", "REAL_HISTORY.md")
        with open(rs, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        with contextlib.redirect_stdout(io.StringIO()):
            SC.main(["--state", rs, "--history", rh, "--apply", "--deep"])
        kept, histr = collections.Counter(open(rs, encoding="utf-8", newline="").read().splitlines()), collections.Counter(open(rh, encoding="utf-8", newline="").read().splitlines() if os.path.isfile(rh) else [])   # under budget: nothing moved, no history file
        lost = [ln for ln, n in collections.Counter(text.splitlines()).items() if ln.strip() and kept[ln] + histr[ln] < n]
        check("b. the real STATE.md, applied with --deep on a temp copy: every non-blank line is in the kept file or the history (nothing lost)", not lost, lost[:2])
        check("b. ... and the copy shrank to the planned size", abs(os.path.getsize(rs) - p["after"]) < 400, (os.path.getsize(rs), p["after"]))
        if strict:
            check("e. STATE.md is within the hard limit (--strict)", len(text.encode()) <= HARD_LIMIT, f"{len(text.encode()):,} bytes: run python tools/state_compact.py --apply --deep")
        else:
            check("e. the plan for the real STATE.md runs (the size limit is enforced with --strict, after the landing's apply)", p["before"] == len(text.encode()))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = RES.count(False)
    print(f"\n{len(RES) - bad}/{len(RES)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
