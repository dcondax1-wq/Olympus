"""python3 -m unittest tests.test_core_studio   (EDITH: call log, website studio, form inbox; the client delivery test of the brief. Everybody here is invented)"""
import os, pathlib, re, subprocess, sys, tempfile, unittest, zipfile
from core import store, tools
from agency.os import calls, sections, studio
tools.load()
def run(tool, **a): return tools.call(tool, a, "edith")
def ok(tool, **a):
    r = run(tool, **a)
    if not r["ok"]: raise AssertionError((tool, r))
    return r
FORM = {"name": "Jordan Lee", "email": "jordan@example.com", "town": "Beaverton", "message": "The back yard floods every spring."}


class Base(unittest.TestCase):
    def setUp(self): os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp()
    def cedar(self): s = ok("studio_sample"); ok("change_decide", id=s["changes"][0], yes=True); return s
    def other(self): return store.find("site", scope="sample", client="lowgear-cycle-repair")[0]
    def approve(self, site, rev): a = run("site_approve", site=site, rev=rev); self.assertEqual("waiting", a["kind"]); tools.answer(a["approval"], True); return ok("site_approve", site=site, rev=rev)


class Delivery(Base):
    """the six steps: one call to one working website"""
    def test_1_and_2_call_brief_task_recap(self):
        s = ok("studio_sample"); r = ok("call_open", id=s["calls"][0]); c = r["call"]
        self.assertEqual(["People keep calling to ask where we work."], c["said"]); self.assertEqual({"areas": ["Portland", "Beaverton", "Lake Oswego"], "action": "Request a visit"}, c["facts"]); self.assertEqual("2026-12-30T10:00-08:00", c["promises"][0]["due"])
        for k, words in c["src"].items(): self.assertIn(words, c["note"], k)
        self.assertEqual((1, 1, 1), (len(r["tasks"]), len(r["drafts"]), len(r["changes"]))); self.assertEqual("2026-12-30T10:00-08:00", r["tasks"][0]["due"]); self.assertIn("Wednesday, December 30 at 10 AM, your time", r["drafts"][0]["text"])
        ok("studio_sample"); self.assertEqual((2, 1), (len(store.find("call", scope="sample")), len(ok("call_open", id=c["id"])["tasks"])))
        self.assertIn(r["tasks"][0]["id"], [x["id"] for x in ok("edith_today", scope="sample")["rows"]]); self.assertEqual([], ok("edith_today")["rows"])
        ok("call_correct", id=c["id"], facts={"areas": ["Portland", "Tigard"]}, next="Send the phone preview"); r = ok("call_open", id=c["id"]); self.assertEqual(c["note"], r["call"]["note"]); self.assertEqual(["Portland", "Tigard"], r["changes"][0]["facts"]["areas"]["now"]); self.assertIn("Tigard", r["drafts"][0]["text"]); self.assertIn("phone preview", r["tasks"][0]["title"])
        self.assertTrue(ok("call_save", note="an import with other words", start=c["start"], company="Cedar & Co.", scope="sample")["again"]); self.assertEqual(["Portland", "Tigard"], store.get(c["id"])["facts"]["areas"])
    def test_3_and_4_page_before_after_and_why(self):
        s = self.cedar(); site = s["site"]; v = ok("site_open", site=site)["versions"]; before, after = ok("site_html", site=site, rev=v[-1]["rev"])["html"], ok("site_html", site=site)["html"]
        self.assertNotIn("Beaverton", before); self.assertNotIn("<form", before); self.assertLess(after.index("In Portland, Beaverton and Lake Oswego"), after.index('id="areas"')); self.assertIn('href="#areas">Where we work', after); self.assertIn('href="#visit">Request a visit', after); self.assertIn("A garden that feels like home.", after)
        w = ok("site_why", site=site, section="areas")["because"][0]; self.assertEqual((s["calls"][0], "Maya Chen", "They work in Portland, Beaverton and Lake Oswego."), (w["call"], w["who"], w["quote"])); self.assertEqual([], ok("site_check", site=site)["faults"]); self.assertEqual([], re.findall(r'(?:src|href)="https?://', after))
    def test_5_changed_town_everywhere_but_not_in_what_was_approved(self):
        s = self.cedar(); site = s["site"]; ok("project_papers", client="cedar", scope="sample"); rev = ok("site_open", site=site)["page"]["rev"]; self.approve(site, rev); frozen = ok("site_html", site=site, approved=True)["html"]
        post = next(d for d in store.find("draft", scope="sample", client="cedar", step="campaign-1")); store.put("draft", {"status": "approved"}, id=post["id"], by="owner"); new = {"areas": ["Portland", "Tigard", "Lake Oswego"]}; hits = ok("facts_where", client="cedar", facts=new, scope="sample")["rows"]
        self.assertTrue({"top", "areas", "visit"} <= {h["id"].split("#")[-1] for h in hits if h["kind"] == "page"}); steps = {store.get(h["id"])["step"] for h in hits if h["kind"] == "draft"}; self.assertTrue({"proposal", "campaign-1", "campaign-2", "post-1", "recap"} <= steps, steps); self.assertNotIn("Tigard", str(store.find("draft", scope="sample")))
        skip = next(h["id"] for h in hits if h["kind"] == "draft" and store.get(h["id"])["step"] == "post-2"); ok("facts_change", client="cedar", facts=new, scope="sample", picks=[h["id"] for h in hits if h["can"] and h["id"] != skip])
        self.assertIn("Beaverton", store.get(post["id"])["text"]); self.assertEqual("approved", store.get(post["id"])["status"]); self.assertIn("Tigard", store.linked(post["id"], "replaces")[0]["text"]); self.assertIn("Beaverton", store.get(skip)["text"])
        self.assertEqual(frozen, ok("site_html", site=site, approved=True)["html"]); now = ok("site_html", site=site)["html"]; self.assertIn("Tigard", now); self.assertNotIn("Beaverton", now); self.assertIn("Beaverton", frozen)
        for d in store.find("draft", scope="sample", client="cedar", step="proposal"): self.assertIn("Portland, Tigard and Lake Oswego", d["text"])
    def test_6_one_form_is_one_request_and_all_comes_back_after_a_restart(self):
        s = self.cedar(); site = s["site"]; a = ok("inquiry_add", site=site, form="form-0001-abcd", fields=FORM)["inquiry"]; self.assertTrue(ok("inquiry_add", site=site, form="form-0001-abcd", fields=FORM)["inquiry"]["again"]); self.assertTrue(ok("inquiry_add", site=site, form="form-0002-abcd", fields=FORM)["inquiry"]["again"])
        self.assertEqual("Maya Chen", a["owner"]); t = ok("client_timeline", client="cedar", scope="sample")["rows"]; self.assertEqual(1, sum(x["kind"] == "inquiry" for x in t)); self.assertEqual({"task", "draft", "site"}, {r["kind"] for r in store.linked(a["id"])}); self.assertEqual([], store.find("inquiry", scope="real"))
        for bad in ({"name": "", "email": "a@b.co"}, {"name": "A", "email": "nope"}, {"name": "A"}): self.assertEqual("bad_input", run("inquiry_add", site=site, form="form-0003-abcd", fields=bad)["kind"], bad)
        code = f"import sys;sys.path.insert(0,{str(pathlib.Path(__file__).resolve().parents[1])!r})\nfrom core import store,tools;tools.load();r=tools.call('site_open',{{'client':'cedar','scope':'sample'}});c=tools.call('call_log',{{'q':'beaverton','scope':'sample'}});print(r['page']['rev'],len(c['rows']),len(store.find('inquiry',scope='sample')),len(store.find('task',scope='sample',client='cedar')))"
        self.assertEqual("2 1 1 2", subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env={**os.environ}).stdout.strip())


