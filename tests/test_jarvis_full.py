"""JARVIS to full potential (owner 2026-12-25): the node suites and the page in a real browser, one line each.
    python -X utf8 -m tests.test_jarvis_full            all (~2 min)
    python -X utf8 -m tests.test_jarvis_full --quick    without the browser page (~40 s)"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SUITES = ["test_jarvis_know.mjs", "test_jarvis_follow.mjs", "test_jarvis_visuals.mjs", "test_jarvis_senses.mjs", "test_jarvis_bank.mjs", "test_jarvis_bank.mjs --bank jarvis_bank2.json", "test_jarvis_bank.mjs --bank jarvis_bank3.json", "test_jarvis_page.cjs", "test_jarvis_parts.cjs", "test_jarvis_core_live.cjs"]


def main():
    bad = 0
    for s in SUITES:
        if s.endswith(".cjs") and "--quick" in sys.argv:
            continue
        try:
            r = subprocess.run(["node", os.path.join(HERE, s.split()[0])] + s.split()[1:], cwd=os.path.dirname(HERE), capture_output=True, text=True, encoding="utf-8", timeout=400)
            out, code = r.stdout + r.stderr, r.returncode
        except (OSError, subprocess.TimeoutExpired) as e:
            out, code = str(e), 1
        lines = [x for x in out.splitlines() if x.strip()]
        print(f"[{'PASS' if code == 0 else 'FAIL'}] {s}  {lines[-1][:140] if lines else ''}")
        if code:
            bad += 1
            print("\n".join("    " + x[:240] for x in lines if "FAIL" in x)[:3000])
    print(f"{'ALL PASS' if not bad else str(bad) + ' FAILED'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
