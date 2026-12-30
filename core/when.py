"""Times in words, on this computer's own clock. No AI.

    at("next friday at nine")      -> When(start, end, day=False, words="next friday at nine")      None when no time is said
    minutes("an hour and a half")  -> 90                                                            None when no length is said
    say(start)                     -> "Friday, January 8, 9:00 AM"  what is always said back, so a wrong guess is seen at once

"at nine" without AM or PM is the working day's nine: 7 to 11 = morning, 12 to 6 = afternoon. "next friday" = the Friday of next week, "friday" = the coming one."""
import collections, datetime as dt, re, zoneinfo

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
                  (rf"\b({_M}) (\d{{1,2}})(?:st|nd|rd|th)?(?:,? (\d{{4}}))?\b", lambda m: _month(m[1], m[2], m[3], today)), (rf"\b(\d{{1,2}})(?:st|nd|rd|th)? (?:of )?({_M})(?: (\d{{4}}))?\b", lambda m: _month(m[2], m[1], m[3], today)),
                  (r"\b(?:(next|this|the|on the|last) )weekend\b", lambda m: (d := today - dt.timedelta(today.weekday()) + dt.timedelta(5 + {"next": 7, "last": -7}.get(m[1], 0)), d + dt.timedelta(1))), (r"\b(?:the )?end of (?:the |this )?(week|month|quarter|year)\b", lambda m: _end(m[1], today)), (r"\b(next|this|last) year\b", lambda m: (dt.date(today.year + {"next": 1, "this": 0, "last": -1}[m[1]], 1, 1), dt.date(today.year + {"next": 1, "this": 0, "last": -1}[m[1]], 12, 31))),
                  (rf"\b(by|before|until|till|in|since|during|(?:the )?end of|(?:the )?beginning of) ({'|'.join(MONTHS)})(?: (\d{{4}}))?\b(?! ?\d)", lambda m: _in_month(m[1], m[2], m[3], today)),
                  (r"(?:\b(?:on|by|before|until|till|due|from) the (?=\w)|^\s*(?:the )?(?=\d))(\d{1,2}(?=st|nd|rd|th)|first|fifteenth|twentieth)(?:st|nd|rd|th)?\b(?: of (?:the|this|every|each) month)?(?=\s*(?:$|[,.|]|(?:at|to|in the|and)\b))", lambda m: _nth(int({"first": 1, "fifteenth": 15, "twentieth": 20}.get(m[1], m[1])), today))):
        if m := re.search(rx, s):
            try: return f(m), m
            except ValueError: return None, m
    return None, None


def _nth(d, t):
    """ "on the 15th": the next one there is; the 31st waits for a month that has it"""
    if not 1 <= d <= 31: raise ValueError(d)
    a = t.replace(day=1)
    while True:
        try: x = a.replace(day=d)
        except ValueError: x = None
        if x and x >= t: return x
        a = (a + dt.timedelta(32)).replace(day=1)
