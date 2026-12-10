"""MNEMOSYNE (tools/mnemosyne.py, research/mnemosyne/registry.json, night-prometheus 2026-12-10): the permanent memory.

  a. the registry loads, validates (fields, kinds, dates, id format) and has NO duplicate id
  b. it is seeded from the repo's real history: every kind present, >= 200 rejected ideas, the experiment registry rows, the
     TESTED_AND_REJECTED bullets, the findings ledger, live-model versions; the anchors (Dec 8 freeze, Dec 9 NinjaTrader close,
     feed blips, LIT 2 bars late, room_f 0.4) are there
  c. every evidence path exists in the repo (on disk or in the git index)
  d. privacy: no account-number fragment, e-mail, token or long digit run; no personal (tax / insurance / family) rows
  e. add() / validate() refuse a duplicate id, a bad kind, a bad date; import is idempotent (a second import adds 0)
  f. search ranks a known rejected idea first and warns; the CLI check / add / search / list work on a temp copy

    python -X utf8 -m tests.test_mnemosyne          (~2 s, no browser)
"""
from __future__ import annotations

import copy
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import mnemosyne as M  # noqa: E402

FAILS, OKS = [], []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    (OKS if cond else FAILS).append(msg)


def git_files() -> set:
    try:
        p = subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True, text=True, timeout=60)
        return set(p.stdout.splitlines())
    except (OSError, subprocess.SubprocessError):
        return set()


def exists(path: str, files: set) -> bool:
    p = path.rstrip("/")
    return os.path.exists(os.path.join(ROOT, p)) or p in files or any(f.startswith(p + "/") for f in files)