class Studio(Base):
    def test_edit_keeps_the_fact_and_going_back_loses_nothing(self):
        site = self.cedar()["site"]; ok("site_edit", site=site, path="top.line", value="All over Portland, Beaverton and Lake Oswego"); ok("facts_change", client="cedar", facts={"areas": ["Salem"]}, scope="sample"); self.assertIn("All over Salem", ok("site_html", site=site)["html"])
        n = len(ok("site_open", site=site)["versions"]); ok("site_back", site=site, rev=1); r = ok("site_open", site=site); self.assertEqual(n + 1, len(r["versions"])); self.assertNotIn("Salem", ok("site_html", site=site)["html"]); self.assertIn("All over Salem", ok("site_html", site=site, rev=n)["html"])
        ok("site_back", site=site, rev=n); ok("site_edit", site=site, path="top.head", value='<img src=x onerror=alert(1)> "Garden"'); self.assertNotIn("<img src=x", ok("site_html", site=site)["html"]); self.assertEqual("bad_input", run("site_edit", site=site, path="top.id.x", value="y")["kind"]); self.assertEqual("denied", run("site_move", site=site, section="top", way="off")["kind"])
    def test_two_clients_share_nothing(self):
        s = self.cedar(); ok("change_decide", id=s["changes"][1], yes=True); two = self.other(); a, b = ok("site_html", site=s["site"])["html"], ok("site_html", site=two["id"])["html"]
        for w in ("Lowgear", "218-555", "Flat tire", "Tuesday"): self.assertNotIn(w, a)
        for w in ("Cedar", "503-555", "Portland", "garden", "Maya"): self.assertNotIn(w, b)
        self.assertIn("$35", b); self.assertEqual([], ok("site_check", site=two["id"])["faults"]); self.assertIsNone(studio.picture(two["client"], "sample")("garden.webp")); self.assertEqual("bad_input", run("site_picture", site=two["id"], section="top", asset="garden.webp")["kind"]); self.assertEqual(set(), {x["id"] for x in ok("client_timeline", client="cedar", scope="sample")["rows"]} & {x["id"] for x in ok("client_timeline", client=two["client"], scope="sample")["rows"]})
    def test_a_client_opens_only_their_own_preview(self):
        s = self.cedar(); site = s["site"]; code = store.get(site)["code"]; self.assertEqual("denied", run("client_view", code=code)["kind"]); self.assertFalse(run("client_view", code="")["ok"]); self.assertNotIn("code", ok("site_open", site=site)["site"]); ok("site_share", site=site, rev=2); v = ok("client_view", code=code); self.assertEqual({"ok", "say", "title", "rev", "html", "approved", "comments"}, set(v)); self.assertNotIn("Lowgear", str(v))
        n = ok("client_comment", code=code, section="areas", text="Please make the towns smaller."); x = ok("client_comment", code=code, section="visit", text="Can you add an online shop?"); self.assertEqual(("", 2), (n["note"]["extra"], n["note"]["rev_of"])); self.assertEqual(("an online shop", 24), (x["note"]["extra"], x["note"]["hours"])); ok("client_comment", code=code, section="areas", text="Please make the towns smaller."); self.assertEqual((2, 1), (len(ok("site_open", site=site)["comments"]), store.find("project", scope="sample", client="cedar")[0]["rounds_used"]))
    def test_a_clients_copy_opens_on_its_own(self):
        r = ok("site_export", site=self.cedar()["site"]); z = zipfile.ZipFile(r["file"]); page = z.read("index.html").decode(); self.assertEqual([], re.findall(r'src="(?!data:)', page)); self.assertIn("garden.webp", z.read("pictures/RIGHTS.txt").decode()); self.assertNotIn("call_", z.read("words.json").decode() + page); self.assertIn("not connected", page)
    def test_a_roofers_page_calls_the_right_number(self):
        f = calls.company_for("Hillside Test Roofing", "sample", trade="roofing"); studio.facts_put(f["slug"], {"phone": "(555) 555-0188", "areas": ["Frederick", "Rockville"], "license": "License #000"}, "sample"); s = ok("site_new", client=f["slug"], scope="sample")["site"]; h = ok("site_html", site=s["id"])["html"]
        self.assertEqual(("roof", []), (s["style"], ok("site_check", site=s["id"])["faults"])); self.assertIn('href="tel:+15555550188">Call (555) 555-0188', h); self.assertIn("License #000", h); self.assertIn("<title>Hillside Test Roofing: roof, siding and gutters in Frederick</title>", h); self.assertIn("<option>Storm damage</option>", h); self.assertNotIn("Portland", h); i = ok("inquiry_add", site=s["id"], form="roof-0001", fields={**FORM, "part": "Roof"})["inquiry"]; self.assertEqual("Roof", i["more"]["part"])
    def test_pictures_need_words_and_rights(self):
        site = self.cedar()["site"]; raw = (sections.HERE / "art" / "flowers.webp").read_bytes()[:900]; import base64; d = base64.b64encode(raw).decode(); self.assertEqual("which", run("asset_add", client="cedar", name="a.webp", data=d, alt="", rights="", scope="sample")["kind"])      # it asks for them, nothing is saved
        self.assertEqual([], [a for a in store.find("asset", scope="sample", client="cedar") if a["key"] == "a.webp"]); self.assertEqual("bad_input", run("asset_add", client="cedar", name="x.png", data=base64.b64encode(b"<svg onload=1>").decode(), alt="a", rights="b", scope="sample")["kind"])
        a = ok("asset_add", client="cedar", name="../../My yard.PNG", data=d, alt="The yard", rights="Theirs", scope="sample")["asset"]; self.assertEqual("my-yard.webp", a["key"]); ok("site_picture", site=site, section="work", asset="my-yard.webp"); self.assertEqual("work", next(x for x in ok("asset_list", client="cedar", scope="sample")["rows"] if x["key"] == "my-yard.webp")["used"][0]["section"])
    def test_our_own_page_takes_a_check_request_and_a_prospect_page_is_marked(self):
        ok("studio_sample"); own = store.find("site", scope="sample", client="agency")[0]; h = ok("site_html", site=own["id"])["html"]; self.assertIn("[Agency name]", h); self.assertIn("a concept, not a client", h); i = ok("inquiry_add", site=own["id"], form="audit-0001", fields={"name": "Sam Ortiz", "email": "sam@example.com", "url": "example.com", "business": "Bakery", "goal": "Bring more calls", "prefer": "Email"})["inquiry"]; self.assertEqual("Bakery", i["more"]["business"]); self.assertEqual(1, len(store.find("inquiry", scope="sample", client="agency")))
        store.put("company", {"name": "Invented Fern Co", "slug": "fern", "trade": "florist", "stage": "prospect"}, key="fern.example"); s = ok("site_new", client="fern"); self.assertIn("Draft made for Invented Fern Co, not their official site", ok("site_html", site=s["site"]["id"])["html"]); self.assertIn('content="noindex"', ok("site_html", site=s["site"]["id"])["html"]); i = ok("inquiry_add", site=s["site"]["id"], form="form-0009-abcd", fields=FORM)["inquiry"]; self.assertEqual("test", i["scope"])


