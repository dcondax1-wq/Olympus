"""Times in words, on this computer's own clock. No AI.

    at("next friday at nine")      -> When(start, end, day=False, words="next friday at nine")      None when no time is said
    minutes("an hour and a half")  -> 90                                                            None when no length is said
    say(start)                     -> "Friday 8 January, 9:00 AM"   what is always said back, so a wrong guess is seen at once

"at nine" without AM or PM is the working day's nine: 7 to 11 = morning, 12 to 6 = afternoon. "next friday" = the Friday of next week, "friday" = the coming one."""
import collections, datetime as dt, re

When = collections.namedtuple("When", "start end day words")
NUM = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())} | {"twenty": 20, "thirty": 30, "forty": 40, "forty-five": 45, "forty five": 45, "fifty": 50, "sixty": 60, "ninety": 90, "a": 1, "an": 1, "a couple of": 2, "a few": 3}
DAYS, MONTHS = "monday tuesday wednesday thursday friday saturday sunday".split(), "january february march april may june july august september october november december".split()
_N = r"(?:\d+(?:\.\d+)?|" + "|".join(sorted(map(re.escape, NUM), key=len, reverse=True)) + ")"
_M = r"(?:" + "|".join(f"{m[:3]}(?:{m[3:]})?" if len(m) > 3 else m for m in MONTHS) + r")\.?"
_CLOCK = rf"(?:(?:at|by|from|around|before|after|until|till|to) )?(?P<h>\d{{1,2}}|{'|'.join(list(NUM)[1:13])})(?:[:.](?P<m>\d\d)|(?P<half> thirty| fifteen| forty-five))? ?(?P<ap>[ap]\.?m\.?|o'?clock)?"
_PART = {"morning": (8, 12), "afternoon": (12, 18), "evening": (18, 22), "night": (18, 23), "lunch": (12, 13)}
num = lambda s: float(s) if re.match(r"\d", s) else NUM[s]
now_ = lambda now=None: now or dt.datetime.now().astimezone()
_at = lambda d, h=0, m=0: dt.datetime(d.year, d.month, d.day, h, m).astimezone()


def minutes(text):
    s = (text or "").lower(); s = re.sub(r"\bquarter[- ](?:of an )?hour\b", "15 minutes", re.sub(r"\bthree[- ]quarters? of an hour\b", "45 minutes", s)); s = re.sub(r"\bhalf[- ](?:an[- ]|a[- ])?hour\b", "30 minutes", s)
    s = re.sub(rf"\b({_N})[- ]hours? and a half\b", lambda m: f"{num(m[1]) * 60 + 30:g} minutes", s); s = re.sub(rf"\b({_N}) and a half hours\b", lambda m: f"{num(m[1]) * 60 + 30:g} minutes", s)
    got = [num(m[1]) * (60 if m[2] == "h" else 1) for m in re.finditer(rf"\b({_N})[- ]?(h|m)(?:(?<=h)(?:ou)?rs?|(?<=h)|(?<=m)in(?:ute)?s?)\b", s)]; return round(sum(got)) if got else None


def _date(s, today):
    """(date, words) of the day that is named; a span like "next week" = (first, last)"""
    for rx, f in ((r"\b(\d{4})-(\d\d)-(\d\d)\b", lambda m: dt.date(int(m[1]), int(m[2]), int(m[3]))), (r"\bday after tomorrow\b", lambda m: today + dt.timedelta(2)), (r"\b(?:today|tonight|this (?:morning|afternoon|evening))\b", lambda m: today), (r"\btomorrow\b", lambda m: today + dt.timedelta(1)), (r"\byesterday\b", lambda m: today - dt.timedelta(1)),
                  (rf"\bin ({_N}) (day|week|month)s?\b", lambda m: today + dt.timedelta(num(m[1]) * {"day": 1, "week": 7, "month": 30}[m[2]])),
                  (r"\b(next|this|last) (week|month)\b", lambda m: _span(m[1], m[2], today)), (r"\b(?:the )?rest of the week\b", lambda m: (today, today + dt.timedelta(max(0, 4 - today.weekday())))),
                  (rf"\b(?:(next|this|last|on) )?({'|'.join(DAYS)})\b", lambda m: _weekday(m[1], DAYS.index(m[2]), today)),
                  (rf"\b({_M}) (\d{{1,2}})(?:st|nd|rd|th)?(?:,? (\d{{4}}))?\b", lambda m: _month(m[1], m[2], m[3], today)), (rf"\b(\d{{1,2}})(?:st|nd|rd|th)? (?:of )?({_M})(?: (\d{{4}}))?\b", lambda m: _month(m[2], m[1], m[3], today))):
        if m := re.search(rx, s):
            try: return f(m), m
            except ValueError: return None, m
    return None, None


