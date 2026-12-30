"""The data desk: a table he exports or pastes is looked at before it is used, matched to our words, compared with the last one, and every total can be opened down to its rows. The original file is never changed.
A gap, an unknown or a guess is named in the answer, not smoothed over."""
import collections, csv, datetime as dt, html, io, json, pathlib, re, statistics as st, time
from . import context as X, store, tools_accounts as A, tools_money as M, web
from .tools import Refused, tool
from .tools_marketing import bag, cut, day as nice, iso, n_

DT, T = "Research", {"type": "string", "maxLength": 400}
OURS = {"id": ("id", "transaction id", "order id", "order", "reference", "ref", "invoice id"), "invoice": ("invoice", "invoice number", "invoice no", "inv"), "client": ("client", "customer", "customer name", "client name", "company", "account name", "bill to", "payee", "name"), "email": ("email", "e-mail", "customer email", "contact email"), "phone": ("phone", "phone number", "tel"), "date": ("date", "paid on", "order date", "created", "created at", "invoice date", "day", "transaction date"), "amount": ("amount", "total", "price", "revenue", "gross", "paid", "value", "sum", "net"), "currency": ("currency",), "cost": ("cost", "delivery cost", "costs", "expense", "our cost"), "hours": ("hours", "time", "hrs", "duration"), "service": ("service", "product", "item", "category", "type", "description"), "status": ("status", "state of payment", "payment status"), "town": ("town", "city", "location", "place"), "state": ("state", "region", "province"), "source": ("source", "provider", "platform", "channel", "account"), "project": ("project",), "effective": ("effective", "effective date", "value date", "settled on")}
MON = {m[:3].lower(): i for i, m in enumerate(web.MONTHS, 1)}
def when(s, dmy=False):
    """a date as written -> (date, the way it is written) or (None, "")"""
    s = str(s).strip()
    for rx, w, f in ((r"(20\d\d)-(\d\d?)-(\d\d?)", "year first", lambda m: (m[1], m[2], m[3])), (r"(\d\d?)[/.-](\d\d?)[/.-](\d{4}|\d\d)", "numbers", lambda m: (m[3], m[2], m[1]) if dmy else (m[3], m[1], m[2])), (r"([A-Za-z]{3,9})\.? (\d\d?)(?:st|nd|rd|th)?,? (20\d\d)", "month in words", lambda m: (m[3], MON.get(m[1][:3].lower(), 0), m[2])), (r"(\d\d?)\.? ([A-Za-z]{3,9})\.?,? (20\d\d)", "month in words", lambda m: (m[3], MON.get(m[2][:3].lower(), 0), m[1]))):
        if m := re.match(rx + r"(?:[ T]\d.*)?$", s):
            y, a, b = map(int, f(m))
            try: return dt.date(y + 2000 * (y < 100), a, b), w
            except ValueError: return None, w
    return None, ""
def num(s):
    s = str(s).strip(); neg = s.startswith("(") and s.endswith(")") or s.startswith("-") or s.endswith("-"); t = re.sub(r"[^\d.,]", "", s); t = t.replace(".", "").replace(",", ".") if re.search(r",\d\d$", t) and "." not in t[-3:] else t.replace(",", "")
    try: return (-1 if neg else 1) * float(t) if t and re.fullmatch(r"[\s$€£()\d.,A-Z-]+", s) else None
    except ValueError: return None
def parse(text):
    text = text.lstrip("\ufeff"); d = max(",;\t|", key=text[:3000].count); R = [r for r in csv.reader(io.StringIO(text), delimiter=d) if any(c.strip() for c in r)]
    if len(R) < 2 or len(R[0]) < 2: raise Refused("That does not look like a table: I need a line with the column names and lines under it.", "bad_input")
    head = [c.strip() or f"column {i + 1}" for i, c in enumerate(R[0])]; return head, [(r + [""] * len(head))[:len(head)] for r in R[1:]]
def study(head, R):
    """each column: what it holds and what is wrong with it"""
    out = []
    for i, h in enumerate(head):
        V = [r[i].strip() for r in R]; F = [v for v in V if v]; D = [when(v) for v in F]; W = collections.Counter(w for _, w in D if w); ns = [num(v) for v in F]; bad = []; k = "empty" if not F else "date" if sum(W.values()) >= .8 * len(F) else "number" if sum(n is not None for n in ns) >= .9 * len(F) else "text"
        if k == "date":
            P = [m for v in F if (m := re.match(r"(\d\d?)[/.-](\d\d?)[/.-]\d", v))]; a, b = any(int(m[1]) > 12 for m in P), any(int(m[2]) > 12 for m in P)
            if len(W) > 1: bad.append(f"mixes {n_(len(W), 'date format')} ({', '.join(f'{w} {n}' for w, n in W.most_common())})")
            if a and b: bad.append("has month first and day first in one column")
            elif P and not a and not b: bad.append("could be month first or day first; I read month first")
            if sum(W.values()) < len(F): bad.append(f"{len(F) - sum(W.values())} are not dates")
        if k == "number" and None in ns: bad.append(f"{ns.count(None)} are not numbers")
        if len(F) < len(V): bad.append(f"{len(V) - len(F)} empty")
        out.append({"name": h, "type": k, "bad": bad, "dmy": k == "date" and any(int(m[1]) > 12 for v in F if (m := re.match(r"(\d\d?)[/.-](\d\d?)[/.-]\d", v))), "mixed": k == "date" and (len(W) > 1 or any("one column" in b for b in bad))})
    return out
folder = lambda: (p := store.home() / "tables", p.mkdir(exist_ok=True))[0]
def roles(head, saved=None):
    """our word for each column. Two columns that want the same word get none: he says which"""
    low = lambda s: re.sub(r"[^a-z ]", " ", s.lower()).strip(); got, both = {}, {}
    for k, names in OURS.items():
        for lvl in (lambda h: low(h) == k, lambda h: low(h) in names, lambda h: any(n in low(h).split() for n in names if " " not in n and n != "id")):
            if hit := [i for i, h in enumerate(head) if lvl(h) and i not in got.values()]: break
        if len(hit) == 1: got[k] = hit[0]
        elif hit: both[k] = hit
    for k, h in (saved or {}).items():
        if h in head: got = {a: b for a, b in got.items() if b != head.index(h)}; got[k] = head.index(h); both.pop(k, None)
    return got, {k: v for k, v in both.items() if k not in got}
def table(q="", back=0):
    q = re.sub(r"^(?:(?:the|this|that|these|those|our|my)\b ?)*(?:data ?set|data|table|import|export|file|report|records?|rows?|sales|list)*(?: records)?$", "", (q or "").strip(" .?"), flags=re.I); L = X.named(q, ("table",)) if q else [r for r in X.pointed("this one", ("table",)) or []] or store.find("table", scope="real", limit=1)
    if not L: raise Refused("There is no table here yet. Put the CSV file in Downloads and say: import these sales records. Or paste it.", "not_ready")
    return L[0]
def rows(t, rev=None):
    """the rows of a table in our words: {n: line in his file, date, amount, client, ...}; what cannot be read stays in raw"""
    d = json.loads((folder() / f"{t['id']}-{rev or t['version']}.json").read_text("utf-8")); got = roles(d["head"], t.get("map"))[0]; C = {c["name"]: c for c in t["cols"]}; out = []
    for i, r in enumerate(d["rows"]):
        x = {"n": i + 2, "raw": dict(zip(d["head"], r))}
        for k, j in got.items(): v = r[j].strip(); x[k] = (when(v, (C.get(d["head"][j]) or {}).get("dmy"))[0] if k in ("date", "effective") else num(v) if k in ("amount", "cost", "hours") else v) if v else None
        out.append(x)
    return out
