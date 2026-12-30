"""The small things people say all day (core/tools_daily.py), through the real sentence."""
import datetime as dt, json, time, unittest
from unittest import mock
from tests.catalog.kit import NOW, Case, get, say
from core import connections, store, tools, tools_daily as D, web, when

def sky(rain=80):
    t = dt.date.today(); D_ = [(t + dt.timedelta(i)).isoformat() for i in range(8)]; n = len(D_)
    return {"body": json.dumps({"current": {"temperature_2m": 41.2, "weather_code": 61, "wind_speed_10m": 6}, "daily": {"time": D_, "temperature_2m_max": [48.0] * n, "temperature_2m_min": [35.0] * n, "precipitation_probability_max": [rain] + [10] * (n - 1), "weather_code": [61] + [0] * (n - 1)}}).encode()}

class Weather(Case):
    def setUp(self):
        super().setUp(); from agency import osm; self.asked = []; self.places = []
        for m, f, v in ((osm, "geocode", lambda p, **k: self.places.append(p) or {"lat": 39.123456, "lon": -77.98765, "city": p.split(",")[0]}), (web, "get", lambda u, **k: self.asked.append(u) or sky())): q = mock.patch.object(m, f, v); q.start(); self.addCleanup(q.stop)
    def test_weather(self):
        r = say("What's the weather like?"); self.assertEqual("place", r["slot"]); self.ok(say("Alderville, MD"), "41 degrees"); self.assertEqual("Alderville, MD", store.meta("home_town")); r = self.ok(say("Do I need an umbrella?"), "Yes, take one", "41 degrees", "80% likely"); self.assertIn("latitude=39.1&longitude=-78.0", self.asked[-1]); self.ok(say("Will it rain tomorrow?"), "clear", "10% likely"); self.assertEqual(1, len(self.asked), "kept for half an hour")
        self.ok(say("How's the weather in Portland tomorrow?"), "Portland"); self.assertEqual("Portland", self.places[-1])
    def test_weather_hard(self):
        """too far away, nobody answers, and a place that does not exist: said, not guessed"""
        from agency import osm
        say("My town is Alderville, MD"); self.assertIn("not further", say("What's the weather " + (dt.date.today() + dt.timedelta(20)).strftime("on %B %d"))["say"] + tools.call("weather", {"day": (dt.date.today() + dt.timedelta(20)).isoformat()})["say"])
        with mock.patch.object(web, "get", side_effect=tools.Refused("x did not answer", "no_connection")): self.assertFalse(say("What's the weather in Birchtown?")["ok"])
        with mock.patch.object(osm, "geocode", side_effect=osm.SourceError("none")): self.assertIn("no place called Nowhereton", say("What's the weather in Nowhereton?")["say"])

