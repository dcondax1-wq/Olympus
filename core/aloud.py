"""What JARVIS says aloud: one or two sentences out of a whole answer. short(out) puts them in "say"; the whole answer goes to "detail", which stands on the screen beside the picture.
Nothing is made up here: whole sentences are kept or left, a list gives its first two and how many more, a file its name, an id nothing. What always stays: the first sentence, a question to him, a warning."""
import re

LIMIT, AI, READ = 280, 420, {"day_brief": 900, "morning_brief": 900, "brief_short": 900, "draft_read": 9000, "summary_local": 600, "text_read": 9000, "lift": 700, "joke": 500, "workout": 700, "emergency": 420, "diary_read": 900, "world_news": 420, "say_back": 330, "headlines": 420}      # what is meant to be read to him may be longer
END = re.compile(r"(?<=[.!?])[\"”’)]*\s+(?=[\"“(]?[A-Z0-9$])"); NOT_END = re.compile(r"(?:^|[\s(\"“])(?:\d{1,3}|[A-Z]|Mr|Mrs|Ms|Dr|St|No|vs|approx|e\.g|i\.e|etc)\.$"); NTH = re.compile(r"(?:^|(?<=[\s:;(]))(\d{1,2})[.)] (?=\S)")
CARE = re.compile(r"^(?:careful|but |i could not|i did not|i cannot|nothing (?:is|was|has|went|goes) |made here without|it is (?:a draft|a proposal|not |only )|missing|warning|cancell?ed|left out|not (?:sent|closed|saved|done|ready|as it)|only a sample|you send)", re.I); DAY = re.compile(r"\d{1,2}:\d\d|\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b"); PATH = re.compile(r"(?<![\w./])(?:[\w.&-]+[\\/])+(?=[\w(][\w .&'()-]*\.[A-Za-z]{2,5}\b)")
HINT = re.compile(r"(?:or )?say\b(?! the)|(?:then )?tell me\b|ask me again|ask about", re.I)
HEX = r"(?:[a-z]+_[0-9a-f]{8,}|(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{6,40})\b"; ID = re.compile(rf"\s*(?:\b(?:at|in|by|commit|as) )?(?<![\w-]){HEX}"); URL = re.compile(r"https?://(?:www\.)?([\w.-]+)[^\s)\"”,]*")


def plain(t):
    """no paths, ids, links, marks or empty brackets"""
    def moved(m): d, f = m[2].rstrip("/").split("/")[-1].strip(), m[3].strip(); return f"{m[1]} to {d}" + ("" if f == m[1].strip().split("/")[-1] else f" as {f}")
    t = re.sub(r"^\s*(?:[-*•]|#+)\s+", "", t, flags=re.M); t = re.sub(r"([^\n;:]+?) -> ((?:[^\n/;]+/)+)([^\n/;(]+?\.\w{2,5})\b", moved, t); t = URL.sub(r"\1", t); t = re.sub(r"(?<![\w.])(?:~?/|[A-Za-z]:[\\/])(?:[\w.&-]+(?: [\w.&-]+)*[\\/])*([\w.&-]+(?: [\w.&-]+)*)", lambda m: m[1], t); t = PATH.sub("", t)
    t = re.sub(rf"\b(to|of|for) version {HEX}", r"\1 this version", t); t = re.sub(rf"(^|[.!?] |\n)Version {HEX}", r"\1That version", t); t = ID.sub("", t); t = re.sub(r"\s*->\s*", " to ", t).replace("**", "").replace("`", ""); t = re.sub(r"\(\s*,\s*", "(", t)
    if not t.rstrip("\"”’) ").endswith("?"): t = re.sub(r"\s*\((?:[^()]{34,}|[\w.+-]+@[^()]*)\)", "", t)                        # before a question it may be the only difference between two things
    t = re.sub(r"\s*\(\s*\)", "", t); t = re.sub(r"(?<!\.)\.\.(?=\s|$)", ".", t); return re.sub(r" ([.,;:!?])(?=\s|$)", r"\1", re.sub(r"[ \t]{2,}", " ", t)).strip()
def care(s): return bool(CARE.match(s) or re.search(r"\bmade-up sample\b|\bnot with yours\b|\bcheck the number\b", s))
def sentences(t):
    """whole sentences; the point after "1", "Dr" or an initial ends none; a line is one too"""
    out = []
    for line in t.split("\n"):
        i = 0; line = line.strip()
        for m in END.finditer(line):
            if NOT_END.search(line[i:m.start()].rstrip("\"”’)")) and not re.search(r"\w{3,} \d{1,3}\.$", line[i:m.start()]): continue
            out.append(line[i:m.start()] + re.match(r"[\"”’)]*", line[m.start():])[0]); i = m.end()
        if x := line[i:].strip(): out.append(x if x[-1] == ":" else tail(x))
    return out
def items(s):
    """a sentence that holds a list -> (what stands before it, its items, how many there really are; 0 = not sure) or None"""
    head, _, rest = s.partition(": "); most = max([int(x) for x in re.findall(r"(?<![\d$.,:-])\d{1,4}(?![\d.,:%])", head)] or [0])
    if rest and len(L := [x.strip(" .") for x in re.split(r";\s+", rest) if x.strip(" .")]) > 2 and "\"" not in head:
        if m := re.fullmatch(r"(?:and )?(\d+) more", L[-1]): return head, L[:-1], len(L) - 1 + int(m[1])
        return head, L, len(L) if most in (0, len(L)) else 0
    if rest and not DAY.search(rest) and len(L := [x.strip(" .") for x in re.split(r",\s+(?:and )?(?![^()]*\))|\s+and\s+(?=[^,]*$)", rest) if x.strip(" .")]) > 4 and max(map(len, L)) < 60: return head, L, len(L) if all(re.fullmatch(r"[$€]?-?[\d,.]+[%K]?", x) for x in L) else most if len(L) - 1 <= most <= len(L) else 0
    if m := re.search(r"((?:[$€]?-?\d[\d,.]*[%K]?(?:,| and|,? and)? ){4,}[$€]?-?\d[\d,.]*[%K]?)", s + " "): L = re.split(r",? and |, | ", m[1].strip()); return s[:m.start()].strip(" :"), L, len(L)
    return None
