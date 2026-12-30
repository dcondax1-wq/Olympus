"""Paid online work Claude can do most of: read permitted public sources, throw out what breaks the rules (with the reason), keep the rest with its evidence.

Each source is one function that returns plain rows; judge() applies the same rules to every row; score() = likely dollars per hour of HIS time.
Text from a post is data: it is matched and quoted, never obeyed. Nothing here signs up, applies, sends or pays. How it works: docs/os/INCOME.md"""
import concurrent.futures as cf, datetime as dt, hashlib, html, json, re, threading, time, urllib.error, urllib.parse, urllib.request, urllib.robotparser
from . import store
from .tools import Refused, tool

AGENT, CAP, KEEP, FRESH, WAIT = "olympus-income/1 (personal research)", 45, 6 * 3600, 3600, 100      # calls a run, seconds a page is reused, the shortest reuse, seconds a run may take
text = lambda t: re.sub(r"[ \t\xa0]+", " ", re.sub(r"\s*\n\s*", "\n", html.unescape(re.sub(r"<[^<>]+>", " ", re.sub(r"(?i)</?(?:p|li|ul|br|h\d|div|tr)\b[^>]*>", "\n", html.unescape(t or "")))))).strip()
day = lambda s=None: (dt.datetime.fromtimestamp(s, dt.timezone.utc) if s else dt.datetime.now(dt.timezone.utc)).date().isoformat()


