"""Flow base builder (captain: z-library). One command, a few seconds, no network:

    python -X utf8 research/flowbase/tools/build.py                 check everything, write KNOWLEDGE.json, brain.json, the book
    python -X utf8 research/flowbase/tools/build.py --check <lane>  a lane checks its own folder, writes nothing (exit 1 on errors)

Reads   research/flowbase/<lane>/findings.jsonl   one claim per line, the 12 keys of docs/FLOWBASE_1225.md
        research/flowbase/<lane>/tests.csv        optional: test_id,family,p,n,effect  (one line per test RUN, raw p, blank p = none)
        research/flowbase/z-skeptic/corrections.jsonl, then research/flowbase/corrections.jsonl
                                                  {"id":..,"set":{key:value},"why":..,"by":"z-skeptic"}; applied last, original kept
        research/flowbase/wave.json               {"tests_run":{lane:n},"pins":{region:[ids]},"void_tests":{"lane/test_id":why}}  (captain only)
Writes  research/flowbase/KNOWLEDGE.json, brain.json, WAVE_TESTS.md and docs/ORDER_FLOW_BASE.md
A bad line is left out and named; it never stops the build. Wave correction: Benjamini-Hochberg at 5% over every test run; a test that
was run but has no p counts as p = 1, so leaving p values out can only make it harder to pass."""
from __future__ import annotations
import csv, datetime, glob, json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(BASE))
KEYS = ["id", "region", "claim", "grade", "status", "market", "n", "effect", "so_what", "money", "source", "asof"]
REGIONS = {  # key: (name, one plain line)
    "tape": ("The tape", "Trades as they happen: who is buying, who is selling (delta)."),
    "book": ("The order book", "Orders that wait: size, walls, icebergs, orders that vanish."),
    "levels": ("Levels and stops", "Prices where stops and orders sit: sweeps, highs and lows, volume at price."),
    "options": ("Options and forced flow", "Dealers, gamma and funds that must trade."),
    "clock": ("The clock", "Time of day, the open, the close, the auctions."),
    "cross": ("Other markets", "The S&P future, the big stocks, who moves first."),
    "fills": ("Fills and costs", "What an order really costs us."),
    "risk": ("Size and rules", "How much to risk, and the prop firm's rules."),
    "mind": ("The mind", "How an AI should read, decide and pass."),
    "news": ("News", "Releases, the Fed, earnings."),
    "data": ("The data", "What we have, what we miss, where to get it."),
    "memory": ("The memory", "What was tested before, so it is not tested twice."),
}
GRADES = {"A": "proven", "B": "likely", "C": "idea", "D": "no edge"}      # not "false": half of the D claims already say "did not pay"
STATUS = {"kept": "a fact we keep", "rejected": "tested, dropped", "waiting": "waits for data", "known": "known from outside"}
MARKETS = {"NQ", "ES", "stocks", "crypto", "china", "general"}
BANNED = [(re.compile(r"\b" + "bl" + r"itz\b", re.I), "names the hidden bot"), (re.compile(r"[\w.+-]+@[\w-]+\.\w+"), "holds an e-mail address"),
          (re.compile(r"\bMFFU[A-Z]*\d{4,}\b|\baccount\s*#?\s*\d{5,}\b", re.I), "holds an account id")]
Q = 0.05