def _span(which, what, t):
    if what == "week": a = t - dt.timedelta(t.weekday()) + dt.timedelta({"next": 7, "this": 0, "last": -7}[which]); return a, a + dt.timedelta(6)
    k = t.year * 12 + t.month - 1 + {"next": 1, "this": 0, "last": -1}[which]; a, b = dt.date(k // 12, k % 12 + 1, 1), dt.date((k + 1) // 12, (k + 1) % 12 + 1, 1); return a, b - dt.timedelta(1)
def _end(what, t):
    """the last day of it; a week ends on Friday, and on a weekend the next one is meant"""
    if what == "week": return t + dt.timedelta((4 - t.weekday()) % 7)
    k = {"month": t.month, "quarter": (t.month + 2) // 3 * 3, "year": 12}[what]; return dt.date(t.year + k // 12, k % 12 + 1, 1) - dt.timedelta(1)
def _in_month(how, m, y, t):
    """ "in June" = the whole month, the nearer one; "by June" = its first day, "end of June" = its last"""
    k = MONTHS.index(m) + 1; away = (k - t.month) % 12; y = int(y) if y else t.year - (k > t.month) if how == "since" or how in ("in", "during") and away > 6 else t.year + (k < t.month); a = dt.date(y, k, 1); b = dt.date(y + k // 12, k % 12 + 1, 1) - dt.timedelta(1)
    return b if how.endswith("end of") else a if how.endswith("beginning of") or how in ("by", "before", "until", "till", "since") else (a, b)
def _weekday(which, i, t):
    if which == "last": return t - dt.timedelta((t.weekday() - i - 1) % 7 + 1)
    if which == "next": return t - dt.timedelta(t.weekday()) + dt.timedelta(7 + i)
    return t + dt.timedelta((i - t.weekday() - 1) % 7 + 1)
def _month(m, d, y, t):
    k = next(i for i, x in enumerate(MONTHS) if x.startswith(m.rstrip(".")[:3])) + 1; x = dt.date(int(y or t.year), k, int(d)); return x if y or x >= t - dt.timedelta(60) else x.replace(year=x.year + 1)


_US = {"eastern": "America/New_York", "et": "America/New_York", "est": "America/New_York", "edt": "America/New_York", "central": "America/Chicago", "ct": "America/Chicago", "cst": "America/Chicago", "cdt": "America/Chicago", "mountain": "America/Denver", "mt": "America/Denver", "mst": "America/Denver",
       "mdt": "America/Denver", "pacific": "America/Los_Angeles", "pt": "America/Los_Angeles", "pst": "America/Los_Angeles", "pdt": "America/Los_Angeles", "utc": "UTC", "gmt": "UTC"}
_ZONE = re.compile(r"(?<=[\dm.]) ?(?:\(?\b(?:in )?(?P<a>(?![ap]m\b|the\b|my\b|a\b|local\b|your\b|our\b|their\b)[a-z]+(?: [a-z]+)?) time(?: ?zone)?\b\)?|(?P<b>[a-z_]+/[a-z_/]+)\b|(?P<c>" + "|".join(k for k in _US if len(k) == 3) + r"|et|ct|mt|pt)\b)", re.I)
def zone(text):
    """the time zone said right after a time -> (its name, None when nobody knows it, "" when none is said; the words): "at 5 pm London time", "9 am PT", "17:00 Asia/Tokyo". "lunch time" is no zone; "Mars time" is one that nobody knows"""
    m = _ZONE.search(text or ""); said = m and next(x for x in m.groups() if x)
    if not m: return "", ""
    k = " ".join(said.lower().replace("_", " ").split()); z = _US.get(k) or next((n for n in sorted(zoneinfo.available_timezones()) if "/" in n and k in (n.lower().replace("_", " "), n.split("/")[-1].lower().replace("_", " "))), None)
    return (z, m[0].strip()) if z or m["b"] or said[0].isupper() else ("", "")


def at(text, now=None):
    z, w = zone(text)
    if w and z is None: return None                                              # a time zone nobody knows: say so, never take it for his own
    if z and (x := at(text.replace(w, " "), now_(now).astimezone(zoneinfo.ZoneInfo(z)))): return x if x.day else x._replace(start=x.start.replace(tzinfo=zoneinfo.ZoneInfo(z)).astimezone(), end=x.end and x.end.replace(tzinfo=zoneinfo.ZoneInfo(z)).astimezone(), words=f"{x.words} {w}".lower())
    now = now_(now); s = " " + (text or "").lower().replace("\u2019", "'") + " "; today = now.date(); d, m = _date(s, today); words = [m[0]] if m else []
    if m and d is None: return None                                          # "February 30": say so, never guess another day
    if x := re.search(rf"\bin ({_N}|half an?)[- ](hour|minute|min)s?\b", s):
        a = now + dt.timedelta(minutes=30 if x[1].startswith("half") else num(x[1]) * (60 if x[2] == "hour" else 1)); return When(a, None, False, x[0].strip())
    rest = s[:m.start()] + " | " + s[m.end():] if m else s; part = next((p for p in _PART if re.search(rf"\b{p}\b", s) and (p != "night" or re.search(r"tonight|(?:tomorrow|day) night|at night", s))), "night" if "tonight" in s else None)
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
            if part == "night" and not ap and 12 < h < 17: c = (h - 12, mi); d = (d or today) + dt.timedelta(1); words.append(x[0].strip()); break          # "tonight at 1": after midnight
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
    return f"{t:%A}, {t:%B} {t.day}{y and ',' + y}" + (f", {t.hour % 12 or 12}:{t:%M} {'AM' if t.hour < 12 else 'PM'}" if clock else "")
def length(n): h, m = divmod(round(n), 60); return " ".join(x for x in (f"{h} hour{'s' * (h != 1)}" if h else "", f"{m} minutes" if m or not h else "") if x)


def hour(on, s, now=None):
    """"12:30" after "At what hour?": on the day he had already said, unless he names another one now"""
    w = at(s, now); x = at(on, now) if on else None
    return w if not w or not x or w.day or re.search(r"day\b|tomorrow|tonight|week|\d[/-]\d|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", s, re.I) else at(f"{x.start:%Y-%m-%d} {w.start:%H:%M}", now)
