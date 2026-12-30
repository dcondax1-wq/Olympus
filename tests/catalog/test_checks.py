"""J569-J584: checks on what somebody else wrote, on invented pages, logs, changes and tables. No page is really read: `pages` hands in what each address answers."""
import datetime as dt, os, subprocess, time
from unittest import mock
from core import store, tools_checks as Q, tools_code as K, web
from core.tools import Refused
from tests.catalog.kit import Case, run, say
P = store.put; T = dt.date.today(); D = lambda n: (T + dt.timedelta(n)).isoformat()
def html(title, body, pub="", site=""): return f"<html><head><title>{title}</title>" + (f'<meta property="article:published_time" content="{pub}">' if pub else "") + (f'<meta property="og:site_name" content="{site}">' if site else "") + f"</head><body>{body}</body></html>"
COPY = "Most owners never answer a cold call. In the towns we looked at, 8% of owners answered cold calls in the morning. The rest let it ring and call back later or not at all."


class Checks(Case):
    def ask(self, text, *words): return self.ok(say(text), *words)
    def pages(self, d):
        self.hits = []
        def get(u, wait=20):
            self.hits.append(u); v = d.get(u)
            if isinstance(v, list): v = v.pop(0) if len(v) > 1 else v[0]
            if v is None: raise Refused(f"{web.host(u)} did not answer.", "no_connection")
            return {"url": u, "status": v if isinstance(v, int) else 200, "type": "text/html", "body": b"" if isinstance(v, int) else v.encode(), "modified": "", "at": time.time()}
        p = mock.patch.object(web, "get", get); p.start(); self.addCleanup(p.stop); return d
    def src(self, title, text="", published=None, **k): return P("source", {"title": title, "url": f"https://{title.split()[0].lower()}.example/a", "publisher": title.split()[0], "published": D(-20) if published is None else published, "retrieved": D(-1), "access": "public", "copy": True, "text": text, **k}, key=title)
    def put(self, name, text): f = self.w["folder"] / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text); store.meta("folders", list({*(store.meta("folders") or []), str(self.w["folder"])})); return f

    # J569
    def test_J569_normal(self):
        self.src("Alpha report", COPY); self.src("Beta study", "We called 400 roofers. 8% of the owners answered cold calls."); self.src("Gamma note", "Cold calls are answered by 40% of the owners, says a phone company.")
        r = self.ask("What do these articles say about owners answering cold calls.", "They contradict each other", "2 different answers from 3 independent sources", "Alpha report", "8% of", "40% of the owners"); self.assertEqual([2, 1], [len(g["who"]) for g in r["groups"]])
        self.src("Gamma note", "Cold calls are answered by 8% of the owners."); self.ask("Do these articles agree that owners answer cold calls.", "All 3 agree")
    def test_J569_edge(self):
        a = self.src("Alpha report", COPY, D(-40)); c = self.src("Copy Times", "Reprint. " + COPY, D(-3)); self.src("Gamma note", "Cold calls are answered by 40% of the owners.")
        r = self.ask("What do these articles say about owners answering cold calls.", "from 2 independent sources", "Copy Times is the text of Alpha report again, so together they count once"); self.assertEqual({a["id"]: [c["id"]]}, r["copies"]); self.assertEqual(2, r["independent"])

    # J570
    def test_J570_normal(self):
        self.pages({"https://acme.example/a": html("Call study", "<p>We asked 400 owners.</p><p>In the morning 8% of the owners answered a cold call.</p>")})
        r = self.ask('Check the quote "8% of the owners answered a cold call" from acme.example/a', "Yes, word for word in Call study, acme.example"); self.assertEqual("word for word", r["state"])
        self.assertEqual("other number", self.ask("Does acme.example/a say that 30% of the owners answered a cold call", "does not say 30%", "8% of the owners")["state"]); r = self.ask("Does acme.example/a say that owners prefer letters with a stamp", "does not say it", "the citation does not hold"); self.assertEqual("gap", r["state"])
    def test_J570_edge(self):
        self.src("Acme study", "In the morning 8% of the owners answered a cold call."); self.pages({"https://acme.example/a": 404}); r = self.ask('Check the quote "8% of the owners answered a cold call" from acme.example/a', "I could not check it", "error (404)", "The claim stays unverified", "what it said then, not what it says today"); self.assertEqual("unverified", r["state"])
        self.pages({}); self.ask('Check the quote "8% of the owners answered a cold call" from other.example/a', "other.example did not answer", "stays unverified")

    # J571
    PRICE = "<nav>Menu</nav><h2>Basic</h2><p>Basic plan costs $20 a month.</p><p>Cancel at any time.</p>"
    def test_J571_normal(self):
        self.pages({"https://acme.example/pricing": [html("Acme prices", self.PRICE), html("Acme prices", self.PRICE.replace("$20", "$25").replace("Cancel at any time.", "You must cancel 30 days before."))]}); self.ask("Watch https://acme.example/pricing", "Acme prices", "twice a day")
        r = self.ask("Check the watched pages now", "Acme prices changed, seen", f"{T:%B} {T.day}" if False else str(T.day), "$25", "$20"); self.assertEqual(D(0), store.find("page", type="watched")[0]["changed"]); self.assertEqual(1, len(r["news"]))
    def test_J571_edge(self):
        self.pages({"https://acme.example/pricing": [html("Acme prices", self.PRICE), html("Acme prices", '<div class="new"><table><tr><td>Cancel at any time.</td></tr></table></div><section><h2>Basic</h2><ul><li>Basic plan costs $20 a month.</li></ul></section><footer>New look</footer>')]}); self.ask("Watch https://acme.example/pricing")
        self.assertEqual([], self.ask("Check the watched pages now", "Nothing that matters changed")["news"]); self.assertFalse(store.find("page", type="watched")[0].get("changed"))

    # J572
    HOME = html("Acme Garden | Gardens in Salem", '<h1>Acme Garden</h1><p>We plan and build gardens.</p><h2>Garden design</h2><p>Plans on paper.</p><h2>Contact us</h2><a href="/services">Our services</a>', site="Acme Garden"); SERV = html("Services", "<h2>Stone walls</h2><p>From $900 per page</p><h2>Lawn care</h2><p>Every week.</p>", site="Acme Garden")
    def test_J572_normal(self):
        self.pages({"https://acme.example": self.HOME, "https://acme.example/services": self.SERV}); r = self.ask("Research the company Acme Garden at acme.example", "Acme Garden, acme.example", "It offers Garden design, Stone walls and Lawn care", "from its home page and our services", "Stone walls From $900"); self.assertTrue(r["same"])
        self.assertIn("https://acme.example/services", r["text"]); self.assertEqual("company", store.get(r["brief"])["type"]); self.assertNotIn("Contact", str(r["offers"]))
    def test_J572_edge(self):
        P("company", {"name": "Acme Garden", "title": "Acme Garden"}, key="acme"); self.pages({"https://acmegardens.example": html("Acme Garden Supply Ohio", "<h1>Acme Garden Supply Ohio</h1><h2>Shovels</h2><p>All sizes.</p>", site="Acme Garden Supply Ohio")})
        r = self.ask("Research the company Acme Garden at acmegardens.example", "Careful, this site belongs to Acme Garden Supply Ohio, not to Acme Garden", "do not treat them as one company", "a different company with a similar name", "Not on the 1 page I read: prices"); self.assertFalse(r["same"]); self.assertEqual("Company: Acme Garden Supply Ohio", store.get(r["brief"])["title"])

    # J573
    def opp(self, title, **k): return P("opportunity", {"title": title, "status": "open", "posted": D(-2), "deadline": "", "pay": "", "payer": "", "link": "https://jobs.example/1", "text": title, "checked": D(0), **k}, key=title)
    def test_J573_normal(self):
        self.opp("Website for a dental office in Ohio", pay="$1,200 fixed", deadline=D(9), payer="Lund Dental"); self.opp("Logo for a bakery", pay="$80"); self.opp("Website for a farm in Texas", pay="$700"); r = self.ask("Find current buyer requests for websites in Ohio", "1 open request for websites in Ohio", "Website for a dental office", "$1,200 fixed", "until", "1 more without a word about Ohio")
        self.assertEqual(D(-2), r["items"][0]["day"]); self.assertEqual(1, len(r["elsewhere"]))
    def test_J573_edge(self):
        x = self.opp("Website for a school", pay="$900", deadline=D(-1)); y = self.opp("Website for a gym", pay="$500", status="closed"); r = self.ask("Find current buyer requests for websites", "No open request for websites", "Left out, expired", "Website for a school (until", "Website for a gym (closed)"); self.assertEqual({x["id"], y["id"]}, set(r["expired"])); self.assertEqual([], r["items"])

    # J574
    def test_J574_normal(self):
        self.pages({f"https://{n}.example": html(n.title(), f"<h2>Starter</h2><p>${p} for 3 pages</p><h2>Business</h2><p>${p * 2} with a booking form</p>", site=n.title() + " Web") for n, p in (("ash", 400), ("birch", 550), ("cedar", 700))}); r = self.ask("Compare the packages and prices of ash.example, birch.example and cedar.example", "Ash Web: Starter $400; Business $800", "Cedar Web: Starter $700; Business $1400")
        self.assertEqual([2, 2, 2], [len(s["packages"]) for s in r["sites"]]); self.assertIn("| [Birch Web](https://birch.example) | Business | $1100 | with a booking form |", store.get(r["brief"])["text"])
    def test_J574_edge(self):
        self.pages({"https://ash.example": html("Ash", "<h2>Starter</h2><p>$400 for 3 pages</p>"), "https://birch.example": html("Birch", "<h2>Studio</h2><p>Everything you need. Price on request.</p>")}); r = self.ask("Compare the packages of ash.example and birch.example", "Birch: Studio price on request", "I do not guess"); self.assertEqual(["Studio at Birch"], r["on_request"]); self.assertEqual("", r["sites"][1]["packages"][0]["price"])

    # J575
    LOG = "> build\nnpm WARN deprecated left@1.0.0\nError: Cannot find module './config'\n    at load (/app/src/start.js:12:9)\n    at next (/app/node_modules/x/index.js:3:1)\nTypeError: Cannot read properties of undefined (reading 'name')\n    at run (/app/src/start.js:40:5)\nnpm ERR! exit 1\n"
    def test_J575_normal(self):
        self.put("Garden site/build.log", self.LOG); r = self.ask("Why did this build fail", "2 possible causes, the likeliest first", "1. The file ./config is not where the code looks for it", "To prove it: look if ./config exists", "2. TypeError", "It stopped in start.js line 12"); self.assertTrue(r["complete"]); self.assertEqual("build.log", r["log"]); self.assertIn("Cannot find module", r["causes"][0]["line"])
        self.ask("Investigate this error: No module named 'requests'", "The package requests is not installed")
    def test_J575_edge(self):
        self.put("Garden site/build.log", 'Traceback (most recent call last):\n  File "/app/run.py", line 8, in <module>\n    main()\n  File "/app/run.py", line 5, in main\n'); r = self.ask("Why did this build fail", "The trace is cut off, so the error itself is missing", "a guess, not a cause", "It stopped in run.py line 5", "from the first line to the last"); self.assertFalse(r["complete"]); self.assertEqual([], r["causes"])

    # J576
    APP = "def score(lead):\n    if not lead:\n        raise ValueError('no lead')\n    return 2 * bool(lead.get('phone'))\n\n\ndef greet(name):\n    return 'Hi ' + name\n"
    def repo(self):
        g = self.w["folder"] / "Garden site"; self.put("Garden site/app.py", self.APP); self.put("Garden site/page.py", "from app import score, greet\nprint(greet('Maya'), score({}))\n"); self.put("Garden site/tests/test_app.py", "from app import score\n\ndef test_score():\n    assert score({'phone': 1}) == 2\n")
        [subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@x.example", *c], cwd=g, check=True, capture_output=True) for c in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "start"])]; return g
    NEW = "def score(lead):\n    return 2 * bool(lead.get('phone'))\n\n\ndef label(lead):\n    return lead['name']\n"
    def test_J576_normal(self):
        self.repo(); self.put("Garden site/app.py", self.NEW); r = self.ask("Review this code change against: a label for each lead; an export button", "1 file written by hand", "a check was taken out: \"if not lead:\"", "greet is gone but page.py:2 still calls it", "No test touches label in app.py", "Asked for, but not in the change: an export button"); self.assertEqual(["an export button"], r["missing"])
        self.assertIn("raise ValueError", self.APP); self.assertEqual(self.NEW, (self.w["folder"] / "Garden site/app.py").read_text())
    def test_J576_edge(self):
        self.repo(); lock = "Garden site/package-lock.json"; self.put(lock, "{}\n"); subprocess.run(["git", "add", "-A"], cwd=self.w["folder"] / "Garden site"); self.put(lock, "\n".join(f'"p{i}": "1.0.{i}"' for i in range(3000))); self.put("Garden site/app.py", self.NEW)
        r = self.ask("Review this code change", "package-lock.json is generated (3,0", "so I judged only the rest", "greet is gone"); self.assertEqual(["package-lock.json"], r["generated"]); self.assertLess(r["lines"], 20)

    # J577
    def test_J577_normal(self):
        self.src("Alpha report", "We asked 900 owners. 30% of the owners answer a cold call."); self.src("Beta study", "Survey of 500 firms. Only 8% of owners answer a cold call."); r = self.ask("Test this assumption: 30% of owners answer a cold call", "is wrong if", "half of it or less (15%)", "Against it already: Beta study", "For it: Alpha report", "the evidence is mixed"); self.assertTrue(r["enough"]); self.assertGreaterEqual(len(r["conditions"]), 2); self.assertEqual(1400, r["seen"])
        self.assertIn("one single clear counterexample", self.ask("What would disprove that all owners answer a cold call")["say"])
    def test_J577_edge(self):
        self.src("Alpha report", "We asked 12 owners. 30% of the owners answer a cold call."); r = self.ask("Test this assumption: 30% of owners answer a cold call", "Not enough to judge yet: 1 independent source and 12 observations", "would be a fair start"); self.assertFalse(r["enough"]); self.assertGreater(r["need"], 100)

    # J578
    CSV = "Order ID,Customer,Date,Total\n1,Garden & Stone,2026-09-03,500\n2,Lund Dental,2026-10-05,550\n3,Garden & Stone,2026-11-09,400\n4,Oak Farm,2026-11-20,200\n"
    def chart(self, text=None): self.ok(run("table_import", text=text or self.CSV, title="Sales")); self.ask("Show the money by month")
    def test_J578_normal(self):
        self.chart(); r = self.ask("Explain this chart", "Money by month, from Sales", "2026-09 $500 (1 row)", "2026-11 $600 (2 rows)", "Highest is 2026-11, lowest 2026-09", "it went up by $100 (20%)", "the biggest step is"); self.assertEqual([500, 550, 600], [b["sum"] for b in r["bars"]]); self.assertNotIn("Careful", r["say"])
    def test_J578_edge(self):
        self.chart(); r = self.ask("Explain this chart where the axis starts at 450", "its axis starts at $450, not at zero", "2026-11 looks 3.0 times as high as 2026-09; really it is 1.2 times"); self.assertEqual((3.0, 1.2), (r["looks"], r["really"])); self.ask("Explain this chart where the axis starts at 500", "2026-09 seems to be nothing; really it is $500")

    # J579
    def test_J579_normal(self):
        self.ok(run("table_import", title="Export", text="Order ID,Customer,Date,Total\n1,Garden & Stone,2026-08-03,500\n2,Lund Dental,2026-09-05,300\n2,Lund Dental,2026-09-05,300\n3,Oak Farm,2026-11-20,\n")); r = self.ask("Audit this export", "4 rows", "Without a single row: October", "1 row there twice: rows 3 and 4, Lund Dental, $300", "Counted once, the total is $800 instead of $1,100", "Empty cells: Total in rows 5", "Nothing was changed"); self.assertEqual([[3, 4]], r["doubles"]); self.assertEqual(["2026-10"], r["empty_months"])
    def test_J579_edge(self):
        self.ok(run("table_import", title="Export", text="Order ID,Customer,Date,Total\n" + "".join(f"{i},Lund Dental,2026-{8 + i:02d}-05,300\n" for i in range(4)) + "9,Oak Farm,2026-09-01,80\n10,Oak Farm,2026-09-01,80\n")); r = self.ask("Audit this export", "No row is there twice", "Lund Dental paid $300 4 times on different days, each with its own number: a repeated payment, not a double", "Oak Farm paid $80 2 times on one day with different numbers: look at it"); self.assertEqual(([], r["total"]), (r["doubles"], r["clean_total"]))

    # J580
    NOTES = '<h2>Version 5.2, December 3, 2026</h2><ul><li>Fixed a typo.</li><li>Breaking: the old export command was removed.</li><li>Security: a hole in the upload was closed.</li></ul><h2>Version 5.1 (2026-10-01)</h2><p>Added dark mode.</p>'
    def test_J580_normal(self):
        self.pages({"https://acme.example/changelog": html("Acme release notes", self.NOTES)}); r = self.ask("What is new in the release notes at acme.example/changelog", "Acme release notes", "Version 5.2", "Security: a hole in the upload was closed", "the old export command was removed", "Version 5.1"); self.assertEqual(["2026-12-03", "2026-10-01"], [e["day"] for e in r["releases"]]); self.assertTrue(r["releases"][0]["changes"][0].startswith("Security"))
    def test_J580_edge(self):
        self.pages({"https://acme.example/changelog": html("Acme release notes", "<h2>Version 6.0 beta, December 20, 2026</h2><p>New engine, now twice as fast.</p>" + self.NOTES)}); r = self.ask("Summarize the release notes at acme.example/changelog", "Not released, only announced as a preview: Version 6.0 beta", "Do not plan on it yet"); self.assertEqual(1, len(r["previews"])); self.assertNotIn("twice as fast", r["say"]); self.assertEqual(2, len(r["releases"]))

    # J581
    def test_J581_normal(self):
        self.pages({"https://blog.example/a": html("Blog post", '<p>As <a href="https://news.example/b">Phone News</a> writes, 30% of owners call back.</p>'), "https://news.example/b": html("Phone News", '<p>30% of owners call back, says the <a href="https://lab.example/study">Lab study</a>.</p>'), "https://lab.example/study": html("Lab study on calls", "<p>We asked 900 owners by phone in March.</p><p>30% of the owners call back within a day.</p>", pub="2026-04-02")})
        r = self.ask("Find the original source of the 30% owners call back in blog.example/a", "The first source is Lab study on calls (lab.example)", "We asked 900 owners", "Blog post (blog.example) to Phone News (news.example) to Lab study"); self.assertEqual(("found", 3), (r["state"], len(r["way"]))); self.assertEqual("2026-04-02", r["original"]["published"])
    def test_J581_edge(self):
        self.pages({"https://blog.example/a": html("Blog post", '<p>As <a href="https://news.example/b">Phone News</a> writes, 30% of owners call back.</p>'), "https://news.example/b": html("Phone News", '<p>30% of owners call back, says the <a href="https://www.blog.example/a/">Blog post</a>.</p>')}); r = self.ask("Find the original source of the 30% owners call back in blog.example/a", "quote each other in a circle", "unproven"); self.assertEqual(("circle", None), (r["state"], r["original"])); self.assertEqual(2, len(self.hits))

    # J582
    def opt(self, name, price, f=(), **k): return P("option", {"title": name, "price": price, "per": "month", "features": {x: True for x in f}, "url": f"https://{name.lower()}.example/pricing", "tiers": [], "checked": D(-9), **k}, key=name.lower())
    def test_J582_normal(self):
        [self.opt(n, p, f) for n, p, f in (("Acme", 30, ("booking", "export")), ("Bolt", 20, ("booking", "export")), ("Core", 10, ("booking",)), ("Dyno", 90, ("booking", "export")))]; self.pages({f"https://{n}.example/pricing": html(n, f"<h2>Plan</h2><p>${p} per month</p>") for n, p in (("acme", 30), ("bolt", 20), ("core", 10), ("dyno", 90))})
        r = self.ask("Compare software with booking and export under $50 a month", "Bolt fits best", "1. Bolt, $20.00 a month, checked today on bolt.example", "2. Acme", "Core, no export", "Dyno, $90.00 a month is over $50"); self.assertEqual(["Bolt", "Acme"], [x["title"] for x in r["items"]])
    def test_J582_edge(self):
        self.opt("Acme", 30, ("booking",)); self.opt("Bolt", 20, ("booking",)); self.pages({"https://acme.example/pricing": html("Acme", "<p>$30 per month</p>"), "https://bolt.example/pricing": html("Bolt", "<h2>Plan</h2><p>£20 per month. Prices for the United Kingdom.</p>")}); r = self.ask("Compare software with booking under $50 a month", "Acme fits best", "Not in the ranking: Bolt, the page shows the price for the United Kingdom, not for the United States"); self.assertEqual(["Acme"], [x["title"] for x in r["items"]])

    # J583
    def test_J583_normal(self):
        a = self.src("Alpha report", "Call back rates.", D(-500)); b = self.src("Beta study", "Fresh.", D(-20)); c = self.src("Core prices", "Plans cost $20.", D(-200)); self.src("Dyno page", "Text.", D(-30), review=D(-1)); run("finding_note", text="Owners call back", sources_=[a["id"]]); r = self.ask("Which claims are outdated", "3 of 4 sources outdated", "Alpha report, it is 16 months old", "Core prices, it is 7 months old and speaks of prices", "you wanted to look again", 'stands only on those: "Owners call back"'); self.assertNotIn(b["id"], r["old"]); self.assertIn(c["id"], r["old"])
    def test_J583_edge(self): a = self.src("Alpha report", "Text.", ""); self.src("Beta study", "Fresh.", D(-20)); r = self.ask("Which claims are outdated", "Without a date: Alpha report", "unknown, not fresh"); self.assertEqual(([], [a["id"]]), (r["old"], r["undated"]))

    # J584
    def test_J584_normal(self):
        self.src("Beta study", "Heat pumps were measured in 40 homes. We measured them for a year.", D(-20), words=4600); a = self.src("Alpha guide to heat pumps", "Heat pumps move heat instead of making it.", D(-300), words=2300); self.src("Core news", "Heat pumps are sold more this year.", D(-2), words=6900); self.src("Dyno page", "About roofs."); r = self.ask("Make a reading list on heat pumps for 45 minutes", "2 texts for 30 of your 45 minutes", "1. Alpha guide to heat pumps, 10 minutes: Heat pumps move heat", "2. Beta study, 20 minutes", "Did not fit: Core news (30 minutes)"); self.assertEqual(a["id"], r["order"][0]); self.assertIn("Alpha guide", store.get(r["brief"])["text"])
    def test_J584_edge(self):
        a = self.src("Alpha guide to heat pumps", "Heat pumps move heat instead of making it.", words=230); b = self.src("Beta daily on heat pumps", "", access="subscribers", copy=False, words=60); r = self.ask("Make a reading list on heat pumps for half an hour", "1 text for 1 of your 30 minutes", "Only for subscribers", "Beta daily on heat pumps"); self.assertEqual(([a["id"]], [b["id"]]), (r["order"], r["paid"])); self.assertIn("not read, so no summary", r["text"])