def money_rows(must=("date", "amount")):
    """the rows every money question reads: his payments when there are any, else the newest table with a date and an amount -> (name, rows)"""
    P = M.done(M.pays())
    if P: return "your payments", [{"n": p["id"], "id": p["id"], "date": iso(p["date"]), "amount": p["cents"] / 100, "currency": p["currency"], "client": p.get("client_name") or p.get("client") or p.get("text", ""), "service": p.get("category") or "", "source": p["account"], "status": p["status"], "raw": {"text": p.get("text", "")}} for p in P]
    for t in store.find("table", scope="real", limit=20):
        R = rows(t)
        if all(any(r.get(k) is not None for r in R) for k in must): return t["title"], R
    raise Refused("There are no dated amounts here yet: no payments and no table with a date and an amount.", "not_ready")
usd = lambda x: f"{'-' if x < 0 else ''}${abs(x):,.2f}".removesuffix(".00")


# ------------------------------------------------------------------ taking a table in
@tool("table_import", "Take in a table from Downloads or pasted text: columns, types and what is wrong with it, before anything uses it", DT, "write", {"file": T, "text": {"type": "string", "maxLength": 2_000_000}, "title": T}, hear=[r"import (?:these|this|the|my) (?P<title>(?:\w+ )?(?:records|table|data|rows|csv|sales|spreadsheet|export))(?: from (?P<file>\S+\.(?:csv|tsv|txt)))?"])
def table_import(ctx, file="", text="", title=""):
    if not text:
        f = next((r for r in X.pointed("this one", ("file",)) or [] if str(r.get("path", "")).lower().endswith((".csv", ".tsv", ".txt"))), None); L = [p for p in A._exports() if p.suffix.lower() == ".csv" and (not file or p.name == file)]; p = pathlib.Path(f["path"]) if f and not file else L[0] if L else None
        if not p: raise Refused("I see no table. Put the CSV file in Downloads, or paste its lines.", "not_ready")
        if p.stat().st_size > 20_000_000: raise Refused("That file is bigger than 20 MB. Export a shorter period.", "bad_input")
        raw = p.read_bytes(); text = raw.decode("utf-8-sig") if b"\xff" not in raw[:2] else raw.decode("utf-16"); title = p.stem if not file else title or p.stem
    head, R = parse(text); cols = study(head, R); key = (title or "Table").strip().lower(); old = next(iter(store.find("table", scope="real", limit=1, name=key)), None); v = (old or {}).get("version", 0) + 1; saved = next((m["map"] for m in store.find("mapping", limit=200) if m["head"] == sorted(h.lower() for h in head)), {}); t = store.put("table", {"title": title or "Table", "name": key, "cols": cols, "count": len(R), "version": v, "map": {**saved, **((old or {}).get("map") or {})}}, key=f"table:{key}", source=file or "pasted", by=ctx["agent"])
    (folder() / f"{t['id']}-{v}.json").write_text(json.dumps({"head": head, "rows": R}), encoding="utf-8"); bad = [(c["name"], b) for c in cols for b in c["bad"]]; mix = [c["name"] for c in cols if c["mixed"]]
    return {"say": f"{t['title']}: {n_(len(R), 'row')}, {n_(len(head), 'column')}. " + ", ".join(f"{c['name']} ({c['type']})" for c in cols[:9]) + "." + (" Look at: " + "; ".join(f"{a} {b}" for a, b in bad[:5]) + "." if bad else " Nothing looks wrong.") + (f" I read each date the way it is written; tell me if {mix[0]} is day first." if mix else "") + (f" It is version {v}; ask what changed." if old else "") + " Your file is untouched.", "table": t["id"], "cols": cols, "count": len(R), "preview": [dict(zip(head, r)) for r in R[:5]], "issues": bad}
@tool("table_map", "Match the columns of an export to our own words, keep the match for next time, and show what is left over", DT, "write", {"what": T}, hear=[r"(?:match|map) (?P<what>(?:this|the|that|my) (?:export|table|file|import|columns?)) (?:to|with|onto) (?:our|the|my) (?:schema|fields|columns|words)"])
def table_map(ctx, what=""):
    t = table(what); head = [c["name"] for c in t["cols"]]; got, both = roles(head, t.get("map")); twice = {h for h, n in collections.Counter(h.lower() for h in head).items() if n > 1}; left = [h for i, h in enumerate(head) if i not in got.values() and not any(i in v for v in both.values())]; m = {k: head[i] for k, i in got.items()}
    store.put("table", {"map": m}, id=t["id"], by=ctx["agent"]); store.put("mapping", {"title": f"Columns of {t['title']}", "head": sorted(h.lower() for h in head), "map": m}, key="map:" + "|".join(sorted(h.lower() for h in head))[:300], by=ctx["agent"])
    return {"say": f"{len(m)} of {len(head)} columns match: " + ", ".join(f"{h} is our {k}" for k, h in m.items()) + "." + "".join(f" {' and '.join(f'column {i + 1} ({head[i]})' for i in v)} could both be our {k}" + (", they even have the same name" if {head[i].lower() for i in v} & twice else "") + f". Say: use column {v[0] + 1} as {k}." for k, v in both.items()) + (f" Not used: {', '.join(left)}." if left else "") + " I use the same match for the next file with these columns.", "map": m, "unsure": {k: [i + 1 for i in v] for k, v in both.items()}, "left": left, "table": t["id"]}
@tool("table_use", "Say which column is which", DT, "write", {"column": {"type": "integer"}, "as_": T}, need=["column", "as_"], hear=[r"use column (?P<column>\d+) as (?:our |the )?(?P<as_>\w+)"])
def table_use(ctx, column, as_):
    t = table(); head = [c["name"] for c in t["cols"]]
    if as_.lower() not in OURS or not 0 < column <= len(head): raise Refused(f"Our words are {', '.join(OURS)}; the table has {len(head)} columns.", "bad_input")
    names = [h if head.count(h) == 1 else f"{h} ({i + 1})" for i, h in enumerate(head)]
    if names != head: f = folder() / f"{t['id']}-{t['version']}.json"; d = json.loads(f.read_text("utf-8")); d["head"] = names; f.write_text(json.dumps(d), encoding="utf-8"); t = store.put("table", {"cols": [{**c, "name": n} for c, n in zip(t["cols"], names)]}, id=t["id"])
    store.put("table", {"map": {**(t.get("map") or {}), as_.lower(): names[column - 1]}}, id=t["id"], by="owner"); return {"say": f"{names[column - 1]} is our {as_.lower()} now.", "table": t["id"]}


# ------------------------------------------------------------------ is it sound
@tool("table_odd", "What is unusual in a table: how many, how spread, what is missing, what stands out", DT, "read", {"what": T}, hear=[r"what(?:'s| is) (?:unusual|odd|strange|wrong) (?:about|in|with) (?P<what>(?:this|the|that|my) (?:data ?set|data|table|import|export|file))"])
def table_odd(ctx, what=""):
    t = table(what); R = rows(t); A_ = [(r, r["amount"]) for r in R if r.get("amount") is not None]; say = [f"{t['title']}: {n_(len(R), 'row')}."]; odd = []; D = sorted(r["date"] for r in R if r.get("date")); few = {}
    if len(A_) >= 4:
        V = sorted(a for _, a in A_); q1, md, q3 = st.quantiles(V, n=4); w = q3 - q1; say.append(f"Amounts go from {usd(V[0])} to {usd(V[-1])}, half of them between {usd(q1)} and {usd(q3)}."); odd = [(r, a) for r, a in A_ if a > q3 + 3 * w or a < q1 - 3 * w] if w else [(r, a) for r, a in A_ if a != md]
        say += [f"Stands out: row {r['n']}, {r.get('client') or r.get('service') or 'no name'}, {usd(a)}." for r, a in sorted(odd, key=lambda x: -abs(x[1] - md))[:3]]
    if D: g = max(((b - a).days, a, b) for a, b in zip(D, D[1:])) if len(D) > 1 else (0, D[0], D[0]); say.append(f"Dates run from {D[0]} to {D[-1]}" + (f"; the longest gap is {g[0]} days, from {g[1]}." if g[0] > 14 else "."))
    for k in ("service", "source", "status"):
        c = collections.Counter(r[k] for r in R if r.get(k))
        if len(c) > 1 and len(c) < len(R): f = [v for v, n in c.items() if n < 5]; few.update({v: c[v] for v in f}); say.append(f"{k.capitalize()}: " + ", ".join(f"{v} {n}" for v, n in c.most_common(4)) + ".")
    if few: say.append(f"Too few to say anything about: {', '.join(f'{v} ({n})' for v, n in list(few.items())[:4])}.")
    miss = [f"{c['name']} {b}" for c in t["cols"] for b in c["bad"]]; return {"say": " ".join(say + ([f"Also: {'; '.join(miss[:4])}."] if miss else [])), "outliers": [r["n"] for r, _ in odd], "few": few, "table": t["id"], "rows": len(R)}