def main() -> int:
    doc = M.load()
    E = doc["entries"]
    ids = [e["id"] for e in E]
    print("-- a. loads and validates")
    check(doc.get("v") == 1 and isinstance(E, list) and len(E) > 0, f"registry loads ({len(E)} entries)")
    bad = M.validate(doc)
    check(not bad, "validate() finds nothing" + (f": {bad[:3]}" if bad else ""))
    check(len(ids) == len(set(ids)), f"no duplicate ids ({len(ids)} ids, {len(set(ids))} unique)")
    check(all(M.ID_RE.match(i) for i in ids), "every id is <date>-<kind>-<slug>")

    print("-- b. seeded from the real history")
    by = {k: [e for e in E if e["kind"] == k] for k in M.KINDS}
    check(all(by[k] for k in M.KINDS), "every kind present: " + ", ".join(f"{k} {len(v)}" for k, v in by.items()))
    check(len(by["rejected"]) >= 200, f">= 200 rejected ideas ({len(by['rejected'])})")
    srcs = {e["source"] for e in E}
    for s in ("research/registry/experiments.jsonl", "docs/TESTED_AND_REJECTED.md", "research/findings/LEDGER.md", "git log", "manual"):
        check(s in srcs, f"source present: {s}")
    reg_rows = [json.loads(x) for x in open(os.path.join(ROOT, "research", "registry", "experiments.jsonl"), encoding="utf-8") if x.strip()]
    have_src = {e.get("src_id") for e in E}
    check(sum(1 for r in reg_rows[:93] if r["id"] in have_src) == min(93, len(reg_rows)), "the 93 experiment-registry rows of 12-07..12-09 are in memory")
    text = {e["id"]: (e["title"] + " " + e["result"]).lower() for e in E}
    anchors = {"Dec 8 freeze": ("incident", "froze"), "Dec 9 NinjaTrader closed": ("incident", "ninjatrader closed"),
               "feed blips": ("incident", "feed stale"), "LIT 2 bars late": ("rejected", "2 bars late"),
               "room_f 0.4": ("decision", "room_f 0.4"), "first payout $250": ("decision", "$250"),
               "a live model version": ("version", "live_model")}
    for name, (k, w) in anchors.items():
        check(any(e["kind"] == k and w in text[e["id"]] for e in E), f"anchor: {name} ({k})")
    check(all(e.get("date") is None or M.DATE_RE.match(e["date"]) for e in E), "dates are YYYY-MM-DD or null (undated in the source)")

    print("-- c. evidence exists")
    files = git_files()
    missing = [e["evidence"] for e in E if not exists(e["evidence"], files)]
    check(not missing, f"every evidence path exists ({len(E) - len(missing)}/{len(E)})" + (f": {missing[:5]}" if missing else ""))

    print("-- d. privacy")
    raw = open(M.REG, encoding="utf-8").read()
    check(not M.ACCT_FRAG.search(raw), "no account-number fragment (...1234)")
    check(not M.PRIVATE_RE.search(raw), "no e-mail, token or long digit run")
    check(not any(M.PERSONAL_RE.search(e["title"] + " " + e["result"]) for e in E if e["source"] != "manual"),
          "no personal (tax / insurance / family) rows imported")

    print("-- e. add / validate / import")
    d2 = copy.deepcopy(doc)
    e = M.add(d2, "experiment", "Test idea for the memory", "nothing, a test row, $0", "tools/mnemosyne.py", "2026-12-10", ["test"])
    check(e["id"] == "2026-12-10-experiment-test-idea-for-the-memory" and not M.validate(d2), "add() makes a valid entry with a slug id")
    for bad_call, why in ((lambda: M.add(d2, "experiment", "x", "y", "z", "2026-12-10", id=e["id"]), "duplicate id"),
                          (lambda: M.add(d2, "idea", "x", "y", "z", "2026-12-10"), "bad kind"),
                          (lambda: M.add(d2, "experiment", "x", "y", "z", "12/10/2026"), "bad date"),
                          (lambda: M.add(d2, "incident", "acct ...4321 broke", "y", "z", "2026-12-10"), "account fragment")):
        try:
            bad_call()
            check(False, f"add() refuses a {why}")
        except ValueError:
            check(True, f"add() refuses a {why}")
    d3 = copy.deepcopy(doc)
    d3["entries"].append(dict(d3["entries"][0]))
    check(any("duplicate id" in x for x in M.validate(d3)), "validate() reports a duplicate id")
    d4 = copy.deepcopy(doc)
    with redirect_stdout(io.StringIO()):
        M.import_all(d4)
        n2 = M.import_all(d4)
    check(sum(n2.values()) == 0 and not M.validate(d4), f"import is idempotent (2nd import adds {sum(n2.values())})")
    rows = M.from_rejected_md("- **Thing A (2026-11-01, `research/writeups/none.md`):** PF 0.9, -$1,200. NO.\n  - sub idea: worse -$5\n- plain one: $3 lost\n", set())
    check(len(rows) == 3 and rows[0]["title"] == "Thing A" and rows[0]["date"] == "2026-11-01" and rows[1]["title"].startswith("Thing A: ")
          and "-$1,200" in rows[0]["result"], "TESTED_AND_REJECTED parser: bold title, date, sub-bullet under its parent, $ kept")

    print("-- f. search + CLI")
    hits = M.search(doc, "ATLAS skip the whole Tier-1 day")
    check(bool(hits) and hits[0]["kind"] == "rejected" and "tier-1" in hits[0]["title"].lower(), "search finds the rejected Tier-1-day skip first")
    check(M.search(doc, "the of and") == [], "a query of stop words finds nothing")
    tmp = tempfile.mkdtemp(prefix="mnemo_")
    try:
        reg = os.path.join(tmp, "registry.json")
        shutil.copy(M.REG, reg)
        cli = lambda *a: subprocess.run([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "mnemosyne.py"), "--registry", reg, *a],
                                        capture_output=True, text=True, timeout=60)
        r = cli("check")
        check(r.returncode == 0 and "OK" in r.stdout, "CLI check exits 0")
        r = cli("add", "--kind", "decision", "--title", "CLI test decision", "--result", "a test, $0", "--evidence", "STATE.md", "--date", "2026-12-10")
        check(r.returncode == 0 and "added" in r.stdout and any(x["title"] == "CLI test decision" for x in M.load(reg)["entries"]), "CLI add writes the entry")
        r = cli("search", "fleet daily loss cap")
        check(r.returncode == 0 and "Fleet daily loss cap" in r.stdout and "CAREFUL" in r.stdout, "CLI search shows the rejected match and the warning")
        r = cli("search", "fleet", "daily", "loss", "cap")
        check(r.returncode == 0 and "Fleet daily loss cap" in r.stdout, "CLI search takes loose words too (the strategy-test skill's `search <words>`)")
        r = cli("list", "--kind", "incident", "--since", "2026-12-08")
        check(r.returncode == 0 and "NinjaTrader" in r.stdout, "CLI list filters by kind and date")
        check(M.load(M.REG) == doc, "the real registry was not touched by the CLI tests")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{'ALL OK' if not FAILS else str(len(FAILS)) + ' FAILED'}\n{len(OKS)}/{len(OKS) + len(FAILS)} passed")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
