"""WHAT IS HIS STAYS HERE (2026-12-31): before anything goes to a page on the internet the engine says whether it is about his own people and matters.
The Breakers found 58 of their private lines on their way to Wikipedia.      python3 -X utf8 -m tests.test_core_own"""
import os, sys, tempfile
os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp()
from core import brain, missions, server, store, tools, tools_quick, tools_world
tools.load(); bad = n = 0
def check(name, ok, more=""):
    global bad, n
    n += 1; bad += not ok; print("PASS" if ok else "FAIL", name, "" if ok else more)
for s in ("Remember that my sister Nora Whitfield lives on Alder Street", "Remember that Maya likes dark green", "Remember that I owe Jules 40 dollars", "Remember that coffee keeps me awake", "Add a task: finish the preview for Pellwick tomorrow at 3",
          "add a task: call Theo Brandt on Friday", "note: Marcus wants the blue door", "journal: dinner with Priya went well", "save a contact: Devon Hale, 555-0133"): server.post("say", {"text": s, "agent": "jarvis"})
for _ in range(30): missions.work()
HIS = ("who is Nora", "tell me about Maya", "who is Theo Brandt", "who is Pellwick", "what is Nora's favourite food", "who is Marcus", "tell me about Priya", "who is Devon", "what was the therapy bill", "what's Robin's birthday", "explain the letter from the bank",
       "what bills do i have", "where is the spare key", "what is the electric bill", "whats the garage word", "who is the landlord", "what did the doctor say", "what is my rent", "is the paycheck in", "what was the thing Robin wanted", "who is Robin", "who's Robin?")
WORLD = ("who is Marie Curie", "what is photosynthesis", "who was Napoleon", "what is the capital of Peru", "tell me about black holes", "what is inflation", "what is coffee", "tell me about the moon", "what is a mortgage", "who wrote Dracula", "what is the bank of England",
         "what is the genetic code", "how does insurance work", "what's the bill of rights", "what is Newton's second law", "who invented the telephone", "how tall is Mount Everest", "what is a security code")
for q in HIS: check(f"his: {q}", server.GET["own"]({"q": q})["own"])
SCRAPS = ("whats her last name", "how many are left", "which one is bigger", "how much do they pay", "what about the second one", "why did you say that", "how long is that", "who else", "is the pc on", "what did the client want", "whats the difference", "how much is Pellwick paying", "how much does Devon owe", "what ink again")
for q in SCRAPS: check(f"half a sentence: {q}", server.GET["own"]({"q": q})["own"])
WORLD += ("how much do nurses make", "how much does the president get paid", "why do cats purr when they sleep", "what is milk made of", "why is the sky blue", "how do you boil an egg", "what do you call a baby kangaroo", "is a tomato a fruit", "how long do turtles live", "who won the world cup in 1998", "what is the longest river")
for q in WORLD: check(f"the world's: {q}", not server.GET["own"]({"q": q})["own"])
def none(*a, **k): raise tools.Refused("No AI here.", "not_ready")
brain.phone, brain.claude, brain.gpt = None, none, none            # no AI: the road that ends at Wikipedia
asked = []; tools_world.get = lambda u: asked.append(u)          # the one door to Wikipedia: nothing really goes out here
def through(q):
    asked.clear()
    try: brain.ask(q)
    except Exception as e: print("   ", type(e).__name__, str(e)[:120])
    return len(asked)
check("a question about the world does go out (so the next check proves something)", through("who was Napoleon") > 0)
out = [q for q in HIS + SCRAPS if through(q)]; check("none of his lines goes out through the engine", not out, out)
print(f"{n - bad}/{n}"); sys.exit(bool(bad))
