"""Two homes, one person: what is written on the phone is on the Mac after a sync, and the other way round. python3 -m unittest tests.test_core_sync"""
import json, os, shutil, tempfile, time, unittest
os.environ["OLYMPUS_TEST"] = "1"
from core import store, sync


class Two(unittest.TestCase):
    def setUp(self): self.was = os.environ.get("OLYMPUS_HOME"); self.H = {k: tempfile.mkdtemp() for k in ("mac", "phone", "pc")}; self.cur = {}; self.at("mac")
    def tearDown(self):
        os.environ.pop("OLYMPUS_HOME", None) if self.was is None else os.environ.__setitem__("OLYMPUS_HOME", self.was); [shutil.rmtree(h, ignore_errors=True) for h in self.H.values()]
    def at(self, k): os.environ["OLYMPUS_HOME"] = self.H[k]; self.here = k
    def one_way(self, a, b):
        """everything new on a goes to b, over real JSON, page by page"""
        while True:
            self.at(b); who = sync.me(); self.at(a); d = json.loads(json.dumps(sync.export(self.cur.get((a, b), 0), who))); self.cur[a, b] = d["upto"]; self.at(b); r = sync.take(d); self.sent = len(d["records"])
            if not d["more"]: return r
    def sync(self, a="phone", b="mac"): x = self.one_way(b, a); y = self.one_way(a, b); return x, y
    def see(self, k, id): self.at(k); r = store.get(id); return r and {**r}

    def test_both_get_everything_and_then_nothing_moves(self):
        self.at("mac"); t = store.put("task", {"title": "Water the plants", "status": "open"}, by="owner"); p = store.put("project", {"title": "Garden"}, key="garden"); store.link(t["id"], p["id"], "for"); store.put("incident", {"title": "Not for the phone"})
        self.at("phone"); n = store.put("note", {"title": "From the bus", "text": "Green"}, by="owner"); self.sync(); self.assertEqual("Water the plants", self.see("phone", t["id"])["title"]); self.assertEqual(t["made"], self.see("phone", t["id"])["made"]); self.assertEqual("Green", self.see("mac", n["id"])["text"])
        self.at("phone"); self.assertEqual([p["id"]], [x["id"] for x in store.linked(t["id"])]); self.assertEqual([], store.find("incident")); self.assertEqual([t["id"]], [x["id"] for x in store.find("task", "plants")], "the search finds it too")
        x, y = self.sync(); self.assertEqual((0, 0, 0, 0), (x["new"], x["changed"], y["new"], y["changed"])); self.assertEqual(0, self.sent, "nothing goes round in circles")
    def test_the_newest_edit_wins_and_the_older_one_stays_in_the_history(self):
        self.at("mac"); t = store.put("task", {"title": "Call", "due": "2026-12-30"}); self.sync(); self.at("phone"); store.put("task", {"due": "2027-01-02"}, id=t["id"]); time.sleep(.01); self.at("mac"); store.put("task", {"due": "2027-01-05"}, id=t["id"]); self.sync()
        for k in ("mac", "phone"): self.assertEqual("2027-01-05", self.see(k, t["id"])["due"], k)
        self.at("phone"); self.assertIn("2027-01-02", [h["data"]["due"] for h in store.history(t["id"])])
    def test_his_own_words_win_over_an_import(self):
        self.at("mac"); c = store.put("contact", {"name": "Maya", "phone": "555-0101"}, key="maya"); self.sync(); self.at("phone"); store.put("contact", {"phone": "555-0199"}, id=c["id"], by="owner"); time.sleep(.01); self.at("mac"); store.put("contact", {"phone": "555-0177", "company": "Garden"}, key="maya", by="import"); self.sync()
        for k in ("mac", "phone"): r = self.see(k, c["id"]); self.assertEqual(("555-0199", "Garden"), (r["phone"], r["company"]), k)
        self.at("mac"); store.put("contact", {"phone": "555-0000"}, key="maya", by="import"); self.assertEqual("555-0199", store.get(c["id"])["phone"], "and a later import on the Mac knows it is his")
    def test_nothing_is_deleted_and_what_he_put_away_stays_away(self):
        self.at("mac"); t = store.put("task", {"title": "Old"}); self.sync(); self.at("phone"); store.drop(t["id"]); x, y = self.sync(); self.assertIsNone(self.see("mac", t["id"])["gone"]); self.at("mac"); store.put("task", {"title": "Old, changed"}, id=t["id"]); x, _ = self.sync(); self.assertEqual(1, x["away"]); self.assertTrue(self.see("phone", t["id"])["gone"])
    def test_the_same_person_saved_on_both_is_one(self):
        self.at("mac"); a = store.put("contact", {"name": "Maya"}, key="maya@garden.example", client="garden"); time.sleep(.01); self.at("phone"); b = store.put("contact", {"name": "Maya", "phone": "555-0101"}, key="maya@garden.example", client="garden"); n = store.put("note", {"title": "x"}); store.link(n["id"], b["id"]); self.sync()
        for k in ("mac", "phone"): self.at(k); L = store.find("contact"); self.assertEqual((1, "555-0101"), (len(L), L[0]["phone"])); self.assertEqual(1, len(store.linked(L[0]["id"], kind="note")), k)
    def test_two_versions_he_wrote_himself_are_shown_to_him(self):
        self.at("mac"); n = store.put("note", {"title": "Plan", "text": "One"}, by="owner"); self.sync(); self.at("phone"); store.put("note", {"text": "On the bus"}, id=n["id"], by="owner"); time.sleep(.01); self.at("mac"); store.put("note", {"text": "At the desk"}, id=n["id"], by="owner"); x, y = self.sync()
        self.assertEqual(1, len(x["clash"])); self.assertEqual("At the desk", self.see("phone", n["id"])["text"]); self.at("phone"); r = store.find("review")[0]; self.assertEqual(("At the desk", "On the bus", "text"), (r["kept"], r["other"], r["field"])); x, y = self.sync(); self.assertEqual([], x["clash"] + y["clash"], "asked once")
    def test_a_wrong_clock_does_not_win(self):
        self.at("mac"); t = store.put("task", {"title": "Call", "due": "a"}); self.sync(); self.at("phone"); store.put("task", {"due": "old phone edit"}, id=t["id"]); self.at("phone"); d = sync.export(self.cur["phone", "mac"], ""); d["now"] += 3600; d["records"] = [{**r, "at": r["at"] + 3600} for r in d["records"]]
        time.sleep(.01); self.at("mac"); store.put("task", {"due": "newer Mac edit"}, id=t["id"]); sync.take(d); self.assertEqual("newer Mac edit", store.get(t["id"])["due"])
    def test_a_third_device_gets_it_through_the_mac(self):
        self.at("phone"); n = store.put("note", {"title": "From the bus"}, by="owner"); self.sync("pc", "mac"); self.sync("phone", "mac"); self.sync("pc", "mac"); self.assertTrue(self.see("pc", n["id"]))
    def test_private_and_broken_things_stay_out(self):
        self.at("mac"); store.put("note", {"title": "Mine alone", "restricted": True}); store.put("note", {"title": "x" * 200000}); store.put("task", {"title": "Sample"}, scope="sample"); self.assertEqual([], sync.export(0)["records"]); store.put("memory", {"text": "password: hunter2hunter2"}); self.assertNotIn("hunter2", json.dumps(sync.export(0)))
        good = {"id": "task_0123456789ab", "kind": "task", "key": None, "client": "", "source": "", "by": "root", "made": 1, "at": time.time() + 9e9, "mine": [], "data": {"title": "ok", "id": "evil", "gone": 1}}
        r = sync.take({"v": 1, "who": "aa", "now": time.time(), "records": [good, {**good, "id": "mission_0123456789ab", "kind": "mission"}, {**good, "id": "task_../x"}, "text", {**good, "id": "note_0123456789ab"}], "links": [["a", "b"], ["task_0123456789ab", "mission_1", "x"]]}); self.assertEqual((1, 4, 0), (r["new"], r["bad"], r["links"]))
        t = store.get("task_0123456789ab"); self.assertEqual(("import", None), (t["by"], t["gone"])); self.assertLess(t["at"], time.time() + 1); self.assertFalse(sync.take({"v": 9})["ok"])
    def test_many_records_go_in_pages(self):
        self.at("mac"); [store.put("note", {"title": f"n{i}", "text": "y" * 4000}) for i in range(100)]; d = sync.export(0); self.assertTrue(d["more"]); self.assertLess(len(json.dumps(d)), 400000); self.one_way("mac", "phone"); self.at("phone"); self.assertEqual(100, len(store.find("note", limit=500)))


if __name__ == "__main__": unittest.main()
