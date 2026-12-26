"""python -X utf8 -m tests.test_w26_a_ops : agency.deliver on many kinds of clients (lane a-ops, wave 12-26). Seconds, no network, nothing sent.

Six very different made-up clients, bad intake files (each must stop with a plain sentence), ad and text limits, the owner's files kept apart,
a second run that keeps the first, a broken service that never stops the others, prices from the book in the ops page data.
"""
from __future__ import annotations

import base64
import contextlib
import csv
import glob
import html
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from agency import deliver as D  # noqa: E402
from agency.makers import registry as R  # noqa: E402
from agency.makers import job as J  # noqa: E402
from agency.upsells import common as K  # noqa: E402

BASE = json.load(open(os.path.join(ROOT, "tests", "fixtures", "w26_made_up_client.json"), encoding="utf-8"))
MIX = {
    "barber": dict(name="Sample Street Barbers", trade="barber", services=[["Haircut", "Scissors or clippers"], ["Beard trim", ""]], tagline="", about="", domain="", hours="Tu-Sa 10:00-19:00"),
    "auto": dict(name="Sample Motor Repair", trade="auto repair", services=["Brakes", "Oil change", "Tires"], package="callengine", about="", tagline=""),
    "law": dict(name="Sample & Partners Law Office of the Greater Frederick Valley", trade="law office", services=[["Wills and trusts", "Plain documents, explained"]], areas=[], about="", tagline="", address="", hours="", package="signature3d", brand_color="#1d6b52"),
    "dentist": dict(name="Sample Dental", trade="dentist", services=[["Check-ups", "Cleaning and x-rays"]], about="", tagline="", google_review_url="https://g.page/r/sample/review"),
    "cafe": dict(name="Sample Caf\u00e9", trade="cafe", services=[["Coffee", "Roasted nearby"]], brand_color="#ffd000", state="VA"),
    "unknown": dict(name="Sample <b>Kite</b> \"Works\"", trade="kite maker", services=["Kites"], about="", tagline=""),
}
BAD = [({"phone": "555-0142"}, "10 digits"), ({"name": ""}, '"name" is missing'), ({"hours": "nine to five"}, "cannot read the hours"), ({"package": "gold"}, "not in the price book"), ({"email": "nope"}, "does not look right"),
       ({"photos": ["no-such.jpg"]}, "cannot find the picture"), ({"tagline": "Voted best in town"}, "Real praise stays"), ({"services": []}, '"services" is missing'), ({"sample": False}, "example number"), ({"state": "Maryland"}, "two letters"),
       ({"services": [[""]]}, "should look like"), ({"brand_color": "blue"}, "should look like"), ({"google_review_url": "javascript:alert(1)"}, "https://"), ({"name": ["x"]}, "plain text"), ({"start": "soon"}, "start date")]
fails, n = [], 0


def ck(name, ok, extra=""):
    global n
    n += 1
    if not ok:
        fails.append(name)
    if not ok or "-v" in sys.argv:
        print(("[PASS] " if ok else "[FAIL] ") + name + (f"  {extra}" if extra and not ok else ""))


TINY = {k: base64.b64decode(v) for k, v in {"jpg": "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAAwAEADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDjKKKK+qPmwooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKAP/9k=",
        "png": "iVBORw0KGgoAAAANSUhEUgAAAEAAAAAwCAIAAAAuKetIAAAAU0lEQVR4nO3PQQ3AIADAQEAD6lCH1IngcVnSU9DOfe74s6UDXjWgNaA1oDWgNaA1oDWgNaA1oDWgNaA1oDWgNaA1oDWgNaA1oDWgNaA1oDWgNaB9F8sBblukHUEAAAAASUVORK5CYII="}.items()}


def run(raw, tmp, name, *args):
    p = os.path.join(tmp, name + ".json")
    json.dump(raw, open(p, "w", encoding="utf-8"))
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = D.main([p, "--out", os.path.join(tmp, name), *args])
    return rc, out.getvalue(), err.getvalue()