def bad(row, lane, seen):
    """every reason a line cannot go in; [] = fine"""
    if not isinstance(row, dict): return ["not an object"]
    e = [f"missing key {k}" for k in KEYS if k not in row] + [f"extra key {k}" for k in row if k not in KEYS]
    if e: return e
    if not isinstance(row["id"], str) or not re.fullmatch(re.escape(lane) + r"-\w+", row["id"]): e.append(f"id must look like {lane}-01")
    elif row["id"] in seen: e.append("id used twice")
    for k, ok in (("region", REGIONS), ("grade", GRADES), ("status", STATUS), ("market", MARKETS)):
        if not isinstance(row[k], str) or row[k] not in ok: e.append(f"{k} {row[k]!r} is not one of {', '.join(sorted(ok))}")
    for k in ("claim", "effect", "so_what", "source"):
        if not isinstance(row[k], str) or not row[k].strip(): e.append(f"{k} is empty")
    if isinstance(row["claim"], str) and len(row["claim"]) >= 180: e.append(f"claim has {len(row['claim'])} characters, keep it under 180")
    n = row["n"]
    if n is not None and (isinstance(n, bool) or not isinstance(n, (int, float)) or not math.isfinite(n) or n < 0): e.append("n must be a number or null")
    if row["money"] is not None and not isinstance(row["money"], str): e.append("money must be text or null")
    try: datetime.date.fromisoformat(row["asof"])
    except (TypeError, ValueError): e.append("asof must be YYYY-MM-DD")
    if isinstance(row["source"], str) and row["source"].strip() and not source_ok(row["source"]): e.append(f"source not found: {row['source']}")
    text = " ".join(str(v) for v in row.values())
    return e + [why for rx, why in BANNED if rx.search(text)]


def source_ok(s):
    """a url, or at least one path that exists in the repo"""
    if re.search(r"https?://\S+\.\S+|\b[\w-]+\.(com|org|net|io|edu|gov|cn|co)/\S+", s): return True
    return any(os.path.exists(os.path.join(ROOT, p.split("#")[0].split(":")[0])) for p in re.split(r"[\s,;()`]+", s) if "/" in p and not p.startswith(("/", "..")))


def warn(row):
    w = []
    if row["grade"] == "A" and row["market"] != "NQ": w.append("grade A means proven on NQ")
    if row["grade"] == "D" and row["status"] not in ("rejected",): w.append("grade D should have status rejected")
    if row["grade"] in "AB" and row["status"] == "rejected": w.append("rejected but graded A or B")
    if "—" in row["claim"]: w.append("long dash in the claim")
    return w


def read_jsonl(path):
    with open(path, encoding="utf-8-sig") as f:
        for i, line in enumerate(f, 1):
            if line.strip():
                try: yield i, json.loads(line)
                except ValueError as x: yield i, x


def load_lane(folder):
    lane = os.path.basename(folder.rstrip("/\\")); rows, errs, warns, seen = [], [], [], set()
    path = os.path.join(folder, "findings.jsonl")
    if not os.path.exists(path): return lane, rows, [f"{lane}: no findings.jsonl"], warns
    for i, r in read_jsonl(path):
        e = [f"not JSON ({r})"] if isinstance(r, Exception) else bad(r, lane, seen)
        if e: errs.append(f"{lane} line {i}: " + "; ".join(e)); continue
        seen.add(r["id"]); rows.append({**r, "lane": lane}); warns += [f"{r['id']}: {x}" for x in warn(r)]
    if lane != "library" and not 8 <= len(rows) <= 60: warns.append(f"{lane}: {len(rows)} claims (asked for 8 to 60)")
    return lane, rows, errs, warns


def load_tests(folder, errs):
    lane, out = os.path.basename(folder.rstrip("/\\")), []
    path = os.path.join(folder, "tests.csv")
    if not os.path.exists(path): return out
    with open(path, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f); alias = {"test": "test_id", "id": "test_id", "raw_p": "p", "p_raw": "p", "what": "family", "p_is_for": "family", "net_usd_per_micro": "effect"}
        rd.fieldnames = [alias.get(h, h) if alias.get(h, h) == h or alias[h] not in (rd.fieldnames or []) else h for h in rd.fieldnames or []]
        if not {"test_id", "p"} <= set(rd.fieldnames): errs.append(f"{lane} tests.csv: needs the columns test_id and p, has {rd.fieldnames}")
        for i, r in enumerate(rd, 2):
            raw = (r.get("p") or "").strip(); p = None
            if raw:
                try: p = float(raw)
                except ValueError: p = -1
                if not 0 <= p <= 1: errs.append(f"{lane} tests.csv line {i}: p {raw!r} is not between 0 and 1"); p = None
            if p is not None and (r.get("p_2026") or "").strip():       # a two-period test is as good as its worse period; other sign = no pattern
                p = max(p, float(r["p_2026"])) if float(r.get("effect") or 0) * float(r.get("effect_2026") or 0) >= 0 else 1.0
            out.append({"lane": lane, "test_id": r.get("test_id") or str(i), "family": r.get("family") or "", "p": p,
                        "n": r.get("n") or "", "effect": r.get("effect") or ""})
    return out