class Calls(Base):
    def test_shared_number_and_unknown_caller_are_the_owners_choice(self):
        a, b = (calls.company_for(n, "real", phone="555-555-0100", slug=n.lower()) for n in ("Oakline", "Birchway")); self.assertNotEqual(a["id"], b["id"])
        x, y = (store.put("contact", {"name": n, "email": e, "phone": "(555) 555-0100", "company": c["id"], "stop": ""}, key=e) for n, e, c in (("Ana Poe", "ana@oak.example", a), ("Ben Roe", "ben@birch.example", b)))
        r = ok("call_save", note="Wants a price by Friday at 3 PM.", start="2026-12-29T09:00-05:00", tz="America/New_York", phone="555 555 0100"); c = r["call"]; self.assertEqual(("", 2), (c["company"], len(c["maybe"]))); self.assertTrue(c["open"][0].startswith("Who was this?")); self.assertEqual("2027-01-01T15:00-05:00", c["due"])
        r = ok("call_correct", id=c["id"], contact=y["id"]); self.assertEqual((b["id"], "birchway"), (r["call"]["company"], r["call"]["client"])); self.assertEqual(1, len(ok("call_log")["rows"])); self.assertEqual("Ana Poe", ok("contact_match", phone="5555550100", person="ana poe")["contact"]["name"]); self.assertIsNone(ok("contact_match", phone="555-555-0177")["contact"]); self.assertEqual(1, len(ok("contact_match", phone="555-555-0177", person="Ana Poe")["maybe"]))
    def test_time_in_the_callers_zone(self):
        for start, tz, words, want in (("2026-12-29T23:30-05:00", "America/Los_Angeles", "tomorrow at 10 AM", "2026-12-30T10:00-08:00"), ("2026-12-30T02:00-05:00", "America/Los_Angeles", "tomorrow at 10 AM", "2026-12-30T10:00-08:00"), ("2026-03-07T12:00-08:00", "America/Los_Angeles", "tomorrow at 9:30 am", "2026-03-08T09:30-07:00"), ("2026-12-29T10:00-06:00", "No/Such", "Tuesday at 12 pm", "2027-01-05T12:00-06:00")): self.assertEqual((want, True), calls.due_in(words, calls.moment(start), tz), words)
        self.assertEqual(("2026-12-30T17:00-08:00", False), calls.due_in("tomorrow", calls.moment("2026-12-29T10:00-08:00"), "America/Los_Angeles")); self.assertIn("What time", ok("call_read", note="We will send the quote tomorrow.", start="2026-12-29T10:00-08:00")["read"]["open"][0])
    def test_search_filters_missed_and_questions(self):
        ok("studio_sample"); s = {"scope": "sample"}; L = lambda **k: len(ok("call_log", **s, **k)["rows"]); self.assertEqual((1, 1, 1, 1, 0), (L(q="beaverton"), L(q="maya tuesday"), L(q="phone preview") or L(q="mobile preview"), L(q="lowgear estimate"), L(q="zebra")))
        ok("call_save", note="No message.", start="2026-12-29T16:00-08:00", way="missed", company="Cedar & Co.", **s); self.assertEqual(1, L(only="missed")); self.assertTrue(any(x["say"].startswith("Call back") for x in ok("edith_today", **s)["rows"])); ok("call_save", note="Rang back. All good.", start="2026-12-29T17:00-08:00", way="out", company="Cedar & Co.", outcome="support", **s); self.assertEqual(0, L(only="missed"))
        q = ok("call_questions", **s)["rows"]; self.assertEqual("Where do you work?", next(x for x in q if x["times"] and "work" in x["question"])["question"]); b = ok("call_prep", company=store.find("company", scope="sample", slug="cedar")[0]["id"]); self.assertEqual(1500, b["quote"]["price"]); self.assertTrue(1 <= len(b["ask"]) <= 3)
    def test_merge_shows_first_and_opt_out_survives(self):
        a, b = store.put("contact", {"name": "Ana Poe", "email": "a@x.example", "phone": "", "stop": ""}, key="a"), store.put("contact", {"name": "A. Poe", "email": "", "phone": "555-555-0101", "stop": "asked us to stop"}, key="b"); r = ok("contact_merge", keep=a["id"], other=b["id"]); self.assertFalse(r["done"]); self.assertEqual(["Ana Poe", "A. Poe"], r["clash"]["name"]); self.assertFalse(store.get(b["id"])["gone"]); ok("contact_merge", keep=a["id"], other=b["id"], go=True); self.assertEqual(("555-555-0101", "asked us to stop"), (store.get(a["id"])["phone"], store.get(a["id"])["stop"])); self.assertTrue(store.get(b["id"])["gone"])
        s = ok("studio_sample"); p = [store.find("company", scope="sample", slug=k)[0]["id"] for k in ("cedar", "lowgear-cycle-repair")]; self.assertEqual("denied", run("contact_merge", keep=p[0], other=p[1], go=True)["kind"])
    def test_sample_money_is_never_real_and_stop_stops(self):
        ok("studio_sample"); ok("project_papers", client="cedar", scope="sample"); ok("project_papers", client="cedar", scope="sample"); self.assertEqual((0, 0), (studio.money("real")["quoted"], studio.money("real")["draft"])); self.assertEqual((1500, 750, 0), tuple(studio.money("sample")[k] for k in ("quoted", "draft", "collected"))); self.assertEqual(1, len(store.find("invoice", scope="sample")))
        store.meta("stop", True); self.assertEqual("stopped", run("call_save", note="x")["kind"]); self.assertEqual([], [c for c in store.find("call") if c["note"] == "x"])
    def test_a_contact_without_a_name_breaks_nothing(self):
        f = calls.company_for("Fern", "real", phone="555-555-0123"); store.put("contact", {"email": "hi@fern.example", "phone": "555-555-0123", "company": f["id"]}, key="hi@fern.example"); store.put("draft", {"lead": "", "step": "first", "to": "hi@fern.example", "subject": "Hello", "text": "Hi", "status": "ready"}, key="x:first")
        self.assertEqual(["Read the email to hi@fern.example"], [r["say"] for r in ok("edith_today")["rows"]]); c = ok("call_save", note="Wants a price.", phone="555-555-0123")["call"]; self.assertEqual(f["id"], c["company"]); ok("call_open", id=c["id"]); ok("call_prep", company=f["id"]); ok("call_log", q="fern"); ok("contact_match", person="Ana")
    def test_words_reach_the_tools(self):
        for words, name in (("log a call: Maya wants a preview tomorrow at 10 AM", "call_save"), ("show me calls from cedar", "call_log"), ("what do people keep asking", "call_questions"), ("load the sample clients", "studio_sample")): self.assertEqual(name, (tools.match(words) or [""])[0], words)


if __name__ == "__main__": unittest.main()