@tool("table_twins", "Rows that are the same thing twice, by the keys that count, with what differs", DT, "read", {"what": T}, hear=[r"(?:which|what|show(?: me)?(?: the)?) (?:rows|records|lines) (?:are|that are|which are) (?:duplicates?|double|twice)", r"find (?:the )?duplicate (?:rows|records|lines)"])
def table_twins(ctx, what=""):
    t = table(what); R = rows(t); by = ("source", "id") if any(r.get("id") for r in R) else tuple(k for k in ("client", "date", "amount", "invoice") if any(r.get(k) is not None for r in R)); g = collections.defaultdict(list)
    if not by: raise Refused("I know no key in this table. Say which column is the id.", "not_ready")
    for r in R:
        if r.get(by[-1] if by[0] == "source" else by[0]) is not None: g[tuple(str(r.get(k) or "").lower() for k in by)].append(r)
    two = [v for v in g.values() if len(v) > 1]; ids = collections.defaultdict(set); [ids[r["id"]].add(r.get("source") or "") for r in R if r.get("id")]; cross = [i for i, s in ids.items() if len(s) > 1]; diff = lambda v: [c for c in v[0]["raw"] if len({r["raw"][c].strip() for r in v}) > 1]
    return {"say": (f"{n_(len(two), 'group')} of double rows, by {' and '.join(k for k in by if any(r.get(k) for r in R))}. " + " ".join(f"Rows {' and '.join(str(r['n']) for r in v)}: " + (f"differ in {', '.join(diff(v))}." if diff(v) else "the same in every column.") for v in two[:4]) if two else "No row is there twice.") + (f" The id {cross[0]} comes from {' and '.join(sorted(ids[cross[0]]))}: two different sales with the same number, so not doubles." if cross else "") + " Nothing is removed.", "groups": [{"rows": [r["n"] for r in v], "differs": diff(v)} for v in two], "same_id_elsewhere": cross, "table": t["id"]}
def domain(e): d = str(e or "").lower().split("@")[-1]; return "" if d in ("", "gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com", "aol.com") else d
@tool("clients_match", "Match clients to invoices by email, domain and number; what is only a similar name is shown, not decided", DT, "write", {"what": T}, hear=[r"match (?:the |our |my )?(?:clients|customers) (?:to|with|and) (?:the |their |our )?invoices(?: (?:in|from) (?P<what>.+))?"])
def clients_match(ctx, what=""):
    I = [{"n": i.get("number") or i["title"], "id": i["id"], "client": i.get("client_name") or i["title"], "email": i.get("email", ""), "town": i.get("town", "")} for i in store.find("invoice", scope="real", limit=2000)]
    if not I: I = [{"n": f"row {r['n']}", "id": None, "client": r.get("client") or "", "email": r.get("email") or "", "town": r.get("town") or ""} for r in rows(table(what))]
    C_ = [{"id": c["id"], "name": c.get("company") if c["kind"] == "contact" else c.get("name") or c.get("title", ""), "email": c.get("email", ""), "town": c.get("town", ""), "client": c["client"]} for k in ("company", "contact") for c in store.find(k, scope="real", limit=5000)]; C_ = [c for c in C_ if c["name"]]; sure, ask, none = [], [], []
    for i in I:
        hit = [c for c in C_ if i["email"] and c["email"] and i["email"].lower() == c["email"].lower()]; how = "the same email"
        if not hit and domain(i["email"]): hit = [c for c in C_ if domain(c["email"]) == domain(i["email"])]; how = "the same email domain"
        names = {c["name"].lower() for c in hit}
        if hit and (len(names) == 1 and len({c["town"] for c in hit}) <= 1): sure.append({"invoice": i["n"], "client": hit[0]["name"], "id": hit[0]["id"], "how": how}); i["id"] and store.link(i["id"], hit[0]["id"], "client"); continue
        near = hit or [c for c in C_ if (w := bag(i["client"])) and (w <= bag(c["name"]) or bag(c["name"]) <= w)]; town = [c for c in near if c["town"] and i["town"] and c["town"].lower() == i["town"].lower()]
        if len({(c["name"], c["town"]) for c in town}) == 1 and hit: sure.append({"invoice": i["n"], "client": f"{town[0]['name']}, {town[0]['town']}", "id": town[0]["id"], "how": how + " and the same town"}); continue
        (ask.append({"invoice": i["n"], "written": i["client"], "maybe": sorted({c["name"] + (f", {c['town']}" if c["town"] else "") for c in near})}) if near else none.append(i["n"]))
    return {"say": f"{len(sure)} of {n_(len(I), 'invoice')} matched for certain: " + "; ".join(f"{s['invoice']} is {s['client']} ({s['how']})" for s in sure[:4]) + "." + "".join(f" Not certain: {a['invoice']} says {a['written']}, that could be {' or '.join(a['maybe'][:4])}" + (", two branches of one company" if len({m.split(',')[0] for m in a["maybe"]}) == 1 and len(a["maybe"]) > 1 else "") + "." for a in ask[:3]) + (f" No client on file for {', '.join(map(str, none[:4]))}." if none else ""), "sure": sure, "ask": ask, "none": none}
TWO = {"springfield": "IL MA MO OH", "portland": "ME OR", "columbus": "GA OH", "columbia": "MD MO SC", "arlington": "TX VA", "aurora": "CO IL", "kansas city": "KS MO", "rochester": "MN NY", "glendale": "AZ CA", "franklin": "MA TN", "washington": "DC PA", "salem": "MA OR", "concord": "CA NC NH", "manchester": "CT NH", "lancaster": "CA PA", "burlington": "NC VT", "georgetown": "DC KY TX", "clinton": "IA MD MS", "hagerstown": "IN MD", "richmond": "CA VA", "jackson": "MI MS TN", "greenville": "NC SC", "wilmington": "DE NC", "bloomington": "IL IN MN", "lexington": "KY MA", "newark": "DE NJ"}
@tool("places_clean", "Write town names one way: shows the changes first and keeps what was there", DT, "write", {"what": T, "go": {"type": "boolean"}}, hear=[r"(?:standardi[sz]e|clean(?: up)?|unify) (?:these|the|our|my) (?:location|town|city|place) names"])
def places_clean(ctx, what="", go=False):
    t = table(what); R = [r for r in rows(t) if r.get("town")]; norm = lambda s: re.sub(r"\s+", " ", re.sub(r"\bst\.? ", "saint ", re.sub(r"\bmt\.? ", "mount ", re.sub(r"\bft\.? ", "fort ", re.sub(r"[.]", "", s.lower().split(",")[0]).strip() + " ")))).strip(); g = collections.defaultdict(collections.Counter)
    if not R: raise Refused("This table has no town column. Say which column is the town.", "not_ready")
    for r in R: g[norm(r["town"])][r["town"]] += 1
    st_of = lambda r: (r.get("state") or (m := re.search(r",\s*([A-Z]{2})\b", r["town"])) and m[1] or "").strip().upper()[:2]; ch, ask = {}, []
    for k, c in g.items():
        S = {st_of(r) for r in R if norm(r["town"]) == k}; good = " ".join(w.capitalize() for w in k.split())
        if (k in TWO and "" in S) or len(S - {""}) > 1 and "" in S: ask.append({"town": good, "states": sorted(S - {""}) or TWO.get(k, "").split(), "rows": [r["n"] for r in R if norm(r["town"]) == k and not st_of(r)]}); continue
        for w in c: ch.update({w: good} if w.split(",")[0] != good or "," in w else {})
    r = store.put("mapping", {"title": f"Towns in {t['title']}", "towns": ch, "table": t["id"]}, key=f"towns:{t['id']}", by=ctx["agent"]); return {"say": (f"{n_(len(ch), 'spelling')} to change: " + "; ".join(f"{a} to {b}" for a, b in list(ch.items())[:6]) + "." if ch else "The names are already written one way.") + "".join(f" {a['town']} is in {' and '.join(a['states'])}: rows {', '.join(map(str, a['rows'][:4]))} do not say which, so I leave them." for a in ask[:3]) + " What was in your file stays beside it.", "changes": ch, "ask": ask, "mapping": r["id"], "table": t["id"]}
