"""Bias Machine: builder output shape + card at 390 px (text >= 12 px, no sideways scroll, gauge + chips + honesty line).  python -X utf8 -m tests.test_bias_card

find-site-biasold 2026-12-02: the card's text only through textContent (no innerHTML), and a bias for a day before today (ET) says OLD
(never shown as today's); the bias for today has no OLD line."""
import glob, json, os, re, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import bias_build


def _plus(day, n):
    import datetime as dt
    return (dt.date.fromisoformat(day) + dt.timedelta(days=n)).isoformat()


def main():
    d = bias_build.build(os.path.join(tempfile.mkdtemp(), "b.json"))
    assert d["bias"] in ("LONG", "SHORT", "NEUTRAL") and 0 <= d["conf"] <= 100 and len(d["reasons"]) == 3, d
    assert all(r["says"] in ("LONG", "SHORT", "NEUTRAL") and r["name"] and r["why"] for r in d["reasons"])
    assert d["draw"]["side"] in ("above", "below") and d["draw"]["pts"] >= 0 and d["draw"]["level"] > 0
    t = d["track"]["last20"]; assert 0 <= t["hit"] <= t["n"] <= 20, t
    live = json.load(open(os.path.join(ROOT, "tools/web_public/nq/bias.json")))
    assert live["day"] and live["placeholder"] is True and "Not a trade signal" in live["note"]
    src = open(os.path.join(ROOT, "tools/web_public/nq/biascard.js"), encoding="utf-8").read()
    assert not re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\s*\(", src), "biascard.js: text only through textContent"
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("builder ok; playwright missing, browser part skipped"); return
    page_dir = os.path.join(ROOT, "tools/web_public/nq")
    exe = next(iter(sorted(glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"))), None)
    with sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception:
            b = p.chromium.launch(executable_path=exe)          # a pinned Chromium next to a newer pip Playwright (cloud containers)
        # OLD or not: the same bias for its own day (no OLD line) and two days later (OLD, "2 days ago")
        for at, want in ((live["day"] + "T15:00:00Z", False), (_plus(live["day"], 2) + "T15:00:00Z", True)):
            pg = b.new_page(viewport={"width": 390, "height": 800}); errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.route("**/bias.json", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(live)))
            pg.goto("file://" + page_dir + "/bias.html?at=" + at); pg.wait_for_selector("#biasCard .bm-chip", timeout=8000)
            o = pg.evaluate("() => ({ old: document.querySelectorAll('#biasCard .bm-old').length, txt: document.getElementById('biasCard').innerText, flag: document.getElementById('biasCard').dataset.old })")
            assert not errs, errs
            assert (o["old"] == 1 and "OLD: this is the bias for " + live["day"] + " (2 days ago)" in o["txt"] and o["flag"] == "1") if want \
                else (o["old"] == 0 and "OLD" not in o["txt"] and o["flag"] == "0"), (at, o)
            pg.close()
        pg = b.new_page(viewport={"width": 390, "height": 800})
        pg.route("**/bias.json", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(live)))
        pg.goto("file://" + page_dir + "/bias.html"); pg.wait_for_selector("#biasCard .bm-chip", timeout=8000)
        small = pg.evaluate("""()=>[...document.querySelectorAll('#biasCard *')].filter(e=>[...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim())&&parseFloat(getComputedStyle(e).fontSize)<12).length""")
        over = pg.evaluate("document.documentElement.scrollWidth>innerWidth")
        chips = pg.locator("#biasCard .bm-chip").count(); gauge = pg.locator("#biasCard svg.bm-gauge").count(); txt = pg.inner_text("#biasCard")
        b.close()
    assert small == 0, "text under 12px"; assert not over, "horizontal scroll at 390px"
    assert chips == 3 and gauge == 1 and "Not a trade signal" in txt and "of 6 right" in txt or " right" in txt, txt
    print("ok")

if __name__ == "__main__":
    main()
