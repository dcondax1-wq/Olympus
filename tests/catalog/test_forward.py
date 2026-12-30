"""The sentences he says when he wants to move: three things for today, money he got, a reminder that keeps its small word."""
import datetime as dt, time, unittest

from core import planner, store, tools
from tests.catalog.kit import Case, get, say


class Forward(Case):
    def test_three_things(self):
        for q in ("make me the best I can be", "lock in", "what is the biggest thing I should do today", "what should I focus on", "coach me"):
            r = say(q); self.assertEqual("best_day", r["did"], q); self.assertIn("For money:", r["say"]); self.assertIn("For you:", r["say"])
    def test_habit_first_then_done(self):
        say("track my stretching as a habit"); self.assertIn("stretching", say("lock in")["say"]); say("I did my stretching"); self.assertNotIn("stretching", say("lock in")["say"])
    def test_paid_today_is_no_answer_to_an_older_question(self):
        self.assertIn("640?", say("I got paid 640 today")["say"]); self.assertIn("200?", say("I made 200 yesterday")["say"]); self.assertIn("$200 from Cedar", say("Cedar")["say"])
    def test_small_word_stays(self):
        self.assertIn("turn the PC on, Thu", say("remind me to turn the PC on Thursday at 2")["say"]); self.assertIn("turn the lamp off", say("remind me to turn the lamp off on Friday")["say"]); self.assertIn("turn the mattress,", say("remind me to turn the mattress on Friday")["say"])

    def test_an_alarm_for_tomorrow_is_a_morning(self):
        for q, h, m in (("set an alarm for 6:30 tomorrow", 6, 30), ("wake me up at 7:15 tomorrow", 7, 15), ("set an alarm for 6:30 pm tomorrow", 18, 30)):
            t = dt.datetime.fromtimestamp(say(q)["timer"]["ends"]); self.assertEqual((h, m, dt.date.today() + dt.timedelta(1)), (t.hour, t.minute, t.date()), q)
    def test_money_put_away(self):
        self.assertIn("$2,600: 26 times", say("save 100 a week for 6 months")["say"]); self.assertIn("$1,200: 24 times", say("save 50 a month for 2 years")["say"]); self.assertIn("$192", say("how much tax should I set aside from 640")["say"])
    def test_what_he_noted_is_read_back(self):
        say("note: ask the landlord about the leak"); self.assertIn("landlord", say("read me my notes")["say"]); self.assertIn("leak", say("what did I tell you about the landlord")["say"]); self.assertEqual("mail_today", say("watch my email")["did"])
    def test_every_example_it_gives_works(self):
        from core import tools_small
        for q in [q for L in tools_small.SHOW.values() for q in L]: r = say(q); self.assertNotEqual("none", r.get("route"), (q, r.get("say"))); self.assertNotRegex(r["say"], r"No AI|needs an AI", q)
        r = say("what can you do"); self.assertEqual("can_do", r["did"]); self.assertEqual(18, sum(len(g["say"]) for g in r["tries"])); self.assertIn("$1,500", say("What should I charge for a website")["say"])
    def test_every_two_hours_in_the_day_only(self):
        from core import missions as M
        r = say("remind me to drink water every 2 hours"); self.assertIn("every 2 hours, from 8 AM to 10 PM", r["say"]); w = r["schedule"]["when"]; at = lambda h, m=0, d=5: dt.datetime(2027, 1, d, h, m).timestamp(); f = lambda t: dt.datetime.fromtimestamp(t).strftime("%d %H:%M")
        self.assertEqual("05 10:00", f(M.slot(w, at(11, 59)))); self.assertEqual("05 12:00", f(M.slot(w, at(12)))); self.assertEqual("04 22:00", f(M.slot(w, at(3)))); self.assertEqual("06 08:00", f(M.coming(w, at(22, 30)))); self.assertEqual("05 14:00", f(M.coming(w, at(12))))
        self.assertIn("every 30 minutes", say("every 30 minutes remind me to stretch")["say"]); self.assertIn("every hour, from 8 AM", say("remind me every hour to stand up")["say"]); self.assertEqual(3, len(say("what runs by itself")["items"]))
    def test_typed_without_the_little_marks(self):
        say("add milk to the shopping list"); self.assertIn("milk", say("whats on the shopping list")["say"].lower()); self.assertEqual("day_look", say("whats my plan for tomorrow")["did"]); self.assertIn("January 1", say("what day is new years")["say"]); self.assertNotEqual("recipe", say("how do I make 5000 a month").get("did")); self.assertEqual("recipe", say("how do i make pancakes")["did"])
    def test_what_was_done_is_work(self):
        say("is it the weekend"); self.assertIn("Nothing was done", say("what did you do last night")["say"]); say("add a task to call the bank"); r = say("what did you do last night"); self.assertIn("call the bank", r["say"]); self.assertEqual(1, len(r["items"]))

    def test_his_week_in_his_own_words(self):
        """asked every natural way, and as a thing that comes by itself; the next time is said as a person says it"""
        for q in ("Give me my week", "How does my week look", "How is this week looking", "Show me my week"): self.assertEqual("due_show", say(q)["did"], q)
        r = say("Every Friday at 9 tell me my week"); self.assertIn("every Friday at 9:00 AM", r["say"])
        r = say("Remind me every day at 7 am to drink water"); self.assertRegex(r["say"], r"The next time is (today|tomorrow, \w+day,) at 7:00 AM")

    def test_the_day_at_the_end_of_a_task(self):
        """the day he says last is the task's day, however he says it; a day that belongs to the words stays in them"""
        d = dt.date.today(); fri = d + dt.timedelta((4 - d.weekday()) % 7 or 7)
        for q, title, due in (("add call the printer friday at 3 to my list", "call the printer", f"{fri}T15:00"), ("put call mom tomorrow at 6 pm on my list", "call mom", f"{d + dt.timedelta(1)}T18:00"), ("add dentist monday 9 am to my list", "dentist", "T09:00"), ("add pay rent march 1 to my tasks", "pay rent", "-03-01")):
            t = say(q)["task"]; self.assertEqual(title, t["title"], q); self.assertIn(due, t["due"], q)
        for q, title in (("add a task to write about friday", "write about friday"), ("add a task to watch black friday deals", "watch black friday deals"), ("add a task to plan sunday", "plan sunday")): t = say(q)["task"]; self.assertEqual((title, ""), (t["title"], t["due"]), q)
        self.assertEqual("list_put", say("add milk and eggs to my list")["did"])
    def test_what_he_bought_leaves_the_task_list_too(self):
        say("add a task to buy printer paper"); r = say("I bought the printer paper"); self.assertIn("Done: buy printer paper", r["say"]); self.assertIn("none of your lists", say("I bought the red umbrella")["say"])
    def test_his_list_is_read_out(self):
        say("add call the plumber to my list"); r = say("what is on my list"); self.assertRegex(r["say"], "no date for today: \\w+"); self.assertIn("call the plumber", str(r)); self.assertNotIn("Nothing is due", r["say"])

    def test_evening_and_night_are_not_the_morning(self):
        d = dt.date.today(); to = d + dt.timedelta(1)
        for q, h in (("remind me tomorrow night at 9 to call mom", 21), ("remind me to stretch tomorrow evening at 7", 19), ("remind me tomorrow morning at 7 to run", 7)): t = say(q)["task"]; self.assertEqual(f"{to}T{h:02d}:00", t["due"][:16], q)
        self.assertEqual("20:00", say("remind me tonight at 8 to lock the door")["task"]["due"][11:16]); self.assertEqual("task_add", say("remind me this evening to call Ann")["did"])
    def test_the_same_reminder_on_two_days_is_two(self):
        a, b = say("remind me tomorrow at 9 to call mom"), say("remind me in 3 days to call mom"); self.assertNotEqual(a["task"]["id"], b["task"]["id"]); self.assertEqual(a["task"]["id"], say("remind me tomorrow at 10 to call mom")["task"]["id"], "the same day: the time moves")

    def test_what_do_i_even_do(self):
        say("add a task to call the plumber tomorrow at 9")
        for q in ("ugh what do i even do today", "what do i do now", "what am i supposed to do first"): r = say(q); self.assertEqual("first_what", r["did"], q); self.assertNotIn("list is empty", r["say"]); c = planner.can(q); self.assertEqual(("first_what", False), (c["tool"], c["weak"]), "the page hands it over")

    def test_a_change_put_away_stays_away_when_the_lists_join(self):
        """the Planner and JARVIS keep one list: writing down that they are joined is no change he has to look at again; a new date is"""
        ask = lambda: [x for g in tools.call("what_changed", {"since": time.time() - 3600}, "jarvis")["groups"] for x in g["rows"] if x["title"].lower() == "paint the shed door"]
        say("add a task to paint the shed door"); x = ask(); self.assertEqual(1, len(x)); tools.call("change_dismiss", {"key": x[0]["key"]}, "jarvis"); self.assertEqual([], ask())
        t = next(t for t in get("task") if t["title"].lower() == "paint the shed door"); self.assertTrue(tools.call("tasks_sync", {"tasks": [], "had": []}, "jarvis")["ok"]); store.put("task", {"synced": {"text": "x"}}, id=t["id"]); self.assertGreater(get("task")[0]["rev"] + store.get(t["id"])["rev"], 2); self.assertEqual([], ask(), "bookkeeping only")
        store.put("task", {"due": f"{dt.date.today() + dt.timedelta(5)}T17:00"}, id=t["id"], by="owner"); self.assertEqual(1, len(ask()), "a new date is a change")


if __name__ == "__main__": unittest.main()