def specialists():
    """The ads, email and SEO builders inside the folder (needs Node; emails also a browser for the pictures)."""
    if not shutil.which("node"):
        print("[SKIP] the specialists' builders: no Node here")
        return
    from agency.makers import specialists as X
    ck("a plumber never gets the heating and AC emails", X.mail_trade(D.Job({**BASE, "trade": "plumber"}, "x")) == "" and X.mail_trade(D.Job({**BASE, "trade": "Auto repair"}, "x")) == "auto")
    with tempfile.TemporaryDirectory() as tmp:
        for k, over in (("plumber", {}), ("barber", MIX["barber"])):
            t0 = time.time()
            rc, out, err = run({**BASE, **over}, tmp, k)
            top = os.path.join(tmp, k)
            read = lambda *x: open(os.path.join(top, *x), encoding="utf-8").read()
            said = " ".join(out.split())
            ck(f"{k}: all made with the specialists, under 20 seconds", rc == 0 and "12 of 12" in out and time.time() - t0 < 20, f"{time.time() - t0:.0f} s {(out + err)[-300:]}")
            ads = read("09-ads", "ads.html")
            pages = glob.glob(top + "/09-ads/pages/*.html")
            ck(f"{k}: one ad page per service, each linked", pages and all(f'href="pages/{os.path.basename(x)}"' in ads and f"09-ads/pages/{os.path.basename(x)}" in read("index.html") for x in pages), str(pages))
            ck(f"{k}: one Google file, all paused", not os.path.exists(top + "/09-ads/google-ads-import.csv") and all("Enabled" not in r and "Active" not in r for r in csv.reader(open(top + "/09-ads/google-ads-editor.csv", encoding="utf-8-sig"))))
            ck(f"{k}: every picture on the ads page exists", (im := re.findall(r'<img src="([^"]+)"', ads)) and all(os.path.isfile(os.path.join(top, "09-ads", x)) for x in im))
            v = dict(re.findall(r"--(bg|ink|hot|on|soft):(#[0-9a-fA-F]{6})", re.search(r":root\{[^}]*\}", open(pages[0], encoding="utf-8").read())[0]))
            main = json.loads(re.search(r'(?s)id="?pd"?[^>]*>(.*?)</script>', read("08-social", "social-posts.html"))[1])["brand"]["fill"]
            ck(f"{k}: the ads wear the client's color and stay readable", v["bg"].lower() == main.lower() and K.contrast(v["bg"], v["ink"]) >= 4.5 and K.contrast(v["hot"], v["on"]) >= 4.5 and K.contrast(v["bg"], v["hot"]) >= 3, f"{v} {main}")
            seo = read("04-seo", "local-search.html")
            ck(f"{k}: one set of search words and one schema", "searches.csv" in seo and "schema-code.txt" in seo and sorted(os.listdir(top + "/04-seo")) == ["local-search.html", "schema-code.txt", "searches.csv"])
            prof = read(D.YOU, "seo", "google-profile.md")
            ck(f"{k}: one Google description", re.search(r"(?s)\*\*Description,.*?```\n\s*(.{40})", prof)[1] in html.unescape(read("05-google", "google-listing.html")))
            client = [os.path.relpath(x, top) for x in glob.glob(top + "/**/*", recursive=True) if D.YOU not in x]
            ck(f"{k}: plans, how-to files and estimates stay with the owner", not [x for x in client if re.search(r"START-HERE|plan\.(txt|md)|estimate|sitemap|google-profile", x) and not x.startswith("02-")] and os.path.isfile(os.path.join(top, D.YOU, "ads", "ads-plan-estimate.html")), str(client)[:200])
            if k == "plumber":
                ck("plumber: our own emails, and the table says why", "no words for a plumber yet" in said and "filter size" not in read("10-email", "email-and-text.html"))
            elif "finished emails" in said:
                mail = read("10-email", "email-and-text.html")
                ck("barber: finished emails, all open from the page, no second version", not os.path.exists(top + "/10-email/drafts") and len(li := re.findall(r'class="ml" href="([^"]+)"', mail)) >= 9 and all(os.path.isfile(os.path.join(top, "10-email", x)) for x in li) and "campaigns/proof.html" in read("index.html"))
                ck("barber: what the emails claim is asked first", "Is this true for you?" in mail and "Ask first" in said)
            else:
                ck("barber: no browser for the pictures: our own emails, and the table says so", "our own version" in said, said[:900])
                print("[NOTE] the email builder found no Chrome or Edge here")
        run({**BASE, "name": "Sample Cafe", "trade": "gym", "services": [["Lunch", "Soup and sandwiches"], ["Crowns", "Made to match"]]}, tmp, "own")
        sold = "".join(open(x, encoding="utf-8").read() for x in glob.glob(tmp + "/own/09-ads/**/*.*", recursive=True))
        ck("ads sell only what the client listed, in his words", "Soup and sandwiches" in sold and not re.search(r"(?i)catering|bridges|lunch box|Tell Us About the Job", sold))
        rc, out, _ = run({**BASE, **MIX["barber"]}, tmp, "barber", "--only", "reviews")
        ck("--only keeps the links to the specialists' pages", "09-ads/pages/" in open(os.path.join(tmp, "barber", "index.html"), encoding="utf-8").read())