@tool("gaps_report", "Where reports have holes, by source and period; days a source never works are not holes", DT, "read", {"what": T}, hear=[r"where are (?:the |our )?(?:reporting |data )?gaps(?: in (?P<what>.+))?"])
def gaps_report(ctx, what=""):
    try: name, R = (lambda t: (t["title"], rows(t)))(table(what))
    except Refused: name, R = money_rows()
    g = collections.defaultdict(set); [g[r.get("source") or name].add(r["date"]) for r in R if r.get("date")]; out, skip = [], []; end = max((d for s in g.values() for d in s), default=None)
    if not g: raise Refused("Nothing in it has a date.", "not_ready")
    for s, D in g.items():
        L = sorted(D); wk = not any(d.weekday() > 4 for d in L) and (L[-1] - L[0]).days >= 14; wk and skip.append(s); every = st.median([(b - a).days for a, b in zip(L, L[1:])]) if len(L) > 2 else 1; lim = max(1, every) * 3
        for a, b in [*zip(L, L[1:]), *([(L[-1], end + dt.timedelta(1))] if (end - L[-1]).days else [])]:
            miss = [a + dt.timedelta(i) for i in range(1, (b - a).days) if not (wk and (a + dt.timedelta(i)).weekday() > 4)]
            if every <= 1 and miss or len(miss) >= lim: out.append({"source": s, "from": miss[0].isoformat(), "to": miss[-1].isoformat(), "days": len(miss)})
    out.sort(key=lambda x: -x["days"]); return {"say": (f"{n_(len(out), 'gap')}. " + "; ".join(f"{x['source']}: {nice(iso(x['from']))} to {nice(iso(x['to']))}, {n_(x['days'], 'day')}" for x in out[:5]) + "." if out else f"No gap in {name}.") + (f" {' and '.join(skip)} never work{'s' * (len(skip) == 1)} on weekends, so those are not counted." if skip else ""), "gaps": out, "no_weekends": skip}
@tool("import_diff", "What changed between the last import and the one before: new, gone and changed rows", DT, "read", {"what": T}, hear=[r"what(?:'s| has| is)? (?:changed|different|new) in (?P<what>(?:this|the|my|that)(?: last| new)? (?:import|export|table|file))"])
def import_diff(ctx, what=""):
    t = table(re.sub(r"\b(?:last|new) ", "", what))
    if t["version"] < 2: raise Refused(f"{t['title']} came in only once, so there is nothing to compare.", "not_ready")
    a, b = rows(t, t["version"] - 1), rows(t); key = lambda r: (r.get("source") or "", r["id"]) if r.get("id") else tuple(str(r.get(k) or "") for k in ("client", "date", "invoice", "service")); K = lambda R: (lambda d: [d[key(r)].append(r) for r in R] and d or d)(collections.defaultdict(list)); A_, B_ = K(a), K(b); new = [r for k, v in B_.items() for r in v[len(A_.get(k, [])):]]; gone = [r for k, v in A_.items() for r in v[len(B_.get(k, [])):]]; ch = [(x, y, [c for c in y["raw"] if x["raw"].get(c, "").strip() != y["raw"][c].strip()]) for k in A_ if k in B_ for x, y in zip(A_[k], B_[k])]; ch = [c for c in ch if c[2]]; same = not (new or gone or ch); lab = lambda r: f"{r.get('client') or r.get('id') or 'row ' + str(r['n'])}" + (f" {usd(r['amount'])}" if r.get("amount") is not None else "")
    return {"say": "Nothing changed" + (". The rows only stand in another order." if [r["raw"] for r in a] != [r["raw"] for r in b] else ".") if same else f"{len(new)} new, {len(gone)} gone, {len(ch)} changed." + (f" New: {', '.join(map(lab, new[:3]))}." if new else "") + (f" Gone: {', '.join(map(lab, gone[:3]))}." if gone else "") + "".join(f" {lab(y)}: {c[0]} was {x['raw'][c[0]]}, is {y['raw'][c[0]]}." for x, y, c in ch[:3]) + (f" The total moved from {usd(sum(r.get('amount') or 0 for r in a))} to {usd(sum(r.get('amount') or 0 for r in b))}." if any(r.get("amount") for r in b) else ""), "new": [r["n"] for r in new], "gone": [r["n"] for r in gone], "changed": [{"row": y["n"], "columns": c} for _, y, c in ch], "table": t["id"]}


# ------------------------------------------------------------------ numbers with a definition
@tool("hours_note", "Write down hours worked: how many, on what, for whom", DT, "write", {"hours": {"type": "number"}, "service": T, "project": T}, need=["hours", "service"], hear=[r"log (?P<hours>[\d.]+) hours? (?:of|on|for) (?P<service>.+?)(?: for (?P<project>.+))?$"])
def hours_note(ctx, hours, service, project=""): S_ = [s.strip().lower() for s in re.split(r" and |,|/", service)]; p = next(iter(X.named(project, ("project",))), None) if project else X.project(); r = store.put("hours", {"title": f"{hours:g} h {service}", "hours": hours, "services": S_, "project": (p or {}).get("title") or project, "day": dt.date.today().isoformat()}, client=(p or {}).get("client", ""), by="owner", source="said"); return {"say": f"Logged: {hours:g} hours of {service}" + (f" for {r['project']}" if r["project"] else "") + ".", "id": r["id"]}
@tool("time_by_service", "Which services take the most time, by service and project; an hour for two services is split, never counted twice", DT, "read", hear=[r"(?:which|what) services? (?:use|take|cost|eat)s? (?:the )?most time", r"where does (?:my|our) time go"])
def time_by_service(ctx):
    H = store.find("hours", scope="real", limit=5000); L = [(h["hours"], h["services"], h["project"]) for h in H]
    if not L:
        try: L = [(r["hours"], [str(r.get("service") or "not said").lower()], r.get("project") or r.get("client") or "") for r in rows(table()) if r.get("hours")]
        except Refused: L = []
    if not L: raise Refused("No hours are written down yet. Say for example: log 3 hours of design for the garden site.", "not_ready")
    S_, P_ = collections.Counter(), collections.defaultdict(collections.Counter); shared = [(h, s) for h, s, _ in L if len(s) > 1]
    for h, s, p in L:
        for x in s: S_[x] += h / len(s); P_[x][p or "no project"] += h / len(s)
    tot = sum(h for h, _, _ in L); return {"say": f"{tot:g} hours in all. " + "; ".join(f"{s}: {h:g} h, {h / tot:.0%} (most on {P_[s].most_common(1)[0][0]})" for s, h in S_.most_common(5)) + "." + (f" {n_(len(shared), 'entry').replace('entrys', 'entries')} belong{'s' * (len(shared) == 1)} to two services: I split the hours evenly, so nothing counts twice." if shared else ""), "total": tot, "services": dict(S_), "projects": {k: dict(v) for k, v in P_.items()}, "shared": len(shared)}
