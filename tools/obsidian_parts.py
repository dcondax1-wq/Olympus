"""ZEUS Brain, the new parts of Olympus (night-1225-obsidian; owner 12-25: "Claude and Olympus should be connected with obsidian as a
whole"). tools/obsidian_brain.py calls it; one hub note per part, linked from ZEUS Home, plus its most useful findings as short notes:

    ZEUS Kalshi Lab   docs/kalshilab + tools/web_public/kalshilab/data (one note per strategy: idea, evidence, verdict)
    ZEUS Deep Field   tools/web_public/deepfield/data (results after the doubt tests, what holds, open questions, day types, paper watch)
    ZEUS Data hubs    tools/web_public/renaissance/intel/registry.json (one note per category: every hub, its state, what it waits for)
    ZEUS Order flow   research/flowbase (one note per region, the grade A facts, the 15 that matter)
    ZEUS JARVIS       tools/web_public/jarvis/book.js + docs/JARVIS_PROOF.md (what the book covers, every exam)

Rules (the brain's): deterministic (no clock, dates come from the files), scrub() on every note, every [[link]] resolves, a missing file
means no note. vault/ is PUBLIC: no money of his (the lab's bankroll and paper account are never read), no account ids, no hidden bot
(ok()), no raw prices. At most about 60 notes in all (MAX_NOTES, tested).
Tests: python -X utf8 -m tests.test_obsidian_claude
"""
from __future__ import annotations

import os
import re

SITE = "https://dcondax1-wq.github.io/"
WEB = os.path.join("tools", "web_public")
LAB = os.path.join(WEB, "kalshilab", "data")
LAB_DOCS = os.path.join("docs", "kalshilab")
DEEP = os.path.join(WEB, "deepfield", "data")
REGISTRY = os.path.join(WEB, "renaissance", "intel", "registry.json")
FLOW = os.path.join("research", "flowbase")
BOOK = os.path.join(WEB, "jarvis", "book.js")
PROOF = os.path.join("docs", "JARVIS_PROOF.md")
MAX_NOTES = 60
_HIDE = re.compile(r"(?i)blitz|bankroll")
STATE_WORD = {"live": "live", "partial": "partly", "needs": "waiting", "planned": "planned"}


def ok(s) -> bool:
    """False for a text that must not be in the public vault (the hidden bot, his bankroll)."""
    return not _HIDE.search(str(s or ""))


def short(s: str, n: int = 74) -> str:
    """The first words of a claim, cut at a word, as a note name."""
    s = re.sub(r"\s+", " ", str(s or "")).strip(" .")
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0].rstrip(" ,;:")


def n0(v) -> str:
    return f"{v:,}" if isinstance(v, int) and not isinstance(v, bool) else str(v if v is not None else "-")


def pct(v, sign: bool = True) -> str:
    return f"{100 * v:{'+' if sign else ''}.1f}%" if isinstance(v, (int, float)) and not isinstance(v, bool) else "-"


