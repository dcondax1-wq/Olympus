"""Agency HQ, the owner's cockpit (wave 12-26, lane a-hq): tools/web_public/agency/{index.html, hq.js, hqcore.js, hq.css, sections.json, hq_data.json}.

    python -X utf8 -m tests.test_w26_a_hq       (about 2 s, no browser, no network)

a. sections.json: all 20 pages, every live page exists on disk (no dead link), every page that is not on disk is off; switching one on = one word
b. hq_data.json: prices equal agency/pricebook.json, the rates agency/pricing.json; every preview link exists; no phone, email or commission
c. node, hqcore.js: the pipeline counts only published shops and what he entered; a yes on the Agency tab follows him; a client on Offers counts
   once; the road equals agency/money.py; the 3 moves (promise first, deposit, no calls at the weekend); junk in, sane out; copy out and back
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agency import hq_data as HD  # noqa: E402
from agency import money as MM  # noqa: E402
from agency import pricebook as PB  # noqa: E402

AG = os.path.join(PB.ROOT, "tools", "web_public", "agency")
RES: list = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def rd(*p):
    with open(os.path.join(AG, *p), encoding="utf-8") as fh:
        return fh.read()


def there(href):
    p = os.path.join(AG, href)
    return os.path.isfile(os.path.join(p, "index.html") if href.endswith("/") else p)


def pages():
    doc = json.loads(rd("sections.json"))
    sec = doc["sections"]
    want = {"launch/", "showcase/", "demos/", "kit/film/", "factory/", "audit/", "seo/", "social/", "ads/", "reviews/", "email/", "offers/", "outreach/", "call.html", "leads/", "portal/", "intake/", "ops/", "expert/"}
    check("a. every agency page is on the list, each with a title, a plain line, a group and a live switch", want <= {s["href"] for s in sec.values()}
          and all(s["title"] and s["line"] and len(s["line"]) <= 60 and s["group"] in {g["id"] for g in doc["groups"]} and isinstance(s["live"], bool) for s in sec.values()))
    check("a. no dead link: every live page exists", all(there(s["href"]) for s in sec.values() if s["live"]), [k for k, s in sec.items() if s["live"] and not there(s["href"])])
    check("a. every summary the HQ asks for exists (no 404)", all(os.path.isfile(os.path.join(AG, s["href"], "summary.json")) for s in sec.values() if s["live"] and s["summary_file"]))
    html = rd("index.html")
    links = [x for x in re.findall(r'<a [^>]*href="([^"#]+)"', html[html.index('id="hq"'):html.index('id="crm"')]) if not x.startswith("http")]
    check("a. the links written in the page exist too", links and all(there(x) for x in links), links)
    check("a. my_leads.json (the PC's own file) is asked for only where the page was opened with ?mine=1", "!window.AGENCY_MINE ? null : getJSON('./my_leads.json')" in rd("agency.js") and "window.AGENCY_MINE" in html)
    css = rd("hq.css")
    small = [x for x in re.findall(r"(?:font-size:\s*|font:\s*\d+\s+)([\d.]+)rem", css) if float(x) * 16 < 13]
    check("a. no text under 13 px, no animation, nothing that moves by itself", not small and "@keyframes" not in css and not re.search(r"animation:(?! none)", css), small)


def data():
    d = json.loads(rd("hq_data.json"))
    p = HD.prices(PB.load())
    check("b. the prices are the price book's", all(d[k] == p[k] for k in p) and HD.main(["--check"]) == 0)
    a = MM.load_pricing()["assumptions"]
    check("b. the rates are agency/pricing.json's (32 calls a client, 3% leave a month)", d["rates"]["churn"] == a["care_churn_per_month"]
          and d["rates"]["dials_per_client"] == a["demo_views_per_sale"] * a["conversations_per_demo_view"] * a["dials_per_conversation"])
    check("b. every preview site it links exists", all(there(x) for x in d["sites"].values()), d["sites"])
    raw = json.dumps(d)
    check("b. nothing private: no phone, email or commission", not re.search(r"\(\d{3}\) ?\d{3}|@|commission", raw))
    check("b. no price typed by hand in the page or its code", not re.search(r"\$(1,?500|79|149|299|2,?500|500)\b", re.sub(r"<!--.*?-->", "", rd("index.html"), flags=re.S) + rd("hq.js") + rd("hqcore.js")))


JS = r"""
import * as Q from './hqcore.mjs'; import fs from 'fs';
const A = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), o = {}, T = '2026-12-28';   // a Monday
const data = Q.normData(A.data), S = Q.normSections(A.sections);
const bot = Q.normBot({ kind: 'agency-bot', made: '2026-12-28T03:00:00Z', sender_ready: false, area: { label: 'Frederick, MD area' }, pool: { eligible: 100, checked_tonight: { tried: 6, up: 2, down: 4 } },
  queue: [{ id: 'a', name: 'Sample A', town: 'Frederick', trade: 'HVAC', package: 'Starter site', why: ['No website'] }, { id: 'b', name: 'Sample B', package: 'Call engine' }, { id: 'c', name: 'Sample C', package: 'Starter site' }, { id: 'c', name: 'Twice' }, { id: '<x>', name: 'Bad' }, null] });