@tool("margin_add", "Add the delivery margin: what is left of each job after its own costs, with the formula", DT, "write", {"what": T}, hear=[r"add (?:a |the )?(?:delivery |profit |gross )?margin(?: metric| number| figure)?(?: (?:to|for) (?P<what>.+))?"])
def margin_add(ctx, what=""):
    t = table(what); R = [r for r in rows(t) if r.get("amount")]; rate = store.meta("hour_cost"); cost = lambda r: r.get("cost") if r.get("cost") is not None else r["hours"] * rate if r.get("hours") and rate else None; ok = [(r, cost(r)) for r in R if cost(r) is not None]; no = [r for r in R if cost(r) is None]; f = "(price - delivery cost) / price" + (f"; without a cost, hours x ${rate:g}" if rate else ""); r0 = store.put("measure", {"title": "Delivery margin", "formula": f, "inputs": ["amount", "cost"] + (["hours"] if rate else []), "table": t["id"], "says": "What is left of a job after what it cost to deliver"}, key="measure:delivery margin", by=ctx["agent"])
    if not ok: return {"say": f"The formula is noted: {f}. But no row says what the delivery cost, so there is no margin yet. I do not count unknown as zero.", "id": r0["id"], "margin": None, "unknown": len(no)}
    a, c = sum(r["amount"] for r, _ in ok), sum(c for _, c in ok); w = min(ok, key=lambda x: (x[0]["amount"] - x[1]) / x[0]["amount"]); return {"say": f"Delivery margin: {(a - c) / a:.0%}. {usd(a)} in, {usd(c)} to deliver, {usd(a - c)} left, on {n_(len(ok), 'job')}. Formula: {f}. The thinnest is {w[0].get('client') or 'row ' + str(w[0]['n'])} with {(w[0]['amount'] - w[1]) / w[0]['amount']:.0%}." + (f" {n_(len(no), 'job')} without a known cost {'is' if len(no) == 1 else 'are'} left out ({usd(sum(r['amount'] for r in no))}), not counted as free." if no else ""), "id": r0["id"], "margin": round((a - c) / a, 4), "rows": [r["n"] for r, _ in ok], "unknown": len(no)}
