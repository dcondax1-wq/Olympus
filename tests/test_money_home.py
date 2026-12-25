"""The Money home screen (home wave 12-25): renaissance/money.html + money.js + money-hs.css.
a. static: the kit, text only, every id the page always had, nothing that tells him to arm or start the bot, the coin files' size.
b / c. tests/money_home_browser.cjs in a phone-size browser (node Playwright, pre-installed): the ring's numbers, the slider, the odds, real
cash, add / edit / undo / export, sizes, six screens, and the honest versions (no file, a loss, reworded odds, reached).
Run: python -X utf8 -m tests.test_money_home   (--static = a only)"""
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REN = os.path.join(ROOT, "tools", "web_public", "renaissance")
IDS = """bMonth oIn oInN oOut oOutN oNet oNetN oAsof flow oStamp oOp oScroll oChart oLegend oCmp oProj vFlow income iYr iSrc iList vInc fIn spending xBiz xBizN xPer
xPerN xList vOut fOut bills bUp bList bSum fRec tax tUsd tWhy tPct fTax vTax goals gList vGoal fGoal freedom fArc fScore fVerdict fNeed fAvg fMile fMileBar fChart fLegend
fParts fPlan fNot vFree sim simT simB backup kN kExp kFile kClr kTxt kImp kMsg toast toastUndo lead overview road""".split()
BAD = []


def check(name, ok, detail=""):
    print(("  ok   " if ok else "  FAIL ") + name + ("" if ok else f"  -> {detail}"))
    if not ok:
        BAD.append(name)


def rd(f):
    with open(os.path.join(REN, f), encoding="utf-8") as fh:
        return fh.read()


def static():
    h, j, c = rd("money.html"), rd("money.js"), rd("money-hs.css")
    ids = re.findall(r'\bid="([^"]+)"', h)
    check("a. the home kit is on (data-hs=money, hs.css, hs.js) and the old HUD is gone", 'data-hs="money"' in h and "hs.css" in h and "hs.js" in h and "hud." not in h)
    check("a. every id of the page is still there, once", all(ids.count(i) == 1 for i in IDS) and len(ids) == len(set(ids)), [i for i in IDS if ids.count(i) != 1])
    check("a. every link stays: Home, Goals, Taxes, the Ledger, six tabs", "business/goals.html#weekH" in j and all(x in h for x in ("home.html", "../business/taxes.html", "../ledger/", "trading.html", "planner.html", "agency.html", "more.html", "data.html")))
    check("a. text only, and nothing here tells him to arm, start the bot or type a phrase", "innerHTML" not in j and not re.search(r"START_BOT|\barm(ed)?\b|live phrase", h + j, re.I))
    check("a. money-hs.css: colours through the kit's tokens (no hex but white and the hero's ink)", set(x.lower() for x in re.findall(r"#[0-9a-fA-F]{3,8}\b", re.sub(r"\[[^\]]*\]|#fArc", "", c))) <= {"#fff", "#f5f7fb"}, re.findall(r"#[0-9a-fA-F]{3,8}\b", c))
    a = os.path.join(REN, "assets")
    s, v = os.path.getsize(os.path.join(a, "hs-money-coin.webp")), os.path.getsize(os.path.join(a, "hs-money-coin.mp4"))
    check(f"a. the coin: still {s // 1000} KB (250 at most), loop {v / 1e6:.1f} MB (3.5 at most)", s <= 250_000 and v <= 3_500_000)


def browser():
    root = subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip() if shutil.which("npm") else ""
    if not root or not os.path.isdir(os.path.join(root, "playwright")):
        print("  SKIP b / c: node Playwright is not installed here")
        return
    r = subprocess.run(["node", os.path.join(ROOT, "tests", "money_home_browser.cjs")], capture_output=True, text=True, timeout=240, env={**os.environ, "NODE_PATH": root})
    try:
        rows = json.loads(r.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        rows = [["b. the browser ran", False, r.stderr[-600:]]]
    for n, ok, d in rows:
        check(n, ok, d)


if __name__ == "__main__":
    static()
    if "--static" not in sys.argv:
        browser()
    print("FAIL" if BAD else "PASS", len(BAD), "bad")
    sys.exit(1 if BAD else 0)
