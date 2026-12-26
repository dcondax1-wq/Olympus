"""Data hubs, business / planner / money and the simulator (lane d-biz). Made-up fixtures only, no network, under a minute.
Run: python tests/test_d_biz.py   (or through pytest)"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def run(name, seconds):
    r = subprocess.run(["node", os.path.join(HERE, name)], cwd=HERE, capture_output=True, text=True, encoding="utf-8", timeout=seconds)
    assert r.returncode == 0, (r.stdout + r.stderr)[-3000:]
    return r.stdout.strip()


def test_data():
    assert "data ok" in run("d_biz_data.mjs", 30)


def test_browser():
    assert "browser ok" in run("d_biz_browser.cjs", 120)


if __name__ == "__main__":
    try:
        test_data(); test_browser()
    except AssertionError as e:
        print("FAIL\n" + str(e)); sys.exit(1)
    print("PASS d-biz: data and browser")
