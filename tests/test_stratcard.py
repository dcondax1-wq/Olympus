"""The Strategy health card on the NQ page (tools/web_public/nq/stratcard.js): real numbers or no card at all, never the made-up example.

    python -X utf8 -m tests.test_stratcard      node with a tiny fake page, no browser, no network
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "tools", "web_public")
RES = []

NODE = r"""
const fs = require('fs'), src = fs.readFileSync(process.argv[1], 'utf8'), files = JSON.parse(process.argv[2]), asked = [];
class El { constructor(t) { this.tag = t; this.kids = []; this.text = ''; this.hidden = true; }
  appendChild(k) { this.kids.push(k); return k; } set textContent(v) { this.text = v; if (v === '') this.kids = []; } get textContent() { return this.text + this.kids.map((k) => k.textContent).join(' '); } }
const box = new El('section');
global.document = { getElementById: (id) => (id === 'stratHealth' ? box : null), createElement: (t) => new El(t) };
global.fetch = async (u) => { asked.push(u); const f = files[u.split('/').pop()]; return { ok: !!f, json: async () => f }; };
new Function(src)();
setTimeout(() => console.log(JSON.stringify({ hidden: box.hidden, text: box.textContent, asked })), 30);
"""


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:500]}"), flush=True)


def run(files):
    r = subprocess.run([shutil.which("node"), "-e", NODE, os.path.join(WEB, "nq", "stratcard.js"), json.dumps(files)], capture_output=True, text=True, timeout=30)
    return json.loads(r.stdout) if r.returncode == 0 else {"hidden": None, "text": r.stderr[-400:], "asked": []}


def main() -> int:
    if not shutil.which("node"):
        print("[SKIP] no node")
        return 0
    example = json.load(open(os.path.join(WEB, "aegis", "data", "health.fixture.json"), encoding="utf-8"))
    real = {"generated": "2026-12-26T12:00:00Z", "headline": "6 health warnings", "verdict": "WARNINGS ONLY: watch", "cards": [{"label": "Warnings", "value": 6, "level": "warn"}]}
    o = run({"health.fixture.json": example})
    check("only the example exists (the published site): no card, no 'HEALTHY'", o["hidden"] is True and o["text"] == "", o)
    check("the example is not even asked for", o["asked"] == ["../aegis/data/health.json"], o["asked"])
    o = run({"health.json": real, "health.fixture.json": example})
    check("the real file: the card shows its own verdict", o["hidden"] is False and "Verdict: WARNINGS ONLY: watch" in o["text"] and "EXAMPLE" not in o["text"], o)
    o = run({"health.json": {"cards": []}, "health.fixture.json": example})
    check("a real file with nothing in it: no card", o["hidden"] is True and o["text"] == "", o)
    page = open(os.path.join(WEB, "nq", "index.html"), encoding="utf-8").read()
    check("the page starts with the card hidden and keeps no empty gap for it", 'id="stratHealth" aria-label="Strategy health" hidden' in page and "nq-late #stratHealth" not in page)
    n = sum(RES)
    print(f"\nstrategy health card: {n}/{len(RES)} " + ("ALL PASS" if n == len(RES) else "FAILED"))
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
