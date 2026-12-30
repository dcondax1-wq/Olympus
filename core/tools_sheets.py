"""Workbooks, slides, forms and picture sheets by voice. A workbook keeps every value as it came (00123 stays 00123); a total is worked out again before he hears it; a slide with a claim nobody checked says so; an unreadable number is shown as unreadable, never guessed in."""
import base64, collections, datetime as dt, hashlib, html as H, json, pathlib, re, shutil, time
from agency.os import calls, sections as brand, studio
from . import brain, context as X, docs as D, missions, search as S, store, tools_data as TD, tools_mac
from .tools import Refused, tool
from .tools_docs import DOC, LONG, N, OPEN, T, answer, bare, book_look, cells, client, doc, folder, join, n_, norm, save, sents, take, text, today, write

usd = lambda x, c="$": f"{'-' if x < 0 else ''}{c}{abs(x):,.2f}".removesuffix(".00")
def col(a): return re.sub(r"\d", "", a)
def grid(s):
    """a sheet as rows of cells, with the row number in front"""
    R = collections.defaultdict(dict); [R[D.rc(a)[0]].__setitem__(D.rc(a)[1], c) for a, c in s["cells"].items()]; return R
def heads(s): R = grid(s); r = min(R, default=0); return r, {c: str(v["v"]) for c, v in R.get(r, {}).items() if v.get("v") is not None}
def book(q): d = doc(q, ("book",)); return d, next((s for s in d["book"] if not s["away"]), d["book"][0])


# ------------------------------------------------------------------ workbooks
@tool("book_open", "Open a CSV as a workbook: every column with its type, identifiers keep their zeros", DOC, "write", {"what": T}, hear=[r"open (?P<what>(?:this|the|that|my) (?:csv|table|export|list)(?: file)?|\S+\.(?:csv|tsv)) (?:as|in) (?:an? )?(?:workbook|spreadsheet|excel(?: file)?)"])
def book_open(ctx, what=""):
    d = doc(re.sub(r"\.\w{3}$", "", what) if "." in what else "csv", ("book",)); s = d["book"][0]; R = grid(s); n = max((max(r) for r in R.values() if r), default=0) + 1; head = [str((R.get(0, {}).get(c) or {}).get("v") or f"Column {c + 1}") for c in range(n)]; B = [[(R[y].get(c) or {}).get("v") or "" for c in range(n)] for y in sorted(R) if y]
    if not B: raise Refused("That file has a head but no rows.", "bad_input")
    K, why = [], []
    for c, h in enumerate(TD.study(head, B)):
        F = [r[c].strip() for r in B if r[c].strip()]; zero = sum(bool(re.fullmatch(r"0\d+", v)) for v in F); long = sum(bool(re.fullmatch(r"\d{12,}", v)) for v in F); back = h["type"] == "number" and all((x := TD.num(v)) is not None and (f"{x:g}" == v or f"{x:,.2f}" == re.sub(r"[^\d.,-]", "", v) or f"{x:.2f}" == re.sub(r"[^\d.-]", "", v) or f"{x:,.0f}" == re.sub(r"[^\d,-]", "", v)) for v in F)
        k = "text" if zero or long or h["type"] == "number" and not back else "date" if h["type"] == "date" and not h["mixed"] and not any("could be" in b for b in h["bad"]) else h["type"] if h["type"] == "number" else "text"; K.append(k); why += [f"{h['name']} stays text, because {n_(zero, 'value')} start with a zero" if zero else f"{h['name']} stays text, because its numbers are too long for a workbook" if long else ""] if zero or long else [f"{h['name']} stays text: {h['bad'][0]}"] if h["type"] == "date" and k == "text" and h["bad"] else []
    con = lambda v, k: "" if not v.strip() else TD.num(v) if k == "number" else TD.when(v)[0] or v if k == "date" else v; money = [K[c] == "number" and any(re.search(r"[$€£]|\.\d\d$", r[c]) for r in B) for c in range(n)]; rows = [head] + [[{"v": con(v, k), "money": True} if m and v.strip() else con(v, k) for v, k, m in zip(r, K, money)] for r in B]; rows = [[int(v) if isinstance(v, float) and v == int(v) else v for v in r] for r in rows]
    b = D.xlsx([{"name": d["title"], "rows": rows}, {"name": "As it came", "rows": [head, *B]}], d["title"]); w = save(ctx, f"{d['title']} workbook", "book", client=d["client"], book=cells(D.xlsx_read(b)), key=f"book:{d['id']}"); f = write(w, "xlsx", b); w = store.put("doc", {"path": f, "sha": hashlib.sha256(b).hexdigest()[:24]}, id=w["id"], keep=False)
    return answer(w, f"{d['title']} is a workbook now: {n_(len(B), 'row')}, " + ", ".join(f"{h} ({k})" for h, k in zip(head, K)) + ". " + "".join(f"{x}. " for x in why if x) + "The second sheet holds every value exactly as it came. The CSV is unchanged.", types=dict(zip(head, K)), path=f, rows=len(B))
@tool("book_check", "Find wrong inputs in a workbook: a cell of another type, a missing cell, a number stored as text", DOC, "read", {"what": T}, hear=[r"(?:find|show|check for|list)(?: me)?(?: the)? (?:bad|wrong|odd|invalid|broken) (?:inputs?|cells?|values?|entries|data) in (?P<what>(?:this|the|that|my) (?:\w+ )?(?:workbook|spreadsheet|sheet|csv))"])
def book_check(ctx, what=""):
    d, s = book(what); top, hd = heads(s); R = grid(s); ok = {x.lower() for x in d.get("blank") or []}; bad, empty, err = [], [], []
    for c, h in hd.items():
        V = {y: R[y][c] for y in R if y > top and c in R[y] and R[y][c].get("v") not in (None, "")}; rows = [y for y in R if y > top and len(R[y]) * 3 >= len(hd) and not re.match(r"\s*(?:sub)?total", str((R[y].get(min(R[y])) or {}).get("v")), re.I)]
        typ = lambda x: "formula" if x.get("f") else "date" if x.get("t") == "date" or TD.when(str(x["v"]))[0] else "number" if isinstance(x["v"], (int, float)) or re.fullmatch(r"-?[$€£]?\s?(?:0|[1-9][\d,]*)(?:\.\d+)?\s?[%$€£]?", str(x["v"]).strip()) else "text"; K = collections.Counter(typ(x) for y, x in V.items() if y in rows)
        if not K: continue
        k, n = K.most_common(1)[0]; note = re.search(r"\((?:blank|empty) ?(?:=|means|is) ?([^)]+)\)", h, re.I)
        for y, x in V.items():
            if x.get("t") == "error": err.append(f"{D.ref(y, c)} shows {x['v']}"); continue
            if y in rows and typ(x) not in (k, "formula") and n >= .6 * sum(K.values()) and k != "text": bad.append({"cell": D.ref(y, c), "column": h, "value": str(x["v"]), "why": f"“{x['v']}” is not a {k}"})
            elif k == "number" and isinstance(x["v"], str) and not d.get("raw") and typ(x) == "number": bad.append({"cell": D.ref(y, c), "column": h, "value": x["v"], "why": f"{x['v']} is stored as text, so a sum skips it"})
        gap = [D.ref(y, c) for y in rows if y not in V]
        if gap and len(V) >= .5 * len(rows): (empty.append({"column": h, "cells": gap, "fine": h.lower() in ok or bool(note), "means": note[1] if note else "you said so" if h.lower() in ok else ""}))
    ask = [e for e in empty if not e["fine"]]; fine = [e for e in empty if e["fine"]]
    return answer(d, (f"{n_(len(bad) + len(err), 'cell')} to look at in {d['title']}: " + "; ".join([f"{b['cell']} ({b['column']}): {b['why']}" for b in bad[:8]] + err) + ". " if bad or err else f"Every filled cell in {d['title']} fits its column. ") + "".join(f"{e['column']} is empty in {join(e['cells'][:6])}: forgotten, or not known? If empty is fine there, say: empty {e['column']} means unknown. " for e in ask) + "".join(f"{e['column']} is empty in {n_(len(e['cells']), 'row')}; that means {e['means']}, so it is no fault. " for e in fine), bad=bad, empty=ask, fine=fine, errors=err)
@tool("blank_ok", "An empty cell in this column is a valid answer: not known", DOC, "write", {"column": T}, need=["column"], hear=[r"(?:an? )?(?:empty|blank) (?P<column>[\w #/-]+?) (?:means|is|counts as) (?:a )?(?:valid )?(?:unknown|not known|fine|ok(?:ay)?|allowed)"])
def blank_ok(ctx, column):
    d, s = book(""); h = next((h for h in heads(s)[1].values() if norm(column).removesuffix(" cell") in norm(h)), None)
    if not h: raise Refused(f"This workbook has no column {column}. It has {join(heads(s)[1].values())}.", "bad_input")
    store.put("doc", {"blank": sorted({*(d.get("blank") or []), h})}, id=d["id"], by="owner"); return answer(d, f"Noted: an empty {h} means not known.")