class Work(Case):
    def test_sites_up(self):
        self.assertFalse(say("Is my website online?")["ok"]); store.put("project", {"live": "https://garden.example"}, id=self.w["project"]["id"]); store.put("site", {"title": "Birch Bakery", "live": "https://birch.example"}, client="birch"); page = lambda u, **k: {"status": 200 if "garden" in u else 500, "body": b"x" * 900, "url": u}
        with mock.patch.object(web, "get", page): self.ok(say("Is the garden site online?"), "Yes, Garden site is online"); r = self.ok(say("Check my websites"), "1 of 2 did not answer", "Birch Bakery (error 500)", "look yourself"); self.assertEqual([True, False], sorted((x["up"] for x in r["sites"]), reverse=True))
        with mock.patch.object(web, "get", lambda u, **k: {"status": 200, "body": b"", "url": u}): self.ok(say("Is the garden site up?"), "empty page")
    def test_clients_attention(self):
        store.put("task", {"title": "Send the price list", "status": "open", "due": NOW(days=-2)}, client="lund"); store.put("invoice", {"title": "Garden site", "client_name": "Garden & Stone", "total": 500, "currency": "USD", "status": "sent", "sent": "2026-10-01", "due": "2026-10-15"}, client="garden"); r = self.ok(say("Which clients need attention?"), "2 clients need you", "1. Lund Dental", "Send the price list was due", "$500 unpaid"); self.assertEqual(["lund", "garden"], r["clients"])
    def test_clients_quiet(self):
        for t in store.find("task"): store.drop(t["id"])
        self.ok(say("Which clients need attention?"), "None of your 2 clients")
    def test_leads_call(self):
        from agency.os import leads as L
        f = [{"code": "form", "fact": "the form goes nowhere", "url": "https://x.example", "how": "opened it"}]; a = L.save({"name": "Alder Roofing", "trade": "roofer", "town": "Frederick", "phone": "555-0111"}, f); L.save({"name": "Birch Bakery", "trade": "bakery", "town": "Frederick", "phone": "555-0112"}); L.save({"name": "Clover Yoga", "trade": "yoga", "town": "Frederick"}, f)
        r = self.ok(say("Which leads should I call?"), "1 lead to call", "Alder Roofing, 555-0111", "the form goes nowhere", "You ring"); self.assertEqual(1, len(r["items"])); self.ok(say("Call the next lead"), "Next: Alder Roofing"); store.put("call", {"title": "Call", "lead": a["id"]}); self.assertFalse(say("Which leads should I call?")["ok"])
    def test_client_add(self):
        r = self.ok(say("Add Lund Dental as a client"), "is your client now, with Maya Lund"); self.assertEqual("lund", r["company"]["slug"]); self.assertEqual(1, len(store.find("project", client="lund"))); self.ok(say("Lund Dental is a client now"), "already your client"); self.assertEqual(1, len([c for c in store.find("company") if c["name"] == "Lund Dental"]))
        self.ok(say("Add Birch Bakery with Rowan Vale as a client"), "with Rowan Vale"); self.assertTrue([c for c in store.find("contact") if c["name"] == "Rowan Vale" and c["company"] == "Birch Bakery"])
    def test_wish(self):
        r = self.ok(say("Maya Lund wants a new logo"), "Maya Lund wants a new logo"); self.assertEqual("lund", r["task"]["client"]); self.assertNotEqual("wish_note", say("Somebody Else wants a new logo").get("did")); n = len(store.find("task")); say("Maya Lund wants a new logo"); self.assertEqual(n, len(store.find("task")), "said twice is one task")

class Him(Case):
    def test_numbers(self):
        self.ok(say("I ran 3 miles today"), "Kept: 3 miles"); self.ok(say("I ran 2 miles"), "5 miles in 2 times"); self.ok(say("Set a goal to save 5000 dollars by June"), "By"); g = store.find("goal")[0]; self.assertEqual((5000, "06-01"), (g["number"], g["by_day"][5:])); r = self.ok(say("How am I doing?"), "0 of 5000", "5 miles (run)"); self.assertEqual(0, r["late"])
    def test_break(self): r = self.ok(say("Give me a break in 20 minutes"), "Take a break"); self.assertTrue([t for t in store.find("task") if t["title"] == "Take a break" and t.get("ring")])
    def test_away_and_back(self):
        say("Take a note: call the printer about the banner"); n = len(store.find("note")); self.ok(say("Read it out loud"), "call the printer"); self.ok(say("Delete that note"), "Put away", "Say undo"); self.assertEqual(n - 1, len(store.find("note"))); self.ok(say("Undo")); self.assertEqual(n, len(store.find("note")))
        store.meta("talk", None); self.assertFalse(tools.call("put_that_away", {"kind": "brief"})["ok"])
    def test_waiting(self):
        from core import missions
        self.ok(say("How long will it take?"), "Nothing is running"); m = missions.start("Big job", [missions.step("a", "task_add", {"title": "x"}, say="Write it down")], "jarvis", source="said"); self.ok(say("Are you done yet?"), "Big job", "cannot say how long"); self.ok(say("Hurry up"), "goes first now"); self.assertTrue(store.get(m["id"])["urgent"])
    def test_months(self):
        now = dt.datetime(2026, 12, 30, 9).astimezone(); A = lambda s: (w := when.at(s, now)) and (w.start.date().isoformat(), w.end and w.end.date().isoformat())
        for s, a, b in (("by June", "2027-06-01", "2027-06-02"), ("end of March", "2027-03-31", "2027-04-01"), ("in November", "2026-11-01", "2026-12-01"), ("this weekend", "2027-01-02", "2027-01-04"), ("end of the year", "2026-12-31", "2027-01-01")): self.assertEqual((a, b), A(s), s)
        self.assertIsNone(A("I may go")); self.assertEqual("2027-03-12", A("before March 12")[0])


if __name__ == "__main__": unittest.main()
