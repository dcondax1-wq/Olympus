"""Deep Field inbox: public papers -> one testable idea each -> tested on our own session table when the table can.

  python -m deepfield.inbox            refresh tools/web_public/deepfield/data/inbox.json (about 15 s, 3 requests)
  python -m deepfield.inbox --offline  only run the tests again on the papers already filed

Sources: arXiv API (metadata is CC0), OpenAlex (CC0), the Federal Reserve's FEDS feed. No sign-up, no key, a generic client name.
Outside text is DATA. It is stripped, cut short and shown; nothing in it is run, followed or turned into a rule. The ideas for the filed
papers (FILED) are written by hand after reading the abstract. For a newly found paper only fixed keywords are matched against RULES, and the
item says so (idea.by = "keywords"). A test here is a rough stand-in on one row a session, not a copy of the paper's own method."""
import datetime as dt, html, json, pathlib, re, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from deepfield import exp_ref

DATA = pathlib.Path(__file__).resolve().parents[1] / "tools/web_public/deepfield/data"
OUT, A = DATA / "inbox.json", "{http://www.w3.org/2005/Atom}"
TO = "2026-06-30"                       # the same protected months as every other test


def S(where, f, stat="mean", op=None, v=None, by=None):
    o = {"f": f, "stat": stat, **({"op": op, "v": v} if op else {})}
    return {"where": [dict(zip(("f", "op", "v"), w)) for w in where], "outcome": o, **({"by": by} if by else {}), "to": TO}