@tool("total_explain", "How a total is made: every cell under it, worked out again, hidden rows named", DOC, "read", {"what": T, "book_": T}, hear=[r"(?:explain|break down|check) (?P<what>(?:the|this|my) (?:\w+ )?total)(?: (?:in|of) (?P<book_>.+))?$", r"(?:how|where) (?:is|does|did) (?P<what>(?:the|this) (?:\w+ )?total) (?:made|worked out|calculated|come from)"])
def total_explain(ctx, what="", book_=""):
    d, _ = book(book_); W = [w for w in re.findall(r"[a-z]+", what.lower()) if w not in ("the", "this", "my", "total")]; C = []
    for s in d["book"]:
        R = grid(s); top, hd = heads(s)
        for a, c in s["cells"].items():
            y, x = D.rc(a); lab = " ".join(str(R[y][k]["v"]) for k in sorted(R[y]) if k < x and isinstance(R[y][k].get("v"), str)) + " " + hd.get(x, "") + " " + s["name"]
            if c.get("f"): C.append((3 * bool(re.search(r"total|sum", lab, re.I)) + 2 * sum(w in lab.lower() for w in W) + (":" in c["f"]), y, s, a, c, lab.split("  ")[0].strip()))
    if not C: raise Refused(f"{d['title']} has no formula, so no total I could trace.", "bad_input")
    _, _, s, a, c, lab = max(C, key=lambda t: t[:2]); U = []; v = D.calc(d["book"], s["name"], c["f"], U); R, (top, hd) = grid(s), heads(s); G = {z["name"]: grid(z) for z in d["book"]}; at = lambda sh, r: next((str(q["v"]) for _, q in sorted(G[sh][D.rc(r)[0]].items()) if isinstance(q.get("v"), str)), ""); hid = [u for u in U if u[3] and isinstance(u[2], (int, float))]; txt = [u for u in U if isinstance(u[2], str) and TD.num(u[2]) is not None]; was = c.get("v"); L = [u for u in U if isinstance(u[2], (int, float)) and u[2]]
    return answer(d, f"{lab.split(hd.get(D.rc(a)[1], chr(0)))[0].strip() or 'The total'} in {s['name']} {a} is ={c['f']}: " + (" + ".join(f"{u[2]:,g} ({at(u[0], u[1]) or u[1]})" for u in L) if len(L) < 9 else f"{n_(len(L), 'number')} from {L[0][1]} to {L[-1][1]}, the largest is {max(L, key=lambda u: abs(u[2]))[2]:,g}") + f". Worked out again it is {v:,g}" + (f"; the file shows {was:,g}, so it was saved before the last change. " if isinstance(was, (int, float)) and abs(was - v) > .005 else ", the same as in the file. " if was is not None else ". ") + "".join(f"Row {D.rc(u[1])[0] + 1} is hidden and counts with {u[2]:,g} ({at(u[0], u[1]) or 'no name'}). " for u in hid) + (f"Without the hidden {'row' if len(hid) == 1 else 'rows'} you would add up {v - sum(u[2] for u in hid):,g}. " if hid and "SUM" in c["f"] else "") + "".join(f"{u[1]} ({u[2]}) is text, so it is not in the total. " for u in txt), value=v, cell=a, cells=[[u[1], u[2]] for u in L], hidden=[u[1] for u in hid], text_cells=[u[1] for u in txt])