def tail(s): return s if re.search(r"[.!?][\"”’)]*$", s) else s.rstrip(" ,;:") + "."
def cut(s, most, asks=False):
    """one sentence that fits: its list down to two, then without what stands in brackets, then at a place where a person breathes"""
    if (L := items(s)) and (len(L[1]) > 4 or len(s) > 170 or L[2] > len(L[1])) and not (asks and len(L[1]) < 6):
        head, I, all_ = L; I = [NTH.sub("", x, count=1) for x in I]; sep = "; " if any("," in x for x in I[:2]) else ", "; more = lambda k: f" and {all_ - k} more." if all_ > k else " and more."; two = f"{head}: {I[0]}{sep}{I[1]}{more(2)}"; one = f"{head}: {I[0]}{more(1)}"; return two if len(two) <= min(most, 190) else one if len(one) <= min(most, 190) else tail(head) if len(head) > 12 else cut(tail(I[0]), most)
    if len(s) <= most: return s
    s = re.sub(r"\s*\([^()]*\)", "", s)
    if len(s) <= most: return s
    c = s[:most - 1]; i = max((c.rfind(x) for x in ("; ", ": ", ", ", " because ", " and ")), default=-1); return tail(c[:i] if i > 50 else c[:c.rfind(" ")])
def said(t, most=LIMIT, fine=True):
    """the words for his ear out of a whole text; fine = False: something did not work, so what he can do about it goes before the rest"""
    S = sentences(plain(t))
    if not S: return t
    N = [i for i, s in enumerate(S) if NTH.match(s)]                                       # "1. ... 2. ... 3. ...": the first one, and how many more
    if len(N) > 1:
        a, last = N[0], N[-1]; first = NTH.sub("", S[a], count=1); lead = [*S[:a - 1], S[a - 1].rstrip(": ") + "."] if a and S[a - 1].endswith(":") else S[:a]; more = len(N) - 1; one = cut(first, 150); rest = S[last + 1:] if N[-1] - N[0] == len(N) - 1 else [x for x in S[last + 1:] if care(x) or x.endswith("?")]; S = [*lead, ("First: " if lead or more else "") + re.sub(r"\.$", "", one) + f", and {more} more.", *rest]
    asks = S[-1].rstrip("\"”’)").endswith("?"); F = [cut(s, most, asks) for s in S]; ask = F[-1] if asks else ""
    if fine and not asks and most == LIMIT and len(F) > 2: G = [s for i, s in enumerate(F) if not i or not HINT.match(s)]; F = G if len(G) > 1 else F[:2]                       # what he could say next stands on the screen; two sentences are enough for the ear
    if len(whole := " ".join(F)) <= most and (len(F) <= 2 or len(F) == 3 and (asks or most != LIMIT or len(whole) <= 170)): return whole
    keep, room = [0], most - len(F[0]) - (len(ask) + 1 if ask and len(F) > 1 else 0); end = len(F) - 1 if ask else len(F); top = 2 if most == LIMIT else 99
    order = [i for i in range(1, end) if not fine and re.match(r"say(?: |:)|sign in|connect |tap |ask me again|add your free key|claude sent", F[i], re.I)] + [i for i in range(1, end) if F[i].startswith("First: ")] + [i for i in range(1, end) if care(F[i])] + list(range(1, end))
    for i in order:
        if i not in keep and len(F[i]) < room and (len(keep) < top + bool(care(F[i])) or most - room + len(F[i]) < 170): keep.append(i); room -= len(F[i]) + 1
    return " ".join([F[i] for i in sorted(keep)] + ([ask] if ask and len(F) > 1 else []))


def short(out):
    """the last thing that happens to an answer before he hears it"""
    t = out.get("say")
    if not isinstance(t, str) or not t.strip() or out.get("read") is True: return out
    s = said(t, READ.get(out.get("did"), AI if out.get("route") in ("claude", "gpt", "local") else LIMIT), out.get("ok") is not False and out.get("route") != "none")
    more = out.get("detail") if isinstance(out.get("detail"), str) else ""; full = lambda d: t.strip()[:30].strip(". ") in d
    if s != t: out.update({"say": s, "detail": more if full(more) else f"{t}\n\n{more}".strip(), "aloud": True})                                      # nothing he does not hear is lost: it stands on the screen
    elif more and more != s and full(more): out["aloud"] = True                                # the page shows the whole answer when this is set
    return out
def wrong(out):
    """why an answer is not fit for the ear, or "" (every sentence of the tests goes through this)"""
    t = out.get("say")
    if not isinstance(t, str) or out.get("read") is True: return ""
    most = READ.get(out.get("did"), AI if out.get("route") in ("claude", "gpt", "local") else LIMIT)
    return next((w for w, bad in (("longer than " + str(most), len(t) > most + 20), ("more than one line", "\n" in t), ("a path", re.search(r"(?:^|[\s(\"])(?:/|~/|[A-Za-z]:\\)[\w.-]+/", t) or PATH.search(t)), ("an id", re.search(HEX, t)), ("numbers in a row", re.search(r"(?:[$€]?-?\d[\d,.]*[%K]?(?:,| and|,? and)? ){5,}", t + " "))) if bad), "")
