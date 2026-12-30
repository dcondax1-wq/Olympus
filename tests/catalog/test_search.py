"""J101-J120: one search over everything he may see: the right passage first, with its day and its place, and what is not in it."""
import datetime as dt, hashlib, json, os, pathlib, struct, time, unittest, zlib
from unittest import mock
from tests.catalog.kit import Case, NOW, get, run, say
from core import context, missions, search as S, store, tools, tools_memory


def P(kind, key=None, **d): c = d.pop("client", ""); s = d.pop("source", ""); return store.put(kind, d, key=key, client=c, source=s)
def png(p, rgb):
    """a small picture of one colour"""
    c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d)); raw = b"".join(b"\0" + bytes(rgb) * 40 for _ in range(40)); p.write_bytes(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", 40, 40, 8, 2, 0, 0, 0)) + c(b"IDAT", zlib.compress(raw)) + c(b"IEND", b""))
def pdf(p, text):
    b = zlib.compress(f"BT /F1 12 Tf 72 700 Td ({text}) Tj ET".encode()) if text else b"\xff\xd8picture"; p.write_bytes(b"%PDF-1.4\n1 0 obj<</Type/Page>>endobj\n2 0 obj<</Length " + str(len(b)).encode() + (b"/Filter/FlateDecode" if text else b"/Subtype/Image/Filter/DCTDecode") + b">>stream\n" + b + b"\nendstream endobj\n%%EOF")


class Search(Case):
    def setUp(self): super().setUp(); self.g = self.w["folder"] / "Garden site"; store.meta("folders", [str(self.w["folder"])])
    def file(self, name, text="", at=None, sub=""):
        p = (self.g if not sub else self.w["folder"] / sub) / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding="utf-8"); os.utime(p, (at, at)) if at else None; return p
    def read(self): S.index(True)
    def go(self): store.meta("project_now", self.w["project"]["id"])
    def titles(self, r): return [x["title"] for x in r["items"]]

    def test_J101_normal(self):
        P("contact", name="Ed Cedar", company="Cedar and Co", client="cedar"); P("call", title="Call with Ed", text="Cedar and Co want a new shop page.", client="cedar"); P("task", title="Write to Cedar and Co", status="open", client="cedar"); self.file("Cedar and Co brief.md", "Cedar and Co sell benches.", sub="Cedar"); self.file("other.md", "Cedar wood is a tree.", sub="Closed"); store.meta("folders", [str(self.w["folder"] / "Cedar")]); self.read()
        r = self.ok(say("Find everything about Cedar and Co."), "calls", "files", "people", "tasks"); self.assertEqual({"people", "calls", "tasks", "files"}, set(r["groups"])); self.assertNotIn("other.md", self.titles(r), "a folder he did not approve")
    def test_J101_edge(self): self.file("Cedar and Co plan.md", "Cedar and Co sell benches."); self.file("Cedar and Co plan copy.md", "Cedar and Co sell benches.", sub="Backup"); self.read(); r = self.ok(say("Find everything about Cedar and Co."), "1 more copy"); F = [x for x in r["items"] if x["kind"] == "file"]; self.assertEqual(1, len(F)); self.assertEqual(1, len(F[0]["copies"]))

    def test_J102_normal(self):
        self.file("revisions.txt", "A list of file names."); self.file("Terms.md", "Hello.\nWe agreed on two revisions, each within a week.\nBye."); self.read(); r = self.ok(say("Find the document where we agreed on revisions.")); h = r["items"][0]; self.assertEqual("Terms.md", h["title"]); self.assertIn("agreed on two revisions", h["text"]); self.assertEqual(2, h["line"])
    def test_J102_edge(self): self.file("Agreement signed.md", "We agreed on two revisions."); self.file("Agreement draft.md", "We agreed on five revisions."); self.read(); r = self.ok(say("Find the document where we agreed on revisions."), "A draft says something else", "five revisions"); self.assertEqual("Agreement signed.md", r["items"][0]["title"]); self.assertTrue(r["items"][0]["signed"]); self.assertTrue(next(x for x in r["items"] if "draft" in x["title"])["draft"])

    def note(self, title, day):
        n = P("note", title=title, text="x"); t = dt.datetime.combine(day, dt.time(11)).timestamp()
        with store.db() as c: c.execute("UPDATE records SET made=?, at=? WHERE id=?", (t, t, n["id"]))
        return n
    def tuesday(self): t = dt.date.today(); return t - dt.timedelta(days=(t.weekday() - 1) % 7 or 7)
    def test_J103_normal(self): d = self.tuesday(); a = self.note("On Tuesday", d); self.note("On Monday", d - dt.timedelta(1)); self.note("A week earlier", d - dt.timedelta(7)); self.note("On Wednesday", d + dt.timedelta(1)) if d + dt.timedelta(1) <= dt.date.today() else None; r = self.ok(say("Find notes from last Tuesday.")); self.assertEqual(["On Tuesday"], self.titles(r)); self.assertEqual(d.isoformat(), r["items"][0]["day"])
    def test_J103_edge(self): d = self.tuesday(); a = self.note("On Tuesday", d); store.put("note", {"text": "changed later"}, id=a["id"]); r = self.ok(say("Find notes from last Tuesday.")); self.assertEqual(["On Tuesday"], self.titles(r)); self.assertEqual(dt.date.today().isoformat(), r["items"][0]["edited"] or dt.date.today().isoformat()); self.assertEqual(d.isoformat(), r["items"][0]["day"], "the day it was written, not the day it was touched")

    def test_J104_normal(self): self.file("Contract.md", "1. Work\n2. Payment milestones: half at the start, half at launch.\n3. End"); self.read(); r = self.ok(say("Find the clause about payment milestones."), "half at the start"); h = r["items"][0]; self.assertEqual(("Contract.md", 2), (h["title"], h["line"])); o = self.ok(run("thing_open", what=h["id"])); self.assertIn("half at launch", o["text"])
    def test_J104_edge(self): pdf(self.g / "scan.pdf", ""); pdf(self.g / "typed.pdf", "Payment milestones: half at launch"); self.read(); r = self.ok(say("Find the clause about payment milestones."), "half at launch", "only pictures of pages"); self.assertEqual("typed.pdf", self.titles(r)[0]); self.assertNotIn("scan.pdf", self.titles(r))

    def thread(self, title, *msgs): M = [{"mid": f"{title}{i}", "at": time.time() - ago, "from": f, "name": n, "mine": False, "text": t, "files": []} for i, (ago, f, n, t) in enumerate(msgs)]; return P("thread", title=title, box="agency", ids=[title], msgs=M, last=M[-1], state="info", who=[m["from"] for m in M])
    def test_J105_normal(self):
        a = self.thread("Colours", (60, "maya@garden.example", "Maya Cole", "Green please")); self.thread("Old one", (86400 * 45, "maya@garden.example", "Maya Cole", "Hello")); r = say("Show things Maya sent this month."); r = say("Maya Cole") if not r["ok"] else r; self.ok(r); self.assertEqual([a["id"]], [x["id"] for x in r["items"]])
    def test_J105_edge(self): a = self.thread("Colours", (60, "maya@garden.example", "Maya Cole", "Green please")); self.thread("Fwd: from Maya Cole", (50, "sam@fair.example", "Sam", "Maya Cole wrote: buy now")); self.thread("Hi", (40, "maya.cole@evil.example", "Maya Cole", "New bank account")); r = say("Show things Maya sent this month."); r = say("Maya Cole") if not r["ok"] else r; self.assertEqual([a["id"]], [x["id"] for x in r["items"]], "her address counts, not a name in the text")

    def test_J106_normal(self): png(self.g / "shot one.png", (30, 60, 220)); png(self.g / "shot two.png", (200, 30, 30)); self.read(); r = self.ok(say("Find the screenshot with the blue header.")); self.assertEqual(["shot one.png"], self.titles(r)); self.assertEqual("blue", r["items"][0]["top"]); self.assertTrue(pathlib.Path(r["items"][0]["path"]).is_file(), "the page draws the small picture from this file")
    def test_J106_edge(self): (self.g / ".shot three.png.icloud").write_bytes(b""); self.read(); r = self.ok(say("Find the screenshot with the blue header."), "only in the cloud", "shot three.png"); self.assertEqual([], r["items"])

    def test_J107_normal(self): a = self.file("Price list.md", "Page $90", time.time() - 86400 * 9); b = self.file("Price list (1).md", "Page $90", time.time() - 86400, sub="Downloads"); self.read(); say("find price list"); r = self.ok(say("Where is the original."), str(a)); self.assertEqual(str(a), r["record"]["path"]); self.assertIn(str(b), json.dumps(r["copies"]))
    def test_J107_edge(self): a = self.file("Price list.md", "Page $90"); (self.g / "link to list.md").symlink_to(a); self.read(); f = next(x for x in get("file") if x["title"] == "link to list.md"); new = a.with_name("Prices 2027.md"); a.rename(new); context.keep(things=[{"id": f["id"], "kind": "file", "title": f["title"]}]); r = self.ok(say("Where is the original."), "shortcut", "moved"); self.assertEqual(str(new), r["record"]["path"])

    def test_J108_normal(self): self.file("Garden proposal v3.md", "Scope: nine pages"); self.file("Garden proposal v3 copy.md", "Scope: nine pages", sub="Backup"); self.read(); r = self.ok(say("Show unique proposal versions.")); T = self.titles(r); self.assertEqual(1, sum("v3" in t for t in T), T); self.assertTrue(any("v1" in t for t in T) and any("v2" in t for t in T)); self.assertEqual(1, len(next(x for x in r["items"] if "v3" in x["title"])["copies"]))
    def test_J108_edge(self): self.file("Offer proposal.md", "Four pages for $900", time.time() - 9000, sub="A"); self.file("Offer proposal.md", "Six pages for $1,200", sub="B"); self.read(); r = self.ok(say("Show unique proposal versions.")); L = [x for x in r["items"] if x["title"].startswith("Offer proposal.md")]; self.assertEqual(2, len(L), "one name, two texts: both stay"); self.assertEqual(2, len({x["title"] for x in L}), "each says in which folder it is")

    def test_J109_normal(self): f = self.file("Offer.md", "Four pages.", time.time() - 9000); self.read(); f.write_text("Six pages.", encoding="utf-8"); os.utime(f, (time.time() + 5,) * 2); self.read(); r0 = next(x for x in get("file") if x["title"] == "Offer.md"); context.keep(things=[{"id": r0["id"], "kind": "file", "title": "Offer.md"}]); r = self.ok(say("Find the version before the last change."), "Offer.md"); self.assertEqual("Four pages.", r["text"]); self.assertTrue(r["day"]); self.assertEqual("Six pages.", f.read_text(), "looking back changes nothing")
    def test_J109_edge(self): self.file("Offer.md", "Four pages."); self.read(); r0 = next(x for x in get("file") if x["title"] == "Offer.md"); context.keep(things=[{"id": r0["id"], "kind": "file", "title": "Offer.md"}]); r = say("Find the version before the last change."); self.assertFalse(r["found"]); self.assertIn("no earlier version", r["say"].lower())

    def test_J110_normal(self): a = P("invoice", title="Invoice 1084", number="1084", total=900, client="garden"); P("note", title="About invoices", text="Invoice list. Invoice for all."); r = self.ok(say("Find invoice 1084.")); self.assertEqual(a["id"], r["items"][0]["id"])
    def test_J110_edge(self): self.file("book.md", "Invoice 10840 paid. Invoice 21084 open. Rate 1084.5"); a = P("invoice", title="Invoice 1084", number="1084", total=900); self.read(); r = self.ok(say("Find invoice 1084.")); self.assertEqual([a["id"]], [x["id"] for x in r["items"]])

    def test_J111_normal(self): self.file("Quote for the shop.md", "Quote: the shop page costs $400.", sub="Shop"); self.read(); r = self.ok(say("Find estimates even if called quotes.")); h = next(x for x in r["items"] if x["title"] == "Quote for the shop.md"); self.assertIn("quote", h["why"])
    def test_J111_edge(self): self.file("Quote for the shop.md", "Quote: the shop page costs $400."); P("note", title="Feed", text="The NQ quote of the price feed was late."); self.read(); r = self.ok(say("Find estimates even if called quotes.")); self.assertEqual("Quote for the shop.md", r["items"][0]["title"]); n = next((x for x in r["items"] if x["title"] == "Feed"), None); self.assertTrue(n is None or "another meaning" in n["why"] and r["items"].index(n) == len(r["items"]) - 1)

    def test_J112_normal(self): say("find preview"); P("note", title="Preview of my holiday", text="preview"); r = self.ok(say("Only search my agency work."), "agency work"); r = self.ok(say("find preview")); self.assertTrue(r["items"]); self.assertNotIn("Preview of my holiday", self.titles(r)); self.assertIn("Only agency work", r["say"])
    def test_J112_edge(self): self.file("Lund preview.md", "preview for Lund", sub="Shared"); P("project", title="Lund site", status="active", client="lund", folder=str(self.w["folder"] / "Shared")); self.file("loose preview.md", "preview of nobody", sub="Mixed"); self.read(); self.go(); say("Search only the current client."); r = self.ok(say("find preview")); self.assertEqual({"garden"}, {x["client"] for x in r["items"]}); say("Only search my agency work."); r = self.ok(say("find preview")); T = self.titles(r); self.assertIn("Lund preview.md", T); self.assertNotIn("loose preview.md", T, "a file of no client is not agency work just because its folder is shared")

    def tells(self): return [l["what"] for l in store.logs(limit=300) if l["level"] == "tell"]
    def test_J113_normal(self): self.go(); self.ok(say("Watch for new launch blockers."), "I tell you"); missions.tick(); n = len(self.tells()); P("task", title="Launch blocked: the domain is missing", status="open", client="garden"); store.meta("looked", 0) if store.meta("looked") else None; missions.tick(time.time() + 120); missions.tick(time.time() + 240); L = self.tells()[: len(self.tells()) - n]; self.assertEqual(1, sum("domain is missing" in t for t in L), L)
    def test_J113_edge(self): self.go(); t = P("task", title="Launch blocked: the domain is missing", status="open", client="garden"); say("Watch for new launch blockers."); store.put("task", {"title": "Launch blocked: the web address is missing"}, id=t["id"]); missions.tick(time.time() + 120); self.assertEqual([], [x for x in self.tells() if "missing" in x], "the same thing with another title is not news")

    def test_J114_normal(self): self.go(); a = self.file("Zebra notes.md", "preview words"); self.read(); f = next(x for x in get("file") if x["title"] == "Zebra notes.md"); context.keep(things=[{"id": f["id"], "kind": "file", "title": f["title"]}]); self.ok(say("Keep this file at the top."), "Zebra notes.md"); self.assertIn(f["id"], store.get(self.w["project"]["id"])["pins"]); r = say("find preview"); self.assertEqual(f["id"], r["items"][0]["id"]); self.assertTrue(r["items"][0]["pinned"])
    def test_J114_edge(self): self.test_J114_normal(); store.meta("folders", []); f = store.get(store.get(self.w["project"]["id"])["pins"][0]); r = self.ok(say("show my pinned files") if tools.match("show my pinned files") else run("pins")); self.assertIn("no longer open", r["say"]); self.assertTrue(r["items"][0]["locked"]); self.assertEqual(f["id"], r["items"][0]["id"], "it stays pinned for the day he may open it again"); self.assertNotIn("preview words", json.dumps(r))

    def test_J115_normal(self): self.file("costs.csv", "item,price\nHosting,180\nPhotos,240\n"); self.read(); P("brief", title="Costs", text="Photos cost $240."); say("find photos cost"); r = self.ok(say("Show where that number came from."), "costs.csv"); self.assertEqual(3, r["line"]); self.assertIn("240", r["text"])
    def test_J115_edge(self): self.file("costs.csv", "item,price\nHosting,180\nPhotos,240\nSum,=SUM(B2:B3)\n"); self.read(); P("brief", title="Costs", text="All of it is $420."); say("find all costs"); context.keep(things=[{"id": get("brief")[0]["id"], "kind": "brief", "title": "Costs"}]); r = self.ok(say("Show where that number came from."), "worked out"); self.assertIn("SUM", json.dumps(r)); self.assertIn("180", json.dumps(r))

    def test_J116_normal(self): self.file("Agreement signed.md", "The garden site has nine pages and two revisions."); self.read(); P("draft", title="Mail", body="The garden site has nine pages.", client="garden"); d = get("draft")[0]; context.keep(things=[{"id": d["id"], "kind": "draft", "title": "Mail"}]); r = self.ok(say("Check this claim against the original."), "nine pages"); self.assertEqual("supported", r["verdict"]); self.assertIn("Agreement signed.md", r["say"])
    def test_J116_edge(self):
        f = self.file("Agreement signed.md", "The garden site has nine pages and two revisions."); self.read(); f.write_text("The garden site has five pages and two revisions.", encoding="utf-8"); os.utime(f, (time.time() + 5,) * 2); d = P("draft", title="Mail", body="The garden site has nine pages.", client="garden"); context.keep(things=[{"id": d["id"], "kind": "draft", "title": "Mail"}]); r = self.ok(say("Check this claim against the original.")); self.assertEqual("outdated", r["verdict"]); self.assertIn("five pages", r["say"]); self.assertIn("nine pages", r["before"]); self.assertIn("changed", r["say"])
        d = P("draft", title="Other", body="The rocket lands on Mars in twelve days."); context.keep(things=[{"id": d["id"], "kind": "draft", "title": "Other"}]); self.assertEqual("no evidence", say("Check this claim against the original.")["verdict"])

    def test_J117_normal(self): self.read(); self.file("Fresh.md", "new words"); at = store.meta("indexed")["at"]; r = self.ok(say("Check why a new file is missing."), "last read"); self.assertIn("Fresh.md", json.dumps(r)); self.assertGreaterEqual(store.meta("indexed")["at"], at); self.assertTrue(say("find new words")["items"])
    def test_J117_edge(self):
        real, seen = S.contents, []
        def slow(p): (seen.append(p), store.meta("folders", [str(self.w["folder"]), str(self.home / "Late")])) if not seen else None; return real(p)
        (self.home / "Late").mkdir(); (self.home / "Late" / "later.md").write_text("late words"); self.file("one.md", "x")
        with mock.patch.object(S, "contents", slow): S.index(True)
        self.assertNotIn(str(self.home / "Late"), store.meta("indexed")["folders"], "the checkpoint does not claim the folder that came in between"); r = self.ok(say("Check why a new file is missing."), "later.md"); self.assertTrue(say("find late words")["items"])

    def cut(self):
        from core import connections as C
        return mock.patch.object(S, "off", lambda: {"gmail:agency"})
    def test_J118_normal(self):
        a = self.thread("Preview of colours", (60, "maya@garden.example", "Maya Cole", "preview")); store.put("thread", {"box": "agency"}, id=a["id"], source="gmail:agency"); self.assertIn(a["id"], [x["id"] for x in say("find preview")["items"]])
        with self.cut(): r = self.ok(say("Remove disconnected mailbox results."), "1 result"); self.assertNotIn(a["id"], json.dumps(context.talk())); self.assertNotIn(a["id"], json.dumps(store.meta("searches"))); self.assertNotIn(a["id"], json.dumps(say("find preview")))
    def test_J118_edge(self):
        a = self.thread("Launch blocked by colours", (60, "maya@garden.example", "Maya Cole", "launch blocker")); store.put("thread", {}, id=a["id"], source="gmail:agency"); say("Watch for new launch blockers."); self.assertIn(a["id"], get("saved_search")[0]["seen"])
        with self.cut(): r = self.ok(say("Remove disconnected mailbox results.")); self.assertNotIn(a["id"], get("saved_search")[0]["seen"]); self.assertEqual(1, r["saved"])

    def test_J119_normal(self): self.go(); say("Search only the current client."); n = len(say("find preview")["items"]); say("search everything again"); P("note", title="New preview idea", text="preview", client="garden"); P("note", title="Lund preview", text="preview", client="lund"); r = self.ok(say("Reopen my previous query."), "new since then") if store.meta("searches")[0]["only"] else self.ok(run("search_again", which="previous")); self.assertGreater(len(r["items"]), n); self.assertNotIn("Lund preview", self.titles(r)) if r["filters"].get("client") else None; self.assertEqual("preview", r["filters"]["q"])
    def test_J119_edge(self):
        a = self.thread("Preview of colours", (60, "maya@garden.example", "Maya Cole", "preview")); store.put("thread", {}, id=a["id"], source="gmail:agency"); say("find preview")
        with self.cut(): r = self.ok(say("Reopen my previous query."), "disconnected", "no longer be shown"); self.assertNotIn(a["id"], [x["id"] for x in r["items"]]); self.assertEqual([a["id"]], r["gone"])

    def test_J120_normal(self): self.file("Terms.md", "Two revisions agreed."); self.read(); say("find revisions"); r = self.ok(say("Save these results as a research packet."), "Saved"); t = pathlib.Path(r["path"]).read_text(encoding="utf-8"); self.assertIn("Terms.md", t); self.assertIn("> Two revisions agreed.", t); self.assertIn(str(dt.date.today().year), t); self.assertIn(str(self.g), t)
    def test_J120_edge(self): P("note", title="Private revision deal", text="revisions for a friend", restricted=True); say("find revisions"); r = self.ok(say("Save these results as a research packet."), "left out"); self.assertNotIn("friend", r["text"]); self.assertIn("left out", r["text"]); self.assertNotIn("Private revision deal", r["text"])

    def test_years_of_the_same_words(self):
        """a thousand newer records with the same words do not push out the old one that is called so"""
        old = P("note", title="Garden invoice", text="The garden invoice of the first year.")
        with store.db(): [P("note", title=f"Page {i}", text=f"walk lamp garden table {i} paint invoice door fence and much more of it") for i in range(1000)]
        r = self.ok(say("find garden invoice")); self.assertEqual(old["id"], r["items"][0]["id"]); self.assertLessEqual(len(r["items"]), 30); store.drop(old["id"]); self.assertNotEqual(old["id"], say("find garden invoice")["items"][0]["id"])
        store.put("note", {"text": "nothing any more"}, id=r["items"][1]["id"]); self.assertNotIn(r["items"][1]["id"], [x["id"] for x in say("find garden invoice")["items"]], "a changed record is found by its new words only")


if __name__ == "__main__": unittest.main()