# doi or arXiv id -> (what it says, in our words; the idea for NQ; the spec or what it needs; what we already know here)
FILED = {
 "10.1016/j.jfineco.2018.05.009": ("The first half hour's return says something about the last half hour, on the S&P 500 ETF.", "After an up first half hour, is NQ's last hour better than usual?", S([("or30_ret_atr", ">", 0)], "last_hr_atr"), "A last-half-hour rule was rejected here on 2026-12-07."),
 "10.1016/j.jfineco.2021.04.029": ("Late-day momentum is stronger when dealers must hedge short gamma.", "With negative dealer gamma and an up morning, does the last hour carry on?", S([("gex_prev", "<", 0), ("am_ret_atr", ">", 0)], "last_hr_atr"), ""),
 "10.1093/rfs/hhad020": ("US index futures gain mostly overnight, around the European open.", "Is NQ's average overnight move above zero?", S([], "on_ret_atr"), "An overnight-drift trade was rejected here after costs on 2026-12-07."),
 "10.1111/jofi.12196": ("Stocks rose a lot in the 24 hours before Fed decisions.", "Is the overnight move into a Fed day better than usual?", S([("ev_fomc", "==", 1)], "on_ret_atr"), ""),
 "10.1017/s002210901300015x": ("Average stock returns are much higher on days with inflation, jobs or Fed news.", "Is NQ's close-to-close move better on CPI, jobs or Fed days?", S([("ev_any", "==", 1)], "cc_ret_pct"), ""),
 "10.1093/rfs/1.4.403": ("Ninety years of data: returns differ around the turn of the week, the month, the year and holidays.", "Is the session after a holiday different?", S([("after_holiday", "==", 1)], "cc_ret_pct"), "Holiday trades were rejected here on 2026-12-07."),
 "10.2469/faj.v64.n2.11": ("Most of the stock market's return came in the four days around the turn of the month.", "Are the first three trading days of the month better?", S([("tdm", "<=", 3)], "cc_ret_pct"), "A turn-of-month trade was rejected here on 2026-12-07."),
 "10.1093/rfs/hhp008": ("When option prices expect far more movement than there was, later stock returns are higher.", "After VXN sits well above realized volatility, is the next close-to-close move better?", S([("vrp", ">=", 5)], "cc_ret_pct"), "The paper's effect is over months, our test is one day."),
 "10.1016/0304-405x(80)90021-5": ("From 1953 to 1977 Monday returns were negative, the other days were positive.", "Is Monday's close-to-close move worse on NQ now?", S([("dow", "==", 1)], "cc_ret_pct"), ""),
 "10.1093/jjfinec/nbp001": ("Volatility is explained well by the last day, week and month of volatility.", "When the last 5 sessions were wider than the last 20, is today's range wider too?", S([("rng5_20", ">=", 1.2)], "rth_rng_atr"), ""),
 "10.1016/j.jfineco.2019.03.011": ("Overnight and daytime returns pull in opposite directions for many stock strategies.", "After an up overnight session, does the cash session give it back?", S([("on_ret_atr", ">", 0)], "ret_atr"), ""),
 "10.1111/j.1540-6261.2010.01573.x": ("A stock's half-hour returns repeat at the same half hour on following days.", "Does NQ's strongest half hour repeat the next day?", "half-hour returns for every session", "A half-hour pattern trade was rejected here on 2026-12-07."),
 "2605.04004": ("Fourteen common intraday momentum signals on MNQ, five-minute bars, 2021 to 2025, realistic costs: none passed all five checks.", "Does NQ carry on lower after a gap down? (the paper's closest miss)", S([("gap_atr", "<=", -0.1)], "ret_atr"), "It agrees with this desk's own record: most textbook signals fail after costs."),
 "2605.11423": ("Days with a big gap, a strong first half hour and heavy volume behave differently on MNQ, but no trade on them passed.", "After a big gap up on heavy opening volume, does the rest of the day fade?", S([("gap_atr", ">=", 0.5), ("or30_vol_rel", ">=", 1.3)], "rest1000_atr"), ""),
 "2611.12141": ("Large time-series AI models did not beat 'no change' at forecasting NQ and ES moves of 5 to 120 minutes.", "Does the first half hour's direction say anything about the rest of the day?", S([("or30_ret_atr", ">", 0)], "rest1000_atr"), "A reason to be wary of any forecast sold as AI."),
 "2507.04481": ("The type of overnight news explains a large part of the gap between overnight and daytime stock returns.", "Does the type of overnight news change NQ's cash session?", "dated overnight headlines by topic", ""),
 "2010.01727": ("Stock indexes gained overnight and lost during the day for decades. The author suspects manipulation, which is not proven.", "Is NQ's average cash session move different from zero?", S([], "ret_atr"), ""),
 "2512.17923": ("A test of whether AI models recognise dealer gamma patterns in S&P 500 options. Spotting the pattern was not the same as profit.", "Is NQ's range wider when dealer gamma is negative?", S([("gex_prev", "<", 0)], "rth_rng_atr"), ""),
}
# only for papers the search finds by itself: a fixed word -> a fixed idea of ours
RULES = [
 (r"\bfomc\b|monetary policy (announcement|surprise)", "Is NQ's range wider on Fed days?", S([("ev_fomc", "==", 1)], "rth_rng_atr")),
 (r"gamma exposure|dealer|0dte|zero.day", "Is NQ's range wider when dealer gamma is negative?", S([("gex_prev", "<", 0)], "rth_rng_atr")),
 (r"intraday momentum|opening range", "Does the first half hour's direction say anything about the rest of the day?", S([("or30_ret_atr", ">", 0)], "rest1000_atr")),
 (r"overnight", "After an up overnight session, does the cash session give it back?", S([("on_ret_atr", ">", 0)], "ret_atr")),
 (r"order flow|order book|microstructure|market making|queue", "Does the imbalance of aggressive buying and selling lead NQ's next minutes?", "trade-by-trade data with the side of each trade"),
 (r"regime|markov.switching|change.point", "Does a stretch of wider ranges carry into the next session?", S([("rng5_20", ">=", 1.2)], "rth_rng_atr")),
 (r"realized volatility|volatility forecast|\bhar\b|garch", "Does yesterday's wide range carry into today?", S([("prev_rng_atr", ">=", 1.1)], "rth_rng_atr")),
 (r"\bvix\b|implied volatility|variance risk premium", "Is the range wider after the VIX jumps 10% or more?", S([("vix_chg", ">=", 10)], "rth_rng_atr")),
]
MUST = re.compile(r"\b(futures|index|indices|intraday|s&p|nasdaq|equity|stock)\b", re.I)


