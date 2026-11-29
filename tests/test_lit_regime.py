"""LIT regime meter: builder output shape + the card renders at 390 px with text >= 12 px.  python -X utf8 -m tests.test_lit_regime"""
import json, os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import lit_regime


def main():
    d = lit_regime.build(os.path.join(tempfile.mkdtemp(), "r.json"))
    assert d["atr_today"] > 0 and d["atr_normal"] > 0 and 0 <= d["killed_pct"] <= 100 and d["tpw"] >= 0, d
    assert d["regime"] in ("calm", "busy", "wide") and len(d["atr_series"]) >= 10 and "ATLAS carries" in d["line"]
    live = json.load(open(os.path.join(ROOT, "tools/web_public/nq/lit_regime.json")))
    assert live["asof"] and live["line"] == d["line"]
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        print("builder ok; playwright missing, browser part skipped"); return
    page_dir = os.path.join(ROOT, "tools/web_public/nq")
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 390, "height": 800}); pg.goto("file://" + page_dir + "/strat.html?s=lit")
        pg.wait_for_selector("#litRegime .lrm, #litRegime h2", timeout=8000)
        small = pg.evaluate("""()=>[...document.querySelectorAll('#litRegime *')].filter(e=>e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim())&&parseFloat(getComputedStyle(e).fontSize)<12).length""")
        over = pg.evaluate("document.documentElement.scrollWidth>innerWidth")
        txt = pg.inner_text("#litRegime"); b.close()
    assert small == 0, "text under 12px"; assert not over, "horizontal scroll at 390px"
    assert "LIT waits for calmer swings" in txt, txt
    print("ok")

if __name__ == "__main__":
    main()