def bh(tests, m):
    """adds q (BH adjusted p) with m = every test run in the wave, also the ones without a p"""
    have = sorted((t for t in tests if t["p"] is not None), key=lambda t: t["p"]); low = 1.0
    for rank in range(len(have), 0, -1):
        t = have[rank - 1]; low = min(low, t["p"] * m / rank); t["q"] = low
    return have


def pv(p):
    return "below 0.001" if p < .001 else f"{p:.3g}"


def is_aside(t, rules):
    """rules = [{"lane":..,"family_has":".."}] from wave.json: set by the KIND of question, never by the result"""
    return any(t["lane"] == r["lane"] and r.get("family_has", "") in t["family"] and t.get("test_id", "").startswith(r.get("id_starts", "")) for r in rules)


def score(r, pins):
    """best first: pinned by the captain, then grade, then what we use, then a $ meaning, then the sample"""
    pin = pins.get(r["region"], [])
    return (pin.index(r["id"]) if r["id"] in pin else 99, "ABCD".index(r["grade"]), ["kept", "known", "waiting", "rejected"].index(r["status"]),
            r["money"] is None, -(r["n"] or 0), r["id"])


def words(s): return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if len(w) > 3}


def twins(rows):
    out, ws = [], [(r, words(r["claim"])) for r in rows]
    for i, (a, x) in enumerate(ws):
        for b, y in ws[i + 1:]:
            if x and y and len(x & y) / len(x | y) >= 0.7: out.append((a["id"], b["id"]))
    return out


def dump(path, obj, **k):
    with open(path, "w", encoding="utf-8", newline="\n") as f: json.dump(obj, f, ensure_ascii=False, **k); f.write("\n")


def cell(s): return str(s).replace("|", "/").replace("\n", " ")


def link(s):
    m = re.search(r"https?://[^\s,;)]+", s)
    return f"[source]({m.group(0)})" if m else f"`{cell(s)}`"


def book(rows, by, lanes, fixes, m, passed):
    g = {k: sum(r["grade"] == k for r in rows) for k in GRADES}
    o = ["# The order flow base", "",
         "Built by `python -X utf8 research/flowbase/tools/build.py` from the lanes of the 2026-12-25 study. Do not edit by hand.", "",
         f"**{len(rows)} claims:** {g['A']} proven, {g['B']} likely, {g['C']} ideas, {g['D']} tested, no edge. "
         f"{len(fixes)} corrected by the skeptic.", "",
         "How to read a grade: **proven** = held up on NQ on days it had not seen. **Likely** = strong public evidence, years of other markets, or our own "
         "measurement, but not a proven NQ edge. **Idea** = plausible, not shown. **No edge** = tested, and there is no money in it, however the sentence is worded. "
         "Numbers from stocks, crypto or China teach method; they are never an NQ result. Effect sizes from papers are the papers' own; 12 paper claims could not be opened by the skeptic.", "",
         f"Luck check over the whole study: {m} tests run, {passed} hold up at 5% after correcting for that number. **None of them is a trade that pays on NQ**: they are patterns in how far price moves, in crypto, or smaller than the cost (`research/flowbase/WAVE_TESTS.md`).", "",
         "| chapter | claims | proven | likely | ideas | no edge | waiting |", "|---|---|---|---|---|---|---|"]
    for k, (name, _) in REGIONS.items():
        rs = by[k]; o.append(f"| {name} | {len(rs)} | " + " | ".join(str(sum(r["grade"] == x for r in rs)) for x in GRADES) + f" | {sum(r['status'] == 'waiting' for r in rs)} |")
    for i, (k, (name, line)) in enumerate(REGIONS.items(), 1):
        o += ["", f"## {i}. {name}", "", line, ""]
        if not by[k]: o.append("Nothing yet."); continue
        o += ["| claim | grade | market, sample | number | what we do | $ | from |", "|---|---|---|---|---|---|---|"]
        for r in by[k]:
            n = "" if r["n"] is None else f", n {r['n']:,}"
            o.append(f"| {cell(r['claim'])} | {GRADES[r['grade']]}, {STATUS[r['status']]}{' (corrected)' if r.get('corrected') else ''} | {r['market']}{n} | "
                     f"{cell(r['effect'])} | {cell(r['so_what'])} | {cell(r['money'] or '')} | {r['id']}, {link(r['source'])} |")
    if fixes:
        o += ["", "## What the skeptic changed", "", "| claim | change | why |", "|---|---|---|"]
        o += [f"| {f['id']} | {cell(f['change'])} | {cell(f['why'])} |" for f in fixes]
    o += ["", "## Lanes in this build", "", ", ".join(f"{a} ({b})" for a, b in lanes), ""]
    return "\n".join(o)