def _span(which, what, t):
    if what == "week": a = t - dt.timedelta(t.weekday()) + dt.timedelta({"next": 7, "this": 0, "last": -7}[which]); return a, a + dt.timedelta(6)
    k = t.year * 12 + t.month - 1 + {"next": 1, "this": 0, "last": -1}[which]; a, b = dt.date(k // 12, k % 12 + 1, 1), dt.date((k + 1) // 12, (k + 1) % 12 + 1, 1); return a, b - dt.timedelta(1)
def _weekday(which, i, t):
    if which == "last": return t - dt.timedelta((t.weekday() - i - 1) % 7 + 1)
    if which == "next": return t - dt.timedelta(t.weekday()) + dt.timedelta(7 + i)
    return t + dt.timedelta((i - t.weekday() - 1) % 7 + 1)
def _month(m, d, y, t):
    k = next(i for i, x in enumerate(MONTHS) if x.startswith(m.rstrip(".")[:3])) + 1; x = dt.date(int(y or t.year), k, int(d)); return x if y or x >= t - dt.timedelta(60) else x.replace(year=x.year + 1)


def at(text, now=None):
    now = now_(now); s = " " + (text or "").lower().replace("\u2019", "'") + " "; today = now.date(); d, m = _date(s, today); words = [m[0]] if m else []
    if m and d is None: return None                                          # "February 30": say so, never guess another day
    if x := re.search(rf"\bin ({_N}|half an?)[- ](hour|minute|min)s?\b", s):
        a = now + dt.timedelta(minutes=30 if x[1].startswith("half") else num(x[1]) * (60 if x[2] == "hour" else 1)); return When(a, None, False, x[0].strip())
    rest = s[:m.start()] + " | " + s[m.end():] if m else s; part = next((p for p in _PART if re.search(rf"\b{p}\b", s) and (p != "night" or "tonight" in s)), "night" if "tonight" in s else None)
    if re.search(r"\bnoon\b|\bmidday\b", rest): c = (12, 0)
    elif re.search(r"\bend of (?:the )?day\b", rest): c = (17, 0)
    else:
        c = None
        for x in re.finditer(r"(?<![\w$.,-])" + _CLOCK + r"(?![\w%]|[.,]\d|[- ]?(?:min|hour|day|week|month|step|option|time|page|item|slot|thing|call|minute))", rest):
            told = re.match(r"(?:at|by|from|around|before|after|until|till)\b", x[0]) or x["ap"] or x["m"]
            if not told: continue
            h = int(x["h"]) if x["h"].isdigit() else NUM[x["h"]]; mi = int(x["m"] or {" thirty": 30, " fifteen": 15, " forty-five": 45}.get(x["half"], 0)); ap = (x["ap"] or "")[:1]
            if h > 23 or mi > 59: return None
            if ap == "p" and h < 12 or ap != "a" and ap != "p" and h < 7 and h > 0 or part in ("evening", "night", "afternoon") and h < 12 and ap != "a": h += 12
            if ap == "a" and h == 12: h = 0
            c = (h, mi); words.append(x[0].strip()); break
    if isinstance(d, tuple): return When(_at(d[0]), _at(d[1] + dt.timedelta(1)), True, " ".join(words))
    if c:
        a = _at(d or today, *c)
        if not d and a <= now: a = _at(today + dt.timedelta(1), *c)
        return When(a, None, False, " ".join(words))
    if part and (d or re.search(r"\b(?:the|this|to)[- ]?(?:morning|afternoon|evening|night|lunch)\b", s)): a, b = _PART[part]; return When(_at(d or today, a), _at(d or today, b), False, " ".join([*words, part]))
    return When(_at(d), _at(d + dt.timedelta(1)), True, " ".join(words)) if d else None


def say(t, clock=True):
    t = t if isinstance(t, dt.datetime) else dt.datetime.fromtimestamp(t).astimezone(); y = "" if t.year == dt.date.today().year or abs((t.date() - dt.date.today()).days) < 60 else f" {t.year}"
    return f"{t:%A} {t.day} {t:%B}{y}" + (f", {t.hour % 12 or 12}:{t:%M} {'AM' if t.hour < 12 else 'PM'}" if clock else "")
def length(n): h, m = divmod(round(n), 60); return " ".join(x for x in (f"{h} hour{'s' * (h != 1)}" if h else "", f"{m} minutes" if m or not h else "") if x)


def hour(on, s, now=None):
    """"12:30" after "At what hour?": on the day he had already said, unless he names another one now"""
    w = at(s, now); x = at(on, now) if on else None
    return w if not w or not x or w.day or re.search(r"day\b|tomorrow|tonight|week|\d[/-]\d|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", s, re.I) else at(f"{x.start:%Y-%m-%d} {w.start:%H:%M}", now)
