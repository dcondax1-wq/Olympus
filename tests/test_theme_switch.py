"""Light / dark switch on every Olympus page + the neon purple skin (owner 2026-12-17).

The owner: "I like neon purple as the main one, then how about like top corner we have a button to change to light / dark mode on
each page". One choice for the whole app (renaissance/theme.js, localStorage 'ren.theme'), applied before the first paint.

Static, no browser, a few seconds. Fails when:
  - a tab page (and its sub-pages) does not load theme.js, or loads it after a stylesheet (the page would flash the wrong theme)
  - two pages load different theme.js versions (?v=)
  - theme.js loses its contract: the storage key, window.OlyTheme, the 44 px button, the slot, the ?theme= hook, framed = no button
  - the cinema pages (the opening film, the Data room reel, the 3D Brain view and Knowledge Graph) start following the switch: they stay
    dark on purpose
  - tools/neon_skin.py's light twins are stale (someone edited a neon stylesheet and did not run `python tools/neon_skin.py light`)

    python -m tests.test_theme_switch
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(HERE, "tools", "web_public")

# every page with a tab-bar or a back link into the app; the switch must be on all of them
PAGES = (
    "renaissance/home.html", "renaissance/today.html", "renaissance/trading.html", "renaissance/planner.html", "renaissance/agency.html", "renaissance/agency-all.html",   # home = the Wallet Home (12-19), today = the classic Home
    "renaissance/more.html", "renaissance/data.html", "renaissance/money.html", "renaissance/activity.html",
    "renaissance/bots.html", "renaissance/mffu.html", "renaissance/night.html", "jarvis/index.html",
    # the tool pages Home's Everything list opens, in the new frame (renaissance/chrome.js, owner 12-18): the switch sits in their top row
    "nq/alerts.html", "nq/brains.html", "nq/market.html", "nq/orderflow.html", "nq/payouts.html", "journal/index.html", "kalshi/index.html",
    "ledger/index.html", "business/taxes.html", "settings/index.html",
    "renaissance/personal.html",   # Personal, the 7th Home card (owner 12-19)
    "nq/terminal.html",            # Quant Terminal (owner 12-20)
    "nq/trainer.html",             # Replay Trainer (night-1221-replay)
    "kalshilab/index.html", "memelab/index.html", "deepfield/index.html", "renaissance/hub.html",   # the three projects (12-25)
    "videos/index.html",           # Google watches the LIT videos (12-29)
)
# full-screen films and the 3D glow scenes stay dark like a cinema screen: the films take ?theme= from the page that frames them, and the
# Brain view / Knowledge Graph draw additive glow that vanishes on white (a light mode there is a redesign, not a palette)
FILMS = ("renaissance/index.html", "renaissance/dataroom.html", "renaissance/brainview.html", "renaissance/graph.html", "renaissance/super.html", "renaissance/livechart.html")

THEME_TAG = re.compile(r"""<script\s+src=["']((?:\.\./)*(?:renaissance/)?theme\.js)(\?v=[\w.-]+)?["']\s*>\s*</script>""", re.I)
CSS_LINK = re.compile(r"""<link\b[^>]*rel=["']stylesheet["'][^>]*>""", re.I)
STYLE_TAG = re.compile(r"<style\b", re.I)


def read(rel):
    with open(os.path.join(WEB, rel), encoding="utf-8") as f:
        return f.read()


def check_pages():
    bad, versions = [], {}
    for rel in PAGES:
        if not os.path.isfile(os.path.join(WEB, rel)):
            bad.append("%s: missing page" % rel)
            continue
        html = read(rel)
        head = html.split("</head>", 1)[0]
        m = THEME_TAG.search(head)
        if not m:
            bad.append("%s: theme.js is not in <head> (as a plain, non-deferred <script src>)" % rel)
            continue
        versions.setdefault(m.group(2) or "(none)", []).append(rel)
        firsts = [x.start() for x in (CSS_LINK.search(head), STYLE_TAG.search(head)) if x]
        if firsts and min(firsts) < m.start():
            bad.append("%s: theme.js comes after the first stylesheet (the page would flash the wrong theme)" % rel)
        target = os.path.normpath(os.path.join(os.path.dirname(rel), m.group(1)))
        if target != os.path.join("renaissance", "theme.js"):
            bad.append("%s: theme.js path %s does not reach renaissance/theme.js" % (rel, m.group(1)))
    if len(versions) > 1:
        bad.append("pages load different theme.js versions: %s" % "; ".join("%s on %s" % (v, ", ".join(p)) for v, p in versions.items()))
    return bad


def check_films():
    bad = []
    for rel in FILMS:
        if os.path.isfile(os.path.join(WEB, rel)) and THEME_TAG.search(read(rel)):
            bad.append("%s: a cinema page follows the switch; it must stay dark (a film takes ?theme= from its frame instead)" % rel)
    return bad


def check_contract():
    js = read("renaissance/theme.js")
    need = {
        "storage key 'ren.theme'": "'ren.theme'",
        "window.OlyTheme": "OlyTheme",
        "the slot [data-theme-slot]": "data-theme-slot",
        "the ?theme= hook": "theme=(light|dark)",
        "the button id thm-btn": "thm-btn",
        "the 44 px tap target": "44px",
        "no button when framed": "framed",
        "page default data-theme-default": "data-theme-default",
        "JARVIS keeps its own data-theme (data-theme-own)": "data-theme-own",
        "other open pages follow (storage event)": "'storage'",
        "reduced motion: no view transition": "prefers-reduced-motion",
    }
    return ["theme.js lost %s" % k for k, v in need.items() if v not in js]


def check_neon():
    r = subprocess.run([sys.executable, os.path.join(HERE, "tools", "neon_skin.py"), "check"], capture_output=True, text=True, timeout=120)
    out = (r.stdout + r.stderr).strip()
    return [] if r.returncode == 0 else ["neon_skin: %s (run: python tools/neon_skin.py light)" % out[-400:]]


if __name__ == "__main__":
    rc = 0
    for name, fn in (("every tab page loads theme.js first, one version (%d pages)" % len(PAGES), check_pages),
                     ("the films and 3D views stay dark", check_films),
                     ("theme.js contract", check_contract),
                     ("neon purple light twins are fresh", check_neon)):
        try:
            bad = fn()
        except Exception as e:  # a crash is a failure, with its reason
            bad = ["crashed: %r" % (e,)]
        if bad:
            rc = 1
            print("[FAIL] " + name)
            for b in bad:
                print("    " + b)
        else:
            print("[PASS] " + name)
    sys.exit(rc)