def build():
    errs, warns, rows, lanes, tests = [], [], [], [], []
    for path in sorted(glob.glob(os.path.join(BASE, "*", "findings.jsonl"))):
        lane, rs, e, w = load_lane(os.path.dirname(path)); rows += rs; errs += e; warns += w; lanes.append((lane, len(rs)))
    for folder in sorted(glob.glob(os.path.join(BASE, "*", ""))): tests += load_tests(folder, errs)
    wave, wp = {}, os.path.join(BASE, "wave.json")
    if os.path.exists(wp):
        with open(wp, encoding="utf-8") as f: wave = json.load(f)
    # corrections
    byid, fixes = {r["id"]: r for r in rows}, []
    for cp in (os.path.join(BASE, "z-skeptic", "corrections.jsonl"), os.path.join(BASE, "corrections.jsonl")):  # the captain's file has the last word
        for i, c in read_jsonl(cp) if os.path.exists(cp) else ():
            if not isinstance(c, dict) or not {"id", "set", "why"} <= set(c) or not isinstance(c["set"], dict): errs.append(f"corrections line {i}: needs id, set, why"); continue
            r = byid.get(c["id"])
            if r is None: errs.append(f"corrections line {i}: no claim {c['id']}"); continue
            new = {k: v for k, v in {**r, **c["set"]}.items() if k in KEYS}
            e = [f"unknown key {k}" for k in c["set"] if k not in KEYS or k == "id"] + bad(new, r["lane"], set())
            if e: errs.append(f"corrections line {i} ({c['id']}): " + "; ".join(e)); continue
            if c.get("wording"): r.update(c["set"]); continue       # same meaning in plain words: not a correction
            change = "; ".join(f"{k}: {r[k]} -> {v}" for k, v in c["set"].items() if r[k] != v)
            r["before"] = {**{k: r[k] for k in c["set"]}, **r.get("before", {})}; r.update(c["set"]); r["corrected"] = c["why"]
            fixes.append({"id": c["id"], "change": change or "no change", "why": c["why"]})
    pins = wave.get("pins", {}); rows.sort(key=lambda r: score(r, pins)); by = {k: [r for r in rows if r["region"] == k] for k in REGIONS}
    # wave correction. Cost measurements and repeats of a test already counted are kept apart: hundreds of sure things
    # in one pool would loosen the bar for every real pattern test (Benjamini-Hochberg moves with the number that pass).
    aside = [t for t in tests if is_aside(t, wave.get("aside", []))]; tests = [t for t in tests if not is_aside(t, wave.get("aside", []))]
    run = dict(wave.get("tests_run", {})); listed = {}
    for t in tests: listed[t["lane"]] = listed.get(t["lane"], 0) + 1
    for k, v in listed.items(): run[k] = max(run.get(k, 0), v)
    void = wave.get("void_tests", {})                    # {"lane/test_id": why}: stays in the count, loses its p
    for t in tests:
        if f"{t['lane']}/{t['test_id']}" in void: t["p"] = None
    m = sum(run.values()); have = bh(tests, m); stand = [t for t in have if t["q"] <= Q]
    stats = {"claims": len(rows), "grades": {g: sum(r["grade"] == g for r in rows) for g in GRADES}, "status": {s: sum(r["status"] == s for r in rows) for s in STATUS},
             "lanes": dict(lanes), "corrected": len(fixes), "tests_run": m, "tests_standing": len(stand), "tests_aside": len(aside)}
    dump(os.path.join(BASE, "KNOWLEDGE.json"), {"asof": max((r["asof"] for r in rows), default=None), "stats": stats, "tests_run": run, "findings": rows}, indent=1)
    pick = lambda r: {"id": r["id"], "claim": r["claim"], "grade": r["grade"], "word": GRADES[r["grade"]], "status": r["status"], "effect": r["effect"], "so_what": r["so_what"]}
    dump(os.path.join(BASE, "brain.json"), {
        "version": 1, "stats": stats, "words": {"grade": GRADES, "status": STATUS},
        "regions": [{"id": k, "name": n, "line": line, "count": len(by[k]), "grades": {g: sum(r["grade"] == g for r in by[k]) for g in GRADES},
                     "status": {s: sum(r["status"] == s for r in by[k]) for s in STATUS}, "best": [pick(r) for r in by[k][:3]],
                     "neurons": [[r["id"], r["grade"], r["status"]] for r in by[k]]} for k, (n, line) in REGIONS.items()]}, separators=(",", ":"))
    with open(os.path.join(ROOT, "docs", "ORDER_FLOW_BASE.md"), "w", encoding="utf-8", newline="\n") as f: f.write(book(rows, by, lanes, fixes, m, len(stand)))
    t = ["# Luck check over the whole study", "", f"Tests run: **{m}** ({', '.join(f'{k} {v}' for k, v in sorted(run.items())) or 'none reported yet'}). With a p value: {len(have)}.",
         f"Benjamini-Hochberg at {Q:.0%} over all {m} (a test without a p counts as p = 1): **{len(stand)} stand**.", "",
         "A test that stands is a real pattern in its own market, not an NQ edge after costs. k-pros T1b and T2b only say how far price moves, not which way; the m-futures ones are far smaller than the spread; the m-crypto ones say that going with the move paid in crypto, not that order flow works (no with / without flow test stands). Most m-learn ones say that crypto price moves partly reverse. Without the m-learn rows, F4-02, Q1 and S03 would just miss 5%, so read those three as borderline.", "", "| lane | test | family | raw p | corrected | n | effect |", "|---|---|---|---|---|---|---|"]
    t += [f"| {x['lane']} | {cell(x['test_id'])} | {cell(x['family'])} | {pv(x['p'])} | {pv(x['q'])}{' stands' if x['q'] <= Q else ''} | {cell(x['n'])} | {cell(x['effect'])} |" for x in have[:200]]
    if aside:
        n = {}
        for x in aside: n[(x["lane"], x["family"])] = n.get((x["lane"], x["family"]), 0) + 1
        t += ["", f"Kept apart ({len(aside)}): cost measurements and repeats of tests counted above. They answer 'how much does it cost', not 'is there an edge';",
              "in one pool their tiny p values would make weak patterns look proven.", ""] + [f"- {a}: {b or 'all'} ({c})" for (a, b), c in sorted(n.items())]
    if void: t += ["", "Voided, counted as p = 1:", ""] + [f"- {k}: {v}" for k, v in void.items()]
    with open(os.path.join(BASE, "WAVE_TESTS.md"), "w", encoding="utf-8", newline="\n") as f: f.write("\n".join(t) + "\n")
    warns += [f"near twins: {a} / {b}" for a, b in twins(rows)]
    return stats, errs, warns


def main(a):
    if a[:1] == ["--check"]:
        if len(a) < 2: print("usage: build.py --check <lane>"); return 2
        folder = a[1] if os.path.isdir(a[1]) else os.path.join(BASE, a[1])
        lane, rows, errs, warns = load_lane(folder); n = len(load_tests(folder, errs)); print(f"{lane}: {len(rows)} good claims, {n} tests listed")
    else:
        stats, errs, warns = build(); print(json.dumps(stats))
    for x in errs: print("ERROR", x)
    for x in warns: print("warn ", x)
    return 1 if errs else 0


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
