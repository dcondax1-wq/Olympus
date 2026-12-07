"""ENGINE MODULE MAP (day-ascA 2026-12-07, ASC-145): every engine/**/*.py has a tag; a new untagged module fails.
    python -X utf8 -m tests.test_module_map
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from tools import module_map as M  # noqa: E402

check = AK.check


def main():
    t = M.load()
    mods = M.modules()
    check("every engine module has a valid tag", not M.problems(t), M.problems(t)[:5])
    check("the table covers at least 260 modules, all five tags used", len(mods) >= 260 and {v["tag"] for v in t.values()} == set(M.VALID), (len(mods), len(t)))
    check("the live bots' own files are tagged live", all(t[m]["tag"] == "live" for m in ("live", "lit_live", "ninjatrader", "second", "account_b", "lit")))
    t2 = dict(t)
    t2.pop("live")
    t2["ghost_module"] = {"tag": "research", "basis": "default"}
    t2["lit"] = {"tag": "bogus", "basis": "x"}
    pr = M.problems(t2)
    check("a new untagged module, a ghost row and a bad tag are all reported", any("untagged" in p and "live.py" in p for p in pr) and any("ghost_module" in p for p in pr) and any("bogus" in p for p in pr), pr)
    doc = open(M.DOC, encoding="utf-8").read()
    check("docs/ENGINE_MAP.md is current (every module name appears)", all(f"`{m}`" in doc for m in mods))
    AK.finish()


if __name__ == "__main__":
    main()
