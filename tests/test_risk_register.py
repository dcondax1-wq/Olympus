"""PANDORA risk register (day-ascA 2026-12-07, ASC-023): research/ops/risks.json validates, every response is written, rules_watch ids are real, the doc is current.
    python -X utf8 -m tests.test_risk_register
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402
from tools import risk_register as RR  # noqa: E402

check = AK.check


def main():
    d = RR.load()
    check("risks.json validates: >= 10 risks, every field, all four categories", not RR.problems(d), RR.problems(d))
    check("every risk has a response of >= 40 characters and a $ line", all(len(r["response"]) >= 40 and "$" in r["impact_usd"] + r["impact_basis"] + "$" for r in d["risks"]))
    bad = RR.problems({"risks": [dict(d["risks"][0], response="")] * 10})
    check("a risk without a response fails the validator", any("missing response" in b for b in bad), bad[:2])
    rw = open(os.path.join(ROOT, "tools", "rules_watch.py"), encoding="utf-8").read()
    ids = {i for r in d["risks"] for i in r.get("rules_watch", [])}
    check("every rules_watch id named exists in tools/rules_watch.py", all(re.search(r'"id": "%s"' % i, rw) for i in ids), [i for i in ids if not re.search(r'"id": "%s"' % i, rw)])
    check("a rules_watch id finds its risk (b50_mll -> R01)", RR.for_rule("b50_mll", d) == ["R01"])
    doc = open(RR.DOC, encoding="utf-8").read()
    check("docs/RISK_REGISTER.md is current (every id + a Changes section)", all(f"## {r['id']} " in doc for r in d["risks"]) and "## Changes" in doc)
    check("no account id / email in the register", not re.search(r"MFFU[A-Z]{2,}\d{3,}|@[a-z0-9-]+\.[a-z]{2,}", open(RR.SRC, encoding="utf-8").read(), re.I))
    AK.finish()


if __name__ == "__main__":
    main()
