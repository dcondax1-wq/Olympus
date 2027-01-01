"""Follow-ups by day (core/earn_shops.py): only what he said, one follow-up, never a weekend or a holiday, and "don't contact me" always wins. Invented shops.
    python3 -m unittest tests.test_core_shops"""
import datetime as dt, re, unittest
from unittest import mock
from tests.catalog import kit
from core import earn_shops as S, planner, store, tools

NEVER = re.compile(r"—|!(?=\s|$)|\bNone\b|\{\w*\}|guarantee|more customers|our clients", re.I)


class Shops(kit.Case):
    def go(self, said, *want):
        r = kit.say(said); t = f"{r.get('say')}\n{r.get('detail') or ''}"; self.assertRegex(str(r.get("did")), r"^(?:work_say|deal_\w+)$", (said, t)); self.assertIsNone(NEVER.search(t), t)
        for w in want: (self.assertNotRegex if w[0] == "~" else self.assertRegex)(t, re.compile(w.lstrip("~"), re.I))
        return r
    def back(self, name, days):
        L = store.meta("earn.shops"); [x.update(next=(dt.date.today() - dt.timedelta(days)).isoformat()) for x in L if x["name"] == name]; store.meta("earn.shops", L)

    def test_a_day_for_each(self):
        self.go("I talked to Fern Hill Dental, they want to think about it", "fern hill dental is up", "two working days"); self.go("I emailed Birch Lane Cafe today", "one follow-up", "then no more"); self.go("I called Oak Street Garage, nobody picked up", "another hour")
        for x in S.log(): self.assertFalse(S.closed(dt.date.fromisoformat(x["next"])), x)
        self.go("who do I follow up with today", "nobody today", "is next"); self.back("Birch Lane Cafe", 2); self.back("Fern Hill Dental", 0)
        r = self.go("who do I follow up with today", "birch lane cafe: ask once more", "then fern hill dental"); self.assertLess(r["detail"].index("Birch"), r["detail"].index("Fern"))

    def test_one_follow_up_and_then_silence(self):
        self.go("I emailed Birch Lane Cafe"); self.go("Birch Lane Cafe didn't answer", "follow-up to Birch Lane Cafe is ready"); r = self.go("write the follow-up for Birch Lane Cafe", "will not write again", "not sent"); self.assertFalse(any(d.get("sent") for d in store.find("draft", limit=20)))
        self.go("I emailed Birch Lane Cafe", "one is enough"); self.assertEqual("", S.find("Birch Lane Cafe")["next"]); self.go("write the follow-up for Birch Lane Cafe", "no more to"); self.go("Birch Lane Cafe didn't answer", "silence is an answer")

    def test_no_and_never(self):
        self.go("I talked to Fern Hill Dental"); self.go("Fern Hill Dental is not interested", "said no"); self.go("write the follow-up for Fern Hill Dental", "leave it there")
        self.go("I called Oak Street Garage and they said don't call me again", "off for good"); self.go("I called Oak Street Garage", "that stays"); self.go("write the follow-up for Oak Street Garage", "write nothing", "~hi oak"); self.assertFalse(tools.call("shop_may", {"name": "Oak Street Garage"}, "jarvis")["may"])
        self.assertEqual([], S.due(dt.date.today() + dt.timedelta(90)))

    def test_the_agency_list_wins_too(self):
        from agency.os import leads as L
        L.suppress("5550142000", "They asked."); r = tools.call("shop_may", {"name": "Cedar Roofing", "phone": "555-014-2000"}, "jarvis"); self.assertFalse(r["may"], r); self.assertIn("never-contact", r["why"])
        with mock.patch.object(L, "suppressed", side_effect=OSError("gone")): self.assertFalse(tools.call("shop_may", {"name": "Cedar Roofing"}, "jarvis")["may"])

    def test_not_his_private_life(self):
        for t in ("I called my mom, she wants to think about it", "I went to the gym", "I went to the shop and bought milk", "I was at the bar yesterday", "I called the bank", "I talked to Anna", "my dentist said call back on Friday"): self.assertIsNone(S.plan(t), t)
        self.assertNotEqual("work_say", planner.can("Fern Hill Dental said yes to the starter site").get("tool"))

    def test_weekends_and_holidays(self):
        d = dt.date; self.assertEqual(d(2027, 1, 4), S.work_day(d(2027, 1, 1))); self.assertEqual(d(2026, 11, 27), S.work_day(d(2026, 11, 26))); self.assertEqual(d(2027, 1, 5), S.work_day(d(2026, 12, 31), 2)); self.assertTrue(S.closed(d(2027, 1, 18)))

    def test_he_can_look_back_and_drop(self):
        self.go("I showed the page to Mike's Barber Shop and he said call back on Tuesday", "tuesday", "day they named"); self.go("where do we stand with Mike's Barber Shop", "thinking about it", "next", "tuesday"); self.go("take Mike's Barber Shop off my follow-ups", "no follow-up day")


if __name__ == "__main__": unittest.main()