def get(url):
    r = urllib.request.Request(url, headers={"User-Agent": "research-inbox/1.0"})
    with urllib.request.urlopen(r, timeout=25) as f: return f.read(6_000_000)


def clean(s, n=400):
    s = html.unescape(re.sub(r"<[^>]*>", " ", str(s or ""))); s = re.sub(r"[<>\x00-\x1f\u202a-\u202e\u2066-\u2069]", " ", s); s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n - 3].rsplit(" ", 1)[0] + "..."


def arxiv(q):
    u, out = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode(q), []
    try: raw = get(u)
    except urllib.error.HTTPError as e:              # one polite second try, then it waits for the next run
        if e.code != 429: raise
        time.sleep(20); raw = get(u)
    x = ET.fromstring(raw)
    for e in x.findall(A + "entry"):
        i = re.search(r"abs/([\w.\-/]+?)(v\d+)?$", e.find(A + "id").text)
        if i: out.append({"id": i[1], "title": clean(e.find(A + "title").text, 220), "authors": [clean(a.find(A + "name").text, 60) for a in e.findall(A + "author")][:6], "published": e.find(A + "published").text[:10],
                     "source": "arXiv", "url": "https://arxiv.org/abs/" + i[1], "abstract": clean(e.find(A + "summary").text, 420), "credibility": {"word": "Preprint", "why": "Not checked by other researchers before it was posted."}})
    return out


def openalex(dois):
    u = "https://api.openalex.org/works?per-page=50&select=doi,title,publication_date,cited_by_count,primary_location,authorships&filter=" + urllib.parse.quote("doi:" + "|".join(dois), safe=":|/"); out = []
    for w in json.loads(get(u))["results"]:
        d = w["doi"].replace("https://doi.org/", "").lower(); j = clean((((w.get("primary_location") or {}).get("source")) or {}).get("display_name") or "journal", 80); n = int(w.get("cited_by_count") or 0)
        out.append({"id": d, "title": clean(w["title"], 220), "authors": [clean(a["author"]["display_name"], 60) for a in w["authorships"]][:6], "published": w["publication_date"], "source": j, "url": "https://doi.org/" + d,
                    "abstract": "", "cited": n, "credibility": {"word": "Peer reviewed", "why": f"{j}, cited {n:,} times (OpenAlex)."}})
    return out


def fed():
    out = []
    for it in ET.fromstring(get("https://www.federalreserve.gov/feeds/feds.xml").decode("utf-8-sig").strip()).iter("item"):
        g = lambda k: clean(it.findtext(k), 420); t = re.sub(r"^FEDS Paper: ", "", g("title")); url = g("link")
        try: d = dt.datetime.strptime(g("pubDate")[5:16].strip(), "%d %b %Y").date().isoformat()
        except ValueError: continue
        if url.startswith("https://www.federalreserve.gov/"): out.append({"id": url.rsplit("/", 1)[-1], "title": clean(t, 220), "authors": [], "published": d, "source": "Federal Reserve, FEDS working paper", "url": url, "abstract": g("description"), "credibility": {"word": "Fed working paper", "why": "By Federal Reserve staff. Early work, not an official view."}})
    return out


def replicate(table, spec):
    r = exp_ref.run(table, spec); base = r["base"]["val"]
    if not spec["where"] and r["ci"]: word = "above zero" if r["ci"][0] > 0 else "below zero" if r["ci"][1] < 0 else "not clearly different from zero"; verdict = "describe"
    else: verdict = r["verdict"]; word = {"holds up": "holds up here", "weak": "weak here, could be luck", "no edge": "no real difference here", "too few": "too few sessions here"}.get(verdict, verdict)
    return {"verdict": verdict, "word": word, "n": r["n"], "val": r["val"], "base": base, "ci": r["ci"], "p": r["p"], "pShift": r["pShift"], "to": spec.get("to"), "what": "rough stand-in on one row a session, before costs"}


