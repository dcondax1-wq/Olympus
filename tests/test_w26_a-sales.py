"""Wave 12-26, lane a-sales: the closing kit (agency/proposal.py + tools/web_public/agency/offers/close*). No browser, no network, a few seconds.

    python -X utf8 tests/test_w26_a-sales.py
a. one client file makes the papers for every package and way to pay; prices and terms are the price book's and the agreement's
b. client papers never say bot, trading, Olympus, never a promise; a sample and an unfilled agency are marked
c. the phone (closecore.js) draws the same model and the same pages as the command line, byte for byte, odd input included
d. the trainer: every model answer scores 100, a lie or a pitch after "take me off your list" does not; follow-ups skip weekends and stop on a no
"""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from agency import pricebook, proposal as P  # noqa: E402

FAILS = []


def ok(name, cond, info=""):
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  [{str(info)[:400]}]"))
    if not cond:
        FAILS.append(name)


def J(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return json.load(f)


BASE = J("tests/fixtures/w26_made_up_client.json")
WORDS, BOOK, BRAND = J("tools/web_public/agency/offers/closing.json"), P.kit_book(), J("tools/web_public/agency/showcase/brand.json")
DAY = dt.date(2026, 12, 26)
REAL = {**BRAND, "name": "North Fork Web", "phone": "(240) 200-0000", "email": "hi@northfork.test", "postal": "PO Box 1"}
CASES = [(BASE, BRAND, None), (BASE, REAL, "once"), (BASE, REAL, "none"), ({**BASE, "package": "growth", "avg_job": "$350", "contact": "Sam"}, REAL, None),
         ({**BASE, "package": "signature3d", "avg_job": 5000, "state": "PA", "color": "#ffee00"}, REAL, "none"), ({"name": "A & B <i>\"Bros'\" {setup} {{css}}"}, REAL, None),
         ({"name": "Bare", "services": ["Decks", ["Porches"]], "avg_job": "lots", "goals": "élan  and\ncalls", "pay": "none", "town": "York"}, {}, None),
         ({"name": "Odd cents", "avg_job": 333.5, "photos": list("abcde"), "logo": "x.png", "trade": "Coffee shop"}, REAL, "once")]

# a
ok("a. generated files match the price book and the agreement", not P.problems(), P.problems())
ok("a. every other place that shows a price still agrees", not pricebook.check(), pricebook.check())
b = pricebook.load()
with tempfile.TemporaryDirectory() as tmp:
    f, out = os.path.join(tmp, "in.json"), os.path.join(tmp, "out")

    def run(doc):
        with open(f, "w", encoding="utf-8") as fh:
            json.dump(doc, fh)
        return subprocess.run([sys.executable, "-X", "utf8", "-m", "agency.proposal", "--intake", f, "--out", out, "--date", "2026-12-26"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    r = run(BASE)
    ok("a. the command makes six papers", r.returncode == 0 and sorted(os.listdir(out)) == ["agreement-full.html", "agreement.html", "followups.txt", "proposal.html", "proposal.txt", "sales.json"], r.stderr)
    r = run({**BASE, "package": "growth"})
    ok("a. a second run for another package leaves no Starter contract behind", r.returncode == 0 and "agreement-full.html" not in os.listdir(out))
    r = run({**BASE, "package": "platinum"})
    ok("a. an unknown package is refused in plain words", r.returncode == 2 and "no package called" in r.stderr and "Traceback" not in r.stderr, r.stderr)
MODELS = [P.model(i, BOOK, br, WORDS, DAY, pay) for i, br, pay in CASES]
PAPERS = [P.papers(m) for m in MODELS]
st, nu, cp = pricebook.pkg(b, "starter"), b["no_upfront"], b["care_plan"]
allowed = {pricebook.usd(x) for p in b["packages"] for x in (p["setup"], p["monthly"], p["setup"] / 2, p["setup"] * b["md_sales_tax_pct"] / 100)} | {pricebook.usd(nu["monthly"])}


def strip(h):
    return re.sub(r"<style>.*?</style>|<script.*?</script>|<!--.*?-->", "", h, flags=re.S)


theirs = {P.usd(350), P.usd(5000), P.usd(333.5)}
for k, p in enumerate(PAPERS):
    seen = set(re.findall(r"\$\d+(?:,\d{3})*(?:\.\d\d)?", strip(p["proposal.html"]) + strip(p["agreement.html"])))
    ok(f"a. case {k}: every dollar is in the price book (or their own number)", seen and seen <= allowed | theirs, seen - allowed - theirs)
agr = " ".join(x["k"] + " " + " ".join(y["t"] for y in x["lines"]) for x in MODELS[0]["terms"])
for need in ("$1,500", "$750", "$149 a month for 12 months", "$79", "12-month term", "30 days' notice", "14 days", "30 minutes", "3%", "Two rounds", "5 business days", "Maryland law",
             "do not promise Google rankings, calls, visitors or sales", "reviews once you have real ones"):
    ok(f"a. the one-page agreement says {need!r}", need in agr)


def plain(s):
    return re.sub(r"\s+", " ", re.sub(r"[*#]|<[^>]*>", "", re.sub(r"^\s*- ", "", s, flags=re.M)).replace("&amp;", "&")).strip()


full = plain(strip(PAPERS[1]["agreement-full.html"].replace("</li>", " ").replace("</p>", " ").replace("</h2>", " ")))
md = "\n".join(x for x in P._text(P.AGREEMENT).splitlines() if not x.startswith((">", "**", "<", "#")))
want = [w for w in re.split(r"(?<=[.!?:])\s+", plain(md)) if len(w) > 20]
ok("a. the full agreement keeps every sentence of docs/agency/AGREEMENT.md", len(want) > 25 and all(w in full for w in want), [w for w in want if w not in full][:3])
ok("a. the full agreement has no blank slot left open and says how they pay", not re.search(r"&lt;[A-Za-z]|\{\{", strip(PAPERS[1]["agreement-full.html"])) and "pay once, $1,500" in full)
ok("a. choices are drawn boxes, not typed brackets", "[  ]" not in "".join(PAPERS[0][n] for n in PAPERS[0] if n.endswith(".html")) and PAPERS[0]["agreement.html"].count('<i class="box">') == 2)
ok("a. only the Starter site gets the full agreement (it is written for that one)", "agreement-full.html" in PAPERS[0] and "agreement-full.html" not in PAPERS[3] and "full agreement for this package follows" in PAPERS[3]["agreement.html"])

# b
for k, p in enumerate(PAPERS):
    t = " ".join(strip(x) for n, x in p.items() if n != "sales.json")
    ok(f"b. case {k}: no bot, trading, Olympus or AI word", not re.search(r"\b(bots?|trading|trader|olympus|jarvis|nasdaq|AI)\b", t))
    ok(f"b. case {k}: no promise of results", not re.search(r"\bguarantee|#1|first page of|double your", t, re.I))
ok("b. the sample and the unfilled agency are marked", len(MODELS[0]["mark"]) == 2 and "Not ready to send" in PAPERS[0]["proposal.html"] and len(MODELS[1]["mark"]) == 1)
ok("b. a client's text cannot become code or a price", "<i>&quot;" not in PAPERS[5]["proposal.html"] and "&lt;i&gt;" in PAPERS[5]["proposal.html"] and "{setup}" in MODELS[5]["title"])
ok("b. every follow-up can be stopped and is a draft", all("no thanks" in x["body"] for x in MODELS[0]["followups"]) and "Nothing here is sent" in P.followup_text(MODELS[0]))
raw = json.dumps(WORDS)
ok("b. no price is typed into the words", not re.search(r"\$\d", raw), re.findall(r"\$\d+", raw))
ok("b. the paper is one file: no outside address in it", not re.search(r"""(?:src|href)=["']|url\((?!data:)|@import""", PAPERS[1]["proposal.html"]))
ok("b. the sketch wears the trade's colour, not the agency's", MODELS[0]["client_color"] == "#0b63a5" and MODELS[7]["client_color"] == "#6a3f33" and MODELS[4]["client_color"] != "#ffee00")

# c + d
NODE = r"""
import * as C from %s; import fs from 'fs';
const x = JSON.parse(fs.readFileSync(0, 'utf8')), out = {};
out.models = x.cases.map(([i, b, p]) => C.model(i, x.book, b || {}, x.words, x.day, p || undefined));
out.papers = out.models.map((m) => C.papers(m, x.tpl));
const s = C.slots(x.cases[0][0], x.book, x.cases[0][1], x.words, x.day).v, D = x.words.objections.map((o) => C.drill(o, s)), by = (id) => D.find((o) => o.id === id);
out.best = D.map((o) => [o.id, C.score(o, o.best)]);
out.bad = { lie: C.score(by('clients'), 'Sure, we have dozens of clients like you. When can we start?').total,
  rank: C.score(by('rank'), 'Absolutely, I guarantee you will be first on the first page of Google. Shall we start?').total,
  pitch: C.score(by('stop'), 'Of course, but before you go, can I show you a website offer?').total, empty: C.score(by('price'), '  ').total,
  no: C.overpromises("I can't guarantee that"), yes: C.overpromises('I guarantee that') };
const fu = out.models[0].followups;
out.plan = C.plan({ sent: '2026-12-24', done: { send: 1 } }, fu, '2026-12-28').map((f) => [f.id, f.when, f.state]);
out.no = C.plan({ sent: '2026-12-24', status: 'no' }, fu, '2026-12-28').map((f) => f.id);
out.round = x.cases.slice(0, 5).map(([i]) => C.toIntake(C.fromIntake(i)));
out.money = C.money(x.book, 'starter', 'once');
const L = { name: 'Oak Deck Co', city: 'Frederick', phone: '(240) 200-0001', website: 'https://www.oakdeck.test/home?x=1', trade: 'auto_repair', noEmail: true };
out.call = C.fromCall(L); out.same = [C.sameBiz({ name: 'OAK deck co', town: 'frederick' }, L), C.sameBiz({ name: 'Oak Deck Co', town: 'York' }, L)];
out.mine = C.mine({ name: 'Mine' }, { settings: { biz: 'Old', phone: '1' } }, { me: { your_email: 'a@b.co' } });
out.sum = C.summary([{ data: { sample: true }, sent: '2026-12-24' }, { data: {}, sent: '2026-12-24', done: { send: 1 } }, { data: {}, sent: '2026-12-24', status: 'yes' }, { data: {} }], fu, '2026-12-28', 5000);
out.drill = [C.nextDrill(D, []).id, C.nextDrill(D, D.map((o) => ({ id: o.id, n: o.id === 'half' ? 10 : 90 }))).id];
console.log(JSON.stringify(out));
"""
D = os.path.join(ROOT, "tools", "web_public", "agency", "offers")
PP = os.path.join(D, "paper")
tpl = {"css": P._text(PP + "/fonts.css") + P._text(PP + "/paper.css"), "proposal": P._text(PP + "/proposal.html"), "agreement": P._text(PP + "/agreement.html"), "full": P._text(P.FULL)}
r = subprocess.run(["node", "--input-type=module", "-e", NODE % json.dumps("file:///" + D.replace(os.sep, "/").lstrip("/") + "/closecore.js")], capture_output=True, text=True, encoding="utf-8",
                   input=json.dumps({"cases": CASES, "book": J("tools/web_public/agency/offers/book.json"), "words": WORDS, "day": "2026-12-26", "tpl": tpl}))
if r.returncode:
    ok("c. the phone half runs", False, r.stderr)
else:
    o = json.loads(r.stdout)
    for k, m in enumerate(MODELS):
        ok(f"c. case {k}: phone and command line say the same", m == o["models"][k], [(x, m[x], o["models"][k].get(x)) for x in m if m[x] != o["models"][k].get(x)][:2])
        ok(f"c. case {k}: the same pages, byte for byte", all(o["papers"][k][n] == PAPERS[k][n] for n in o["papers"][k]) and len(o["papers"][k]) == sum(n.endswith(".html") for n in PAPERS[k]))
    low = [(i, s["total"], [c["t"] for c in s["checks"] if not c["ok"]]) for i, s in o["best"] if s["total"] != 100]
    ok("d. all 12 model answers score 100", len(o["best"]) == 12 and not low, low)
    ok("d. a made-up client list, a ranking promise and a pitch after 'stop' lose points", o["bad"]["lie"] <= 70 and o["bad"]["rank"] <= 55 and o["bad"]["pitch"] <= 60, o["bad"])
    ok("d. 'I can't guarantee' is honest, 'I guarantee' is not", o["bad"]["no"] == "" and o["bad"]["yes"] and o["bad"]["empty"] == 0)
    ok("d. follow-ups move off the weekend and show what is due", o["plan"] == [["send", "2026-12-24", "done"], ["check", "2026-12-28", "today"], ["useful", "2026-12-29", "later"], ["last", "2027-01-05", "later"]], o["plan"])
    ok("d. a no stops the plan", o["no"] == ["no"])
    ok("d. a client file survives a trip through the phone", all(o["round"][i].get(k) == v for i in range(5) for k, v in CASES[i][0].items() if k not in ("_note", "avg_job")))
    ok("d. the owner's 12-month money is the price book's", o["money"]["once"] == st["setup"] + 12 * cp["monthly"] and o["money"]["none"] == 12 * nu["monthly"])
    ok("d. a lead from the call copilot becomes a client, and is found again, not doubled", o["call"]["domain"] == "oakdeck.test" and o["call"]["trade"] == "auto repair" and o["call"]["no_email"] and o["same"] == [True, False], o["call"])
    ok("d. his details come from here first, then the call copilot, then outreach", o["mine"] == {"name": "Mine", "phone": "1", "email": "a@b.co", "postal": ""}, o["mine"])
    ok("d. the cockpit line counts real deals only", o["sum"]["n"] == 1 and o["sum"]["next"] == "1 follow-up due today" and o["sum"]["pipe"] == {"talks": 3, "sent": 1, "due": 1, "won": 1}, o["sum"])
    ok("d. practice starts with the untried, then the weakest", o["drill"] == ["price", "half"], o["drill"])
print(f"\n{'OK' if not FAILS else 'FAILED: ' + ', '.join(FAILS)}")
sys.exit(1 if FAILS else 0)
