"""V8/V9 candidates: the same question on Kalshi and Polymarket by the words (rare words count more), then quick prices.
The words only bring pairs together: whether two questions ARE the same is decided by reading both rules (twins.json), never by this score."""
import json
import math
import re
import sys
from datetime import date, timedelta
from collections import Counter, defaultdict

import structlib as s
from scan_poly import rate

STOP = set("will the a an of in on at to be is by for or and any who what which how many before after than that this it its s vs next win wins winner".split())
SYN = {"january": "jan", "february": "feb", "march": "mar", "april": "apr", "june": "jun", "july": "jul", "august": "aug", "september": "sep", "october": "oct", "november": "nov", "december": "dec",
       "united": "us", "states": "", "u": "", "above": "above", "bitcoin": "btc", "ethereum": "eth", "democratic": "democrat", "democrats": "democrat", "republicans": "republican", "gop": "republican", "presidential": "president",
       "nominated": "nominee", "nomination": "nominee"}


def toks(t):
    t = re.sub(r"(?<=\d),(?=\d)", "", (t or "").lower())
    return {y for x in re.findall(r"[a-z]+|\d+(?:\.\d+)?", t) if (y := SYN.get(x, x)) and y not in STOP}


MONTHS = {x: i + 1 for i, x in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
LOOSE = set("first out become official officially happen win be become 2 new end year month date day time during between if get have has new still time any there been do does did next more less least most over under above below either another other least one 1 31 30".split())


def end_day(text, default=None):
    """'before Jan 1, 2028', 'by December 31, 2027', 'in 2027' and 'before 2028' all end on the same day: the first day that is too late."""
    t = (text or "").lower()
    m = re.search(r"\b(before|by|prior to|on or before)\s+(?:the end of\s+)?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s*(20\d\d)?", t)
    if m:
        y = int(m[4]) if m[4] else (default.year if default else 2026)
        try:
            d = date(y, MONTHS[m[2]], int(m[3]))
        except ValueError:
            return None
        return d if m[1] in ("before", "prior to") else d + timedelta(1)
    m = re.search(r"\bbefore\s+(20\d\d)\b", t)
    if m:
        return date(int(m[1]), 1, 1)
    m = re.search(r"\b(?:in|by end of|by the end of|during)\s+(20\d\d)\b", t)
    return date(int(m[1]) + 1, 1, 1) if m else None


def nums(t):
    """numbers that are not part of a date"""
    t = re.sub(r"(?<=\d),(?=\d{3})", "", (t or "").lower())
    t = re.sub(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? \d{1,2}(st|nd|rd|th)?,?( 20\d\d)?", " ", t)
    return {float(x) for x in re.findall(r"\d+(?:\.\d+)?", t) if not re.fullmatch(r"20[2-4]\d", x)}


MATERIAL = set("vice women woman men reach hit draw default primary nominee touch announce release first last half tie womens margin combo turnout second runoff acting interim resignation launch lowest highest low high dip drop".split())


def days(t):
    """the calendar days named in a title"""
    return set(re.findall(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.? (\d{1,2})\b", (t or "").lower()))


def years(t):
    return set(re.findall(r"\b(20[2-4]\d)\b", t or ""))


def run(K, P, floor=.55):
    A, B = [], []
    for e in K:
        for m in e["markets"]:
            b, a = s.quote(m)
            if a or b:
                A.append((e, m, toks(f"{e['title']} {m.get('title', '')} {m.get('yes_sub_title', '')}")))
    for e in P:
        for m in e["markets"]:
            if m.get("acceptingOrders") and m.get("outcomes", "").lower().replace(" ", "") == '["yes","no"]':
                B.append((e, m, toks(f"{e['title']} {m['question']} {m.get('groupItemTitle', '')}")))
    df = Counter(w for x in A + B for w in x[2])
    N = len(A) + len(B)
    w = {k: math.log(N / v) for k, v in df.items()}
    inv = defaultdict(list)
    for i, x in enumerate(B):
        for t in x[2]:
            if df[t] < 4000:
                inv[t].append(i)
    nb = [math.sqrt(sum(w[t] ** 2 for t in x[2])) or 1 for x in B]
    out = []
    for e, m, t in A:
        c = defaultdict(float)
        for x in t:
            for i in inv.get(x, ()):
                c[i] += w[x] ** 2
        na = math.sqrt(sum(w[x] ** 2 for x in t)) or 1
        top = sorted(((v / na / nb[i], i) for i, v in c.items()), reverse=True)[:3]
        for sc, i in top:
            if sc < floor:
                break
            pe, pm, pt = B[i]
            kb, ka = s.quote(m)
            pb, pa = pm.get("bestBid") or None, pm.get("bestAsk") or None
            r = rate(pm)
            e1 = 1 - ka - s.fee1(ka) - (1 - pb) - s.fee1(pb, 1, r) if ka and pb else None      # YES Kalshi, NO Polymarket
            e2 = 1 - (1 - kb) - s.fee1(kb) - pa - s.fee1(pa, 1, r) if kb and pa and pa < 1 else None
            kd = end_day(f"{m.get('yes_sub_title', '')} . {m.get('title', '')}") or end_day(m.get("rules_primary"))
            pd = end_day(pm["question"], date.fromisoformat(pm["endDate"][:10]) - timedelta(1) if pm.get("endDate") else None) or end_day(pm.get("description"))
            diff = sorted((x for x in t ^ pt if x not in LOOSE and not x.isdigit() and x not in MONTHS), key=lambda x: -w[x])
            rel = "same" if kd == pd else "K later" if kd and pd and kd > pd else "P later" if kd and pd else "?"
            ok1, ok2 = rel in ("same", "K later"), rel in ("same", "P later")          # which side is allowed: YES on the later one + NO on the earlier one
            n1, n2 = nums(f"{m.get('title', '')} {m.get('yes_sub_title', '')}"), nums(f"{pm['question']} {pm.get('groupItemTitle', '')}")
            gap = max(e1 if ok1 and e1 is not None else -9, e2 if ok2 and e2 is not None else -9)
            kt, ptx = f"{e['title']} {m.get('title', '')} {m.get('yes_sub_title', '')}", f"{pe['title']} {pm['question']}"
            clash = bool(days(kt) and days(ptx) and not days(kt) & days(ptx) and rel == "same" and kd is None) or bool(years(kt) and years(ptx) and not years(kt) & years(ptx) and kd is None) or bool((t ^ pt) & MATERIAL)
            name = {x for x in toks(m.get("yes_sub_title")) if x not in LOOSE and not re.fullmatch(r"[\d.]+", x) and x not in MONTHS and x not in ("yes", "party", "above", "below", "exactly")}
            clash = clash or bool(name - pt)                           # the contract's own name (a city, a person) must be in the other question
            out.append({"clash": clash, "rel": rel, "kd": str(kd), "pd": str(pd), "diff": diff, "nums": n1 == n2 or n1 <= n2 and not n2 - n1 - {1.0, 31.0, 30.0}, "gap": round(gap, 4), "side": "YES K + NO P" if ok1 and e1 == gap else "NO K + YES P", "score": round(sc, 3), "k": m["ticker"], "p": pm["id"], "kq": f"{m.get('title', '')} [{m.get('yes_sub_title', '')}]", "pq": pm["question"], "kb": kb, "ka": ka, "pb": pb, "pa": pa,
                        "yk_np": e1 and round(e1, 4), "nk_yp": e2 and round(e2, 4), "kclose": m.get("close_time"), "pend": pm.get("endDate"), "cat": e["category"], "psize": pm.get("volumeNum")})
    return len(A), len(B), out


if __name__ == "__main__":
    na, nb, out = run(s.load(sys.argv[1]), s.load(sys.argv[2]))
    json.dump(out, open(sys.argv[3], "w"))
    good = [x for x in out if x["nums"] and not x["clash"] and x["rel"] != "?" and len(x["diff"]) <= 3]
    print("Kalshi", na, "Polymarket", nb, "pairs by words", len(out), "same numbers, few other words", len(good), "of them same date", sum(x["rel"] == "same" for x in good), "price gap > 0", sum(x["gap"] > 0 for x in good))
    for x in sorted((x for x in good if x["gap"] > 0), key=lambda x: -x["gap"] / max(20, (date.fromisoformat((x["pend"] or "2027-06-01")[:10]) - date.today()).days))[:int(sys.argv[4]) if len(sys.argv) > 4 else 60]:
        print(x["score"], x["gap"], x["side"], x["rel"], x["k"], "|", x["kq"][:120], "|", x["p"], x["pq"][:100], "|", x["kb"], x["ka"], x["pb"], x["pa"], x["diff"], x["kd"], x["pd"])