const mk = (deals, dec, calls, offers) => { const d = Q.follow(Q.normDeals(deals), bot, dec, calls, data, T); return [d, Q.pipeline({ bot, decisions: dec, deals: d, offers, data })]; };
const n = (p) => Object.fromEntries(p.rows.map((r) => [r.id, [r.n, r.usd]])), mv = (p, dow, hour, extra) => Q.moves({ pipe: p, bot, data, sections: S, today: T, dow, hour, ...extra }).slice(0, 3).map((m) => m.id);
let [d0, p0] = mk(null, {}, {});
o.empty = [n(p0), Q.money(p0, T), mv(p0, 1, 11), mv(p0, 0, 11)];
let [d1, p1] = mk(null, { a: { s: 'approve' }, b: { s: 'approve' }, c: { s: 'skip' } }, { b: 'yes' });
o.follow = [n(p1), d1.deals.a.auto === true, mv(p1, 1, 11), mv(p1, 6, 11)];
o.undo = Object.keys(Q.follow(d1, bot, { b: { s: 'approve' } }, { b: 'no' }, data, T).deals).join() + ':' + Q.follow(d1, bot, { b: { s: 'approve' } }, { b: 'no' }, data, T).deals.b.stage;
const gone = Q.normBot({ kind: 'agency-bot', queue: [] }); o.rotate = Object.keys(Q.follow(d1, gone, { a: { s: 'approve' }, b: { s: 'approve' } }, {}, data, T).deals).length;
let mine = Q.setDeal(d1, 'a', { stage: 'won' }, T); mine = Q.setDeal(mine, 'b', { stage: 'prop', next: '2026-12-26' }, T);
const p2 = Q.pipeline({ bot, decisions: { a: { s: 'approve' }, b: { s: 'approve' }, c: { s: 'skip' } }, deals: mine, offers: { clients: [{ name: 'Sample A', monthly: 79 }, { name: 'Other Shop', monthly: 100, start: '2026-01-01' }, { name: 'Left', monthly: 9, active: false }] }, data });
o.won = [n(p2), Q.money(p2, T), mv(p2, 1, 11), mine.deals.a.won, mine.deals.a.auto === undefined];
o.nothing = Q.setDeal(mine, 'a', { stage: 'lost' }, T).deals.a.won === undefined;
o.go = data.packages.map((p) => Q.toGo(5000, 0, p)).concat(Q.toGo(5000, 598, data.packages[1]), Q.toGo(5000, 6000, data.packages[1]));
o.road = [1, 3, 5, 8].map((k) => { const r = Q.road({ mrr: 0, perMonth: k, p: data.packages[0], churn: .03, goal: 5000, months: 12 }); return [r.rows[5].all, r.rows[11].all, r.total]; });
const E = { bot: null, data, desk: Q.normDesk({ list: [{ id: 'c1', made: '2026-12-02', pkg: 'callengine', pay: 'standard', done: {}, intake: { name: 'Sample Creek Plumbing', town: 'Frederick' } }, { id: 'c2', sample: true, pkg: 'starter', intake: { name: 'Practice' } }, { id: 'c3', pkg: 'starter', pay: 'no_upfront', done: { deposit: '2026-12-03' }, intake: { name: 'Sample N' } }, { intake: 5 }, null] }, A.book) };
const four = { offers: { clients: [{ name: 'sample creek plumbing', monthly: 120 }] }, close: Q.normClose({ deals: [{ id: 'r1', sent: '2026-12-01', status: '', data: { name: 'Sample Creek Plumbing', package: 'starter' } }] }, data), deals: Q.followLeads({ deals: { 'you-1': { name: 'Sample Creek Plumbing', stage: 'prop', setup: 1, monthly: 2 } } }, { x9: { s: 'won' } }, { leads: [{ id: 'x9', name: 'Sample Creek Plumbing.', town: 'Frederick, MD', pkg: { setup: 1500, monthly: 79 } }] }, data, T) };
const show = (p) => [Object.values(n(p)).reduce((a, x) => a + x[0], 0), p.by.won.n, Q.money(p, T).mrr, p.by.won.items.map((d) => d.from || 'hq').join()], bq = { queue: [{ id: 'q9', name: 'SAMPLE CREEK PLUMBING', town: 'Frederick', pkg: 'Starter site' }] };
o.once = [show(Q.pipeline({ ...E, ...four, bot: bq })), show(Q.pipeline({ ...E, desk: [], ...four, bot: bq })), show(Q.pipeline({ ...E, desk: [], ...four, deals: null })), show(Q.pipeline({ ...E, desk: [], ...four, deals: null, offers: null })), Q.sameShop({ name: 'A B', town: 'Frederick' }, { name: 'a.b', town: 'Hagerstown' })];
const mk2 = { x1: { s: 'interested', t: 1 }, x2: { s: 'called', t: 1 }, x3: { s: 'won', t: 1 } }, L100 = { leads: [{ id: 'x1', name: 'Lead One', pkg: { setup: 1500, monthly: 79 } }, { id: 'x2', name: 'Lead Two' }, { id: 'x3', name: 'Lead Three', pkg: { setup: 1500, monthly: 79 } }] };
const f1 = Q.followLeads(null, mk2, L100, data, T), f2 = Q.followLeads(f1, { x1: { s: 'no' }, x3: { s: 'won' } }, null, data, T); o.leads = [Object.entries(f1.deals).map(([k, d]) => k + d.stage).join(), Object.keys(f2.deals).join(), Q.wantsNames(mk2, null), Q.wantsNames(mk2, f1), Object.keys(Q.follow(f1, bot, {}, {}, data, T).deals).length];
o.junk = [Object.keys(Q.normDeals({ deals: { ok: { name: 'A', stage: 'call', setup: 'NaN', monthly: -4 }, '<b>': { name: 'x', stage: 'call' }, no: { stage: 'call' }, bad: { name: 'x', stage: 'zzz' } } }).deals).join(), Q.normBot('x'), Q.normData(7).packages.length, Q.normSections(null).length, Q.pipeline({ bot: null, decisions: 'x', deals: 'y', offers: 4, data: Q.normData(null) }).rows.length];
const dead = Q.normSections({ groups: [], sections: { x: { title: 'X', href: 'javascript:alert(1)', live: true }, y: { title: 'Y', href: '../../etc/', live: true }, z: { title: 'Z', href: 'https://a.example/', live: true } } }); o.href = dead[0].rows.map((r) => [r.href, r.live]);
o.copy = [Q.parseCopy(Q.copyOf(mine, T)).n, Q.parseCopy('{').ok, Q.parseCopy('{"kind":"x"}').ok];
o.team = Q.team({ bot, data, sections: S, sums: {}, pipe: p0 }).map((t) => t.id + ':' + t.state + ':' + (t.href ? 1 : 0));
o.off = Q.team({ bot: null, data, sections: S, sums: {}, pipe: p0 })[0].state;
const L = [...Q.logFor('a', 'call', 'talk', false, T), ...Q.logFor('b', 'call', 'call', true, T), ...Q.logFor('c', 'talk', 'prop', false, T), ...Q.logFor('d', '', 'call', false, T), { d: '2026-12-27', k: 'call', id: 'z' }, { d: 'x', k: 'call', id: 'z' }];
const many = [...Array(40)].map((_, i) => ({ d: '2026-12-01', k: 'call', id: 'q' + i })).concat({ d: T, k: 'won', id: 'q1' });
o.score = [Q.score(L, T), Q.score(many, T).own, Q.score(many.slice(20), T).own];
o.week = [Q.isoWeek(new Date(2026, 10, 20)), Q.isoWeek(new Date(2027, 0, 1))];
o.done = Q.moves({ pipe: p0, bot, data, sections: S, today: T, dow: 1, hour: 11 }).every((m) => m.text && m.why && m.id);
console.log(JSON.stringify(o));
"""


def core():
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in (("hqcore.mjs", rd("hqcore.js")), ("t.mjs", JS), ("in.json", json.dumps({"data": json.loads(rd("hq_data.json")), "sections": json.loads(rd("sections.json")), "book": json.loads(rd("portal", "book.json"))}))):
            with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
                fh.write(text)
        r = subprocess.run(["node", "t.mjs", "in.json"], cwd=tmp, capture_output=True, text=True, timeout=60)
    if r.returncode:
        check("c. node runs", False, r.stderr[-600:])
        return
    o = json.loads(r.stdout)
    st, ce = PB.pkg(PB.load(), "starter"), PB.pkg(PB.load(), "callengine")
    ys, yc = st["setup"] + 12 * st["monthly"], ce["setup"] + 12 * ce["monthly"]
    e = o["empty"]
    check("c. a new phone: 3 shops to decide at the price book's first year, nothing else counted, $0", e[0]["decide"] == [3, 2 * ys + yc] and all(e[0][k] == [0, 0] for k in ("call", "talk", "prop", "won", "lost"))
          and e[1] == {"mrr": 0, "setup": 0, "clients": 0, "warm": 0, "open": 0}, e)
    check("c. a new phone's moves: decide, the script, the emails' name and address", e[2] == ["decide", "script", "sender"] and e[3][:2] == ["decide", "script"], e[2:])
    f = o["follow"]
    check("c. a yes on the tab = to call, a yes on the phone = talking, a skip leaves", f[0]["call"] == [1, ys] and f[0]["talk"] == [1, yc] and f[0]["decide"] == [0, 0] and f[1] is True, f)
    check("c. Monday: proposal first, then the call; Saturday: the call waits, nothing says call now", f[2][:2] == ["talk-b", "call-a"] and f[3][0] == "talk-b" and f[3][1] != "call-a", f[2:])
    check("c. taken back on the tab = gone here; a 'not now' follows; a shop stays when the nightly list moves on", o["undo"] == "b:lost" and o["rotate"] == 2, (o["undo"], o["rotate"]))
    w = o["won"]
    check("c. a client: monthly plans add up, one on Offers with the same name counts once, one who left does not", w[1]["mrr"] == st["monthly"] + 100 and w[1]["clients"] == 2 and w[1]["setup"] == st["setup"] and w[0]["won"][0] == 2, w)
    check("c. a promise that is due comes first, then the deposit", w[2][:2] == ["due-b", "dep-a"] and w[3] == "2026-12-28" and w[4] is True and o["nothing"], w)
    check("c. windows to light: 64 Starter, 17 Call engine; 15 more with 2 clients; 0 past the goal", o["go"] == [64, 17, 64, 15, 0], o["go"])
    avg = {"setup": st["setup"], "monthly": st["monthly"]}
    want = [[round(MM.month_income(k, avg, .03, 6)), round(MM.month_income(k, avg, .03, 12)), MM.months_to(5000, k, avg, .03) or 0] for k in (1, 3, 5, 8)]
    check("c. the road is agency/money.py's maths to the dollar", all(abs(a - b) <= 1 for x, y in zip(o["road"], want) for a, b in zip(x, y)), (o["road"], want))
    check("c. junk in, sane out", o["junk"] == ["ok", None, 0, 0, 6], o["junk"])
    check("c. only a page of this folder can become a link", all(x == ["", False] for x in o["href"]), o["href"])
    check("c. a saved copy comes back; a broken or foreign file changes nothing", o["copy"] == [2, False, False], o["copy"])
    live = {k for k, s in json.loads(rd("sections.json"))["sections"].items() if s["live"]}
    check("c. the team: no agent of a page that is off is 'ready' or a link; no bot file = 'no news', never 'worked'",
          all((t.split(":")[1] == "soon") == (t.split(":")[0] not in live) for t in o["team"] if t.split(":")[0] in ("seo", "social", "ads", "reviews", "ops")) and o["off"] == "off" and o["done"], o["team"])
    w1, nu = o["once"], PB.load()["no_upfront"]["monthly"]
    check("c. one client on the desk, in Offers, in the closing room, typed here, marked Won in the Top 100 and on the nightly list = 1 client, the desk's monthly dollars once (a second desk client adds his own, a sample nothing)",
          w1[0] == [2, 2, ce["monthly"] + nu, "desk,desk"], w1)
    check("c. off the desk the same client still counts once: his Top 100 win, else Offers, else the open proposal at $0", w1[1] == [1, 1, st["monthly"], "hq"] and w1[2] == [1, 1, 120, "offers"] and w1[3] == [1, 0, 0, ""], w1)
    check("c. the same name in another town is another shop", w1[4] is False)
    check("c. Interested or Won on a Leads page comes in by itself, leaves when he takes the mark back", o["leads"] == ["x1talk,x3won", "x3", True, False, 2], o["leads"])
    s = o["score"]
    check("c. what he did: an answered or tried call counts once, last week stays out of this week; his own rate only from 30 calls and a client",
          s[0]["week"] == {"call": 2, "talk": 1, "prop": 1, "won": 0} and s[0]["calls"] == 3 and s[1:] == [40, 0], s)
    check("c. ISO weeks", o["week"] == ["2026-W47", "2026-W53"], o["week"])


def main():
    pages()
    data()
    core()
    print(f"\nw26_a_hq: {sum(RES)}/{len(RES)} " + ("ALL PASS" if all(RES) else "FAILED"))
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
