"""Facts about the world with no AI and no key (core/tools_world.py). The sources are stand-ins with invented or shortened words; one address read = one line in ASKED."""
import datetime as dt, unittest, urllib.parse
from unittest import mock
from core import brain, planner, store, tools, tools_world as W
from core.tools import Refused
from tests.catalog.kit import Case, say
ASKED, REAL = [], brain.ask
PAGES = {"Lima": "Lima is the capital and largest city of Peru, as well as a primate city. It lies in the valleys of three rivers.", "Capital punishment in Peru": "Capital punishment in Peru was last used in 1979. In the same year, it was abolished for ordinary crimes.", "Peru": "Peru, officially the Republic of Peru, is a country in western South America. Its capital has ten million people.",
         "Mount Everest in 2018": "A total of 807 climbers summited Mount Everest in 2018.", "Mount Everest": "Mount Everest is the highest mountain on Earth above sea level. Its height was most recently measured in 2020 as 8,848.86 m (29,031 ft).",
         "Telephone": "A telephone is a device that lets two people talk at a distance.", "Alexander Graham Bell": "Alexander Graham Bell (March 3, 1847 – August 2, 1922) was an inventor who is credited with patenting the first practical telephone. He lived in Boston.",
         "Ada Example": "Ada Example (born March 3, 1990) is a singer. She lives in Rome.", "Deep Trench": "Deep Trench is a trench in the ocean."}
FIND = {"peru": ["Lima", "Capital punishment in Peru", "Peru"], "everest": ["Mount Everest in 2018", "Mount Everest"], "telephone": ["Telephone", "Alexander Graham Bell"], "example": ["Ada Example"], "trench": ["Deep Trench"]}
WHOLE = {"Deep Trench": "Deep Trench is a trench in the ocean.\n\n== Shape ==\nThe deepest point of Deep Trench is 10,935 m below the sea.\n\n== References ==\nDeep Trench is 99 m deep."}


def fake(u):
    ASKED.append(u); p = urllib.parse.urlsplit(u); a = dict(urllib.parse.parse_qsl(p.query))
    if "frankfurter" in u: return {"date": "2026-12-29", "rates": {a["symbols"]: {"EUR": .9, "USD": 1.25, "JPY": 150.0}[a["symbols"]]}} if a["symbols"] in ("EUR", "USD", "JPY") else {"rates": {}}
    if "dictionaryapi" in u: return [{"phonetic": "/x/", "sourceUrls": ["https://en.wiktionary.org/wiki/calm"], "meanings": [{"partOfSpeech": "adjective", "definitions": [{"definition": "Without strong feelings.", "example": "Stay calm."}], "synonyms": ["quiet", "still"]}]}] if u.endswith("/calm") else None
    if "titles" in a: return {"query": {"pages": [{"title": a["titles"], "extract": WHOLE.get(a["titles"], PAGES[a["titles"]])}]}}
    L = next((v for k, v in FIND.items() if k in a["gsrsearch"].lower()), []); return {"query": {"pages": [{"index": i, "title": t, "fullurl": "https://en.wikipedia.org/wiki/" + t.replace(" ", "_"), "extract": PAGES[t]} for i, t in enumerate(L)]}} if L else {}