class Parts:
    def __init__(self, b, ob):
        self.b, self.ob, self.root = b, ob, b.root
        self.made = []            # every note name
        self.hubs = []            # (hub note, one line) for ZEUS Home

    # -- helpers
    def js(self, *p):
        d = self.ob.read_json(os.path.join(self.root, *p), None)
        return d if isinstance(d, dict) else {}

    def md(self, *p) -> str:
        return self.ob.read_text(os.path.join(self.root, *p))

    def t(self, s, n: int = 600) -> str:
        s = self.ob.unlink_md(self.ob.oneline(s, n))
        return s if ok(s) else ""

    def day(self, s) -> str:
        m = re.match(r"^(20\d\d-\d\d-\d\d)", str(s or ""))
        return m.group(1) if m else ""

    def dl(self, s) -> str:
        d = self.day(s)
        return self.ob.link(f"Day {d}", d) if d in self.b.day_set else (d or "-")

    def see(self, *names) -> str:
        return " · ".join(self.ob.link(n) for n in names if n in self.b.names or n == "ZEUS Home")

    def add(self, folder, name, lines):
        name = self.b.add(folder, name, "\n".join(x for x in lines if x is not None))
        self.made.append(name)
        return name

    def hub(self, name, line, lines):
        self.add("", name, lines)
        self.hubs.append((name, line))

    def page(self, path, label) -> str:
        return f"[{label}]({SITE}{path})"

    # ================================================================ Kalshi Lab
    def kalshilab(self):
        ob = self.ob
        S = self.js(LAB, "strategies.json")
        items = [s for s in (S.get("strategies") or []) if isinstance(s, dict) and s.get("name") and ok(s.get("name"))]
        summ = self.md(LAB_DOCS, "EXECUTIVE_SUMMARY.md")
        if not items and not summ:
            return
        date = self.day(S.get("at"))
        rows, notes = [], []
        for s in sorted(items, key=lambda s: (s.get("rank") or 99, str(s.get("id")))):
            name = ob.fname(f"Lab {s['name']}")
            x = s.get("numbers") or {}
            net = x.get("netPer$1")
            rng = f"{pct(x.get('ciLow'))} to {pct(x.get('ciHigh'))}" if isinstance(x.get("ciLow"), (int, float)) else "-"
            nums = [[a, v] for a, v in (("Bets", n0(x.get("bets")) if x.get("bets") else None), ("Won", pct(x.get("winRate"), False) if x.get("winRate") else None),
                                        ("Average price", f"{100 * x['avgPrice']:.0f}c" if x.get("avgPrice") else None),
                                        ("Net per $1 after fees", pct(net) if net is not None else None), ("Likely range", rng if rng != "-" else None)) if v]
            self.add("Kalshi Lab", name, [
                ob.front(["zeus/kalshilab", "market/kalshi", f"proof/{ob.tagify(s.get('levelName'))}"], type="lab-strategy", date=date or None, rank=s.get("rank")),
                f"# {self.t(s['name'])}", "", ob.callout("abstract", f"Rank {s.get('rank')} · {self.t(s.get('levelName'))}", [self.t(s.get("verdict"))]), "",
                f"**The idea.** {self.t(s.get('hypothesis'))}", "", f"**How.** {self.t(s.get('edge'))}" if s.get("edge") else None, "",
                f"**What the test says.** {self.t(s.get('evidence'), 900)}", "", ob.md_table(["Number", "Value"], nums) or None, "",
                f"**What kills it.** {self.t(s.get('fails'))}" if s.get("fails") else None,
                f"**Risk.** {self.t(s.get('risk'))}" if s.get("risk") else None, "",
                f"Back to {ob.link('ZEUS Kalshi Lab')} · {self.see('ZEUS Kalshi')}"])
            notes.append(name)
            rows.append([s.get("rank"), ob.link(name, s["name"]), self.t(s.get("levelName")), pct(net) if net is not None else "-", rng, self.t(s.get("verdict"), 140)])
        m = re.search(r"\*\*Bottom line:\s*(.+?)\*\*\s*(.*)", summ)
        bottom = f"{m.group(1)} {m.group(2)}".strip() if m else "Paper only."
        bottom = bottom[:1].upper() + bottom[1:]
        sur = [self.t(x[2:], 400) for x in ob.section(summ, r"surprises").splitlines() if x.startswith("- ")]
        qa = [self.t(re.sub(r"^\d+\. |\*\*", "", x), 420) for x in summ.splitlines() if re.match(r"^\d+\. ", x) and not re.search(r"(?i)capital|responsible", x)]
        st = self.md(LAB_DOCS, "PROJECT_STATUS.md")
        scan = re.search(r"([\d,]+) events,\s*([\d,]+) markets, ([\d,]+) order books, ([\d,]+) ideas priced, \*\*(\d+) worth", st)
        self.hub("ZEUS Kalshi Lab", f"{len(items)} strategies tested on paper, none proven", [
            ob.front(["zeus/kalshilab", "market/kalshi"], type="part", date=date or None, strategies=len(items)), "# Kalshi Lab", "",
            ob.callout("warning", "Paper only: real orders are off", [self.t(bottom)]), "",
            f"Last full scan: {scan.group(1)} events, {scan.group(2)} markets, {scan.group(3)} order books, {scan.group(4)} ideas priced, {scan.group(5)} worth a paper bet." if scan else None, "",
            "## Every strategy, best first", "", ob.md_table(["#", "Strategy", "Proof", "Net per $1", "Likely range", "Verdict"], rows), ""]
            + (["## The questions that matter", ""] + ["- " + q for q in qa if q] + [""] if qa else [])
            + (["## What surprised us", ""] + [f"- {x}" for x in sur if x] + [""] if sur else [])
            + ["## Where", "", f"- Page: {self.page('kalshilab/', 'Kalshi Lab')}", "- Files: `docs/kalshilab/`, `kalshilab/`", f"- See also: {self.see('ZEUS Kalshi', 'Kalshi K8', 'ZEUS Home')}"])

    # ================================================================ Deep Field
    def deepfield(self):
        ob = self.ob
        K, U, R, S, Q = (self.js(DEEP, f + ".json") for f in ("skeptic", "unknown", "regimes", "strategies", "status"))
        if not (K and U):
            return
        date = self.day(U.get("at"))
        fr = lambda typ, **kw: ob.front(["zeus/deepfield", "market/nq"], type=typ, date=date or None, **kw)  # noqa: E731
        back = f"Back to {ob.link('ZEUS Deep Field')}"
        names = []
        funnel = [x for x in (K.get("funnel") or []) if isinstance(x, dict)]
        lw = K.get("luckWorlds") or {}
        best = next((m for m in (lw.get("measures") or []) if isinstance(m, dict) and m.get("id") == "bestT"), {})
        names.append((self.add("Deep Field", "Deep Field - nothing beats luck yet", [
            fr("deep-result"), "# Nothing beats luck yet", "", ob.callout("failure", "The short answer", [
                f"{n0(funnel[0].get('n'))} strategies were tried and {n0(funnel[-1].get('n'))} still stand once every try is counted."] if funnel else ["-"]), "",
            ob.md_table(["Step", "Rules left"], [[self.t(x.get("k")), n0(x.get("n"))] for x in funnel]), "",
            f"**The coin-flip worlds.** {self.t(lw.get('how'))}" if lw.get("how") else None, "",
            f"The best rule scored t {best.get('real')} on real data. In {lw.get('worlds')} worlds made of luck the best rule usually scored {best.get('luckTypical')}, up to {best.get('luckBest')}." if best else None, "",
            "## What broke the rules", "", ob.md_table(["Test", "Rules broken"], [[self.t(x.get("test")), n0(x.get("n"))] for x in (K.get("brokenBy") or [])]), "", back]),
            "how many rules survived each doubt test"))
        con = [a for a in (U.get("anomalies") or []) if isinstance(a, dict) and a.get("status") == "confirmed pattern" and ok(a.get("text"))]
        cn = U.get("counts") or {}
        kinds = cn.get("by_kind") or {}
        names.append((self.add("Deep Field", "Deep Field - size can be read, direction cannot", [
            fr("deep-result", patterns=len(con)), "# Size can be read, direction cannot", "", ob.callout("success", f"{n0(cn.get('confirmed'))} patterns held in two separate periods", [self.t(U.get("headline"))]), "",
            ob.md_table(["About", "Tried", "Held twice"], [[k, n0(v.get("tried")), n0(v.get("confirmed"))] for k, v in sorted(kinds.items())]), "",
            "A pattern is a fact about the day, not a trade by itself.", "", "## The patterns that held", "",
            ob.md_table(["Pattern", "Known at", "About", "Why"], [[self.t(a.get("text"), 200), a.get("known"), a.get("kind"), self.t(a.get("why"), 140)] for a in con[:40]]), "", back]),
            "what the night and the open tell about the day"))
        qs = [q for q in (U.get("questions") or []) if isinstance(q, dict) and q.get("q") and ok(q.get("answer"))]
        names.append((self.add("Deep Field", "Deep Field - the big questions", [
            fr("deep-result", questions=len(qs)), "# The big questions, answered from the data", ""]
            + [x for q in qs for x in (ob.callout("question", self.t(q["q"], 200), [f"**{self.t(q.get('status'))}** (n {n0(q.get('n'))}). {self.t(q.get('answer'), 700)}"]), "")] + [back]), f"{len(qs)} questions, each with its answer"))
        cs = [c for c in (U.get("concepts") or []) if isinstance(c, dict) and ok(c.get("name"))]
        names.append((self.add("Deep Field", "Deep Field - ideas everyone teaches", [
            fr("deep-result", ideas=len(cs)), "# Ideas everyone teaches, tested plainly on NQ", "", "One micro, costs in, the plainest form of each idea.", "",
            ob.md_table(["Idea", "Trades", "PF", "$ a trade", "Verdict"], [[self.t(c.get("name"), 120), n0(c.get("n")), c.get("pf"), ob.usd(c.get("usd_per_mnq"), True), self.t(c.get("verdict"))] for c in cs]), "",
            f"See {self.see('ZEUS Lessons', 'ZEUS Order flow') or '-'}", "", back]), f"{len(cs)} classic ideas and their real numbers"))
        rs = [s for s in (R.get("states") or []) if isinstance(s, dict)]
        if rs:
            names.append((self.add("Deep Field", "Deep Field - kinds of days", [
                fr("deep-result", states=len(rs)), "# The kinds of days", "", ob.callout("abstract", "What they tell", [self.t(R.get("verdict"))]), "",
                ob.md_table(["Kind", "Share of days", "Usual cash range", "Trend days"], [[self.t(s.get("name")), pct(s.get("share"), False), f"{s.get('range_pts'):.0f} points" if isinstance(s.get("range_pts"), (int, float)) else "-", pct(s.get("trend_day"), False)] for s in rs]), "", back]),
                f"{len(rs)} kinds, from quiet to storm"))
        fw = [s for s in (S.get("items") or []) if isinstance(s, dict) and s.get("status") == "Forward Testing" and ok(s.get("name"))]
        if fw:
            names.append((self.add("Deep Field", "Deep Field - watched on paper", [
                fr("deep-result", rules=len(fw)), "# Watched on paper, not proven", "",
                ob.md_table(["Rule", "When and how", "Why it is watched"], [[f"{s.get('id')} {self.t(s.get('name'))}", self.t(", ".join(str((s.get('dna') or {}).get(k)) for k in ("trigger", "direction", "timing") if (s.get("dna") or {}).get(k)), 200),
                                                                          self.t(s.get("why"), 260)] for s in fw]), "", back]), f"{len(fw)} frozen rules, nothing real"))
        ses, c = Q.get("sessions") or {}, Q.get("counts") or {}
        self.hub("ZEUS Deep Field", f"{n0(c.get('strategies') or K.get('tries', {}).get('strategies'))} NQ rules tried, none proven", [
            fr("part"), "# Deep Field, the NQ research engine", "",
            ob.callout("abstract", "Where it stands", [f"{n0(c.get('strategies'))} strategies and {n0(c.get('relations'))} questions tried on {n0(ses.get('n'))} NQ sessions ({ses.get('from')} to {ses.get('to')}).",
                                                      "No rule is proven. The size of a day can be read ahead, its direction cannot."] if c else ["-"]), "",
            "## What it found", ""] + [f"- {ob.link(n)}: {w}" for n, w in names]
            + ["", "## Where", "", f"- Page: {self.page('deepfield/', 'Deep Field')}", "- Run: `python -m deepfield run --minutes 6`", "- Files: `deepfield/`, `docs/deepfield/`",
               f"- See also: {self.see('ZEUS Findings', 'ZEUS Lessons', 'ZEUS Markets', 'ZEUS Home')}"])

    # ================================================================ the Data hubs
    def datahubs(self):
        ob = self.ob
        G = self.js(REGISTRY)
        cats = [c for c in (G.get("categories") or []) if isinstance(c, dict) and c.get("id")]
        hubs = [h for h in (G.get("hubs") or []) if isinstance(h, dict) and h.get("name") and ok(h.get("name")) and ok(h.get("line"))]
        if not cats or not hubs:
            return
        cname = {c["id"]: ob.fname(f"Data {c.get('name')}") for c in cats}
        by = {h.get("id"): h for h in hubs}
        see = {"olympus": ("ZEUS Apps", "ZEUS State"), "jarvis": ("ZEUS JARVIS",), "trading": ("ZEUS Trades", "ZEUS Deep Field"), "market": ("ZEUS Markets", "ZEUS Order flow"),
               "knowledge": ("ZEUS Findings", "ZEUS Lessons"), "agency": ("ZEUS Business",), "money": ("ZEUS Business",), "cross": ("ZEUS Decisions",)}
        rows = []
        for c in cats:
            hs = sorted([h for h in hubs if h.get("cat") == c["id"]], key=lambda h: (h.get("n") or 0, str(h.get("id"))))
            if not hs:
                continue
            near = sorted({by[x]["cat"] for h in hs for x in (h.get("links") or []) if x in by and by[x].get("cat") in cname and by[x]["cat"] != c["id"]})
            cnt = {s: sum(1 for h in hs if h.get("state") == s) for s in ("live", "partial", "needs", "planned")}
            n = self.add("Data hubs", cname[c["id"]], [
                ob.front(["zeus/datahubs", f"data/{ob.tagify(c['id'])}"], type="data-category", hubs=len(hs), live=cnt["live"]), f"# Data: {self.t(c.get('name'))}", "",
                ob.callout("abstract", self.t(c.get("line")) or "-", [f"{len(hs)} hubs: {cnt['live']} live, {cnt['partial']} partly, {cnt['needs'] + cnt['planned']} waiting."]), "",
                ob.md_table(["Hub", "What it shows", "State", "What it waits for"], [[self.page(f"renaissance/hub.html?id={h.get('id')}", self.t(h["name"])), self.t(h.get("line")),
                                                                                  STATE_WORD.get(h.get("state"), "-"), self.t(h.get("needs"), 160) or "-"] for h in hs]), "",
                "Next to: " + ", ".join(ob.link(cname[x]) for x in near) if near else None, "",
                f"Back to {ob.link('ZEUS Data hubs')} · {self.see(*see.get(c['id'], ()), 'ZEUS Home')}"])
            rows.append([ob.link(n, c.get("name")), self.t(c.get("line")), len(hs), cnt["live"], cnt["partial"], cnt["needs"] + cnt["planned"]])
        tot = {s: sum(1 for h in hubs if h.get("state") == s) for s in STATE_WORD}
        self.hub("ZEUS Data hubs", f"{len(hubs)} hubs, {tot['live']} live", [
            ob.front(["zeus/datahubs"], type="part", hubs=len(hubs), live=tot["live"]), "# Data hubs", "",
            ob.callout("abstract", f"{len(hubs)} hubs in {len(rows)} groups", [f"{tot['live']} live, {tot['partial']} partly, {tot['needs'] + tot['planned']} waiting for data. The numbers live on the pages, not here."]), "",
            ob.md_table(["Group", "What it answers", "Hubs", "Live", "Partly", "Waiting"], rows), "", "## Where", "",
            f"- Pages: {self.page('renaissance/data.html', 'Data')} · {self.page('renaissance/observatory.html', 'Observatory')}", f"- See also: {self.see('ZEUS Markets', 'ZEUS Apps', 'ZEUS Home')}"])

    # ================================================================ order flow
    def orderflow(self):
        ob = self.ob
        F = self.js(FLOW, "KNOWLEDGE.json")
        B = self.js(FLOW, "brain.json")
        fs = [f for f in (F.get("findings") or []) if isinstance(f, dict) and f.get("claim") and ok(f"{f.get('claim')} {f.get('effect')} {f.get('so_what')} {f.get('money')}")]
        regs = [r for r in (B.get("regions") or []) if isinstance(r, dict) and r.get("id")]
        if not fs or not regs:
            return
        date, by = self.day(F.get("asof")), {f.get("id"): f for f in fs}
        W = (B.get("words") or {}).get("grade") or {}
        rn = {r["id"]: ob.fname(f"Flow {r.get('name')}") for r in regs}
        facts = []
        for f in [f for f in fs if f.get("grade") == "A"][:10]:
            name = ob.fname("Flow fact - " + short(f["claim"]))
            facts.append((name, f))
        fact_of = {f["id"]: n for n, f in facts}
        for name, f in facts:
            self.add("Order flow", name, [
                ob.front(["zeus/orderflow", "grade/a", "market/nq"], type="flow-fact", date=date or None, id=f["id"]), f"# {self.t(f['claim'])}", "",
                ob.callout("success", f"Grade A ({W.get('A') or 'proven'})", [f"Seen {n0(f.get('n'))} times. {self.t(f.get('effect'))}"]), "",
                f"**So what.** {self.t(f.get('so_what'))}", "", f"**In money.** {self.t(f.get('money'))}" if f.get("money") else None, "",
                f"Region: {ob.link(rn[f['region']])}" if f.get("region") in rn else None, f"Source: `{f.get('source')}`", "", f"Back to {ob.link('ZEUS Order flow')}"])
        rows = []
        for r in regs:
            mine = [f for f in fs if f.get("region") == r["id"]]
            cnt = {g: sum(1 for f in mine if f.get("grade") == g) for g in "ABCD"}
            best = [by[x["id"]] for x in (r.get("best") or []) if isinstance(x, dict) and x.get("id") in by]
            seen = {f["id"] for f in best}
            order = {"A": 0, "B": 1, "D": 2, "C": 3}
            more = sorted([f for f in mine if f["id"] not in seen and f.get("status") != "waiting" and f.get("grade") in "ABD"], key=lambda f: (order.get(f["grade"], 9), -(f.get("n") or 0) if isinstance(f.get("n"), (int, float)) else 0, f["id"]))
            row = lambda f: [ob.link(fact_of[f["id"]], self.t(f["claim"], 200)) if f["id"] in fact_of else self.t(f["claim"], 200), W.get(f.get("grade")) or f.get("grade"), self.t(f.get("effect"), 160), self.t(f.get("so_what"), 160)]  # noqa: E731
            wait = sum(1 for f in mine if f.get("status") == "waiting")
            self.add("Order flow", rn[r["id"]], [
                ob.front(["zeus/orderflow", f"flow/{ob.tagify(r['id'])}"], type="flow-region", date=date or None, findings=len(mine)), f"# Order flow: {self.t(r.get('name'))}", "",
                ob.callout("abstract", self.t(r.get("line")) or "-", [f"{len(mine)} findings: {cnt['A']} proven, {cnt['B']} likely, {cnt['C']} ideas, {cnt['D']} no edge. {wait} wait for data."]), "",
                "## The ones to remember", "", ob.md_table(["What we know", "How sure", "The number", "So what"], [row(f) for f in best]) or "_none yet_", "",
                "## More from here", "", ob.md_table(["What we know", "How sure", "The number", "So what"], [row(f) for f in more[:12]]) or "_none yet_", "", f"Back to {ob.link('ZEUS Order flow')}"])
            rows.append([ob.link(rn[r["id"]], r.get("name")), self.t(r.get("line")), len(mine), cnt["A"], cnt["B"], cnt["C"], cnt["D"]])
        top = []
        for ln in self.md(FLOW, "TOP.md").splitlines():
            c = [x.strip() for x in ln.strip().strip("|").split("|")]
            if len(c) >= 4 and c[0].isdigit() and ok(ln):
                top.append([c[0], self.t(c[1], 420), self.t(c[2], 260), self.t(c[3], 220)])
        topn = None
        if top:
            topn = self.add("Order flow", "Order flow - what matters most", [
                ob.front(["zeus/orderflow"], type="flow-top", date=date or None, findings=len(top)), "# Order flow: what matters most", "",
                ob.md_table(["#", "What we learned", "In money", "Next step"], top), "", f"Strategies: {self.see('Zlarior (LIT)', 'ATLAS')}", "", f"Back to {ob.link('ZEUS Order flow')}"])
        st = F.get("stats") or {}
        g, s = st.get("grades") or {}, st.get("status") or {}
        self.hub("ZEUS Order flow", f"{len(fs)} graded findings, {len(facts)} proven", [
            ob.front(["zeus/orderflow", "market/nq"], type="part", date=date or None, findings=len(fs)), "# Order flow", "",
            ob.callout("abstract", f"{len(fs)} findings, {n0(st.get('tests_run'))} tests run", [
                f"{g.get('A', 0)} proven, {g.get('B', 0)} likely, {g.get('C', 0)} ideas, {g.get('D', 0)} no edge. {s.get('waiting', 0)} wait for data.",
                "We looked hard for money in order flow and did not find a trade. What it gives: what not to do, and what a fill really costs."]), "",
            f"Start with {ob.link(topn)}." if topn else None, "", "## The regions", "", ob.md_table(["Region", "What it is", "Findings", "Proven", "Likely", "Ideas", "No edge"], rows), "",
            "## Proven facts", ""] + [f"- {ob.link(n, self.t(f['claim'], 160))}" for n, f in facts]
            + ["", "## Where", "", f"- Page: {self.page('renaissance/hubs/giant.html', 'The giant')}", "- Files: `research/flowbase/`, `docs/ORDER_FLOW_BASE.md`",
               f"- See also: {self.see('Hub Order flow', 'ZEUS Markets', 'ZEUS Lessons', 'ZEUS Home')}"])

    # ================================================================ JARVIS
    def jarvis(self):
        ob = self.ob
        book, proof = self.md(BOOK), self.md(PROOF)
        if not book and not proof:
            return
        secs = re.findall(r"^\s{2,6}\['([a-z_]+)', '([a-z_]+)', async", book, re.M)
        keys = self.js(WEB, "jarvis", "meaning-vecs.json").get("keys")
        keys = len(keys) if isinstance(keys, (list, dict)) else 0
        ask = self.js(WEB, "jarvis", "meaning-ask.json").get("ask")
        ask = len(ask) if isinstance(ask, (list, dict)) else 0
        plain = {"accounts": "every account: balance, room, to pass, days left, rules", "payouts": "payouts: first, smallest, biggest, after the split", "odds": "the odds to pass, lose or reach a payout",
                 "days": "every day, week and month on file", "vol": "volatility", "terrain": "the market terrain", "gamma": "gamma", "markets": "the markets", "liquidity": "the liquidity map",
                 "orderflow": "order flow", "dayplan": "the day plan", "twins": "days like today", "news": "news and releases", "earnings": "earnings", "rates": "rates and the Fed", "scout": "what the Scout read",
                 "kalshi": "Kalshi", "strategy": "the rules of the bots", "plan": "the plan and the open decisions", "pc": "the PC", "notes": "this brain", "agency": "the website agency", "research": "the research", "phone": "his own planner (stays on his phone)"}
        near = {"accounts": "ZEUS Home", "liquidity": "Hub Liquidity map", "gamma": "Hub Gamma field", "twins": "Hub Twins (trade memory)", "news": "ZEUS News", "earnings": "Hub Earnings radar", "rates": "Hub Rates and Fed",
                "orderflow": "ZEUS Order flow", "kalshi": "ZEUS Kalshi", "strategy": "Zlarior (LIT)", "plan": "ZEUS Decisions", "agency": "ZEUS Business", "research": "ZEUS Lessons", "scout": "ZEUS Markets", "dayplan": "Hub Day plan"}
        out = []
        if secs:
            n = self.add("JARVIS", "JARVIS book of facts", [
                ob.front(["zeus/jarvis"], type="jarvis-book", areas=len(secs)), "# JARVIS' book of facts", "",
                ob.callout("abstract", f"{len(secs)} areas", ["Every number the dashboards show, as a full sentence that names the account, the day and the source. Read fresh from the site's files; nothing is typed in."]), "",
                f"The finder by meaning knows {n0(keys)} ways to ask, with everyday wordings for {n0(ask)} topics. It runs on the phone: a question never leaves it for this." if keys else None, "",
                ob.md_table(["Area", "What it answers", "Note"], [[a, plain.get(a, a), self.see(near[a]) if near.get(a) in self.b.names or near.get(a) == "ZEUS Home" else "-"] for a, _ in secs]), "", f"Back to {ob.link('ZEUS JARVIS')}"])
            out.append(f"- {ob.link(n)}: {len(secs)} areas")
        ex = [self.t(x, 160) for x in re.findall(r"^## (.*\b(?:[Ee]xam|bank)\b.*)$", proof, re.M) if re.search(r"\d+ of \d+", x)]
        verdict = re.search(r"^\*\*Verdict:\s*(.+?)\*\*\s*(.*)$", proof, re.M)
        if ex:
            n = self.add("JARVIS", "JARVIS exams", [
                ob.front(["zeus/jarvis"], type="jarvis-exam", exams=len(ex)), "# JARVIS' exams", "", "Sealed questions, answered blind, graded by hand. A new brain goes live only when it beats the old one.", "",
                "\n".join(f"- {x}" for x in ex), "", ob.callout("info", "Newest verdict", [self.t(verdict.group(1) + " " + verdict.group(2), 700)]) if verdict else None, "",
                "Source: `docs/JARVIS_PROOF.md`", "", f"Back to {ob.link('ZEUS JARVIS')}"])
            out.append(f"- {ob.link(n)}: {ex[0]}")
        self.hub("ZEUS JARVIS", ex[0] if ex else f"{len(secs)} areas in his book", [
            ob.front(["zeus/jarvis"], type="part"), "# JARVIS", "", ob.callout("abstract", "The assistant inside Olympus", [
                "He answers from the site's own files, says how old a number is, and says it when he does not know.", "He never tells anyone to trade, arm a bot or change a size."]), "", "## Notes", ""] + out
            + ["", "## Where", "", f"- Page: {self.page('renaissance/more.html', 'JARVIS')}", "- Files: `tools/web_public/jarvis/`, `docs/JARVIS_FULL.md`, `docs/JARVIS_PROOF.md`",
               f"- He reads this brain too: ask \"what have we learned about ...\". See {self.see('ZEUS Data hubs', 'ZEUS Findings', 'ZEUS Apps', 'ZEUS Home')}"])

    # ================================================================ all
    def build(self):
        self.orderflow()
        self.deepfield()
        self.kalshilab()
        self.jarvis()
        self.datahubs()

    def home_block(self) -> list:
        if not self.hubs:
            return []
        order = ["ZEUS JARVIS", "ZEUS Data hubs", "ZEUS Deep Field", "ZEUS Order flow", "ZEUS Kalshi Lab"]
        return ["## The parts of Olympus", ""] + [f"- {self.ob.link(n)}: {w}" for n, w in sorted(self.hubs, key=lambda x: order.index(x[0]))] + [""]
