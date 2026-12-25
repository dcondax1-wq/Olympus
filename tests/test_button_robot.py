"""The button robot (tools/button_robot.py) on a small made-up site: it must catch each kind of bad button and leave the good ones alone.

    python -X utf8 -m tests.test_button_robot            # about 30 s (one short browser run); --static = the fast half only

a. links: a missing page, a redirect that leads nowhere and a malformed outside address are caught; good ones are not
b. every page of rooms.js has a lane that owns it, and every lane's page pattern still matches a real page
c. taps: dead button, dead hand-cursor card, covered button, a tap that throws, a tap that only saves something = bad;
   navigation, sheet, the close button inside the sheet, toggle, copy, field = fine; a page whose clock ticks does not hide a dead button
d. nothing leaves the machine: an outside link is never opened, a post to an outside host never goes out
"""
from __future__ import annotations

import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import button_robot as B  # noqa: E402

RES = []

PAGE = """<!doctype html><meta name=viewport content="width=device-width"><title>t</title>
<style>button,a,.card,input{display:block;height:48px;width:200px;margin:4px}.card{cursor:pointer;background:#ccc}#wrap{position:relative;width:200px;height:48px}
#veil{position:absolute;inset:0;background:#fff}button:active{opacity:.5}#sheet[hidden]{display:none}#tiny{width:20px;height:20px}</style>
<span id=clock>0</span>
<button id=dead>Dead</button><button id=pressonly>Press look only</button><div class=card id=deadcard>Dead card</div>
<div id=wrap><button id=under>Under</button><div id=veil></div></div>
<button id=throws>Throws</button><button id=silent>Silent save</button>
<button id=toggle aria-pressed=false>Toggle</button><button id=copy>Copy</button><input id=field placeholder=Name><button id=tiny>x</button>
<button id=open>Open sheet</button><div id=sheet hidden><button id=close>Close sheet</button><button id=deadin>Dead inside</button></div>
<form id=frm><input id=note placeholder=Note><button id=save>Save note</button></form><button id=post>Post</button><button disabled id=dis>Disabled</button>
<a href="two.html">Two</a><a href="missing.html">Missing</a><a href="loop.html">Stub</a><a href="https://example.com/x">Outside</a><a href="https://undefined/x">Bad outside</a>
<script>
const $ = (i) => document.getElementById(i);
setInterval(() => { $('clock').textContent = +$('clock').textContent + 1; }, 50);
$('dead').addEventListener('click', () => {});
const b = $('pressonly'); b.addEventListener('touchstart', () => b.classList.add('p')); b.addEventListener('touchend', () => b.classList.remove('p'));
$('under').onclick = () => { document.title = 'x'; };
$('throws').onclick = () => { null.x(); };
$('silent').onclick = () => localStorage.setItem('a', '1');
$('toggle').onclick = (e) => e.target.setAttribute('aria-pressed', e.target.getAttribute('aria-pressed') !== 'true');
$('copy').onclick = () => navigator.clipboard ? navigator.clipboard.writeText('x') : document.execCommand('copy');
$('frm').onsubmit = (e) => { e.preventDefault(); if ($('note').value) { const s = document.createElement('p'); s.textContent = $('note').value; document.body.append(s); } };
$('tiny').onclick = () => { $('tiny').textContent = 'y'; };
$('open').onclick = () => { $('sheet').hidden = false; }; $('close').onclick = () => { $('sheet').hidden = true; };
$('post').onclick = () => { fetch('https://example.com/hook', { method: 'POST', body: 'x' }).catch(() => { $('post').textContent = 'No network'; }); };
</script>"""


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:500]}"))


def site(d):
    files = {"one.html": PAGE, "two.html": "<title>two</title><p>" + "words " * 80,
             "loop.html": '<meta http-equiv="refresh" content="0;url=nowhere.html">'}
    for f, h in files.items():
        with open(os.path.join(d, f), "w", encoding="utf-8") as fh:
            fh.write(h)


def static(d):
    ck = lambda h: B.check_link("one.html", h, d)  # noqa: E731
    check("a. a missing page is caught", "missing.html" in ck("missing.html"), ck("missing.html"))
    check("a. a redirect to nowhere is caught", "nowhere.html" in ck("loop.html"), ck("loop.html"))
    check("a. malformed outside addresses are caught", ck("https://undefined/x") and ck("mailto:") and ck("https:///x"))
    good = ["two.html", "two.html?a=1#b", "#x", "https://example.com/x", "mailto:a@b.co", "tel:+19705551234", "javascript:void 0", "shortcuts://run-shortcut?name=x"]
    check("a. good addresses pass", not any(ck(h) for h in good), [h for h in good if ck(h)])
    pages = B.rooms_pages()
    check("b. rooms.js is read (40+ pages, all real files)", len(pages) > 40 and all(os.path.isfile(os.path.join(B.WEB, p)) for p in pages), pages)
    check("b. every page in rooms.js has a lane", all(B.owner(p).startswith("t-") for p in pages), [p for p in pages if not B.owner(p).startswith("t-")])
    lanes = {B.owner(p) for p in pages}
    check("b. every page lane still owns a page", lanes == {lane for _, lane in B.OWNERS}, {lane for _, lane in B.OWNERS} ^ lanes)


def browser(d):
    res = B.crawl(["one.html"], web=d, jobs=2, budget=80, hop=False, log=lambda *_: None)
    pg = res["pages"]["one.html"]
    v = {x["id"] or x["lab"]: x for x in pg["rows"]}
    got = {k: x["v"] for k, x in v.items()}
    for i in ("dead", "pressonly", "deadcard", "silent", "deadin"):
        check(f"c. {i} is called dead", got.get(i) == "dead", got)
    check("c. the covered button is called covered, with the culprit", got.get("under") == "covered" and "veil" in v["under"]["over"], v.get("under"))
    check("c. a tap that throws is an error", got.get("throws") == "error", v.get("throws"))
    for i in ("toggle", "copy", "field", "open", "close", "save", "post", "Two", "tiny"):
        check(f"c. {i} is fine", got.get(i) == "ok", v.get(i))
    check("c. the small button is marked under 44 px, the others are not", v["tiny"]["small"] and not v["toggle"]["small"], v["tiny"])
    check("c. the disabled button is not called dead", got.get("dis", "off") == "off", got)
    check("c. the sheet's buttons were reached through the sheet", v["close"]["path"] == ["button|open||,,,,,|"], v.get("close"))
    check("c. the link moved to the right page", v["Two"]["nav"] == "two.html", v["Two"])
    check("d. the outside link was checked by address, not opened", v["Outside"]["eff"] == ["outside link"] and not v["Outside"].get("nav"), v["Outside"])
    check("d. the outside post never went out (the page saw no network)", v["post"]["v"] == "ok", v["post"])
    check("a. three bad links in the page's list", len(pg["bad_links"]) == 3, pg["bad_links"])
    md = B.report(res)
    check("the report names the bad ones", "Dead card" in md and "missing.html" in md and "Toggle" not in md, md)


def main():
    with tempfile.TemporaryDirectory() as d:
        site(d)
        static(d)
        if "--static" not in sys.argv:
            browser(d)
    print(f"{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