@tool("month_chart", "Money by month as bars; a month without data is a gap, not a zero", DOC, "read", {"what": T}, hear=[r"(?:visuali[sz]e|chart|plot|graph|draw|show me) (?:the |my |our )?monthly (?P<what>revenue|income|sales|takings|costs|spending|expenses)"])
def month_chart(ctx, what="revenue"):
    out_ = bool(re.search(r"cost|spend|expens", what)); src, R = TD.money_rows(); R = [r for r in R if r.get("date") and r.get("amount") is not None and (r["amount"] < 0 if out_ else r["amount"] > 0)]; cur = collections.Counter(r.get("currency") or "USD" for r in R)
    if not R: raise Refused(f"There is no dated {what} in {src} yet.", "not_ready")
    c = cur.most_common(1)[0][0]; M = collections.Counter(); [M.update({(r["date"].year, r["date"].month): abs(r["amount"])}) for r in R if (r.get("currency") or "USD") == c]; (y, m), z = min(M), max(M); L = []
    while (y, m) <= z: L.append(((y, m), M.get((y, m)))); y, m = (y, m + 1) if m < 12 else (y + 1, 1)
    L = L[-24:]; gap = [store.nice(dt.date(a, b, 1), "%B") for (a, b), v in L if v is None]; now = dt.date.today(); part = z == (now.year, now.month); hi = max(L, key=lambda x: x[1] or 0); sg = {"USD": "$", "EUR": "€", "GBP": "£"}.get(c, c + " "); w = max(34, 860 // len(L)); H_ = 300; top = hi[1]; k = lambda v: v / top * (H_ - 40); name = lambda a, b, f="%b": dt.date(a, b, 1).strftime(f); title = f"{name(*hi[0], '%B')} was the best month: {usd(hi[1], sg)}" if len(L) > 1 and not out_ else f"{what.capitalize()} by month"
    bars = "".join((f'<g><title>{name(a, b, "%B %Y")}: no data</title><rect x="{i * w + 5}" y="40" width="{w - 10}" height="{H_ - 40}" rx="4" fill="none" stroke="#5f5a70" stroke-dasharray="4 5"/><text x="{i * w + w / 2}" y="{H_ / 2 + 20}" class="m" transform="rotate(-90 {i * w + w / 2} {H_ / 2 + 20})">no data</text></g>' if v is None else f'<g><title>{name(a, b, "%B %Y")}: {usd(v, sg)}{" so far" if part and (a, b) == z else ""}</title><rect x="{i * w + 5}" y="{H_ - k(v):.1f}" width="{w - 10}" height="{max(2, k(v)):.1f}" rx="4" fill="#A78BFA" {"fill-opacity=" + chr(34) + ".55" + chr(34) if part and (a, b) == z else ""}/>' + (f'<text x="{i * w + w / 2}" y="{H_ - k(v) - 8:.1f}" class="v">{usd(round(v), sg)}</text>' if len(L) < 13 or (a, b) == hi[0] else "") + "</g>") + (f'<text x="{i * w + w / 2}" y="{H_ + 22}" class="m">{name(a, b)}{chr(39) + str(a)[2:] if b == 1 or not i else ""}</text>' if len(L) < 13 or not i % 2 else "") for i, ((a, b), v) in enumerate(L))
    lines = "".join(f"<tr><td>{name(a, b, '%B %Y')}<td>{'no data' if v is None else usd(v, sg)}</tr>" for (a, b), v in L)
    d = save(ctx, f"Monthly {what}", "chart", [{"id": "months", "head": f"{what.capitalize()} by month, {c}", "rows": [["Month", c]] + [[name(a, b, "%B %Y"), "no data" if v is None else f"{v:,.2f}"] for (a, b), v in L]}]); f = folder(d) / f"Monthly {what}.html"
    f.write_text(f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Monthly {what}</title><style>body{{margin:0;padding:28px 20px;background:#0b0a10;color:#f2effa;font:16px/1.5 system-ui}}h1{{font-size:26px;line-height:1.2;margin:0 0 4px}}p{{color:#b9b3c9;margin:0 0 20px}}.s{{overflow-x:auto}}.m{{fill:#b9b3c9;font-size:13px;text-anchor:middle}}.v{{fill:#f2effa;font-size:13px;text-anchor:middle}}table{{margin-top:24px;border-collapse:collapse}}td,th{{padding:6px 18px 6px 0;text-align:left;border-bottom:1px solid #2b2738}}td+td{{text-align:right}}</style><h1>{title}</h1><p>{what.capitalize()} in {c} by month, from {H.escape(src)}{'; the last bar is this month so far' if part else ''}</p><div class=s><svg role=img aria-label='{what} by month' width='{w * len(L)}' height='{H_ + 32}'>{bars}<line x1=0 x2='{w * len(L)}' y1='{H_}' y2='{H_}' stroke='#5f5a70'/></svg></div><table><tr><th>Month<th>{c}</tr>{lines}</table></html>", "utf-8")
    return answer(d, f"{title}. {n_(len(L), 'month')} in {c}, from {src}. " + (f"{join(gap)} {'has' if len(gap) == 1 else 'have'} no data at all: drawn as {'a gap' if len(gap) == 1 else 'gaps'}, not as zero. " if gap else "") + (f"{name(*z, '%B')} is not over yet. " if part else "") + (f"Not in it, another currency: {join(n_(v, 'row') + ' in ' + q for q, v in cur.items() if q != c)}." if len(cur) > 1 else ""), months=[[f"{a}-{b:02}", v] for (a, b), v in L], gaps=gap, path=str(f))
ITEM = re.compile(r"^(?P<name>.*?[A-Za-z].*?)[\s:,-]+(?:(?P<q>\d+(?:\.\d+)?)\s*(?:x|×|times|months? (?:at|of)|hours? (?:at|of)|days? (?:at|of)|at)\s*)?(?P<c>[$€£]|USD|EUR|GBP)?\s?(?P<p>\d[\d,]*(?:\.\d+)?)\s?(?P<c2>dollars?|euros?|pounds?|USD|EUR|GBP|€|£)?(?: each| a month| per \w+)?\.?$", re.I); CUR = {"$": "USD", "€": "EUR", "£": "GBP", "dollar": "USD", "euro": "EUR", "pound": "GBP"}
@tool("cost_sheet", "A cost worksheet with formulas; currencies are never added together", DOC, "write", {"items": LONG}, hear=[r"(?:build|make|create|write) (?:a |the |me a )?cost (?:work)?sheet(?: (?:for|from|with|of)[: ]*(?P<items>.+))?"])
def cost_sheet(ctx, items=""):
    c, name = client(); src = "what you said"
    if len(items.split()) < 2: r = next((x for k in ("doc", "note") for x in store.find(k, scope="real", limit=300) if (not c or x["client"] == c) and x.get("form") != "book" and len([1 for l in S.body(x).split("\n") if ITEM.match(re.sub(r"^\s*[-*•]\s*", "", l).strip())]) > 1), None); items, src = (S.body(r), missions.name(r)) if r else (items, src)
    L, no = [], []
    for l in re.split(r"\n+|; |, (?=[A-Za-z])| and (?=[A-Za-z]+ (?:\d|[$€£]))", items):
        l = re.sub(r"^\s*(?:[-*•]|and\b)\s*", "", l).strip(" .")
        if m := ITEM.match(l): u = m["c"] or m["c2"] or "$"; L.append([m["name"].strip(" :,-").capitalize(), float(m["q"] or 1), float(m["p"].replace(",", "")), CUR.get(u.lower().rstrip("s"), u.upper())])
        elif l and re.search(r"[A-Za-z]{3}", l) and src == "what you said": no.append(l)
    if not L: raise Refused("I found no items with a price. Say it like: design $1,200, hosting 12 x $20, photos $300.", "bad_input")
    iv = lambda x: int(x) if x == int(x) else x; order = list(dict.fromkeys(x[3] for x in L)); L.sort(key=lambda x: order.index(x[3])); rows = [["Item", "Quantity", "Price", "Currency", "Amount"]]; tot = {}
    for q in order:
        a = len(rows) + 1; [rows.append([n, iv(k), {"v": p}, u, {"f": f"B{len(rows) + 1}*C{len(rows) + 1}", "v": round(k * p, 2)}]) for n, k, p, u in L if u == q]; tot[q] = round(sum(k * p for _, k, p, u in L if u == q), 2); z = len(rows); rows.append([f"Total {q}" if len(order) > 1 else "Total", "", "", q, {"f": f"SUM(E{a}:E{z})", "v": tot[q]}])
        if q != order[-1]: rows.append([])
    b = D.xlsx([{"name": "Costs", "rows": rows}], "Costs"); d = save(ctx, f"Costs{' for ' + name if name else ''}", "book", client=c, book=cells(D.xlsx_read(b)), formulas={x: v["f"] for x, v in D.xlsx_read(b)[0]["cells"].items() if v.get("f")}); f = write(d, "xlsx", b); store.put("doc", {"path": f, "sha": hashlib.sha256(b).hexdigest()[:24]}, id=d["id"], keep=False); sg = {"USD": "$", "EUR": "€", "GBP": "£"}
    return answer(d, f"{n_(len(L), 'item')} from {src}, each amount is a formula. " + join(f"{q} total {usd(v, sg.get(q, q + ' '))}" if len(order) > 1 else f"Total {usd(v, sg.get(q, q + ' '))}" for q, v in tot.items()) + ". " + (f"The items are in {n_(len(order), 'currency', 'currencies')}, so there {'are two totals' if len(order) == 2 else 'is one total for each'} and I did not add them up: that needs the exchange rate of the day. " if len(order) > 1 else "") + (f"Without a price, so left out: {join(no)}." if no else ""), totals=tot, left=no, path=f)


# ------------------------------------------------------------------ a table out of a page, a report with new figures
def amount(s):
    """(number, sure) of a cell a scanner or an eye read: 12?50 and 1 2.50 are not sure"""
    t = re.sub(r"[$€£\s]", "", str(s)) if re.fullmatch(r"[$€£\s\d.,?O-]+", str(s)) else ""
    if not t: return None, True
    if "?" in str(s) or "O" in t or re.search(r"\d \d", str(s).strip()): return None, False
    v = TD.num(t); return v, v is not None and not re.search(r"\d,\d{1,2}$", t)
@tool("table_lift", "Take the table out of an invoice page into a workbook: what I could not read for sure is marked and checked against the sums", DOC, "write", {"what": T, "text": LONG}, hear=[r"(?:extract|lift|pull|copy|get)(?: out)? (?:a |the |this )?table(?: (?:from|out of|in|on|off) (?P<what>.+))?$"])
def table_lift(ctx, what="", text=""):
    src, eye = "the text you gave me", False
    if not text:
        S.index(True); W = [w for w in re.findall(r"[a-z0-9]+", what.lower()) if w not in ("this", "the", "that", "page", "scanned", "scan", "file", "pdf", "my")]; L = [r for r in X.pointed("this one", ("file",)) or [] if not W] or sorted((r for r in store.find("file", scope="real", limit=5000) if not S.hidden(r) and pathlib.Path(r["path"]).suffix.lower() in (".pdf", *S.IMAGES) and all(S.stem(w) in norm(r["title"]) for w in W)), key=lambda r: -(r.get("changed") or 0))
        if not L: raise Refused(f"I see no {what or 'page'} here. Put the PDF or the photo in an approved folder, or paste its text.", "bad_input")
        f = tools_mac.inside(L[0]["path"]); b = f.read_bytes(); src = f.name; P = bare(D.pdf_pages(b)) if f.suffix.lower() == ".pdf" else []; text = "\n".join(p["text"] for p in P)
        if not text.strip():
            j = re.search(rb"/DCTDecode.*?stream\r?\n(.*?)\r?\nendstream", b, re.S) if P else None; pic = (j[1] if j else None) if P else b; k = pic and D.size_of(pic)
            if not k or k[2] not in ("png", "jpg", "webp", "gif"): raise Refused(f"{src} is a picture in a form I cannot look at. Save the page as JPG or PNG.", "bad_input")
            r = brain.ask("Read the table in this picture. One line per row, cells separated by |, the head first. Write ? for every digit or point you cannot read for sure. Nothing else.", ctx["agent"], {"kind": "quick", "image": {"mime": {"jpg": "image/jpeg"}.get(k[2], f"image/{k[2]}"), "data": base64.b64encode(pic).decode()}}); eye = True
            if r.get("route") in ("none", "refused"): raise Refused(f"{src} is a picture, and no AI that can look at pictures is ready. {r['say']}", "not_ready")
            text = r["say"]
    R = [[c.strip() for c in re.split(r"\t|\s*\|\s*| {3,}", l.strip(" |"))] for l in text.split("\n") if l.strip(" |") and not re.fullmatch(r"[\s|:-]+", l)]; n = max(collections.Counter(len(r) for r in R if len(r) > 1).items(), key=lambda x: (x[1], x[0]), default=(0, 0))[0]; i = next((i for i, r in enumerate(R) if len(r) == n and n > 1), None)
    if i is None: raise Refused(f"I see no table in {src}: no line has two columns.", "bad_input")
    head, body = R[i], [r for r in R[i + 1:] if 1 < len(r) <= n]; low = [h.lower() for h in head]; at = lambda rx: next((k for k, h in enumerate(low) if re.search(rx, h)), None); q, p, a = at(r"qty|quant|hours|units|days"), at(r"price|rate|unit cost|each"), at(r"amount|total|sum|line"); out, look = [], []; total = None
    for r in body:
        if re.match(r"\s*(?:grand |sub)?total", r[0], re.I) and len(r) <= n: v = [amount(c) for c in r[1:] if amount(c)[0] is not None or not amount(c)[1]]; total = v[-1] if v else total; continue
        r = r + [""] * (n - len(r)); V = {k: amount(r[k]) for k in (q, p, a) if k is not None}; why, idea = "", None
        dark = [k for k, (v, ok) in V.items() if not ok]; val = lambda k: V.get(k, (None, True))[0]
        if dark:
            k = dark[0]; idea = round(val(q) * val(p), 2) if k == a and val(q) is not None and val(p) is not None else round(val(a) / val(q), 2) if k == p and val(a) and val(q) else round(val(a) / val(p), 2) if k == q and val(a) and val(p) else None; why = f"{head[k]} “{r[k]}” cannot be read for sure" + (f"; the other cells make it {idea:,.2f}" if idea is not None else "")
        elif None not in (val(q), val(p), val(a)) and abs(val(q) * val(p) - val(a)) > .011: why = f"{val(q):g} times {val(p):,.2f} is {val(q) * val(p):,.2f}, not {val(a):,.2f}"
        out.append({"cells": r, "sure": not why, "why": why, "idea": idea}); look += [f"row {len(out)}, {r[0]}: {why}"] if why else []
    sm = sum(amount(o["cells"][a])[0] or 0 for o in out) if a is not None else None; gap = total and total[0] is not None and sm is not None and round(total[0] - sm, 2); dark = [o for o in out if o["idea"] is None and "cannot be read" in o["why"]]
    if gap and len(dark) == 1 and a is not None: dark[0]["idea"] = gap; dark[0]["why"] += f"; the total leaves {gap:,.2f} for it"
    fits = total and total[0] is not None and sm is not None and abs(sm + sum(o["idea"] or 0 for o in out if o["why"] and amount(o["cells"][a])[0] is None) - total[0]) < .011
    cv = lambda c: amount(c)[0] if amount(c)[0] is not None and amount(c)[1] and not re.fullmatch(r"0\d+", str(c)) else c
    b = D.xlsx([{"name": "Table", "rows": [[*head, "Check"]] + [[*(cv(c) for c in o["cells"]), "read" if o["sure"] else "LOOK: " + o["why"]] for o in out]}], src); d = save(ctx, f"Table from {pathlib.Path(src).stem}", "book", book=cells(D.xlsx_read(b))); f = write(d, "xlsx", b); store.put("doc", {"path": f, "sha": hashlib.sha256(b).hexdigest()[:24]}, id=d["id"], keep=False)
    return answer(d, f"{n_(len(out), 'row')} out of {src}" + (", read from the picture" if eye else "") + f": {join(head)}. " + (f"Look at {n_(len(look), 'row')}: {'; '.join(f'row {i + 1}, ' + o['cells'][0] + ': ' + o['why'] for i, o in enumerate(out) if o['why'])}. I left the unreadable value as it is. " if look else "Every row adds up. " if None not in (q, p, a) else "") + ("" if not total or total[0] is None else f"The total {total[0]:,.2f} fits" + (", with the values I worked out. " if look else ". ") if fits else f"The rows add up to {sm:,.2f}, the page says {total[0]:,.2f}. "), rows=out, total=total and total[0], path=f)
def cells_set(b, name, new):
    """new numbers into single cells of a workbook file; everything else in it stays byte for byte"""
    Z = D.unzip(b); wb = Z["xl/workbook.xml"].decode(); rel = Z["xl/_rels/workbook.xml.rels"].decode(); rid = next(re.search(r'r:id="([^"]+)"', s)[1] for s in re.findall(r"<sheet [^>]*>", wb) if f'name="{D.X(name)}"' in s); t = next(re.search(r'Target="([^"]+)"', r)[1] for r in re.findall(r"<Relationship [^>]*>", rel) if f'Id="{rid}"' in r); p = "xl/" + t.lstrip("/").removeprefix("xl/"); x = Z[p].decode()
    for a, v in new.items():
        def put(m): at = re.sub(r'\s+t="[^"]*"', "", m[1]); return f"<c {at.rstrip('/ ')}><v>{v!r}</v></c>"
        x, n = re.subn(rf'(?s)<c ([^>]*\br="{a}"[^>]*?)(?:/>|>.*?</c>)', put, x, count=1); assert n, a
    Z[p] = x.encode(); Z["xl/workbook.xml"] = (re.sub(r"<calcPr[^>]*?/>", '<calcPr fullCalcOnLoad="1"/>', wb) if "<calcPr" in wb else wb.replace("</workbook>", '<calcPr fullCalcOnLoad="1"/></workbook>')).encode(); import io, zipfile; o = io.BytesIO()
    with zipfile.ZipFile(o, "w", zipfile.ZIP_DEFLATED) as z: [z.writestr(n, d) for n, d in Z.items()]
    return o.getvalue()
@tool("report_update", "Put new figures into a recurring report; his own words and formulas stay", DOC, "write", {"what": T, "figures": LONG}, hear=[r"(?:update|refresh) (?:a |the |this |my )?(?:recurring |weekly |monthly )?(?P<what>report|workbook|cost sheet|costs)(?: with(?: the| these| new)*(?: figures| numbers)?:? ?(?P<figures>.*))?$"])
def report_update(ctx, what="", figures=""):
    d, s = book("workbook" if what in ("report", "") else what); f = pathlib.Path(d["path"]) if d.get("path") else None
    if not f or not f.exists() or f.suffix.lower() != ".xlsx": raise Refused(f"{d['title']} is not an Excel file I can write a new version of.", "bad_input")
    b = f.read_bytes(); B = D.xlsx_read(b); s = next(x for x in B if not x["away"]); made = d.get("formulas") or {}; F = {}
    if ITEM.search(figures.split(",")[0].strip()) or re.search(r"\w+ (?:is|=|:)? ?\$?\d", figures): F = {norm(m[1]): float(m[2].replace(",", "")) for m in re.finditer(r"([A-Za-z][A-Za-z &-]*?)\s*(?:is|are|=|:|to)?\s*[$€£]?(\d[\d,]*(?:\.\d+)?)", figures)}; src = "what you said"
    else: t = TD.table(); src = t["title"]; F = {norm(str(r.get("service") or r.get("client") or next(iter(r["raw"].values())))): r["amount"] for r in TD.rows(t) if r.get("amount") is not None}
    R, (top, hd), new, held, no = grid(s), heads(s), {}, [], dict(F)
    for y in sorted(R):
        lab = next((norm(str(c["v"])) for _, c in sorted(R[y].items()) if isinstance(c.get("v"), str)), ""); k = next((k for k in F if k == lab or k and (k in lab or lab in k) and lab and not lab.startswith("total")), None)
        if y <= top or k is None: continue
        N_ = [(x, c) for x, c in sorted(R[y].items()) if isinstance(c.get("v"), (int, float))]; tgt = next(((x, c) for x, c in N_ if re.search(r"price|figure|value|amount|this|actual|new", hd.get(x, ""), re.I) and not c.get("f")), None) or next(((x, c) for x, c in N_ if not c.get("f")), None); a = tgt and D.ref(y, tgt[0]); no.pop(k, None); own = [D.ref(y, x) for x, c in N_ if c.get("f") and made and made.get(D.ref(y, x)) != c["f"]]
        for o in own: held.append(f"{o} (={s['cells'][o]['f']}{', it was =' + made[o] if o in made else ''})")
        if tgt: new[a] = (tgt[1]["v"], F[k])
        else: held.append(f"{lab} (a formula, no plain number in the row)")
    held += [f"{a} (={c['f']}, it was ={made[a]})" for a, c in s["cells"].items() if made and c.get("f") and a in made and made[a] != c["f"] and not any(h.startswith(a + " ") for h in held)]
    if not new: raise Refused(f"None of the new figures has a row in {d['title']}: {join(F)}.", "bad_input")
    b2 = cells_set(b, s["name"], {a: v[1] if v[1] != int(v[1]) else int(v[1]) for a, v in new.items()}); g = f; k = 2
    while g.exists(): g = f.with_name(f"{re.sub(r' v[0-9]+$', '', f.stem)} v{k}.xlsx"); k += 1
    g.write_bytes(b2); B = D.xlsx_read(b2); s2 = next(x for x in B if x["name"] == s["name"]); w = store.put("doc", {"book": cells(B), "path": str(g), "sha": hashlib.sha256(b2).hexdigest()[:24]}, id=d["id"], by=ctx["agent"]); tot = next(((a, D.calc(B, s["name"], c["f"])) for a, c in reversed(list(s2["cells"].items())) if c.get("f") and "SUM" in c["f"]), None)
    return answer(w, f"New figures from {src} in {g.name}: " + "; ".join(f"{a} {v[0]:,g} to {v[1]:,g}" for a, v in new.items()) + ". " + (f"Your own {'formula' if len(held) == 1 else 'formulas'} stayed: {join(held)}. " if held else "") + (f"The total is {tot[1]:,g} now. " if tot else "") + (f"No row for: {join(no)}. " if no else "") + f"The file before, {f.name}, is unchanged.", new={a: v[1] for a, v in new.items()}, held=held, left=list(no), path=str(g))


# ------------------------------------------------------------------ slides
def pictures(c):
    """his pictures that may be shown: [(record, bytes)], and those that may not, with the reason"""
    ok, no = [], []; b = next(iter(store.find("brandbook", client=c, limit=1)), {}); bad = [w.lower() for w in b.get("avoid") or []]
    for a in store.find("asset", client=c, limit=300):
        f = store.home() / "assets" / c / a["key"]; why = "its rights are for review only" if re.search(r"internal|review only|not cleared|unknown", a["rights"], re.I) else next((f"the style excludes {w}" for w in bad if w in norm(f"{a['title']} {a['alt']}")), "") or ("the file is gone" if not f.exists() else "")
        ok.append((a, f.read_bytes())) if not why else no.append((a["title"], why))
    return ok, no
def deck(ctx, title, slides, c, note=""):
    b_, look = book_look(c); b = D.pptx([{**s, "picture": s.get("pic")} for s in slides], title, look); d = save(ctx, title, "deck", [{"id": f"slide-{i}", "head": s["title"], "text": "\n".join(s.get("lines") or []), "note": s.get("note") or ""} for i, s in enumerate(slides, 1)], client=c, slides=D.pptx_read(b)); f = write(d, "pptx", b); return store.put("doc", {"path": f, "sha": hashlib.sha256(b).hexdigest()[:24]}, id=d["id"], keep=False), f
@tool("deck_build", "A short pitch as slides he can edit, with speaker notes; a claim nobody checked stays off the slide", DOC, "write", {"n": T, "who": T}, hear=[r"(?:build|make|create|write|prepare) (?:me )?(?:a |an |the )?(?P<n>\w+)[- ]slide (?:pitch|presentation|deck|talk)(?: (?:for|to|about) (?P<who>.+))?"])
def deck_build(ctx, n="five", who=""):
    from .tools_sites import NUM
    S.index(True); k = int(n) if n.isdigit() else NUM.get(n, 5); c, name = client(who); F = (calls.client_brief(c, "real") or {}).get("facts") or {}; talk = [s for r in store.find("call", scope="real", limit=50) if r["client"] == c for s in sents(S.body(r))]; want = [s for s in talk if re.search(r"\b(?:wants?|needs?|asked)\b", s, re.I) and not re.search(r"\bmight\b", s, re.I)]; pr = max((r for r in store.find("file", scope="real", limit=2000) if r["client"] == c and "proposal" in r["title"].lower() and not S.hidden(r)), key=lambda r: r.get("changed") or 0, default=None); P = {s["id"]: s["text"] for s in take(pr)["sections"]} if pr else {}; says = lambda s: re.sub(r"^(?:She|He|They) wants?", "You want", s)
    ev = [r for kd in ("evidence", "proof", "testimonial") for r in store.find(kd, scope="real", limit=200) if r["client"] in (c, "")]; sure = [r for r in ev if r.get("verified") or r.get("status") == "verified"]; loose = [r for r in ev if r not in sure]; tx = lambda r: str(r.get("fact") or S.body(r) or missions.name(r))
    A = [{"title": name or "Your next website", "lines": [f"A website that gets {('visits' if re.search('visit|garden|book', ' '.join(talk), re.I) else 'requests')} booked"], "note": "Say who you are and why you called. One minute."},
         {"title": "What you told us", "lines": [says(s).rstrip(".") for s in want[:3]] or ["[Missing: what the client wants]"], "note": "Source: " + (join(dict.fromkeys(missions.name(r) for r in store.find("call", scope="real", limit=50) if r["client"] == c)) or "no call on record") + ".\nAsk: did I get that right?"},
         {"title": "What we build", "lines": [x for x in (P.get("scope", "").rstrip("."), P.get("revisions", "").rstrip(".").capitalize() and f"Changes included: {P.get('revisions', '').rstrip('.')}", f"For {calls.listed(F['areas']['value'])}" if "areas" in F else "") if x][:3] or ["[Missing: the scope]"], "note": f"Source: {pr['title'] if pr else 'no proposal on file'}."},
         {"title": "Why us", "lines": [tx(r) for r in sure[:3]] or ["[Proof to come: nothing is checked yet]"], "note": "\n".join([f"Source: {r.get('url') or missions.name(r)}" for r in sure[:3]] + [f"NOT VERIFIED, do not say it as a fact: {tx(r)}" for r in loose[:4]]) or "We have no clients to show yet. Say so, and show the sample site."},
         {"title": "Price and next step", "lines": [x for x in (P.get("price", "").rstrip("."), P.get("payment", "").rstrip("."), "Next: a first page to look at") if x], "note": f"Source: {pr['title'] if pr else 'the price list'}.\nThen be quiet and let them talk."}]
    A = [A[0], A[2], A[4]][:k] if k < 4 else [a for i, a in enumerate(A) if k > 4 or i != 3] + [{"title": "Questions", "lines": ["What would you change?"], "note": "Leave this one up."}] * (k > 5) ; ok, no = pictures(c); A[0]["pic"] = (ok[0][1], ok[0][0]["alt"]) if ok and D.size_of(ok[0][1]) and D.size_of(ok[0][1])[2] in ("png", "jpg", "gif") else None
    d, f = deck(ctx, f"Pitch for {name or 'a client'}", A, c); gaps = [g for a in A for l in a["lines"] for g in OPEN.findall(l)]; store.link(d["id"], pr["id"], "from") if pr else None
    return answer(d, f"{n_(len(A), 'slide')} for {name}: {join(a['title'] for a in A)}. Every slide has speaker notes with its source. " + (f"{n_(len(loose), 'claim')} nobody checked {'is' if len(loose) == 1 else 'are'} not on a slide, only in the notes as not verified: {tx(loose[0])[:120]}. " if loose else "") + (f"Still open: {join(g.strip('[]') for g in gaps)}. " if gaps else "") + "You can edit it in PowerPoint, Keynote or Google Slides.", slides=[a["title"] for a in A], loose=[r["id"] for r in loose], gaps=gaps, path=f)
@tool("notes_slides", "Turn an approved outline and photos into slides", DOC, "write", {"notes": T}, hear=[r"(?:convert|turn|make) (?P<notes>(?:these|the|my|this|those|an?)(?: approved)? (?:notes|outline)(?: and (?:the )?photos)?) (?:in)?to (?:slides|a (?:deck|presentation|slide ?show))", r"convert notes to slides"])
def notes_slides(ctx, notes=""):
    d = next((r for r in store.find("doc", scope="real", limit=200) if r["form"] in ("proposal", "project brief", "notes", "outline") and (not client()[0] or r["client"] == client()[0])), None) or doc(re.sub(r"approved|notes|outline|photos|and", "", notes)); c = d["client"]; ok, no = pictures(c); use, odd = [], [(f"{t}", w) for t, w in no]
    S.index(True)
    for r in store.find("file", scope="real", limit=2000):
        if r.get("image") and r["client"] == c and not S.hidden(r) and pathlib.Path(r["path"]).exists(): ok.append(({"title": r["title"], "alt": pathlib.Path(r["title"]).stem.replace("-", " ").replace("_", " ")}, pathlib.Path(r["path"]).read_bytes()))
    for a, b in ok:
        k = D.size_of(b); (use.append((a, b)) if k and k[2] in ("png", "jpg", "gif") else odd.append((a["title"], f"slides cannot show {'this kind of ' + k[2].upper() if k else pathlib.Path(a['title']).suffix.lstrip('.').upper() or 'this'} picture, save it as JPG or PNG")))
    A = [{"title": d["title"], "lines": [d.get("sub") or today()], "note": "From: " + d["title"]}]; fit = lambda s: s if len(s) < 120 else s[:s.rfind(" ", 0, 116)] + " ..."
    for s in d["sections"]:
        L = [re.sub(r"\*\*|^\s*[-*•] +| ?\[\d+(?:, \d+)*\]$", "", l).strip() for l in (s.get("text") or "").split("\n") if l.strip()]
        for i in range(0, len(L) or 1, 5): A.append({"title": s["head"] + (" (more)" if i else ""), "lines": [fit(l) for l in L[i:i + 5]], "note": "\n".join(l for l in L[i:i + 5] if len(l) >= 120) or "Source: " + (join(x["title"] for x in s.get("src") or []) or d["title"])})
    P = list(use)
    for a in A:                                                             # a picture goes where its words fit, the rest one after the other
        hit = next((p for p in P if set(re.findall(r"[a-z]{4,}", p[0]["alt"].lower() + " " + p[0]["title"].lower())) & set(re.findall(r"[a-z]{4,}", f"{a['title']} {' '.join(a['lines'])}".lower()))), None)
        if hit: a["pic"] = (hit[1], hit[0]["alt"]); P.remove(hit)
    for a in A:
        if P and not a.get("pic"): x = P.pop(0); a["pic"] = (x[1], x[0]["alt"])
    w, f = deck(ctx, f"{d['title']}, slides", A, c); return answer(w, f"{n_(len(A), 'slide')} from {d['title']}, with {n_(sum(bool(a.get('pic')) for a in A), 'picture')}. " + (f"Not in it: {join(f'{t} ({w_})' for t, w_ in odd)}. " if odd else "") + "Long lines are short on the slide and whole in the notes.", slides=len(A), left=[t for t, _ in odd], path=f)
SAFE = {"arial", "helvetica", "georgia", "verdana", "tahoma", "trebuchet ms", "times new roman", "courier new", "calibri", "cambria", "+mj-lt", "+mn-lt"}
@tool("deck_check", "Look over slides: words that run out of their box, weak colors, fonts others do not have, claims without a source, charts cut off", DOC, "read", {"what": T}, hear=[r"(?:check|review|look over) (?P<what>(?:the|this|my|that|a) (?:\w+ )?(?:deck|presentation|slides|slide deck))(?: for .+)?$"])
def deck_check(ctx, what=""):
    d = doc(what, ("deck",)); P = D.pptx_read(pathlib.Path(d["path"]).read_bytes()) if d.get("path") and pathlib.Path(d["path"]).exists() else d["slides"]; F, fonts, blind = [], collections.Counter(), 0; add = lambda n, k, w: F.append({"slide": n, "kind": k, "what": w})
    for p in P:
        pw, ph = p["points"]; words = " ".join(t[0] for b in p["boxes"] for t in b["text"])
        for b in p["boxes"]:
            nm = f"“{b['text'][0][0][:40]}”" if b["text"] else b["name"] or b["kind"]
            if b["x"] is None: blind += bool(b["text"]); continue
            out = max(-b["x"], -b["y"], b["x"] + b["w"] - 1, b["y"] + b["h"] - 1)
            if out > .004: add(p["n"], "clipped", f"{'the chart' if b['chart'] else 'the picture' if b['kind'] == 'pic' else nm} runs {out * 100:.0f}% over the edge")
            if b["chart"] and b["crop"] > .02: add(p["n"], "clipped", f"the chart is cut by {b['crop'] * 100:.0f}%")
            if b["text"]:
                need = sum(len(D.wrap(t, b["w"] * pw * .98, z)) * z * 1.2 for t, z, _, _ in b["text"]); have = b["h"] * ph
                if need > have * 1.06: add(p["n"], "overflow", f"{nm} needs {need / have * 100 - 100:.0f}% more room than its box has")
                for t, z, hue, ft in b["text"]:
                    if ft and ft.lower() not in SAFE: fonts[ft] += 1
                    if hue and p["bg"] and (r := brand.contrast(hue, p["bg"])) < (3 if z >= 24 else 4.5): add(p["n"], "contrast", f"{hue} on {p['bg']} is hard to read ({r:.1f} to 1): “{t[:40]}”"); break
        if re.search(r"\d+(?:\.\d+)? ?%|\b\d+ times\b|\bstud(?:y|ies)\b|\b\d[\d,]{3,}\b(?! ?(?:slides|minutes))|[Rr]esearch shows", words) and not re.search(r"\bsource|https?://|\baccording to\b", f"{words} {p['note']}", re.I): add(p["n"], "source", f"a number or claim without a source: “{next(t[0] for b in p['boxes'] for t in b['text'] if re.search(r'[0-9]|stud|esearch', t[0]))[:70]}”")
        if not p["note"].strip(): add(p["n"], "notes", "no speaker notes")
    main = [f for f in F if f["kind"] != "notes"]; none = [f["slide"] for f in F if f["kind"] == "notes"]
    return answer(d, (f"{n_(len(main), 'thing')} to fix in {d['title']}: " + "; ".join(f"slide {f['slide']}, {f['what']}" for f in main[:8]) + ". " if main else f"{n_(len(P), 'slide')}: nothing runs over, every color can be read, every number has a source. ") + "".join(f"The font {f} is not on every computer. I measured with Arial, so there the lines may break elsewhere: embed the font, export a PDF, or take Arial. " for f in fonts) + (f"No speaker notes on slide {join(none)}. " if none else "") + (f"{n_(blind, 'text')} sit where the template puts them; I cannot measure those. " if blind else "") + "Measured, not looked at.", faults=main, fonts=list(fonts), notes=none)


# ------------------------------------------------------------------ forms
ASK = [("What does your business do, in one sentence?", ""), ("Who are your best customers?", ""), ("What should a visitor do on the site? (call / book / send a request)", "required"), ("Do you have a website now? (yes / no)", "required"), ("What is its address?", "if 4 is yes, web address"), ("Which towns do you serve?", "required"), ("Do you have your own photos? (yes / no)", ""), ("Which three sites do you like, and why?", ""), ("When should it be online?", "date"), ("Who decides?", "required"), ("Your email", "required, email")]
KINDS = {"email": r"[^@\s]+@[^@\s]+\.[^@\s]+", "number": r"-?\d[\d,]*(?:\.\d+)?", "phone": r"[\d +().-]{7,20}", "date": r"\d{4}-\d\d-\d\d", "web address": r"(?:https?://)?[\w-]+(?:\.[\w-]+)+(?:/\S*)?"}
def questions(L):
    Q, odd = [], []
    for i, (q, rule) in enumerate(L, 1):
        o = re.search(r"\(([^()]*(?:/| or )[^()]*)\)", q); w = re.search(r"\b(?:only )?if (?:question )?[\"“]?(.+?)[\"”]? is [\"“]?([\w ]+?)[\"”]?(?:,|$)", rule, re.I); Q.append({"id": f"q{i}", "q": re.sub(r"\s*\([^()]*\)", "", q).strip() if o else q.strip(), "options": [x.strip() for x in re.split(r"/| or ", o[1])] if o else [], "type": next((k for k in KINDS if re.search(rf"\b{k}\b", rule, re.I)), "text"), "need": bool(re.search(r"\brequired|must\b", rule, re.I)), "when": [w[1], w[2].strip()] if w else None})
    for q in Q:
        if q["when"]:
            a, v = q["when"]; t = next((x for x in Q if x is not q and (x["id"] == f"q{a}" or norm(a) in norm(x["q"]))), None) if a else None
            if not t: odd.append(f"“{q['q']}” depends on “{a}”, which is not in the form"); q["when"] = None
            elif t["options"] and v.lower() not in [o.lower() for o in t["options"]]: odd.append(f"“{q['q']}” waits for the answer “{v}”, but “{t['q']}” only offers {join(t['options'])}"); q["when"] = None
            else: q["when"] = [t["id"], v.lower()]
    return Q, odd
def form_faults(Q, A):
    """{question id: what is wrong} for a set of answers; the page checks the same way"""
    out = {}
    for q in Q:
        if q["when"] and str(A.get(q["when"][0], "")).lower() != q["when"][1]: continue
        v = str(A.get(q["id"], "")).strip()
        if not v: out |= {q["id"]: "Please fill this in."} if q["need"] else {}
        elif q["options"] and v.lower() not in [o.lower() for o in q["options"]]: out[q["id"]] = f"Pick one: {join(q['options'])}."
        elif q["type"] in KINDS and not re.fullmatch(KINDS[q["type"]], v): out[q["id"]] = f"This is not {'an' if q['type'] == 'email' else 'a'} {q['type']}."
    return out
@tool("form_make", "A questionnaire or fillable form as a page: rules checked while filling in, questions that appear only when they matter", DOC, "write", {"text": LONG, "who": T}, hear=[r"(?:create|make|build|write|prepare) (?:me )?(?:a |the )?(?:discovery |client |intake )?questionnaire(?: (?:for|to) (?P<who>[^:]+))?(?:: (?P<text>.+))?$", r"(?:build|make|create) (?:a |the )?(?:fillable|intake|discovery) form(?: (?:from|with|out of) (?P<text>.+))?$"])
def form_make(ctx, text="", who=""):
    c, name = client(who if who and store.find("contact", limit=1) and X.named(who, ("contact",)) else ""); L = []; r = next((r for r in X.pointed("this one", ("note", "doc", "file")) or [] if "?" in S.body(r)), None) or next((r for r in store.find("note", scope="real", limit=300) if r["client"] == c and re.search(r"question|intake|form", r["title"], re.I)), None) if not text or len(text.split()) < 5 else None
    for l in re.split(r"\n|(?<=[?)]) (?=[A-Z0-9])", S.body(r) if r else text if len(text.split()) > 4 else ""):
        l = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", l).strip()
        if l: m = re.match(r"(.+?)\s*[\[(]((?:required|optional|email|number|phone|date|web address|only if|if)\b[^\])]*)[\])]\s*$", l, re.I) or re.match(r"(.+?\?)\s*[-:]\s*((?:required|optional|email|number|phone|date|if)\b.*)$", l, re.I); L.append((m[1], m[2]) if m else (l, ""))
    std = not L; Q, odd = questions(L or ASK); d = save(ctx, f"Questions for {name or who or 'a new client'}", "form", [{"id": q["id"], "head": q["q"], "text": join(filter(None, [" / ".join(q["options"]), q["type"] if q["type"] != "text" else "", "required" if q["need"] else "", f"only when {next(x['q'] for x in Q if x['id'] == q['when'][0])} is {q['when'][1]}" if q["when"] else ""]))} for q in Q], client=c, questions=Q); bad = form_faults(Q, {}); _, look = book_look(c); main = look.get("main") or "#23314F"
    row = lambda q: f'<fieldset id="{q["id"]}" {"hidden" if q["when"] else ""}><legend>{H.escape(q["q"])}{"" if q["need"] else " <i>(if you like)</i>"}</legend>' + ("".join(f'<label><input type=radio name="{q["id"]}" value="{H.escape(o)}"> {H.escape(o)}</label>' for o in q["options"]) if q["options"] else f'<input name="{q["id"]}" type="{ {"email": "email", "phone": "tel", "date": "date"}.get(q["type"], "text")}" aria-label="{H.escape(q["q"])}">' if q["type"] != "text" else f'<textarea name="{q["id"]}" rows=2 aria-label="{H.escape(q["q"])}"></textarea>') + "<p role=alert></p></fieldset>"
    page = f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{H.escape(d['title'])}</title><style>body{{font:17px/1.5 system-ui;color:#1b1d22;background:#fff;max-width:640px;margin:0 auto;padding:36px 20px}}h1{{font-size:28px;line-height:1.15;color:{main}}}fieldset{{border:0;padding:0;margin:0 0 26px}}legend{{font-weight:600;padding:0;margin-bottom:8px}}i{{font-weight:400;color:#5b6170;font-style:normal}}label{{display:block;min-height:44px;padding:8px 0}}input:not([type=radio]),textarea{{width:100%;box-sizing:border-box;font:inherit;padding:11px 12px;border:1px solid #8a90a0;border-radius:8px}}p[role=alert]{{color:#a3180e;margin:6px 0 0;min-height:0}}button{{font:inherit;font-weight:600;background:{main};color:#fff;border:0;border-radius:8px;padding:14px 22px;min-height:48px}}</style><h1>{H.escape(d['title'])}</h1><form novalidate>{''.join(map(row, Q))}<button>Save my answers</button><p role=alert id=all></p></form><script>const Q={json.dumps(Q).replace('<', chr(92) + 'u003c')},K={json.dumps(KINDS).replace('<', chr(92) + 'u003c')},f=document.forms[0],v=i=>(new FormData(f).get(i)||'').trim(),on=q=>!q.when||v(q.when[0]).toLowerCase()==q.when[1];f.oninput=()=>Q.forEach(q=>document.getElementById(q.id).hidden=!on(q));f.onsubmit=e=>{{e.preventDefault();let first;const out={{}};Q.forEach(q=>{{const b=document.getElementById(q.id),x=v(q.id);let w='';if(on(q)){{if(!x)w=q.need?'Please fill this in.':'';else if(K[q.type]&&!new RegExp('^(?:'+K[q.type]+')$').test(x))w='This is not '+(q.type=='email'?'an ':'a ')+q.type+'.';if(x)out[q.q]=x}}b.querySelector('p').textContent=w;if(w&&!first)first=b}});if(first){{document.getElementById('all').textContent='Something is missing above.';first.querySelector('input,textarea').focus();return}}document.getElementById('all').textContent='';const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(out,null,1)],{{type:'application/json'}}));a.download='answers.json';a.click()}}</script></html>"
    f = write(d, "html", page.encode()); return answer(d, f"{n_(len(Q), 'question')}{' for a first talk' if std else ''}, {len([q for q in Q if q['need']])} must be answered, {len([q for q in Q if q['when']])} appear only when they matter. " + (f"Without a trigger, so always shown: {'; '.join(odd)}. " if odd else "") + (f"I tried it empty: it stops and names {n_(len(bad), 'question')}, first “{next(q['q'] for q in Q if q['id'] in bad)}”. " if bad else "Nothing in it must be answered, so it can be sent empty. ") + "The answers are saved as a file by whoever fills it in; nothing is sent to anybody.", questions=Q, odd=odd, empty=bad, path=f)


# ------------------------------------------------------------------ pictures
@tool("photo_sheet", "All pictures of a brand on one page with their names, sizes and rights", DOC, "write", {"who": T}, hear=[r"(?:show|put|lay out) (?:me )?(?:these|the|our|all|my|their)(?: \w+)? (?:photos|pictures|images) (?:together|side by side|on one page)", r"(?:make |build |create )?(?:a |an )?contact sheet(?: (?:of|for) (?P<who>.+))?$"])
def photo_sheet(ctx, who=""):
    c, name = client(who); S.index(True); A = [(a["title"], a["alt"], a["rights"], store.home() / "assets" / c / a["key"]) for a in store.find("asset", client=c, limit=500)] + [(r["title"], "", "rights not noted", pathlib.Path(r["path"])) for r in store.find("file", scope="real", limit=5000) if r.get("image") and r["client"] == c and not S.hidden(r)]; no, out = [], []
    if not A: raise Refused(f"There are no pictures for {name or 'this client'} yet.", "bad_input")
    for t, alt, rights, f in A:
        b = f.read_bytes() if f.exists() else b""; k = D.size_of(b); why = "the file is gone" if not b else f"a browser cannot show {f.suffix.lstrip('.').upper()}" if not k else "it is saved for print (CMYK)" if k[2] == "cmyk" else "the file is cut off" if k[2] == "jpg" and b[-2:] != b"\xff\xd9" and b"\xff\xd9" not in b[-64:] or k[2] == "png" and b"IEND" not in b[-64:] else ""
        no.append((t, why)) if why else None; img = f"<div class=x>{why}</div>" if why else f"<img alt=\"{H.escape(alt or t)}\" loading=lazy src=\"{'data:image/' + ('jpeg' if k[2] == 'jpg' else k[2]) + ';base64,' + base64.b64encode(b).decode() if len(b) < 1_500_000 else f.as_uri()}\">"; out.append(f"<figure>{img}<figcaption><b>{H.escape(t)}</b>{f'{k[0]} × {k[1]}, ' if k and not why else ''}{round(len(b) / 1024)} KB<br>{H.escape(rights)}</figcaption></figure>")
    d = save(ctx, f"Pictures of {name}", "sheet", [{"id": "list", "head": "Pictures", "rows": [["Name", "Rights", "Problem"]] + [[t, r, dict(no).get(t, "")] for t, _, r, _ in A]}], client=c); f = write(d, "html", ("<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Pictures</title><style>body{font:15px/1.45 system-ui;margin:0;padding:24px;color:#1b1d22;background:#fff}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,240px),1fr));gap:22px}figure{margin:0}img,.x{width:100%;aspect-ratio:4/3;object-fit:contain;background:#eef0f4;display:grid;place-items:center;text-align:center;padding:0}b{display:block;overflow-wrap:anywhere}figcaption{color:#4d5362;padding-top:6px}b{color:#1b1d22}</style>" + f"<h1>Pictures of {H.escape(name)}</h1><main>{''.join(out)}</main></html>").encode())
    return answer(d, f"{n_(len(A), 'picture')} of {name} on one page, each with name, size and rights. " + (f"{n_(len(no), 'picture')} cannot be shown and {'has' if len(no) == 1 else 'have'} an empty frame: {join(f'{t} ({w})' for t, w in no)}. " if no else "Every one can be shown."), count=len(A), broken=[t for t, _ in no], path=f)
STYLES = {"neon": "natural light", "cartoon": "a real photo", "stock smiles": "people at work, not looking at the camera", "black and white": "muted, true colors", "3d": "a real photo", "dark": "soft morning light", "vintage": "clean, present-day light", "drone": "eye level"}
@tool("brand_avoid", "A picture style this brand never uses", DOC, "write", {"words": T}, need=["words"], hear=[r"(?:our |the |their |this )?brand (?:never uses|excludes|does not use|doesn't use|avoids) (?P<words>.+)"])
def brand_avoid(ctx, words):
    c, name = client(); b = next(iter(store.find("brandbook", client=c, limit=1)), {}); W = [w.strip(" .") for w in re.split(r",| and | or ", words.lower()) if w.strip(" .")]; store.put("brandbook", {"title": b.get("title") or f"Colors and type of {name}", "colors": b.get("colors") or {}, "font": b.get("font") or "", "avoid": sorted({*(b.get("avoid") or []), *W}), "approved": True}, key=c, client=c, by="owner"); return {"say": f"Noted: {name} never uses {join(W)}."}
@tool("picture_brief", "A direction for a picture: what is in it, for whom, the light, and which files are needed", DOC, "write", {"what": T, "style": T}, hear=[r"(?:prepare|write|make|give me) (?:an? |the )?(?:image|picture|photo|art) (?:direction|brief)(?: for (?P<what>.+?))?(?: (?:in|with) (?:an? )?(?P<style>.+?) (?:style|look))?$"])
def picture_brief(ctx, what="", style=""):
    from .tools_sites import part, site
    c, name = client(); b = next(iter(store.find("brandbook", client=c, limit=1)), {}); avoid = b.get("avoid") or []; s = next(iter(store.find("site", client=c, limit=1)), None); p = studio.page_of(s) if s else None; x = p["sections"][0] if p else None; W = re.sub(r"\b(?:this|the|a|page|section|of|website|site)\b", " ", what).strip()
    if p and W:
        try: x = part(p, W)
        except Refused: pass
    look = [w for w in re.split(r",| and ", style.lower()) if w.strip()]; out_ = [w.strip() for w in look if any(a in w or w in a for a in avoid)]; use = [w.strip() for w in look if w.strip() not in out_] or [STYLES.get(o, "natural light") for o in out_] or ["natural light"]; hero = (p or {}).get("hero") or "split"; co = next(iter(store.find("company", client=c, limit=1)), {}); F = (calls.client_brief(c, "real") or {}).get("facts") or {}; towns = calls.listed(F["areas"]["value"]) if "areas" in F else co.get("town") or ""
    comp = {"cover": "Wide, 16:9. The subject on the right third, a calm dark area at the lower left where the words lie. Keep the middle strip whole: a phone shows only that.", "split": "Upright or square, 4:5. One subject, near and large, nothing important in the outer tenth."}.get(hero if x and x["type"] == "hero" else "split"); size = "2400 × 1350" if hero == "cover" and x and x["type"] == "hero" else "1600 × 2000"; ok, no = pictures(c)
    L = [("What it shows", f"{co.get('trade', 'The work').capitalize()} for {brand.fill(x.get('head') or '', p['facts']) if x else name}: the real place or the real hands, not a symbol for it."), ("Composition", comp), ("For whom", f"Somebody{' in ' + towns if towns else ''} who is about to ask {name} for the first time and wants to see how the work really looks."), ("Light", f"{'; '.join(use).capitalize()}. No filter over it."), ("Colors", f"Close to {join(f'{k} {v}' for k, v in list(b.get('colors', {}).items())[:4])}." if b.get("colors") else "[Missing: the approved colors]"), ("Never", join([*avoid, "text in the picture", "a logo of somebody else", "faces without a signed yes"]) + "."), ("Files needed", f"- One picture, {size} pixels or more, JPG or PNG\n- One sentence that says what it shows, for people who cannot see it\n- Who took it, and that it may be used on the web" + (f"\n- Already here: {join(a['title'] for a, _ in ok[:3])}" if ok else ""))]
    d = save(ctx, f"Picture for {brand.fill(x.get('head') or 'the page', p['facts']) if x else name}", "picture brief", [{"id": norm(h).replace(" ", "-"), "head": h, "text": t} for h, t in L], client=c, sub=name); return answer(d, f"The direction for {d['title'][12:]}: {L[1][1].split('.')[0].lower()}, {', '.join(use)}, {size} pixels. " + (f"{join(out_).capitalize()} is out: {name}'s style excludes it. I put {join(use)} instead. " if out_ else "") + ("There is no approved color yet. " if not b.get("colors") else ""), left=out_, light=use, path=write(d, "pdf", D.pdf(d)[0]))


# ------------------------------------------------------------------ packages
def parts(c):
    """everything of a client that can go into a package: [{"title", "version", "path", "sha", "open": [...]}]"""
    L = []
    for r in store.find("doc", scope="real", client=c, limit=500):
        if r["form"] in ("manifest", "comparison", "template", "chart", "file", "sheet") or r.get("private"): continue
        L.append({"id": r["id"], "title": r["title"], "version": r["rev"], "path": r.get("path") or "", "open": [g.strip("[]") for g in OPEN.findall(r.get("text") or "")], "kind": "doc"})
    for s in store.find("site", client=c, limit=20): p = studio.page_of(s); L.append({"id": s["id"], "title": f"Website of {s['title']}", "version": p["rev"], "path": "", "open": (["not approved yet"] if (s.get("approved") or {}).get("rev") != p["rev"] else []) + studio.check(s["id"])["faults"][:3], "kind": "site"})
    for r in store.find("file", scope="real", client=c, limit=2000):
        if not S.hidden(r) and pathlib.Path(r["path"]).suffix.lower() in (".pdf", ".docx", ".pptx", ".xlsx", ".md", ".csv", *S.IMAGES): L.append({"id": r["id"], "title": r["title"], "version": len(store.history(r["id"])) + 1, "path": r["path"], "sha": r.get("same") or "", "open": [g.strip("[]") for g in OPEN.findall(r.get("text") or "")], "kind": "file"})
    return L
@tool("review_pack", "The list for a review: every version, where its file is, and what is still open", DOC, "write", {"who": T}, hear=[r"(?:prepare|build|make|put together|assemble) (?:the |a |my )?(?:review|approval) (?:package|pack|bundle)(?: (?:for|of) (?P<who>.+))?"])
def review_pack(ctx, who=""):
    c, name = client(who); S.index(True); L = parts(c); key = f"manifest:{c}"; old = next(iter(store.find("doc", client=c, form="manifest", limit=1)), None); by = {i["sha"]: i for i in L if i.get("sha")}; now = {i["path"] for i in L if i["path"]}; was, gone = [], []
    if not L: raise Refused(f"There is nothing of {name or 'this client'} to review yet.", "bad_input")
    for i in (old or {}).get("parts") or []:
        if i.get("path") and i["path"] not in now and i["kind"] == "file": n = by.get(i.get("sha")); (was.append((i["title"], n)) if n else gone.append(i["title"]))
    for o, n in was: n["was"] = o
    notes = [r for r in store.find("note", client=c, limit=500) if r.get("status") == "open"]; op = [f"{i['title']}: {join(i['open'][:3])}" for i in L if i["open"]] + [f"Comment: {S.body(r)[:80]}" for r in notes[:5]]
    d = save(ctx, f"Review package for {name}", "manifest", [{"id": "files", "head": "What is in it", "rows": [["Name", "Version", "Where"]] + [[i["title"] + (f" (was {i['was']})" if i.get("was") else ""), i["version"], i["path"] or "in the studio"] for i in L]}, {"id": "open", "head": "Not settled", "text": "\n".join(f"- {o}" for o in op) or "Nothing."}], client=c, key=key, parts=L, sub=today())
    return answer(d, f"The review package for {name}: {n_(len(L), 'part')}, each with version and place. " + "".join(f"{o} is called {n['title']} now; it is the same file. " for o, n in was) + (f"Gone since last time: {join(gone)}. " if gone else "") + (f"Not settled yet: {'; '.join(op[:5])}." if op else "Nothing is open."), renamed={o: n["title"] for o, n in was}, gone=gone, open=op, path=write(d, "pdf", D.pdf(d)[0]))
@tool("delivery_folder", "A folder for the client with the approved site, documents as PDF, pictures with rights and setup notes", DOC, "write", {"who": T}, hear=[r"(?:assemble|build|make|prepare|put together) (?:a |the |my )?(?:delivery|hand-?over|final) (?:folder|package|pack)(?: (?:for|of) (?P<who>.+))?"])
def delivery_folder(ctx, who=""):
    from .tools_launch import site_pack
    c, name = client(who); d0 = {"client": c}; base = f"Delivery {dt.date.today().isoformat()}"; k = 1; root = store.home() / "documents" / (c or "general")
    while (root / (base + (f" {k}" if k > 1 else ""))).exists(): k += 1
    F = folder(d0, base + (f" {k}" if k > 1 else "")); got, no = [], []
    for s in store.find("site", client=c, scope="real", limit=5):
        if not s.get("approved"): no.append(f"the website: no version is approved yet"); continue
        r = site_pack(ctx, s["id"]); shutil.copy(r["path"], F / "website.zip"); got.append("website.zip"); no += [f"{x}: the page shows a gap there" for x in [*r["lost"], *r["dead"]]]
    ok, bad = pictures(c); P = F / "pictures"
    for a, b in ok: P.mkdir(exist_ok=True); (P / a["key"]).write_bytes(b); got.append(f"pictures/{a['key']}")
    no += [f"{t}: {w}" for t, w in bad]
    for r in store.find("doc", scope="real", client=c, limit=300):
        if r["form"] not in ("proposal", "project brief", "report", "facts", "memo") or r.get("private"): continue
        g = OPEN.findall(r.get("text") or "")
        if g: no.append(f"{r['title']}: {n_(len(g), 'gap')} in it"); continue
        f = f"{re.sub(r'[^A-Za-z0-9 .&-]+', '', r['title'])[:80]}.pdf"; (F / f).write_bytes(D.pdf(r)[0]); got.append(f)
    if not got: shutil.rmtree(F); raise Refused(f"Nothing of {name} is approved or finished, so there is nothing to deliver: {join(no) or 'no site, no document, no picture'}.", "not_ready")
    (F / "START HERE.txt").write_text(f"Delivery for {name}, {today()}\n\nIn this folder:\n" + "".join(f"- {g}\n" for g in got) + (f"\nNot in it:\n" + "".join(f"- {n}\n" for n in no) if no else "") + "\nThe website: unpack website.zip and read the START HERE inside; it says how to put it online.\nThe pictures: rights.txt says who made each and where it may be used.\n", "utf-8")
    if ok: (P / "rights.txt").write_text("".join(f"{a['key']}: {a['rights']}\n" for a, _ in ok), "utf-8")
    d = save(ctx, f"Delivery for {name}", "manifest", [{"id": "in", "head": "In the folder", "text": "\n".join(f"- {g}" for g in got)}, {"id": "out", "head": "Not in it", "text": "\n".join(f"- {n}" for n in no) or "Nothing is missing."}], client=c, key=f"delivery:{c}:{F.name}"); return answer(d, f"The folder {F.name} is ready: {join(got[:8])}. " + (f"Not in it: {'; '.join(no)}. " if no else "Nothing is missing. ") + "Setup notes are in START HERE. It is on this computer; nothing was sent.", files=got, left=no, path=str(F))
