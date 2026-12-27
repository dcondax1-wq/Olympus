"""From yes to live (agency/golive, tools/web_public/agency/live): the finished site, the change request, the row, the papers. Offline, invented shops only.
    python -X utf8 -m tests.test_agency_golive            about 20 s        (the whole dress rehearsal with a browser: python -m agency.golive rehearse)"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
LIVE = os.path.join(ROOT, "tools", "web_public", "agency", "live")
BAD, N = [], [0]


def ok(name, cond, more=""):
    N[0] += 1
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"   {more}"))
    if not cond:
        BAD.append(name)


def node(js: str):
    with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False, encoding="utf-8") as f:
        f.write(js)
    try:
        r = subprocess.run(["node", f.name], capture_output=True, text=True, encoding="utf-8", timeout=60)
    finally:
        os.remove(f.name)
    if r.returncode:
        raise SystemExit(r.stderr[-800:])
    return json.loads(r.stdout)


def main() -> int:
    if not shutil.which("node"):
        print("[SKIP] no node on this computer")
        return 0
    from agency.golive import __main__ as M
    from agency.golive import site as G
    from agency.nightly import export, words as W
    ok("the looks for the finished sites are the nightly looks (python -m agency.nightly.export)", export.main(["--check"]) == 0)
    shop = {**M.INVENTED, **M.ANSWERS}
    url = lambda f: "file://" + os.path.join(ROOT, "tools", "web_public", "agency", f)  # noqa: E731

    # the change request, in plain words
    cases = [("Saturday 9 to 1", "hours", "Mo-Fr 07:30-17:00; Sa 09:00-13:00; Su off"), ("we close at 3 pm on Fridays", "hours", "Mo-Th 07:30-17:00; Fr 07:30-15:00; Sa 08:00-12:00; Su off"),
             ("hours: Mon-Fri 7am-5pm, Sat 8am-noon, Sun closed", "hours", "Mo-Fr 07:00-17:00; Sa 08:00-12:00; Su off"), ("New phone 301 555 0177", "phone", "(301) 555-0177"), ("our email is now hello@example.org", "email", "hello@example.org"),
             ("we also serve Brunswick and Mount Airy", "areas", ["Frederick", "Walkersville", "Middletown", "Brunswick", "Mount Airy"]), ("take Middletown off the towns", "areas", ["Frederick", "Walkersville"]),
             ("We moved to 12 Example Street, Frederick, MD 21702", "zip", "21702"), ("change our name to Copper Lamp Plumbing", "name", "Copper Lamp Plumbing"), ('change "Two plumbers" to "Three plumbers"', "about", M.ANSWERS["about"].replace("Two plumbers", "Three plumbers"))]
    r = node(f"import {{read}} from '{url('live/changecore.js')}';const it={json.dumps(shop)};"
             f"const c={json.dumps([c[0] for c in cases])};const f=(t,x=it)=>read(t,x,{{today:'2026-12-27',page:'Call or write'}});"
             "console.log(JSON.stringify({c:c.map(t=>f(t)),x:f('Closed December 31 to January 2'),y:f('closed for Thanksgiving'),un:f('make it pop. 7 to 5'),half:f('Saturday 9 to 1',{...it,hours:''}),svc:f('add a service: Sump pumps - Checked before spring. Drain cleaning starts at $120. We no longer do water heaters'),lic:f('about: We are licensed and insured.'),pic:f('swap this photo'),same:JSON.stringify(it)===JSON.stringify(" + json.dumps(shop) + "),w:f('change \"Call or write\" to \"Say hello\"'),evil:f('change the headline to <img src=x onerror=alert(1)>')}))")
    for (t, k, want), got in zip(cases, r["c"]):
        ok(f"understood: {t}", got["next"][k] == want and len(got["done"]) == 1 and not got["left"], [got["next"].get(k), got["left"]])
    ok("a closed day over New Year becomes a line that goes away by itself", r["x"]["next"]["site"].get("notice_until") == "2027-01-02" and r["x"]["next"]["hours"] == shop["hours"], r["x"]["done"])
    ok("Thanksgiving is found in the calendar", r["y"]["next"]["site"]["notice_until"] == "2027-11-25", r["y"]["next"].get("site"))
    ok("what it does not understand is handed back word for word, nothing is changed", "make it pop" in " ".join(r["un"]["left"]) and "7 to 5" in " ".join(r["un"]["left"]) and not r["un"]["done"] and r["un"]["next"]["hours"] == shop["hours"], r["un"])
    ok("one known day never makes the other days closed", r["half"]["next"]["hours"] == "Sa 09:00-13:00" and "not known" in r["half"]["done"][0]["note"], r["half"]["done"])
    ok("services: one new, one price, one gone", [s[0] for s in r["svc"]["next"]["services"]] == ["Leaks and pipes", "Drains", "Sump pumps"] and "$120" in r["svc"]["next"]["services"][1][1], r["svc"]["next"]["services"])
    ok("a claim that needs proof says so", "proof" in r["lic"]["done"][0]["note"])
    ok("a photo change waits for the picture", len(r["pic"]["need"]) == 1 and not r["pic"]["done"])
    ok("the client file given in is never touched", r["same"])
    ok("words that stand on the page can be changed", r["w"]["next"]["site"]["words"] == [["Call or write", "Say hello"]], r["w"])

    # the finished site
    with tempfile.TemporaryDirectory() as t:
        shutil.copyfile(os.path.join(ROOT, "tools", "web_public", "agency", "f", "kit", "img", "room-window-w.webp"), os.path.join(t, "room.webp"))
        for i, (trade, look) in enumerate((("roofer", "storm"), ("hvac", "dial"), ("plumber", "asks"), ("electrician", "switch"), ("contractor", "pencil"), ("landscaping", "seasons"), ("auto repair", "poster"), ("painter", "swatch"), ("dentist", "arch"), ("salon", "comb"), ("restaurant", "table"))):
            x = {**shop, "trade": trade, "site": {"look": look, "seed": i}, "photos": ["room.webp"] if look == "table" else []}
            a = G.make(x, f"{t}/{look}", t)
            y = {k: v for k, v in x.items() if k not in ("sample", "_note")}
            y["domain"] = "shop.test"
            G.make(y, f"{t}/{look}-live", t, live=True)
            pre, live = ("".join(open(f"{t}/{d}/{f}", encoding="utf-8").read() for f in a["pages"]) for d in (look, look + "-live"))
            ok(f"{look}: the preview keeps the draft line, the live site has no open place, no example words and every link inside works",
               pre.count("not their official site") == len(a["pages"]) and pre.count("noindex") >= len(a["pages"]) and not re.search(r'class="slot"|not their official|Example picture|\[\[|undefined|made up', live) and live.count("noindex") == 2
               and all(os.path.exists(os.path.join(t, look + "-live", h.lstrip("/"))) for h in set(re.findall(r'(?:href|src|srcset)="(?!https?:|tel:|#|data:)([^"]+)"', live))) and 'data-netlify="true"' in live and not re.search("[\u2013\u2014]", live))
        for f, why in (({}, "made-up"), ({"sample": None, "email": ""}, "email"), ({"sample": None, "hours": "Mo-Fr 08:00-17:00"}, "every day"), ({"sample": None, "domain": "shop.test", "about": "Licensed and insured."}, "proof"), ({"sample": None, "trade": "restaurant", "site": {}}, "own room")):
            try:
                G.make({k: v for k, v in {**shop, "domain": "shop.test", **f}.items() if v is not None}, t + "/no", live=True)
                ok(f"no live site: {why}", False)
            except G.Problem as e:
                ok(f"no live site while it must not be ({why})", why in str(e) or (why == "proof" and "Check first" in str(e)), str(e))
        G.make({**shop, "name": 'Tom & "Jo" <b>x</b>', "site": {"look": "asks", "headline": "<img src=x onerror=alert(1)>", "words": [["Home", "<script>alert(1)</script>"]]}}, t + "/evil")
        h = open(t + "/evil/index.html", encoding="utf-8").read()
        ok("typed code never runs on the site", "<img src=x" not in h and "<script>alert" not in h and "<b>x</b>" not in h.replace("<b>Tom", ""))
        # the papers
        cf = os.path.join(t, "client.json")
        json.dump(shop, open(cf, "w", encoding="utf-8"))
        from agency import deliver as D
        from agency.makers.job import Job, read
        rows = D.deliver(Job(read(cf), cf), t + "/out")
        site = next(x for x in rows if x["id"] == "website")
        inv = open(os.path.join(t, "out", D.YOU, "invoice-launch-draft.html"), encoding="utf-8").read()
        book = json.load(open(os.path.join(ROOT, "agency", "pricebook.json"), encoding="utf-8"))
        rest = book["packages"][0]["setup"] * (100 - book["deposit_pct"]) // 100
        ok("deliver makes the site in the look of their draft, and all 12 things", site["by"] == "agency.golive" and sum(x["state"] == "made" for x in rows) == 12, site)
        ok("the launch invoice is a draft with the rest from the price book", f"${rest:,}" in inv and "Not sent" in inv)
        json.dump({**shop, "pay": "none"}, open(cf, "w", encoding="utf-8"))
        D.deliver(Job(read(cf), cf), t + "/out2")
        ok("nothing upfront: no launch invoice", not os.path.exists(os.path.join(t, "out2", D.YOU, "invoice-launch-draft.html")))

    # the row on the Agency page and the client desk
    r = node("globalThis.localStorage={getItem:()=>null,setItem(){}};" + f"import * as R from '{url('live/row.js')}';import * as K from '{url('portal/clientcore.js')}';import fs from 'fs';import {{seedOf}} from '{url('live/sitecore.js')}';"
             f"const B=JSON.parse(fs.readFileSync('{os.path.join(ROOT, 'tools/web_public/agency/portal/book.json')}'));const it={json.dumps({k: v for k, v in shop.items() if k not in ('sample', '_note')})};"
             "const d='2026-12-27',p=K.newProject({...it,email:'',domain:'',needdomain:true},B,d,'c1'),o=[],see=()=>{const n=R.nextFor(p,B,d);o.push([n.title,n.step||'',R.model([p],B,d).rows[0].at])};"
             "see();K.setStep(p,'deposit',true,d);see();p.intake.email='a@example.com';see();K.setStep(p,'draft',true,d);see();K.setStep(p,'changes',true,d);see();p.intake.domain='shop.example.com';see();K.setStep(p,'domain',true,d);see();K.setStep(p,'balance',true,d);see();K.setStep(p,'live',true,d);see();"
             "const s=K.newProject({...it,sample:true},B,d,'s');"
             "console.log(JSON.stringify({o,empty:R.model([s],B,d).rows.length,site:K.clean(JSON.parse(JSON.stringify(p))).intake.site}))")
    ok("the row: one next thing at every step, in the right order", [x[1] for x in r["o"]] == ["deposit", "", "draft", "changes", "", "domain", "balance", "live", ""] and [x[2] for x in r["o"]] == [1, 2, 3, 3, 4, 4, 4, 4, 5], r["o"])
    ok("the money in the row comes from the price book", f"${rest:,}" in r["o"][0][0] and f"${rest:,}" in r["o"][6][0], r["o"][0])
    ok("a made-up shop never shows as a client", r["empty"] == 0)
    ok("the client desk keeps the look of the draft", r["site"] == {"look": "asks", "seed": 0}, r["site"])
    src = "".join(open(os.path.join(LIVE, f), encoding="utf-8").read() for f in os.listdir(LIVE) if f.endswith((".js", ".html", ".css")))
    pub = "".join(open(os.path.join(LIVE, "looks", f), encoding="utf-8").read() for f in os.listdir(os.path.join(LIVE, "looks")))
    ok("the public pages hold no shop, no phone and no email, and send nothing", not re.search(r"\(\d{3}\) (?!555-01)\d{3}-\d{4}|[\w.]+@(?!example)[\w-]+\.(?:com|net|org)", src + pub) and not re.search(r"sendBeacon|XMLHttpRequest|method:\s*'POST'", src))
    ok("every trade we make drafts for can be finished", all(os.path.exists(os.path.join(LIVE, "looks", f"{lk}-{k}.json")) for k, w in W.TRADES.items() for lk in w["looks"]))
    print(f"\n{N[0] - len(BAD)}/{N[0]} passed")
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