def span(m0, days): return m0, m0 + dt.timedelta(days)
@tool("quarter_changes", "This quarter against the same number of days of the last one", DT, "read", hear=[r"what(?:'s| has)? changed this quarter"])
def quarter_changes(ctx):
    name, R = money_rows(); now = dt.date.today(); q0 = dt.date(now.year, 3 * ((now.month - 1) // 3) + 1, 1); days = (now - q0).days + 1; p0 = (q0 - dt.timedelta(1)).replace(day=1); p0 = dt.date(p0.year, 3 * ((p0.month - 1) // 3) + 1, 1); full = (q0 - p0).days; n = min(days, full); cut_ = lambda a: [r for r in R if r.get("date") and a <= r["date"] < a + dt.timedelta(n) and r.get("amount") is not None]; A_, B_ = cut_(q0), cut_(p0); tot = lambda L: sum(r["amount"] for r in L if r["amount"] > 0); out = lambda L: -sum(r["amount"] for r in L if r["amount"] < 0); who = lambda L: (lambda c: [c.update({r.get("client") or "no name": r["amount"]}) for r in L if r["amount"] > 0] and c or c)(collections.Counter()); a, b = who(A_), who(B_); mv = sorted(((k, a[k] - b[k]) for k in set(a) | set(b)), key=lambda x: -abs(x[1])); first = min(r["date"] for r in R if r.get("date"))
    return {"say": f"The first {n} days of this quarter against the first {n} of the last: {usd(tot(A_))} in, before {usd(tot(B_))}" + (f" ({(tot(A_) - tot(B_)) / tot(B_):+.0%})" if tot(B_) else "") + (f"; {usd(out(A_))} out, before {usd(out(B_))}" if out(A_) or out(B_) else "") + "." + (f" The biggest move: {mv[0][0]} {mv[0][1]:+,.0f} dollars." if mv and mv[0][1] else "") + (f" The quarter is not over: {(dt.date(q0.year + (q0.month == 10), (q0.month + 3 - 1) % 12 + 1, 1) - now).days - 1} days are still to come, so I do not compare it with a full one." if days < 89 else "") + (f" Our records only start {nice(first)}, so the last quarter may be missing days." if first > p0 else "") + f" From {name}.", "days": n, "now": round(tot(A_), 2), "before": round(tot(B_), 2), "rows": [r["n"] for r in A_]}
@tool("month_why", "Why a month looks different: the few rows that did it, each with its source", DT, "read", {"month": T}, hear=[r"why (?:is|was|does|did) (?P<month>this month|last month|january|february|march|april|may|june|july|august|september|october|november|december) (?:look )?(?:so )?(?:unusual|different|odd|high|low|strange|bad|good)"])
def month_why(ctx, month="this month"):
    name, R = money_rows(); m = M.month_of(month); by = collections.defaultdict(list); [by[r["date"].isoformat()[:7]].append(r) for r in R if r.get("date") and r.get("amount") is not None]; S_ = {k: sum(r["amount"] for r in v) for k, v in by.items()}; past = [v for k, v in S_.items() if k < m]
    if m not in S_ or not past: raise Refused("I need this month and at least one earlier month to say what is unusual.", "not_ready")
    usual = st.median(past); L = sorted(by[m], key=lambda r: -abs(r["amount"])); typ = st.median([abs(r["amount"]) for k, v in by.items() if k != m for r in v]) or 1; big = [r for r in L if abs(r["amount"]) > 2 * typ][:3] or L[:1]; once = [r for r in big if re.search(r"refund|chargeback|deposit return|tax|one[- ]time", str(r["raw"]), re.I)]; rest = S_[m] - sum(r["amount"] for r in once); src = lambda r: f"row {r['n']}" if isinstance(r["n"], int) else r.get("source") or "your payments"
    return {"say": f"{M.mname(m)} stands at {usd(S_[m])}; a usual month is {usd(usual)}. What did it: " + "; ".join(f"{usd(r['amount'])} {r.get('client') or r['raw'].get('text') or ''}, {nice(r['date'])} ({src(r)})" for r in big) + "." + (f" {'One of them happens' if len(once) == 1 else f'{len(once)} of them happen'} only once ({usd(sum(r['amount'] for r in once))}). Without it the month is {usd(rest)}, " + ("about usual, so there is no trend." if abs(rest - usual) <= .25 * abs(usual or 1) else "still not usual.") if once else ""), "month": m, "total": round(S_[m], 2), "usual": round(usual, 2), "rows": [r["n"] for r in big], "once": [r["n"] for r in once], "without": round(rest, 2)}
@tool("term_set", "Write down what one of our words means, as a rule", DT, "write", {"term": T, "means": T}, need=["term", "means"], hear=[r"^(?!(?:that|this|it|which|what|how|if|so|he|she|they|i|we)\b)(?:an? )?(?P<term>[\w ]{3,30}?) (?:here )?means (?P<means>.{8,})"])
def term_set(ctx, term, means): r = store.put("measure", {"title": term.strip().capitalize(), "says": means.strip(), "where": "you"}, key=f"measure:{term.strip().lower()}", by="owner", source="said"); return {"say": f"{r['title']} means: {r['says']}. Version {r['rev']}, from today.", "id": r["id"]}
@tool("term_means", "What one of our words means: the rule, its version and where it is used", DT, "read", {"term": T}, need=["term"], hear=[r"what does (?P<term>.+?) mean (?:here|for us|in (?:this|our) \w+)", r"how do we define (?P<term>.+)"])
def term_means(ctx, term):
    w = bag(term); L = [r for r in store.find("measure", scope="real", limit=500) if bag(r["title"]) == w or w and w <= bag(r["title"])]
    if not L and w <= bag("qualified lead leads"): from agency.os import leads as Q; p = Q.profile(); L = [{"title": "Qualified lead", "says": f"a business within {p['miles']} miles, open, not on the never-contact list, with at least one fault on its website we can prove", "rev": 1, "where": "the agency's rules", "id": None, "at": None}]
    if not L: raise Refused(f"Nobody has written down what {term} means here. Say: {term} means ... and I use that everywhere.", "bad_input")
    D = {r["says"] + str(r.get("formula") or "") for r in L}
    return {"say": " ".join(f"{r['title']}{' (' + r['where'] + ')' if r.get('where') and len(L) > 1 else ''}: {r['says']}" + (f" Formula: {r['formula']}." if r.get("formula") else "") + f" Version {r['rev']}" + (f", from {nice(dt.date.fromtimestamp(r['at']))}" if r.get("at") else "") + "." for r in L[:3]) + (f" {len(D)} places use different rules, so their totals cannot agree. Pick one: {L[0]['title'].lower()} means ..." if len(D) > 1 else ""), "items": [{"title": r["title"], "says": r["says"], "where": r.get("where", ""), "version": r["rev"], "id": r["id"]} for r in L], "agree": len(D) == 1}


# ------------------------------------------------------------------ one client, one bar, one page
def chart(title, bars, name): store.meta("last_chart", {"title": title, "bars": [{"label": k, "rows": [r["n"] for r in v], "sum": round(sum(r["amount"] for r in v), 2)} for k, v in bars], "from": name, "at": time.time()})
def filt(R): f = store.meta("data_filter"); return [r for r in R if bag(f["name"]) <= bag(r.get("client"))] if f else R
@tool("client_only", "Show the results of one client, chart and rows; the filter stays visible until it is taken off", DT, "write", {"client": T}, hear=[r"show (?:me )?(?:the )?results (?:for|of) (?P<client>.+)", r"only show (?P<client>.+?)(?:'s results)?$"])
def client_only(ctx, client):
    if re.fullmatch(r"(?:one|a|this|the|that)(?: single)? client", client, re.I):
        p = X.project(); c = next((r for r in X.pointed("this one", ("contact", "company", "lead")) or []), None); client = (c or {}).get("company") or (c or {}).get("name") or next((k.get("company") for k in store.find("contact", client=p["client"], limit=1) if p and p["client"]), "")
        if not client: _, R = money_rows(); L = sorted({r["client"] for r in R if r.get("client")})[:6]; raise Refused(f"Which client: {', '.join(L)}?" if L else "Which client?", "bad_input")
    name, R = money_rows(); store.meta("data_filter", {"name": client}); L = filt(R); by = collections.defaultdict(list); [by[r["date"].isoformat()[:7]].append(r) for r in L if r.get("date") and r.get("amount") is not None]
    if not L: return {"say": f"Showing only {client}. There is no row for them in {name}, so every chart is empty: that is the filter, not a loss. Say \"show all clients\" to take it off.", "filter": client, "rows": [], "bars": []}
    B = sorted(by.items()); chart(f"{client} by month", B, name); return {"say": f"Showing only {client}: {n_(len(L), 'row')}, {usd(sum(r.get('amount') or 0 for r in L))}. " + "; ".join(f"{k} {usd(sum(r['amount'] for r in v))}" for k, v in B[-4:]) + ". The filter stays on until you say \"show all clients\".", "filter": client, "rows": [r["n"] for r in L], "bars": store.meta("last_chart")["bars"]}
@tool("filter_off", "Take the client filter off", DT, "write", hear=[r"show all (?:the |our |my )?clients", r"(?:take|remove|clear) (?:off )?(?:the )?filter"])
def filter_off(ctx): f = store.meta("data_filter"); store.meta("data_filter", None); return {"say": f"All clients again{' (before: only ' + f['name'] + ')' if f else ''}."}
@tool("money_chart", "Money by service, client or month as bars that open", DT, "read", {"by": T}, hear=[r"(?:show|chart)(?: me)? (?:the )?(?:money|sales|revenue|income) by (?P<by>service|client|month|source)"])
def money_chart(ctx, by="month"):
    name, R = money_rows(); g = collections.defaultdict(list); [g[(r["date"].isoformat()[:7] if by == "month" else r.get(by) or "unknown")].append(r) for r in filt(R) if r.get("amount") is not None and r.get("date")]; B = sorted(g.items(), key=(lambda x: x[0]) if by == "month" else lambda x: -sum(r["amount"] for r in x[1])); f = store.meta("data_filter"); chart(f"Money by {by}", B, name); return {"say": f"Money by {by}{' (only ' + f['name'] + ')' if f else ''}: " + "; ".join(f"{k} {usd(sum(r['amount'] for r in v))}" for k, v in B[:8]) + ". Say which bar to open.", "bars": store.meta("last_chart")["bars"], "from": name}
@tool("bar_open", "The exact rows behind a bar, and that they add up to it", DT, "read", {"bar": T}, hear=[r"(?:open|show)(?: me)? (?:the )?(?:transactions|rows|payments|records) (?:behind|in|under) (?:this|the|that) ?(?P<bar>.*?) ?bar", r"open the (?P<bar>.+?) bar"])
def bar_open(ctx, bar=""):
    c = store.meta("last_chart")
    if not c: raise Refused("There is no chart open. Say: show the money by service.", "not_ready")
    bar = bar.strip(); b = next((b for b in c["bars"] if bar and bar.lower() in b["label"].lower()), None) or (max(c["bars"], key=lambda b: abs(b["sum"])) if not bar else None)
    if not b: raise Refused(f"There is no bar called {bar}. There are: {', '.join(x['label'] for x in c['bars'][:8])}.", "bad_input")
    _, R = money_rows(); L = [r for r in R if r["n"] in b["rows"]]; s = round(sum(r["amount"] for r in L), 2); unk = b["label"] == "unknown"
    return {"say": f"{b['label']}: {n_(len(L), 'row')}, {usd(s)}" + (", exactly the bar" if abs(s - b["sum"]) < .005 else f", but the bar said {usd(b['sum'])}: the data changed since") + ". " + "; ".join(f"{r['date']} {r.get('client') or 'no name'} {usd(r['amount'])}" for r in sorted(L, key=lambda r: -abs(r["amount"]))[:6]) + "." + (" In all of them the file does not say what it was for. They are not lost and not spread over the other bars." if unk else ""), "bar": b["label"], "rows": [{"n": r["n"], "date": r["date"].isoformat(), "client": r.get("client"), "amount": r["amount"]} for r in L], "sum": s, "matches": abs(s - b["sum"]) < .005}
SAFE = ("views", "clicks", "requests")
@tool("client_snapshot", "A page for one client with only the numbers he picks: no other client, no cost, no hidden words", DT, "write", {"client": T}, hear=[r"(?:create|make|build) (?:me )?(?:an? |the )?client[- ]safe (?:snapshot|page|report)(?: for (?P<client>.+))?"])
def client_snapshot(ctx, client=""):
    p = X.project(); c = next(iter(X.named(client, ("contact", "company"))), None) if client else next(iter(store.find("contact", scope="real", client=p["client"], limit=1)), None) if p and p["client"] else None
    if not c: raise Refused("For which client?", "bad_input")
    slug, name = c["client"], c.get("company") or c["name"]; Q = [m for m in store.find("metric", scope="real", client=slug, limit=500)]; E = [e for e in store.find("evidence", scope="real", client=slug, limit=200) if e.get("approved")]; tot = {k: sum(m.get(k) or 0 for m in Q) for k in SAFE}; esc = html.escape
    others = {w for o in store.find("contact", scope="real", limit=2000) if o["client"] != slug for w in (o.get("company"), o.get("name"), o.get("email"), o.get("phone")) if w}
    if not Q and not E: raise Refused(f"There is no number and no approved proof for {name} yet, so the page would be empty.", "not_ready")
    page = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>{esc(name)}</title><style>body{{margin:0;background:#08070d;color:#f3efff;font:17px/1.55 Inter,system-ui,sans-serif}}main{{max-width:760px;margin:auto;padding:48px 20px}}h1{{font-size:34px;margin:0 0 6px}}dl{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:14px;margin:28px 0}}dl div{{border:1px solid #3a2b63;border-radius:14px;padding:16px}}dt{{color:#b9aede}}dd{{margin:4px 0 0;font-size:30px}}</style></head><body><main><h1>{esc(name)}</h1><p>As of {dt.date.today():%B %d, %Y}</p><dl>' + "".join(f"<div><dt>{k.capitalize()}</dt><dd>{tot[k]:,}</dd></div>" for k in SAFE if Q) + "</dl>" + ("<h2>What was done</h2><ul>" + "".join(f"<li>{esc(e['fact'])}</li>" for e in E) + "</ul>" if E else "") + "</main></body></html>"
    if leak := next((w for w in others if len(str(w)) > 3 and str(w).lower() in page.lower()), None): raise Refused(f"I stopped: another client's name or address ({leak}) stands in the approved text. Change that proof first.", "denied")
    to = store.home() / "exports" / slug; to.mkdir(parents=True, exist_ok=True); f = to / f"snapshot-{dt.date.today()}.html"; f.write_text(page, encoding="utf-8"); left = [k for k in ("spend",) if any(m.get(k) for m in Q)] + (["the notes behind each number"] if any(m.get("note") or m.get("means") for m in Q) else []) + ([f"{n_(n, 'proof')} you have not approved"] if (n := len([e for e in store.find("evidence", scope="real", client=slug, limit=200) if not e.get("approved")])) else [])
    return {"say": f"A page for {name}, in {f.name}: {', '.join(f'{tot[k]:,} {k}' for k in SAFE) if Q else 'no numbers'}, {n_(len(E), 'approved proof')}." + (f" Left out: {', '.join(left)}." if left else "") + " No tooltips and no hidden data: what is not written on it is not in the file. It is not sent.", "file": str(f), "left_out": left, "html": page}


# ------------------------------------------------------------------ reports that stay
def part(s):
    """one section of a report from its source, right now -> {"text", "total"} or raises Refused"""
    if s == "money": n, R = money_rows(); d0 = dt.date.today() - dt.timedelta(7); L = [r for r in R if r.get("date") and r["date"] > d0 and r.get("amount") is not None]; return {"text": f"{usd(sum(r['amount'] for r in L if r['amount'] > 0))} in, {usd(-sum(r['amount'] for r in L if r['amount'] < 0))} out, {n_(len(L), 'payment')} (from {n})", "total": round(sum(r["amount"] for r in L), 2)}
    if s == "work": D = [t for t in store.find("task", scope="real", limit=5000)]; d0 = time.time() - 7 * 86400; a, b = [t for t in D if t["status"] == "done" and t["at"] > d0], [t for t in D if t["status"] == "open"]; return {"text": f"{len(a)} tasks done, {len(b)} open", "total": len(a)}
    if s == "sales":
        from agency.os import leads as Q; B = Q.board(); return {"text": f"{n_(len(B), 'business')} on the list, {sum(x['stage'] in ('talking', 'proposal') for x in B)} talking".replace("businesss", "businesses"), "total": len(B)}
    if s == "time": H = [h for h in store.find("hours", scope="real", limit=5000) if iso(h["day"]) > dt.date.today() - dt.timedelta(7)]; return {"text": f"{sum(h['hours'] for h in H):g} hours", "total": sum(h["hours"] for h in H)}
    if s.startswith("table:"):
        t = store.get(s[6:])
        if not t or t["gone"]: raise Refused("the table is no longer there")
        R = rows(t); return {"text": f"{n_(len(R), 'row')}, {usd(sum(r.get('amount') or 0 for r in R))} (version {t['version']}, {n_(t.get('partial_of', 0) or len(R), 'row')} expected)" if t.get("partial_of") else f"{n_(len(R), 'row')}, {usd(sum(r.get('amount') or 0 for r in R))}", "total": round(sum(r.get("amount") or 0 for r in R), 2), "part": bool(t.get("partial_of") and len(R) < t["partial_of"])}
    raise Refused(f"I know no source called {s}")
def fill(r, by="jarvis"):
    old, out, moved, lost, part_ = r.get("now") or {}, {}, [], [], []
    for s in r["sources"]:
        lab = (store.get(s[6:]) or {}).get("title", "Table") if s.startswith("table:") else s.capitalize()
        try: x = part(s)
        except (Refused, OSError, KeyError) as e: o = old.get(s); out[s] = {**(o or {"text": "nothing yet", "total": None}), "stale": (o or {}).get("stale") or (o or {}).get("day") or "never read", "why": str(e).split(". ")[0]}; lost.append((lab, out[s])); continue
        o = old.get(s)
        if x.get("part") and o and not o.get("part"): out[s] = {**o, "stale": o.get("day"), "why": f"the refresh brought only part of the rows ({x['text']})"}; part_.append((lab, x["text"])); continue
        out[s] = {**x, "day": dt.date.today().isoformat()}
        if o and o.get("total") is not None and o["total"] != x["total"]: moved.append((lab, o["total"], x["total"]))
    text = f"# {r['title']}\n\n" + "\n".join(f"**{(store.get(s[6:]) or {}).get('title', 'Table') if s.startswith('table:') else s.capitalize()}**: {v['text']}" + (f" (not new: {v['why']}, last good {v['stale']})" if v.get("stale") else "") for s, v in out.items()) + f"\n\nRead {dt.date.today()}."; return store.put("report", {"now": out, "text": text}, id=r["id"], by=by), moved, lost, part_
@tool("report_build", "A weekly report that is saved with its sources and definitions, so it can be refreshed", DT, "write", {"title": T}, hear=[r"(?:build|make|create) (?:me )?(?:an? |the )?(?P<title>weekly (?:operations |ops )?report)"])
def report_build(ctx, title="weekly operations report"):
    S_ = ["money", "work", "sales", "time", *(f"table:{t['id']}" for t in store.find("table", scope="real", limit=2))]; f = store.meta("data_filter"); r = store.put("report", {"title": title.capitalize(), "sources": S_, "filter": f and f["name"], "means": {"money": "settled payments of the last 7 days, moves between your own accounts left out", "work": "tasks closed in 7 days", "sales": "businesses on the agency's list", "time": "hours you logged in 7 days"}, "every": "week"}, key=f"report:{title.lower()}", by=ctx["agent"]); r, _, lost, _ = fill(r, ctx["agent"])
    return {"say": f"{r['title']}: " + "; ".join(f"{k.split(':')[0]}: {v['text']}" for k, v in r["now"].items() if not v.get("stale")) + "." + "".join(f" {l}: {v['why']}" + (f", shown as of {v['stale']}." if v["stale"] != "never read" else ".") for l, v in lost[:3]) + " It is saved with its sources and what each number means. Say: update the current report.", "report": r["id"], "text": r["text"], "missing": [l for l, _ in lost]}
@tool("report_refresh", "Read the sources of the current report again and show which totals changed", DT, "write", hear=[r"(?:update|refresh) (?:the |this |my )?(?:current |weekly )?report"])
def report_refresh(ctx):
    r = next(iter(X.pointed("this one", ("report",)) or []), None) or next(iter(store.find("report", scope="real", limit=1)), None)
    if not r or r.get("gone"): raise Refused("There is no saved report. Say: build a weekly operations report.", "not_ready")
    r, moved, lost, part_ = fill(r, ctx["agent"]); return {"say": f"{r['title']} is new from today. " + ("Changed: " + "; ".join(f"{l} from {a:,.10g} to {b:,.10g}" for l, a, b in moved) + "." if moved else "No total changed.") + "".join(f" {l} brought only part of its rows ({t}), so I kept the last full number and marked it." for l, t in part_) + "".join(f" {l} could not be read ({v['why']}): shown as of {v['stale']}." for l, v in lost[:3]), "report": r["id"], "text": r["text"], "changed": [l for l, _, _ in moved], "partial": [l for l, _ in part_], "missing": [l for l, _ in lost]}
@tool("totals_differ", "Why two totals do not agree: filter, doubles, currency, missing days, another date", DT, "read", {"a": T, "b": T}, hear=[r"why do (?:these|the|our|my) (?:dashboard |two )?(?:totals|numbers|sums) (?:differ|disagree|not match|not agree)"])
def totals_differ(ctx, a="", b=""):
    L = [table(a), table(b)] if a and b else store.find("table", scope="real", limit=2); S_ = [(t["title"], [r for r in rows(t) if r.get("amount") is not None]) for t in L]
    if len(S_) < 2:
        P = [{"n": p["id"], "id": p.get("ref") or p["id"], "date": iso(p["date"]), "amount": p["cents"] / 100, "currency": p["currency"], "client": p.get("text", ""), "status": p["status"]} for p in M.pays()]; S_ += [("your payments", P)] if P else []
    if len(S_) < 2: raise Refused("I need two sources to compare: two tables, or a table and your payments.", "not_ready")
    (na, A_), (nb, B_) = S_[:2]; ta, tb = sum(r["amount"] for r in A_), sum(r["amount"] for r in B_); why = []; left = tb - ta; key = lambda r: str(r.get("id") or (r.get("client"), r["amount"], r.get("date"))); f = store.meta("data_filter")
    def twins(n, R): nonlocal A_, B_; c = collections.Counter(map(key, R)); x = sum((k - 1) * next(r["amount"] for r in R if key(r) == q) for q, k in c.items() if k > 1); return x
    for n, R, sg in ((na, A_, -1), (nb, B_, 1)):
        if x := twins(n, R): why.append({"what": f"{n} has rows twice", "usd": round(x, 2)}); left -= sg * x
        cur = {r.get("currency") or "USD" for r in R}
        if len(cur) > 1 or cur - {"USD"}: o = [r for r in R if (r.get("currency") or "USD").upper() != "USD"]; why.append({"what": f"{n} adds {', '.join(sorted(cur - {'USD'}))} as if it were dollars ({n_(len(o), 'row')})", "usd": round(sum(r["amount"] for r in o), 2)})
        bad = [r for r in R if re.search(r"fail|pend|refund|void|cancel", str(r.get("status") or ""), re.I)]
        if bad: why.append({"what": f"{n} counts {n_(len(bad), 'row')} that {'is' if len(bad) == 1 else 'are'} not settled", "usd": round(sum(r["amount"] for r in bad), 2)})
    IA, IB = {key(r): r for r in A_}, {key(r): r for r in B_}; oa, ob = [r for k, r in IA.items() if k not in IB], [r for k, r in IB.items() if k not in IA]; mv = [(IA[k], IB[k]) for k in IA if k in IB and IA[k].get("date") and IB[k].get("date") and (IA[k].get("effective") or IA[k]["date"]) != (IB[k].get("effective") or IB[k]["date"])]
    for n, o in ((na, oa), (nb, ob)):
        if o: d = sorted(r["date"] for r in o if r.get("date")); why.append({"what": f"{n_(len(o), 'row')} only in {n}" + (f", from {d[0]} to {d[-1]}" if d else ""), "usd": round(sum(r["amount"] for r in o), 2)})
    if mv: why.append({"what": f"{n_(len(mv), 'row')} {'has' if len(mv) == 1 else 'have'} another day in each ({mv[0][0].get('effective') or mv[0][0]['date']} and {mv[0][1].get('effective') or mv[0][1]['date']}): one goes by the day it was made, the other by the day it counts, so a month's edge falls differently", "usd": round(sum(abs(x["amount"]) for x, _ in mv), 2)})
    if f: why.append({"what": f"the filter \"only {f['name']}\" is on", "usd": 0})
    return {"say": f"{na}: {usd(ta)}. {nb}: {usd(tb)}. " + ("They agree." if abs(ta - tb) < .005 and not why else f"{usd(abs(tb - ta))} apart. " + " ".join(f"{i}. {w['what'][0].upper() + w['what'][1:]}" + (f", {usd(w['usd'])}" if w["usd"] else "") + "." for i, w in enumerate(why, 1)) if why else f"{usd(abs(tb - ta))} apart, and I found no reason in the rows."), "a": round(ta, 2), "b": round(tb, 2), "why": why}
@tool("next_month", "What next month looks like if it goes like the last ones; every assumption can be changed", DT, "read", {"months": T, "change": {"type": "integer"}}, hear=[r"what if next month (?:resembles|looks like|is like|goes like) (?:the )?last (?P<months>\w+)(?: months?)?(?:,? (?:but with|but|with) (?P<change>-?\d+)(?: ?%| percent)?(?: \w+)?)?"])
def next_month(ctx, months="three", change=0):
    k = {"month": 1, "one": 1, "two": 2, "three": 3, "four": 4, "six": 6, "twelve": 12}.get(months.lower()) or int(re.sub(r"\D", "", months) or 3); name, R = money_rows(); now = dt.date.today().replace(day=1); L = []; m = now
    for _ in range(k): m = (m - dt.timedelta(1)).replace(day=1); L.append(m.isoformat()[:7])
    by = {x: [r for r in R if r.get("date") and r["date"].isoformat()[:7] == x and r.get("amount") is not None] for x in L}; days = {x: {r["date"] for r in v} for x, v in by.items()}; hole = [x for x, v in by.items() if not v]; part_ = [x for x, d in days.items() if d and (max(d) - min(d)).days < 14 and len(by[x]) < max(map(len, by.values())) / 2]; use = [x for x in L if x not in hole and x not in part_]
    if not use: raise Refused(f"None of the last {k} months has numbers.", "not_ready")
    I, O = ([sum(r["amount"] for r in by[x] if (r["amount"] > 0) == p) for x in use] for p in (True, False)); i, o = st.mean(I) * (1 + change / 100), -st.mean(O); lo, hi = (min(I) * (1 + change / 100) - max(-x for x in O), max(I) * (1 + change / 100) - min(-x for x in O))
    return {"say": f"If next month is like {' and '.join(M.mname(x) for x in reversed(use))}: about {usd(round(i, 2))} in, {usd(round(o, 2))} out, {usd(round(i - o, 2))} left. The worst mix of these months leaves {usd(round(lo, 2))}, the best {usd(round(hi, 2))}." + (f" With {change:+d}% on what comes in." if change else "") + (f" {' and '.join(M.mname(x) for x in hole + part_)} {'has' if len(hole + part_) == 1 else 'have'} a hole in the records, so I left {'it' if len(hole + part_) == 1 else 'them'} out instead of counting zero. This stands on {n_(len(use), 'month')} only." if hole + part_ else "") + " It is a what-if, not a forecast. Change it: say but with 20%.", "in": round(i, 2), "out": round(o, 2), "left": round(i - o, 2), "used": use, "skipped": hole + part_, "range": [round(lo, 2), round(hi, 2)]}