class World(Case):
    def setUp(self):
        super().setUp(); ASKED.clear(); self.was = W.get; W.get = fake; self.addCleanup(setattr, W, "get", self.was); no = mock.Mock(side_effect=Refused("No AI here.", "not_ready"))
        for k, v in (("ask", REAL), ("claude", no), ("gpt", no)): p = mock.patch.object(brain, k, v); p.start(); self.addCleanup(p.stop)
    def go(self, q, tool): r = self.ok(say(q)); self.assertEqual(tool, r["did"], q); return r

    def test_how_is_it_now(self):          # it once answered "how is the market" with a nursery rhyme
        for q in ("How is the market?", "how is NQ doing", "What is the market doing", "how are things"): self.assertIsNone(W.plain(q), q)
    def test_a_question_without_any_ai_gets_an_answer_with_its_page(self):
        for q, has, page in (("What is the capital of Peru?", "Lima is the capital", "Lima"), ("How tall is Mount Everest?", "8,848.86 m", "Mount Everest"), ("Who invented the telephone?", "Alexander Graham Bell", "Alexander Graham Bell")):
            r = planner.answer("jarvis", q); self.assertEqual((r["route"], has in r["say"], r["from"]), ("facts", True, f"Wikipedia: {page}"), (q, r)); self.assertTrue(r["sources"][0]["url"].startswith("https://en.wikipedia.org/wiki/" + page.split()[0]))

    def test_an_age_is_worked_out_for_the_living_only(self):
        t = dt.date.today(); age = t.year - 1990 - ((t.month, t.day) < (3, 3)); self.assertIn(f"Ada Example is {age}, born March 3, 1990", W.plain("How old is Ada Example?")["say"]); self.assertNotIn(" is 1", W.plain("how old is alexander graham bell telephone")["say"][:40])

    def test_what_the_opening_does_not_say_is_looked_for_once_in_the_whole_page_never_in_its_references(self):
        r = W.plain("How deep is the Deep Trench?"); self.assertIn("10,935 m", r["say"]); self.assertEqual(2, len(ASKED))

    def test_no_clear_answer_is_said_and_nothing_made_up(self):
        r = W.plain("Who won the chess prize in Peru in 2031?"); self.assertFalse(r["found"]); self.assertIn("no clear answer", r["say"]); self.assertNotIn("1979", r["say"]); self.assertFalse(W.plain("Who is Zorblax the Unfindable?")["found"])

    def test_nothing_of_his_leaves(self):
        for q in ("what is my rent", "who is my dentist", "how much do we owe the garden client", "when did i pay the phone bill"): self.assertIsNone(W.plain(q), q)
        brain.ask("what is the diagnosis of my wife"); self.assertEqual([], ASKED); self.assertRaises(Refused, W.world_fact, {}, "who is our best client")

    def test_offline_looks_nothing_up(self):
        W.get = self.was; store.meta("offline", True); self.assertRaises(Refused, W.money_convert, {}, a="dollars", b="euros", amount="5"); self.assertRaisesRegex(Refused, "working offline", brain.ask, "What is the capital of Peru?"); brain.claude.assert_not_called(); store.meta("offline", False); self.assertEqual("none", (setattr(W, "get", mock.Mock(side_effect=Refused("no", "no_connection"))), brain.ask("What is the capital of Peru?"))[1]["route"])

    def test_world_news_quotes_the_line_and_its_paper(self):
        page = """{{Current events|year=2026|month=12|day=29|content=
<!-- All news items below this line -->
;Disasters and accidents
*[[2026 Example storm]]
**A storm crosses [[Exampleland|the coast of Exampleland]] and 12,000 people leave their homes.<ref name="a">x</ref> [https://news.example/storm (Example Press)]
;Sports
*''The [[Example Cup]]'' ends in a draw after two hours. [https://sport.example/cup (Sport Example)] [https://two.example/cup (Second Paper)]
<!-- All news items above this line -->}}"""; days = []
        W.get = lambda u: (days.append(urllib.parse.parse_qs(u)["page"][0]), {"parse": {"wikitext": page if len(days) == 2 else ""}} if len(days) < 3 else {})[1]
        r = self.go("what's happening in the world", "world_news"); self.assertEqual(2, len(days), "today is still empty, so yesterday"); self.assertEqual(["Disasters and accidents", "Sports"], [x["topic"] for x in r["news"]]); self.assertEqual("A storm crosses the coast of Exampleland and 12,000 people leave their homes.", r["news"][0]["text"]); self.assertEqual(("https://two.example/cup", "Second Paper"), (r["news"][1]["url"], r["news"][1]["paper"])); self.assertNotIn("[[", r["detail"]); self.assertEqual("Yesterday in the world. From Example Press: A storm crosses the coast of Exampleland and 12,000 people leave their homes. From Second Paper: The Example Cup ends in a draw after two hours.", r["say"]); self.assertEqual((dt.date.today() - dt.timedelta(1)).isoformat(), r["day"])
        W.get = lambda u: {}; self.assertFalse(say("world news")["ok"])

    def test_money(self):
        for q, out in (("convert 250 dollars to euros", "$250.00 is €225.00."), ("how much is 100 pounds in dollars", "£100.00 is $125.00."), ("$40 in yen", "$40.00 is ¥6,000."), ("how many euros is 2k bucks", "$2,000.00 is €1,800.00."), ("250 usd to eur", "$250.00 is €225.00.")):
            r = self.go(q, "money_convert"); self.assertEqual(out, r["say"], q); self.assertIn("Tuesday, Dec 29", r["detail"])
        r = say("convert 10 dollars to francs"); self.assertFalse(r["ok"]); self.assertIn("no public rate", r["say"])

    def test_words(self):
        r = self.go("what does calm mean", "word_meaning"); self.assertIn("Calm means without strong feelings. You could also say quiet or still.", r["say"]); self.assertIn("Stay calm.", r["detail"]); self.assertFalse(say("define qwxzt")["ok"]); self.assertNotEqual("word_meaning", (tools.match("what does that mean") or [""])[0])

    def test_holidays(self):
        d = W.holiday_next({}, "")["date"]; self.assertGreaterEqual(d, dt.date.today().isoformat()); self.assertEqual([dt.date(2027, 3, 28), dt.date(2026, 4, 5), dt.date(2038, 4, 25)], [W.easter(y) for y in (2027, 2026, 2038)])
        r = self.go("when is thanksgiving", "holiday_next"); x = dt.date.fromisoformat(r["date"]); self.assertEqual((11, 3), (x.month, x.weekday())); self.assertIn("Independence Day", self.go("when is the 4th of july", "holiday_next")["say"]); self.assertIn("is not a US holiday", self.go("is august 12 a holiday", "holiday_next")["say"]); self.assertIn("Easter is Sunday", self.go("when is easter", "holiday_next")["say"])

    def test_sentences_end_where_they_end(self):
        self.assertEqual(3, len(W.sentences("He was born in the U.S. in 1901 and met Dr. Bell. It is 8,848.86 m high. J. R. Smith wrote it down.")))


if __name__ == "__main__": unittest.main()