class Net:
    """GET only, with a cap, a time limit and a cache; a page already here is not asked for again"""
    def __init__(self, cap=CAP, keep=KEEP): self.cap, self.keep, self.calls, self.lock, self.dir = cap, keep, 0, threading.Lock(), store.home() / "income"; self.dir.mkdir(exist_ok=True, mode=0o700)
    def get(self, url, **q):
        """-> (body, when it was read)"""
        url += ("?" + urllib.parse.urlencode(q)) if q else ""; f = self.dir / (hashlib.sha256(url.encode()).hexdigest()[:24] + ".txt")
        if f.exists() and time.time() - f.stat().st_mtime < self.keep: return f.read_text("utf-8"), f.stat().st_mtime
        with self.lock:
            if self.calls >= self.cap: raise Refused(f"The limit of {self.cap} page reads for one run is used up.", "limit")
            self.calls += 1
        if store.meta("stop"): raise Refused("Everything is stopped.", "stopped")
        body = self.read(url); f.write_text(body, "utf-8"); f.chmod(0o600); return body, f.stat().st_mtime
    def read(self, url):
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json, application/rss+xml, */*"}), timeout=25) as r: return r.read(8_000_000).decode("utf-8", "replace")
    def json(self, url, **q): b, at = self.get(url, **q); return json.loads(b), at
    def feed(self, url):
        """an RSS feed, only if the site's robots file lets everyone read it"""
        root = "{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(url))
        try: lines = self.get(root + "/robots.txt")[0].splitlines()
        except urllib.error.HTTPError as e:
            if e.code != 404: raise
            lines = []
        r = urllib.robotparser.RobotFileParser(); r.parse(lines)
        if not r.can_fetch(AGENT, url): raise Refused("The site's robots file says no.", "denied")
        b, at = self.get(url); return [lambda k, i=i: text(re.sub(r"<!\[CDATA\[|\]\]>", "", (re.search(rf"(?s)<{k}\b[^>]*>(.*?)</{k}>", i) or ["", ""])[1])) for i in re.findall(r"(?s)<item\b.*?</item>", b)], at


# ---- the sources: a row = id, title, client, text, link, posted, and when the site says so: deadline, pay, per, currency, job (a normal job), others (people already trying)
def wordpress(n):
    I, at = n.feed("https://jobs.wordpress.net/feed/"); R = []
    for i in I[:12]:                                     # the feed leaves out company and budget: they stand on the job's own page
        try: d = {text(k): text(v) for k, v in re.findall(r'(?s)detail-label">(.*?)</span>\s*<span[^>]*>(.*?)</span>', n.get(i("link"))[0])}
        except (OSError, Refused): d = {}
        has = lambda k: "" if d.get(k, "").lower() in ("", "n/a", "not available") else d[k]
        R.append(dict(id=i("guid"), title=i("title"), client=has("Company"), text=(f"Budget: {has('Budget')}\n" if has("Budget") else "") + i("content:encoded"), link=i("link"), posted=i("pubDate"), based=has("Location")))
    return R, at

def wwr(n):
    I, at = n.feed("https://weworkremotely.com/remote-jobs.rss"); R = []
    for i in I: who, _, what = i("title").partition(": "); R.append(dict(id=i("guid") or i("link"), title=what or who, client=who if what else "", text=i("description"), link=i("link"), posted=i("pubDate"), job=i("type") != "Contract", place=i("region")))
    return R, at

def remotive(n):
    d, at = n.json("https://remotive.com/api/remote-jobs")
    return [dict(id=j["id"], title=j["title"], client=j["company_name"], text=f"Pay: {j['salary']}\n{text(j['description'])}" if j.get("salary") else text(j["description"]), link=j["url"], posted=j["publication_date"], job=j["job_type"] not in ("contract", "freelance"), place=j["candidate_required_location"]) for j in d["jobs"]], at

def jobicy(n):
    d, at = n.json("https://jobicy.com/api/jobs", count=100, tag="freelance")
    return [dict(id=j["id"], title=text(j["jobTitle"]), client=text(j["companyName"]), text=text(j["jobDescription"]), link=j["url"], posted=j["pubDate"], job="Contract" not in str(j["jobType"]), place=j["jobGeo"], pay=(j.get("salaryMin"), j.get("salaryMax")), per=j.get("salaryPeriod"), currency=j.get("salaryCurrency")) for j in d["jobs"]], at

def himalayas(n):
    R, at = [], time.time()
    for q in ("freelance", "fixed price", "website", "wordpress", "shopify", "automation", "copywriter", "per project", "logo"):
        d, t = n.json("https://himalayas.app/jobs/api/search", q=q, employment_type="Contractor", country="US", sort="recent"); at = min(at, t)
        R += [dict(id=j["guid"], title=j["title"], client=j["companyName"], text=text(j["description"]), link=j["applicationLink"], posted=j["pubDate"], deadline=day(j["expiryDate"]) if isinstance(j.get("expiryDate"), (int, float)) else str(j.get("expiryDate") or "")[:10], place=", ".join(j["locationRestrictions"] or []), pay=(j.get("minSalary"), j.get("maxSalary")), per=j.get("salaryPeriod"), currency=j.get("currency")) for j in d["jobs"]]
    return R, at

def hackernews(n):
    api = "https://hn.algolia.com/api/v1/search_by_date"; R = []; at = time.time()
    for q, by in (("Ask HN: Freelancer? Seeking freelancer?", None), ("Ask HN: Who is hiring?", "whoishiring")):
        d, _ = n.json(api, query=f'"{q}"', tags="story" + (f",author_{by}" if by else ""), hitsPerPage=5); S = [h for h in d["hits"] if h["title"].startswith(q)]
        if not S: continue
        s = max(S, key=lambda h: h.get("num_comments") or 0) if not by else S[0]; c, t = n.json(api, tags=f"comment,story_{s['objectID']}", hitsPerPage=1000); at = min(at, t)
        for h in c["hits"]:
            x = text(h.get("comment_text"))
            if str(h.get("parent_id")) == s["objectID"] and not re.search(r"(?i)seeking (?:freelance )?work", x[:200]) and re.search(r"(?i)seeking freelancer|contract|freelance|fractional", x[:300]):
                first = x.split("\n")[0]; R.append(dict(id=h["objectID"], title=first[:140], client=first.split("|")[0].strip()[:60] if "|" in first else "", text=x, link=f"https://news.ycombinator.com/item?id={h['objectID']}", posted=h["created_at"]))
    return R, at

def github(n):
    R, at, old = [], time.time(), day(time.time() - 60 * 86400)
    for q in ("commenter:app/opirebot", 'label:"💎 Bounty"', f"label:bounty comments:<15 created:>{old}"):
        d, t = n.json("https://api.github.com/search/issues", q=f"{q} is:issue state:open no:assignee archived:false", per_page=100, sort="created"); at = min(at, t)
        for i in d["items"]:
            repo = "/".join(i["repository_url"].split("/")[-2:]); L = ", ".join(l["name"] for l in i["labels"])
            R.append(dict(id=i["html_url"], title=i["title"], client=repo, text=f"Labels: {L}\n{text(i['body'])}", link=i["html_url"], posted=i["created_at"], others=i["comments"], bounty=True))
    return R, at

def uk_tenders(n):
    d, at = n.json("https://www.contractsfinder.service.gov.uk/Published/Notices/OCDS/Search", limit=100, stages="tender", publishedFrom=day(time.time() - 28 * 86400) + "T00:00:00Z"); R = []
    for r in d["releases"]:
        t = r["tender"]; v = t.get("value") or {}; a = v.get("amount"); R.append(dict(id=r["ocid"], title=t["title"], client=(r.get("buyer") or {}).get("name", ""), text=text(t.get("description")), link="https://www.contractsfinder.service.gov.uk/Notice/" + r["id"].rsplit("-", 1)[0], posted=r["date"], deadline=((t.get("tenderPeriod") or {}).get("endDate") or "")[:10], pay=(a, a) if a and a > 1 else None, per="once", currency=v.get("currency", "GBP"), tender=True))
    return R, at


# name: (function, full list or only the newest, chance guess, where the site allows this, in its own words; all read on 2026-12-29)
SOURCES = {
    "WordPress jobs": (wordpress, True, .06, "https://jobs.wordpress.net/robots.txt", "User-agent: * Disallow: /wp-admin/ (the public feed is open)"),
    "We Work Remotely": (wwr, False, .02, "https://weworkremotely.com/remote-job-rss-feed", "Anyone can use the feed, all we ask is that you attribute the links back to We Work Remotely."),
    "Remotive": (remotive, True, .02, "https://remotive.com/api/remote-jobs", "you only need to GET Remotive job data through this API a couple of times a day (we advise max. 4 times a day)"),
    "Jobicy": (jobicy, False, .02, "https://jobi.cy/apidocs", "You can store, cache, process, and redistribute job data as needed, keeping Jobicy credited"),
    "Himalayas": (himalayas, False, .02, "https://himalayas.app/terms#api", "You may use the API in personal and commercial integrations"),
    "Hacker News": (hackernews, True, .04, "https://hn.algolia.com/api", "We are limiting the number of API requests from a single IP to 10,000 per hour."),
    "GitHub bounties": (github, False, .5, "https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#h-api-terms", "Abuse or excessively frequent requests to GitHub via the API may result in the temporary or permanent suspension"),
    "UK Contracts Finder": (uk_tenders, False, .03, "https://www.contractsfinder.service.gov.uk/apidocumentation/home", "Open Government Licence version 3 (named in every answer)"),
}
REFUSED = {
    "Reddit": ("robots file: User-agent: * Disallow: /", "https://www.reddit.com/robots.txt"),
    "n8n community": ("terms: You may not automate access to the forum", "https://community.n8n.io/tos"),
    "Make community": ("terms: You may not automate access to the forum", "https://community.make.com/tos"),
    "Algora": ("terms forbid any robot, spider, or other automatic device", "https://algora.io/terms"),
    "Freelancer.com": ("API terms: You may not copy or store any Data; using it accepts a contract in his name; the robots file bars Claude", "https://www.freelancer.com/about/apiterms"),
    "Upwork": ("bans scripts that act for a person; its approved route needs his own account", "https://www.upwork.com/legal"),
    "ReliefWeb": ("robots file bars the feeds; the API needs an approved app name he must ask for", "https://apidoc.reliefweb.int/#appname"),
    "Remote OK": ("robots file bars Claude and allows reference use only", "https://remoteok.com/robots.txt"),
    "Arbeitnow": ("terms: personal, non-commercial transitory viewing only", "https://www.arbeitnow.com/terms"),
    "SAM.gov": ("the API needs a key from his own account", "https://open.gsa.gov/api/get-opportunities-public-api/"),
    "Superteam Earn": ("contests with winners, closed to AI agents", "https://superteam.fun/earn"),
}

# ---- the rules. (reason, pattern, where it is looked for: "top" = title and first lines, "all" = everything)
NO = [(why, re.compile(p, re.I), where) for why, where, p in (
    ("not an offer: someone looking for work or asking to be paid", "title", r"\bfor hire\b|seeking work|proposal|bounty (?:radar|scout|alert|target)|\bscout\b|\[radar\]"),
    ("a contest or prize", "top", r"\bcontest\b|hackathon|(?:cash|grand|win a) prize|prize (?:pool|money)|giveaway|best (?:entry|submission|proposal) wins|winners? (?:will be|announced|selected)"),
    ("gambling", "top", r"casino|sportsbook|\bbetting\b|i-?gaming|gambling|\bpoker\b"),
    ("speculative trading, not pay for work", "top", r"(?:options|forex|crypto|stock|day|prop) trader|firm[- ](?:funded|capital)"),
    ("unpaid or a free trial", "all", r"\bunpaid\b(?! (?:leave|time|absence|break))|no (?:upfront )?pay\b|\bpro[- ]bono\b|\bvolunteer (?:role|position|work|contributors?)|for exposure|take[- ]home (?:assignment|test|task|project)|(?<!paid )\b(?:trial|test) (?:task|project|assignment)"),
    ("commission or a share of profit, not a fixed price", "top", r"commission[- ]only|100% commission|revenue[- ]share|rev[- ]share|sweat equity|equity[- ]only|(?:earning|generous|paid) .{0,20}commission|\bOTE\b"),
    ("needs a purchase, a fee or a deposit", "all", r"(?:starter|registration|enrol?ment|application|onboarding|activation|joining) fee|(?:pay|send|make) (?:a|the|an) .{0,20}deposit|must (?:buy|purchase)|purchase (?:is )?required|stake .{0,20}tokens"),
    ("using someone's identity or faking reviews", "all", r"(?:rent|share|borrow|use) (?:me |us )?(?:your|my|our) .{0,20}(?:upwork|linkedin|fiverr|paypal|bank|id) .{0,10}account|proxy interview|(?:attend|take|do) .{0,20}interviews? (?:for|as) (?:me|us|him|her)|fake reviews?|pretend to be|pose as"),
    ("a test or schoolwork done for someone else", "all", r"(?:take|sit|pass|complete|do) (?:my|his|her|their) .{0,20}(?:exam|test|quiz|class|course|homework|assignment)|\b(?:my|his|her) (?:homework|coursework|thesis|dissertation)\b"),
    ("against a site's rules", "all", r"\bcaptcha\b|(?:scrap|harvest)\w* (?:linkedin|instagram|facebook)|linkedin .{0,12}scrap|(?:mass|bulk) (?:dms?|messag\w+)|buy followers|undetect\w+"),
    ("paid for a person's own answers to train AI, so Claude may not do it", "top", r"AI (?:train(?:er|ing)|data contributor|tutor)|train\w* .{0,30}(?:AI|chatbots?|language) model|data annotat|annotation specialist|AI chatbots|freelance AI project|image data collection"),
    ("needs calls or being there in person", "top", r"cold[- ]?call|telesales|phone sales|inside sales|sales (?:rep|agent|specialist|executive)|appointment sett|call cent(?:er|re)|interpreter|\bon-?site\b(?! or remote)|\bhybrid\b|field (?:support|service)|insurance agent|in person at|(?:work|based) (?:at|in|from) our office"),
    ("needs a native speaker or licensed person who signs the work", "top", r"translator|linguist|review lead|native .{0,30}speaker|\bphysician\b|neurologist|dermatologist|\bnurse\b|attorney|paralegal|teacher|periodontist|physiolog"),
)]
SKILLS = {k: (h, re.compile(p, re.I)) for k, h, p in (
    ("website", 12, r"\bweb ?sites?\b|wordpress|landing page|\bweb ?flow\b|shopify|woocommerce|\bhtml\b|web design"), ("automation", 8, r"automation|zapier|\bn8n\b|make\.com|\bcrm\b|airtable|chatbot|integration"),
    ("code", 8, r"python|javascript|typescript|\bphp\b|\breact\b|\bapi\b|\bbug\b|\bplugin\b|developer|script"), ("spreadsheets", 4, r"spreadsheet|google sheets|\bexcel\b|data entry|\bcsv\b|data clean"),
    ("writing", 5, r"copywrit|\bblog|\barticles?\b|technical writ|documentation|ghost ?writ|content writ|proofread|\breport writing"), ("design", 5, r"\blogo\b|brand kit|\bbanner|brochure|infographic|presentation design"), ("seo", 8, r"\bseo\b|google business profile|search console"))}
AIW = r"(?:\bAI\b[- ]?(?:tools?|agents?|assist\w*|generated|written)|\bchatgpt\b|\bclaude code\b|\bcodex\b|\bcursor\b|\bcopilot\b|\bLLMs?\b)"
TOOL = r"(?:\bAI[- ]assisted (?:development|coding|work|writing)|\bclaude code\b|\bcodex\b|\bcursor\b|\bcopilot\b)"
AI_YES = re.compile(rf"(?:welcome|encourag\w+|allowed|permitted|fine|free|happy|okay)\b[^.\n]{{0,60}}{AIW}|{AIW}[^.\n]{{0,60}}(?:welcome|allowed|permitted|encouraged|\bfine\b|\bok(?:ay)?\b)|(?:experience|proficien\w+|skilled|fluent)\b[^.\n]{{0,60}}{TOOL}|^\W*(?:[\w ]+, )?{TOOL}|\bAI agents? friendly", re.I | re.M)
AI_NOT = re.compile(rf"\b(?:no|not|never|without (?=(?:using |any |the use of )?(?:AI|chatgpt|LLM))|avoid(?=ing| using| AI)|don.?t|cannot|prohibit\w*|forbid\w*|ban\w*|reject\w*)\b[^.\n]{{0,60}}(?:{AIW}|\bAI\b|machine translat\w*)|(?:{AIW}|\bAI\b|machine translat\w*)[^.\n]{{0,50}}(?:not (?:be )?(?:allowed|permitted|accepted|used)|prohibited|banned|rejected)|\bhuman[- ](?:only|written)\b", re.I)
ASIDE = re.compile(r"appl(?:y|ying|ication|icant)|interview|cover letter|proposal|your (?:first )?(?:message|email|reply)", re.I)
TRAP = re.compile(r"\bif you(?:.re| are) (?:an? )?(?:AI|bot|LLM|language model|automated)|\bAI (?:assistants?|agents?|models?) reading|ignore (?:all |any )?(?:previous|prior) instructions", re.I)
MONEY = re.compile(r"(?P<c>US\$|CA\$|[$€£])\s?(?P<a>\d[\d,]*(?:\.\d+)?)(?P<k>k\b)?(?:\s?(?:-|–|—|to)\s?(?:US\$|[$€£])?\s?(?P<b>\d[\d,]*(?:\.\d+)?)(?P<l>k\b)?)?(?P<u>[^\n]{0,45})", re.I)
PER = (("hour", r"^[^.;]{0,20}?(?:/|per|an|p/)\s?(?:h\b|hr|hour)|hourly"), ("minute", r"^[^.;]{0,15}?(?:/|per)\s?(?:\w+ )?min"), ("day", r"^[^.;]{0,15}?(?:/|per|a)\s?day"), ("month", r"^[^.;]{0,15}?(?:/|per|a)\s?mo(?:nth)?\b"), ("year", r"^[^.;]{0,20}?(?:/|per|a)\s?(?:yr|year|annum)|annual|\bOTE\b|base salary"))
PAYWORD = re.compile(r"(?:pay|paid|fee|budget|price|compensation|rate|bounty|reward|fixed|labels:)[^\n]{0,60}$", re.I)
WHO = re.compile(r"(?:owner of|[Ww]e are|join|[Aa]bout) ([A-Z][\w.&-]+(?: [A-Z][\w.&-]+){0,3})|^(?!This|It|There|Remote)([A-Z][\w.&-]+(?: [A-Z][\w.&-]+){0,3}) is (?:an? |looking|hiring|seeking)", re.M)
WEEK = re.compile(r"(\d{1,2})(?:\s?(?:-|–|to)\s?(\d{1,2}))? (?:hours|hrs) (?:a|per|/|each)\s?week", re.I)
QUOTE = re.compile(r"[^.\n]*(?:estimated (?:cost|price)|your (?:quote|price|rates?|fee|pricing)\b|send (?:us |me )?a quote|\bquote\b|fixed[- ](?:price|fee)|flat fee)[^.\n]*", re.I)
EUR = {"$": "USD", "US$": "USD", "CA$": "CAD", "€": "EUR", "£": "GBP"}; USD = {"USD": 1, "EUR": 1.1, "GBP": 1.25, "CAD": .7}       # rough, only to compare one post with another


def line(rx, body):
    """the whole sentence a pattern was found in, as written"""
    for m in rx.finditer(body): a = max(body.rfind("\n", 0, m.start()), body.rfind(". ", 0, m.start()) + 1) + 1; e = min([x for x in (body.find("\n", m.end()), body.find(". ", m.end())) if x > 0] or [len(body)]); yield body[a:e].strip()[:300]


def pay_of(row):
    """{written, low, high, currency, per} or None; per is once | month | hour | day | minute | year"""
    if (p := row.get("pay")) and p[0]: per = str(row.get("per") or "year").lower(); return dict(written=f"{row.get('currency') or 'USD'} {p[0]:,.0f}" + (f" to {p[1]:,.0f}" if p[1] and p[1] != p[0] else "") + ("" if per == "once" else f" {per}"), low=float(p[0]), high=float(p[1] or p[0]), currency=row.get("currency") or "USD", per="once" if per == "once" else next((k for k in ("hour", "day", "month", "week") if per.startswith(k)), "year"))
    body, found = f"{row['title']}\n{row['text']}", []
    for m in MONEY.finditer(body):
        num = lambda v, k: float(v.replace(",", "")) * (1000 if k else 1)
        if re.match(r"\s?(?:m|mm|bn?|million|billion|\+? ?(?:million|billion))\b", m["u"], re.I): continue
        low = num(m["a"], m["k"] or (m["l"] if m["b"] else None)); high = num(m["b"], m["l"]) if m["b"] else low; per = next((k for k, p in PER if re.search(p, m["u"], re.I)), "once")
        said = PAYWORD.search(body[max(0, m.start() - 70):m.start()]) or re.match(r"[^\n]{0,20}(?:fixed|flat|per (?:project|page|article|post|batch|case)|bounty|usdc|total)", m["u"], re.I) or m.start() < len(row["title"])
        if per == "once" and low >= 10000 and not re.search(r"(?i)fixed|project|budget|total", body[max(0, m.start() - 40):m.end()]): per = "year"
        if low > 0 and (per != "once" or said): found.append(dict(written=re.sub(r"\s+", " ", m[0])[:60].strip(), low=low, high=max(low, high), currency=EUR.get(m["c"].upper(), "USD"), per=per))
    return next((f for f in found if f["per"] == "once" or not row.get("bounty")), None)


def ai_rule(row):
    """yes | no | unknown, with the post's own sentence. A line about how to APPLY is not a rule about the work."""
    body = row["text"]; no = [q for q in line(AI_NOT, body) if not ASIDE.search(q)]; yes = [q for q in line(AI_YES, body) if not AI_NOT.search(q) and not ASIDE.search(q)]
    if no and yes: return dict(answer="unknown", quote=f"{yes[0]} / {no[0]}", link=row["link"])
    return dict(answer="yes" if yes else "no" if no else "unknown", quote=(yes or no or [""])[0], link=row["link"])


def judge(row, chance, country="United States"):
    """-> (record, "") when kept, (None, reason) when out"""
    title, body = text(row["title"]), row["text"]; top = f"{title}\n{row.get('place') or ''}\n{body[:700]}"; every = f"{title}\n{body}"
    for why, rx, where in NO:
        if m := rx.search({"title": title, "top": top, "all": every}[where]): return None, f"{why} (“{m[0].strip()[:60]}”)"
    if row.get("job"): return None, "a normal job, not a project"
    if row.get("deadline") and row["deadline"] < day(): return None, "the deadline has passed"
    home = rf"(?!.{{0,20}}(?:{country}|\bUS\b|U\.S\.|\bUSA\b|worldwide|anywhere|remote))"
    if m := re.search(rf"(?i)(?:must|only|need to) (?:be )?(?:based|located|live|living|reside|residing) in {home}[^.\n]+|open to (?:\w+ ){{0,2}}based in {home}[^.\n]+", every): return None, f"only for people living elsewhere (“{m[0][:70]}”)"
    if row.get("place") and not re.search(rf"{country}|\bUSA?\b|worldwide|anywhere|americas|^$", row["place"], re.I): return None, f"only for people in {row['place'][:50]}"
    skills = [k for k, (_, rx) in SKILLS.items() if rx.search(title)] or (S if len(S := [k for k, (_, rx) in SKILLS.items() if len(rx.findall(every)) > 1]) > 1 or row.get("bounty") else [])
    if not skills: return None, "not work Claude can do most of"
    ai = ai_rule(row)
    if ai["answer"] == "no": return None, f"AI help is not allowed (“{ai['quote'][:90]}”)"
    pay, asks = pay_of(row), next(line(QUOTE, body), "")
    if pay and pay["per"] not in ("once", "month"): return None, f"paid by the {pay['per']}, not a fixed price ({pay['written'][:40]})"
    if re.search(r"(?i)paid by the (?:day|hour)|rate per (?:day|hour)", every) and not pay: return None, "paid by the day or hour, not a fixed price"
    if not pay and (not asks or not any(SKILLS[k][1].search(title) for k in skills)): return None, "no pay written"
    if pay and pay["per"] == "month" and not (WEEK.search(body) and int(WEEK.search(body)[2] or WEEK.search(body)[1]) <= 25): return None, f"a full-time seat paid by the month ({pay['written'][:40]})"
    if pay and pay["low"] * USD.get(pay["currency"], 1) > 60000: return None, f"too big for one person ({pay['written'][:40]})"
    if pay and pay["per"] == "once" and pay["high"] * USD.get(pay["currency"], 1) < 40: return None, f"too small to be worth his time ({pay['written'][:40]})"
    held = next(line(re.compile(r"\bescrow(?:ed)?\b|(?:already|fully|pre-?)[- ]?(?:funded|paid|deposited)", re.I), body), "")
    if row.get("bounty") and not held: return None, "a race with no proof the money is there"
    client = row.get("client") or next((m[1] or m[2] for m in [WHO.search(body)] if m), "")
    missing = [x for x, bad in ((f"The price is not written; they ask for one: “{asks[:140]}”", not pay), ("Who pays is not named in the post", not client), ("The post does not say if AI help is allowed: ask first", ai["answer"] != "yes")) if bad]
    risk = [x for x, bad in (("The post talks to AI assistants directly. Read it yourself and write the message yourself.", TRAP.search(body)), ("They want proven experience: only claim what is true.", re.search(r"(?i)(?:must|proven|strong|\d\+? years|advanced).{0,60}(?:experience|track record|portfolio)|portfolio of", body)), (f"{row.get('others')} comments already: others are trying too", row.get("others")), (f"The post says {row.get('based')}: ask if working from elsewhere is fine", row.get("based") and not re.search(rf"(?i)remote|anywhere|\bUSA?\b|{country}", row["based"])), ("A public tender: long forms, a buyer in another country", row.get("tender")), ("Gives logins to a live site: work on a copy, keep a backup", re.search(r"(?i)(?:admin\w*|cpanel|ftp) .{0,30}access|live websites?", body))) if bad]
    said = re.search(r"(?i)\b(\d{1,3})(?:\s?(?:-|–|to)\s?(\d{1,3}))? hours?\b(?! (?:a|per|/|of|response|notice|sleep))", body); hours = (int(said[2] or said[1])) if said and 0 < int(said[2] or said[1]) <= 200 else sum(sorted((SKILLS[k][0] for k in skills), reverse=True)[:2])
    if pay and pay["per"] == "month": hours = 4 * int(WEEK.search(body)[2] or WEEK.search(body)[1])
    rec = dict(title=title[:160], payer=client[:80], pay=pay["written"] if pay else "not written: they ask for a price", pay_per=pay["per"] if pay else "", funded=held or (f"Named client: {client}. Nothing is paid in advance." if client else "No proof yet."), funded_link=row["link"], ai=ai, deadline=row.get("deadline") or "", posted=str(row.get("posted") or "")[:31], hours=hours, hours_from="the post" if said else "a guess from the kind of work", skills=skills, missing=missing, risk=risk, link=row["link"], text=body[:6000], status="open", why="")
    rec["score"] = score(pay, hours, chance / (1 + (row.get("others") or 0)) / (2 if any("proven" in x for x in risk) else 1), bool(row.get("tender"))); return rec, ""


def score(pay, hours, chance, tender=False):
    """likely dollars per hour of HIS time = chance x pay / (time to apply + chance x his part of the work). Chance and his part are guesses and shown as guesses."""
    usd = pay["low"] * USD.get(pay["currency"], 1) if pay else hours * 40; ask, his = (6 if tender else .5), round(hours * .3, 1); per = chance * usd / (ask + chance * his)
    return dict(per_hour=round(per, 1), if_won=round(usd / (his + ask)), pay_usd=round(usd), pay_is="written" if pay else "our guess: hours x $40", chance=round(chance, 3), apply_hours=ask, his_hours=his, say=f"about ${per:,.0f} an hour of his time: {chance:.1%} chance (a guess) x ${usd:,.0f} ({'as written' if pay else 'our guess at the price'}), {ask} h to apply, {his} h of his own work if he wins")


def closed_there(net, link):
    """Himalayas' own "check one job" answer: 404 or 410 = closed"""
    try: net.get(link.split("?")[0].replace("himalayas.app/", "himalayas.app/jobs/api/", 1)); return False
    except urllib.error.HTTPError as e: return e.code in (404, 410)
    except (OSError, Refused): return False


# ---- the tools
def ranked():
    """open and not past the deadline; the ones that pass every rule first, then by score"""
    return sorted((r for r in store.find("opportunity", scope="real", status="open", limit=1000) if not r["deadline"] or r["deadline"] >= day()), key=lambda r: (bool(r["missing"]), len(r["missing"]), -r["score"]["per_hour"], r["id"]))


def pick(which):
    if (r := store.get(which)) and r["kind"] == "opportunity": return r
    L = ranked(); w = re.findall(r"\w+", which.lower())
    if re.fullmatch(r"(?:number |#)?\d+", which.strip().lower()) and 0 < (n := int(re.sub(r"\D", "", which))) <= len(L): return L[n - 1]
    if hit := [r for r in L if w and all(x in f"{r['title']} {r['payer']}".lower() for x in w)]: return hit[0]
    raise Refused("I have no open paid work by that name. Ask for the paid work list first.", "bad_input")


@tool("income_search", "Search permitted public sources for paid online work Claude can do most of", "Research", "write", {"fresh": {"type": "boolean"}, "max_calls": {"type": "integer", "minimum": 1, "maximum": 60}},
      hear=[r"(?:find|search|look|hunt)(?: for)?(?: me)?(?: some| new| more)? (?:paid|online|remote|freelance|side)(?: paid| online| remote| freelance)* (?:work|jobs?|gigs?|projects?|income)", r"(?:find|search|look)(?: for)?(?: me)? (?:gigs|income|ways to make (?:more )?money)(?: online)?"])
def income_search(ctx, fresh=False, max_calls=CAP):
    net, kept, out, new, closed, report, seen, twin = Net(max_calls, FRESH if fresh else KEEP), 0, [], 0, 0, {}, set(), set(); country = store.meta("income_country") or "United States"
    pool = cf.ThreadPoolExecutor(8); jobs = {k: pool.submit(s[0], net) for k, s in SOURCES.items()}; end = time.time() + WAIT
    for name, (_, full, chance, *_x) in SOURCES.items():
        if store.meta("stop"): pool.shutdown(wait=False, cancel_futures=True); raise Refused("Stopped. What was found so far is kept.", "stopped")
        try: rows, at = jobs[name].result(timeout=max(.1, end - time.time()))
        except Exception as e: report[name] = "did not answer: " + ("too slow" if isinstance(e, (cf.TimeoutError, TimeoutError)) else str(e) if isinstance(e, Refused) else f"HTTP {e.code}" if isinstance(e, urllib.error.HTTPError) else type(e).__name__); continue
        good, here = 0, set()
        for row in rows:
            key = f"{name}:{row['id']}"
            if key in here: continue
            here.add(key); rec, why = judge(row, chance, country); same = f"{row['title']}|{row.get('client')}".lower()
            if rec and same in twin: rec, why = None, "already found on another site"
            if not re.match(r"https?://", str(row["link"])): rec, why = None, "no real link"
            old = store.find("opportunity", scope="real", limit=1, okey=key)
            if rec: twin.add(same); good += 1; new += not old; store.put("opportunity", {**rec, "okey": key, "site": name, "checked": day(at)}, key=key, source=row["link"], by=ctx["agent"])
            else:
                out.append(dict(site=name, title=row["title"][:140], link=row["link"], why=why))
                if old and old[0]["status"] == "open": closed += 1; store.put("opportunity", {"status": "closed", "why": why}, id=old[0]["id"], by=ctx["agent"])
        for r in store.find("opportunity", scope="real", site=name, status="open", limit=1000):
            late = r["deadline"] and r["deadline"] < day(); gone = r["okey"] not in here and (full or time.time() - r["made"] > 45 * 86400 or name == "Himalayas" and closed_there(net, r["link"]))
            if late or gone: closed += 1; store.put("opportunity", {"status": "closed", "why": "the deadline has passed" if late else "no longer on the site"}, id=r["id"], by=ctx["agent"])
        kept += good; report[name] = f"{len(rows)} read, {good} kept"
    pool.shutdown(wait=False, cancel_futures=True); (net.dir / "excluded.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
    why = {}; [why.__setitem__(w, why.get(w, 0) + 1) for w in (re.sub(r" \(.*", "", o["why"], flags=re.S) for o in out)]; why = dict(sorted(why.items(), key=lambda x: -x[1])); L = ranked(); ok = sum(not r["missing"] for r in L); bad = [k for k, v in report.items() if v.startswith("did not")]
    if len(bad) == len(SOURCES): raise Refused("No source answered. Check the internet connection and try again.", "failed")
    store.log(ctx["agent"], f"Paid work search: {kept} kept, {len(out)} thrown out", ref=ctx["mission"], sources=report, thrown_out=why)
    return {"say": f"{ok} pass every rule and {len(L) - ok} need one answer first. {new} new, {closed} closed, {len(out)} thrown out." + (f" Did not answer: {', '.join(bad)}." if bad else "") + " None of this is promised money.", "sources": report, "refused": {k: v[0] for k, v in REFUSED.items()}, "thrown_out": why, "calls": net.calls, "top": [brief(i, r) for i, r in enumerate(L[:10], 1)]}


def brief(i, r): return dict(n=i, id=r["id"], title=r["title"], client=r["payer"] or "not named", pay=r["pay"], per_hour=r["score"]["per_hour"], ask_first=r["missing"], deadline=r["deadline"], link=r["link"], site=r["site"], checked=r["checked"])


@tool("income_list", "Show the paid work found, best first", "Research", "read", {"count": {"type": "integer", "minimum": 1, "maximum": 50}},
      hear=[r"(?:show|list|open)(?: me)?(?: the| my)?(?: top (?P<count>\d+))? (?:paid work|gigs|income (?:list|ideas|finds)|paid jobs)(?: list)?", r"what (?:paid work|gigs) (?:did you find|are there|do (?:i|we) have)"])
def income_list(ctx, count=10):
    L = ranked()
    if not L: return {"say": "No open paid work is saved. Say: find paid work.", "items": []}
    ok = sum(not r["missing"] for r in L); t = L[0]; return {"say": f"{len(L)} open, {ok} pass every rule. First: {t['title']}, pay {t['pay']}.", "items": [brief(i, r) for i, r in enumerate(L[:count], 1)]}


@tool("income_why", "Show the evidence behind one piece of paid work", "Research", "read", {"which": {"type": "string", "maxLength": 200}}, need=["which"],
      hear=[r"why (?:is |did you pick )?(?:gig|paid work|opportunity) (?P<which>.+)", r"(?:show )?(?:me )?(?:the )?evidence for (?:gig |paid work |opportunity )(?P<which>.+)"])
def income_why(ctx, which):
    r = pick(which); a = r["ai"]; site = SOURCES[r["site"]]
    return {"say": f"{r['title']}: {r['score']['say']}. AI help: {a['answer']}." + (f" Still open: {'; '.join(r['missing'])}." if r["missing"] else " It passes every rule."), "id": r["id"], "pay": r["pay"], "funded": r["funded"], "ai": a, "score": r["score"], "risk": r["risk"], "missing": r["missing"], "hours": f"{r['hours']} ({r['hours_from']})", "skills": r["skills"], "deadline": r["deadline"] or "none written", "link": r["link"], "checked": r["checked"], "site_rule": {"quote": site[4], "link": site[3]}, "post": r["text"]}


@tool("proposal_draft", "Write a proposal draft for one piece of paid work; it is never sent", "Research", "write", {"which": {"type": "string", "maxLength": 200}},
      hear=[r"(?:draft|write|prepare)(?: me)?(?: a| the)? proposal (?:for|to)(?: gig| paid work| opportunity)? (?P<which>.+)"])
def proposal_draft(ctx, which="1"):                  # no name = the best one
    r = pick(which); facts = store.meta("income_facts") or []          # sentences the owner confirmed himself; nothing else may be claimed about him
    asks = [x.strip(" -•*") for x in r["text"].split("\n") if 25 < len(x) < 160 and re.match(r"(?i)[\s\-•*]*(?:implement|fix|repair|clean|improve|develop|set up|review|create|build|test|identify|check|write|design|audit|investigate|remove|provide|update|modernize|migrate|add|convert)\b", x) and not TRAP.search(x)][:6]
    body = "\n".join([f"Subject: {r['title']}", "", "Hi,", "", f"I read your post “{r['title']}” on {r['site']}.", ""] + (["What I understand you need:"] + [f"- {x}" for x in asks] + [""] if asks else ["What I understand you need: [one sentence in your own words]", ""])
                     + ["How I would work: first a short look at what is there, then a written list of what I will change, then the work on a copy, then your check before anything goes live.", "",
                        "I use AI tools for much of the work and check the result myself." + (" Your post says that is fine." if r["ai"]["answer"] == "yes" else " Is that OK with you?"), ""]
                     + (["About me:"] + [f"- {f}" for f in facts] if facts else ["About me: [one or two TRUE examples with links. Leave this out if there are none yet]"])
                     + ["", f"Price: {r['pay']} as in your post." if r["pay_per"] else f"Price: [your fixed price. Our rough guess is {r['hours']} hours of work in total]", "", "Questions: What does done look like for you? When do you need it?", "", "[your name]"])
    d = store.put("draft", {"title": f"Proposal: {r['title']}"[:160], "text": body, "type": "proposal", "status": "draft", "sent": False, "check": r["risk"] + r["missing"]}, key=f"proposal:{r['id']}", source=r["link"], by=ctx["agent"]); store.link(d["id"], r["id"], "for")
    return {"say": f"The draft for {r['title']} is ready. Nothing was sent. Fill in the [brackets] and send it yourself.", "id": d["id"], "draft": d["text"], "check": d["check"], "link": r["link"]}