def main():
    svcs = R.load_services()
    ck("12 services, one maker each", len(svcs) == 12 and [s["id"] for s in svcs] == list(R.MAKERS))
    for s in svcs:
        one = sum(x["min"] for x in s["steps"] if not x.get("every"))
        mon = sum(x["min"] * (4 if x.get("every") == "week" else 1) for x in s["steps"] if x.get("every"))
        ck(f"{s['id']}: the times add up", (s["first"], s["monthly"]) == (one, mon), f"{one}/{mon}")
        ck(f"{s['id']}: checklist, gate, tools", len(s["check"]) >= 2 and len(s["gate"]) >= 2 and s["tools"])
    ck("no price outside the price book", "$" not in open(R.FILE, encoding="utf-8").read())
    ck("docs/agency/OPERATIONS.md is up to date (python -m agency.deliver --docs)", open(D.DOCS, encoding="utf-8").read() == D.docs())
    which = shutil.which
    shutil.which = lambda x, *a, **k: None if x == "node" else which(x, *a, **k)      # first as on a machine without Node: all twelve are still made
    with tempfile.TemporaryDirectory() as tmp:
        for k, over in MIX.items():
            rc, out, err = run({**BASE, **over}, tmp, k)
            top = os.path.join(tmp, k)
            ck(f"{k}: all 12 made", rc == 0 and "12 of 12" in out, (out + err)[-300:])
            pages = glob.glob(top + "/**/*.html", recursive=True)
            nm = {**BASE, **over}["name"]
            for p in pages:
                t = open(p, encoding="utf-8").read()
                rel = os.path.relpath(p, top)
                vis = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"</?(?:b|a|span)\b[^>]*>", "", re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", t))))
                ck(f"{k}/{rel}: name, nothing broken", nm in html.unescape(t) and "<b>Kite</b>" not in t and not re.search(r"\bNone\b|\bundefined\b|\{\w+\}| ,|\.\.(?!\.)|  \.", re.sub(r"\s+", " ", vis).replace("...", "")), re.sub(r"\s+", " ", vis)[:0])
                ck(f"{k}/{rel}: under 150 KB", os.path.getsize(p) < 150_000)
                if not rel.startswith("02-"):
                    ck(f"{k}/{rel}: loads nothing from the web", not re.search(r"""<(?:script|link|img|iframe)[^>]+(?:src|href)=["']https?:""", t))
            ck(f"{k}: no sample reviews on the website", not any("ample review" in open(p, encoding="utf-8").read() for p in glob.glob(top + "/02-website/*.html")))
            you = os.path.join(top, D.YOU)
            with zipfile.ZipFile(glob.glob(you + "/*.zip")[0]) as z:
                names = z.namelist()
            ck(f"{k}: the zip holds only the client's part", any(x.endswith("/index.html") for x in names) and not any(D.YOU in x or "run-sheet" in x or "intake" in x or "invoice" in x for x in names))
            ck(f"{k}: the client's page never points at the owner's folder", D.YOU not in open(top + "/index.html", encoding="utf-8").read())
            rows = list(csv.reader(open(top + "/09-ads/google-ads-import.csv", encoding="utf-8-sig")))
            ads = [r for r in rows if r[6] == "Responsive search ad"]
            ck(f"{k}: ads inside the limits, all paused", ads and all(r[1] == "Paused" for r in rows[1:]) and all(len(x) <= 30 for r in ads for x in r[7:22]) and all(len(x) <= 90 for r in ads for x in r[22:]) and all(sum(map(bool, r[7:22])) >= 3 and sum(map(bool, r[22:])) >= 2 for r in ads))
            ck(f"{k}: without Node the table says so", (o1 := " ".join(out.split())).count("no Node on this machine") + ("no words for" in o1) == 3, o1[600:1900])
            ck(f"{k}: email drafts are unsent and unaddressed", (e := glob.glob(top + "/10-email/drafts/*.eml")) and all("X-Unsent: 1" in (t := open(p).read()) and "\nTo:" not in t for p in e), str(len(e)))
            gone = [(os.path.relpath(p, top), u) for p in glob.glob(top + "/**/*.html", recursive=True) if "/older/" not in p and "/02-website/" not in p
                    for u in re.findall(r'url\("([^":)]+\.woff2)"\)', open(p, encoding="utf-8").read()) if not os.path.isfile(os.path.join(os.path.dirname(p), u))]
            ck(f"{k}: every page finds its fonts", not gone, str(gone[:3]))
            mark = re.search(r'<rect[^>]*fill="(#[0-9a-fA-F]{6})"', "".join(open(p).read() for p in glob.glob(top + "/02-website/**/favicon.svg", recursive=True)))
            pd = json.loads(re.search(r'(?s)id="?pd"?[^>]*>(.*?)</script>', open(top + "/08-social/social-posts.html", encoding="utf-8").read())[1])
            ck(f"{k}: website, brand kit and posts wear one color", mark and mark[1].lower() in open(top + "/11-brand/mark.svg").read().lower() and pd["brand"]["fill"].lower() == mark[1].lower(), f"{mark and mark[1]} {pd['brand']}")
            ck(f"{k}: at least 5 post layouts", len({p["look"] for p in pd["posts"]}) >= 5)
            check = json.load(open(you + "/deliver.json", encoding="utf-8"))
            ck(f"{k}: every page the index opens exists", all(os.path.isfile(os.path.join(top, s["page"])) for s in check["services"]))
        law = open(os.path.join(tmp, "law", "01-proposal", "proposal.html"), encoding="utf-8").read()
        from agency import config as C
        me = C.identity({"agency": {"name": "Northside Web", "your_name": "Sam Sample", "phone": "(301) 555-9911", "email": "sam@northside.test"}, "_placeholders": []})
        ck("the agency's own name wins once it is set", me["ready"] and me["name"] == "Northside Web" and me["source"]["phone"] == "config", str(me))
        no = C.identity({"agency": {"name": "Your Agency", "phone": "(555) 555-0100", "email": "hello@example.com"}, "_placeholders": []})
        ck("placeholders never pass as real", "name" in no["missing"] and "555-01" not in no["phone"] and "example.com" not in no["email"], str(no))
        for pay, now, never in (("no_upfront", "$149", "$750"), ("once", "$750", "$149"), ("", "$750", None)):
            rc, _, top = run({**BASE, "pay": pay, "proof": "License 1234", "need_domain": True, "domain": ""}, tmp, "pay_" + (pay or "both"))
            inv = open(os.path.join(tmp, "pay_" + (pay or "both"), D.YOU, "invoice-deposit-draft.html"), encoding="utf-8").read()
            ck(f"pay={pay or 'not said'}: the first invoice asks for {now}", rc == 0 and f"<b>{now}</b>" in inv and (never is None or never not in inv))
            prop = "".join(open(x, encoding="utf-8").read() for x in glob.glob(os.path.join(tmp, "pay_" + (pay or "both"), "01-proposal", "proposal.html")))
            ck(f"pay={pay or 'not said'}: the proposal says the same", now in prop and (pay != "no_upfront" or "$750" not in prop))
            sheet = open(os.path.join(tmp, "pay_" + (pay or "both"), D.YOU, "run-sheet.html"), encoding="utf-8").read()
            ck("the form's extra answers reach his run sheet only", "License 1234" in sheet and "in their name" in sheet and "not a field I know" not in sheet and "License 1234" not in prop)
        long = "We find the leak first, show you, and agree the price before we open a wall."
        for kind, svc in (("rows", [["Leak repair", "Find it, fix it", long, "from $120"], ["Drain cleaning", "Kitchen and bath"]]), ("named", [{"name": "Leak repair", "line": "Find it, fix it", "details": long, "price": "from $120"}, "Drain cleaning"])):
            rc, out, _ = run({**BASE, "services": svc}, tmp, "svc_" + kind)
            web = " ".join(open(x, encoding="utf-8").read() for x in glob.glob(os.path.join(tmp, "svc_" + kind, "02-website", "**", "*.html"), recursive=True))
            ck(f"{kind}: a service's longer text and price reach the website", rc == 0 and long in html.unescape(web) and "from $120" in web, out[-500:])
            ck(f"{kind}: every tool can read the file", "12 of 12" in out and "failed" not in out, out[:1500])
        ck("a claim in the longer text is stopped too", run({**BASE, "services": [["Leak repair", "x", "The best in town, guaranteed", ""]]}, tmp, "svc_claim")[0] == 2)
        for pic in ("van.jpg", "mark.png"):                       # their real pictures must reach the website, not only our folders
            with open(os.path.join(tmp, pic), "wb") as f:
                f.write(TINY[pic[-3:]])
        rc, out, _ = run({**BASE, "logo": "mark.png", "photos": ["van.jpg"]}, tmp, "pics")
        sent = D.intake_for(D.Job({**BASE, "logo": "mark.png", "photos": ["van.jpg"]}, os.path.join(tmp, "pics.json")), tempfile.mkdtemp(dir=tmp))
        got = json.load(open(sent, encoding="utf-8"))
        ck("pictures lie next to the file the website tool reads", rc == 0 and got["photos"] == ["photo-1.jpg"] and got["logo"] == "logo.png" and all(os.path.isfile(os.path.join(os.path.dirname(sent), x)) for x in ("photo-1.jpg", "logo.png")), out[-400:])
        web = glob.glob(os.path.join(tmp, "pics", "02-website", "**", "*"), recursive=True)
        ck("their photo is in the website", any(x.lower().endswith((".jpg", ".jpeg")) for x in web) or "data:image/jpeg" in "".join(open(x, encoding="utf-8").read() for x in web if x.endswith(".html")), str([os.path.basename(x) for x in web]))
        ck("the package decides the price", "$2,500" in law and "$1,500" not in law and "$149" not in law)
        ck("the review code warns until the real link is there", "Before printing" in open(tmp + "/auto/06-reviews/reviews.html").read() and "Before printing" not in open(tmp + "/dentist/06-reviews/reviews.html").read())
        ck("health replies share nothing", "do not discuss visits" in open(tmp + "/dentist/06-reviews/reviews.html").read())
        # again: only one service, the old one is kept
        rc, out, _ = run({**BASE, **MIX["auto"]}, tmp, "auto", "--only", "reviews")
        old = glob.glob(os.path.join(tmp, "auto", D.YOU, "older", "*", "*"))
        ck("--only makes one again and keeps the old one", rc == 0 and [os.path.basename(x) for x in old] == ["06-reviews"] and bool(glob.glob(os.path.join(tmp, "auto", "02-website", "**", "index.html"), recursive=True)))
        # one broken maker
        keep = R.MAKERS["ads"]
        R.MAKERS["ads"] = (None, lambda job, out: 1 / 0)
        rc, out, _ = run(BASE, tmp, "broken")
        R.MAKERS["ads"] = keep
        ck("one broken service: the other 11 are made and the table says so", rc == 1 and "11 of 12" in out and "NOT MADE" in out and "Not ready yet" in open(tmp + "/broken/index.html").read())
        for over, say in BAD:
            rc, out, err = run({**BASE, **over}, tmp, "bad")
            ck(f"bad intake {list(over)[0]}: stops in plain words", rc == 2 and say in err and "Traceback" not in err and not os.path.exists(tmp + "/bad"), err[-200:])
        rc, _, err = run({**BASE, "sevices": []}, tmp, "typo", "--check")
        ck("a misspelled field gets a hint", any("Did you mean" in w for w in J.check({**BASE, "sevices": []})[1]))
        open(tmp + "/x.json", "w").write('{"name": "A"\n "trade": "b"}')
        with contextlib.redirect_stderr(io.StringIO()) as e:
            ck("broken JSON names the line", D.main([tmp + "/x.json"]) == 2 and "line 2" in e.getvalue(), e.getvalue())
        os.makedirs(tmp + "/mine/index.html")
        ck("never writes over somebody's own files", run(BASE, tmp, "mine")[0] == 2)
        real = {**BASE, "sample": False, "phone": "(301) 555-7788", "email": "office@samplecreekplumbing.com"}
        p = os.path.join(tmp, "real.json")
        json.dump(real, open(p, "w"))
        with contextlib.redirect_stderr(io.StringIO()) as e:
            ck("a real client is never written into the public project", D.main([p, "--out", os.path.join(ROOT, "tools", "web_public", "agency", "zz")]) == 2 and "public project" in e.getvalue(), e.getvalue())
    shutil.which = which
    specialists()
    from agency import build_site as B
    from agency.makers.web import recolor
    for k, th in B.THEMES.items():
        for c in ("#ffd000", "#0b5cad", "#000000", "#ffffff", "#c2410c", "#7fffd4"):
            p = recolor(th["palette"], c)
            ck(f"look {k} in {c} reads", all(K.contrast(p[a], p[b]) >= r for a, b, r in B.CONTRAST), str(p))
    print(f"\n{n - len(fails)}/{n} passed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