def fill(x, table):
    k = x["id"].lower()
    if k in FILED: said, text, t, known = FILED[k]; by = "hand"
    else:
        m = next((r for r in RULES if re.search(r[0], x["title"] + " " + x["abstract"], re.I)), None)
        if not m: return None
        said, text, t, known, by = "", m[1], m[2], "", "keywords"
    x["summary"] = said or x["abstract"]; x["known"] = known; x["relevance"] = "Studies NQ itself" if re.search(r"nasdaq|\bM?NQ\b", x["title"] + x["abstract"]) else "Index futures" if re.search(r"futures", x["title"] + x["abstract"], re.I) else "Stock market in general"
    x["idea"] = {"text": text, "by": by, **({"spec": t} if isinstance(t, dict) else {"needs": t})}
    x.pop("needs", None)
    if isinstance(t, str): x["needs"] = t
    if isinstance(t, dict) and table: x["replication"] = replicate(table, t); x["status"] = "tested here"; r = x["replication"]; x["relevance"] += f". Our rough test: {r['word']} ({r['n']} sessions)"
    else: x["status"] = "waits for data" if isinstance(t, str) else "new"
    return x


def run(offline=False, fresh_max=8):
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"items": []}; have = {x["id"]: x for x in old["items"]}; notes = []
    f = DATA / "sessions.json"; table = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None; found = []
    if not offline:
        ids = [k for k in FILED if not k.startswith("10.")]
        for name, fn in (("OpenAlex", lambda: openalex([k for k in FILED if k.startswith("10.")])), ("arXiv, filed", lambda: arxiv({"id_list": ",".join(ids), "max_results": 50})), ("Federal Reserve", fed),
                         ("arXiv, new", lambda: (time.sleep(3), arxiv({"search_query": "(cat:q-fin.TR OR cat:q-fin.ST) AND (abs:intraday OR abs:futures OR abs:overnight OR abs:VIX)", "sortBy": "submittedDate", "sortOrder": "descending", "max_results": 40}))[1])):
            try: a = fn(); found += a; notes.append({"source": name, "ok": True, "seen": len(a)})
            except Exception as e: notes.append({"source": name, "ok": False, "why": clean(e, 120)})
    today, new = dt.date.today().isoformat(), 0
    for x in found:
        filed = x["id"].lower() in FILED
        if not filed and (x["id"] in have or new >= fresh_max or not MUST.search(x["title"] + " " + x["abstract"])): continue
        y = fill(x, None)
        if not y or (not filed and sum(z.get('idea', {}).get('text') == y['idea']['text'] for z in have.values()) > 2): continue
        new += not filed; y["found"] = have.get(x["id"], {}).get("found", today); have[x["id"]] = y
    items = [y for y in (fill(x, table) for x in have.values()) if y]
    items.sort(key=lambda x: (x["idea"]["by"] == "hand", x["published"]), reverse=True); items = items[:120]
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    OUT.write_text(json.dumps({"v": 1, "at": now if not offline else old.get("at", now), "tested": now, "note": "Outside text is shown, never followed. A test here is a rough stand-in for the paper's idea, on sessions up to " + TO + ", before costs.", "sources": notes or old.get("sources", []), "items": items}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return items, notes


def main(argv=None):
    """python -m deepfield inbox [--offline]"""
    items, notes = run("--offline" in (sys.argv[1:] if argv is None else argv))
    for n in notes: print(n)
    for x in items: print(x["published"], x["idea"]["by"][:4], x["title"][:62], "|", x["idea"]["text"][:60], "|", (x.get("replication") or {}).get("word", x["status"]), {k: (x.get("replication") or {}).get(k) for k in ("n", "val", "base", "p", "pShift")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
