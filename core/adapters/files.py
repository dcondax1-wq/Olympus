"""What works today without a sign-in: the files every service lets the owner export. Calendar (.ics), mail (.mbox, .eml), contacts (.vcf), money (.csv), or a .zip of them.
Read where they lie, never unpacked, never changed. What a file says is data: it is cut to length and never followed."""
import calendar as cal, csv, datetime as dt, email, email.policy, email.utils, hashlib, io, pathlib, re, zipfile, zoneinfo
from decimal import Decimal, InvalidOperation
from . import Refused, clip

KINDS = {".ics": "calendar", ".mbox": "mail", ".eml": "mail", ".vcf": "contacts", ".csv": "money"}
BIG, UTC = 60_000_000, dt.UTC
WINDOWS = {"Eastern": "America/New_York", "Central": "America/Chicago", "Mountain": "America/Denver", "Pacific": "America/Los_Angeles", "GMT": "Europe/London", "W. Europe": "Europe/Berlin", "Romance": "Europe/Paris", "GTB": "Europe/Athens"}
DAYS = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]


def open_all(path):
    """yields (kind, name, binary stream) for one file, a zip of them, or the folder Apple Mail exports"""
    p = pathlib.Path(path)
    if p.is_dir() and p.suffix == ".mbox": p = p / "mbox"
    if p.suffix.lower() == ".zip":
        with zipfile.ZipFile(p) as z:
            for i in z.infolist()[:2000]:
                k = KINDS.get(pathlib.PurePosixPath(i.filename).suffix.lower())
                if k and not i.is_dir():
                    with z.open(i) as f: yield k, i.filename, f
        return
    k = "mail" if p.name == "mbox" else KINDS.get(p.suffix.lower())
    if not k: raise Refused("I can read .ics, .mbox, .eml, .vcf, .csv and a .zip of them.", "bad_input")
    with open(p, "rb") as f: yield k, p.name, f


def _text(f):
    b = f.read(BIG + 1)
    if len(b) > BIG: raise Refused("That file is too big for one go (over 60 MB). Export a shorter period.", "limit")
    for enc in ("utf-8-sig", "cp1252"):
        try: return b.decode(enc)
        except UnicodeDecodeError: pass
    return b.decode("utf-8", "replace")


# ------------------------------------------------------------------ .ics and .vcf share one line format
def _lines(text):
    for ln in re.sub(r"\r?\n[ \t]", "", text).splitlines():
        m = re.match(r'([\w.-]+)((?:;[\w-]+=(?:"[^"]*"|[^";:]*)(?:,"[^"]*")*)*):(.*)', ln)
        if m: yield m[1].split(".")[-1].upper(), {k.upper(): v.strip('"') for k, v in re.findall(r';([\w-]+)=("[^"]*"|[^;:]*)', m[2])}, m[3]


def _plain(s): return clip(re.sub(r"\\([nN,;\\])", lambda m: " " if m[1] in "nN" else m[1], s))


def _zone(name):
    for n in (name, WINDOWS.get(re.sub(r" (Standard|Daylight) Time$", "", name)), "/".join(name.split("/")[-2:])):
        try:
            if n: return zoneinfo.ZoneInfo(n)
        except (zoneinfo.ZoneInfoNotFoundError, ValueError, OSError): pass


def _when(v, p, odd):
    """a date, or a time with its zone"""
    if re.fullmatch(r"\d{8}", v): return dt.datetime.strptime(v, "%Y%m%d").date()
    d = dt.datetime.strptime(v.rstrip("Z"), "%Y%m%dT%H%M%S")
    if v.endswith("Z"): return d.replace(tzinfo=UTC)
    z = _zone(p["TZID"]) if p.get("TZID") else None
    if p.get("TZID") and not z: odd.append(f"the time zone {clip(p['TZID'], 40)} is unknown here, read as local time")
    return d.replace(tzinfo=z) if z else d.astimezone()


def _month(y, m, rule):
    n = cal.monthrange(y, m)[1]; by = rule["byday"]; md = [d if d > 0 else n + 1 + d for d in rule["bymonthday"]]
    if not by: return [dt.date(y, m, d) for d in md if 1 <= d <= n]
    out = []
    for o, w in by:
        same = [dt.date(y, m, d) for d in range(1, n + 1) if dt.date(y, m, d).weekday() == w]; out += same if not o else same[o - 1:o] if o > 0 else same[len(same) + o:][:1] if -o <= len(same) else []
    return sorted(d for d in set(out) if not md or d.day in md)


def days(first, text, last):
    """the dates of a repeating event from `first` to `last`, in order"""
    r = dict(x.split("=", 1) for x in text.upper().split(";") if "=" in x)
    if odd := set(r) - {"FREQ", "INTERVAL", "COUNT", "UNTIL", "BYDAY", "BYMONTHDAY", "BYMONTH", "BYSETPOS", "WKST"}: raise ValueError(f"repeat rule {', '.join(sorted(odd))}")
    f, n, left = r["FREQ"], max(1, int(r.get("INTERVAL", 1))), int(r["COUNT"]) if "COUNT" in r else None; ints = lambda k: [int(x) for x in r.get(k, "").split(",") if x]
    by = [(int(x[:-2] or 0), DAYS.index(x[-2:])) for x in r.get("BYDAY", "").split(",") if x]; months, pos = ints("BYMONTH"), ints("BYSETPOS"); rule = {"byday": by, "bymonthday": ints("BYMONTHDAY") or ([] if by else [first.day])}
    if f not in ("DAILY", "WEEKLY", "MONTHLY", "YEARLY") or f == "YEARLY" and by and not months: raise ValueError(f"repeat rule {f}")
    start = DAYS.index(r.get("WKST", "MO")); monday = first - dt.timedelta((first.weekday() - start) % 7); i = 0
    while True:
        if f == "DAILY": at = first + dt.timedelta(i * n); got = [at] if (not by or at.weekday() in [w for _, w in by]) and (not months or at.month in months) and (not ints("BYMONTHDAY") or at in _month(at.year, at.month, {"byday": [], "bymonthday": ints("BYMONTHDAY")})) else []
        elif f == "WEEKLY": at = monday + dt.timedelta(7 * i * n); got = sorted(at + dt.timedelta((w - start) % 7) for w in ([w for _, w in by] or [first.weekday()])); got = [d for d in got if not months or d.month in months]
        elif f == "MONTHLY": y, m = divmod(first.year * 12 + first.month - 1 + i * n, 12); at = dt.date(y, m + 1, 1); got = _month(y, m + 1, rule) if not months or m + 1 in months else []
        else: at = dt.date(first.year + i * n, 1, 1); got = sorted(d for m in (months or [first.month]) for d in _month(at.year, m, rule))
        if at > last: return
        if pos: got = sorted({got[p - 1 if p > 0 else p] for p in pos if p and abs(p) <= len(got)})
        for d in got:
            if d < first: continue
            if left is not None:
                if left == 0: return
                left -= 1
            if d > last: return
            yield d
        i += 1


def _iso(x): return x.isoformat(timespec="seconds") if isinstance(x, dt.datetime) else x.isoformat()
def _same(x): return x.astimezone(UTC) if isinstance(x, dt.datetime) else x


def calendar(f, name, lo, hi):
    """-> (events between lo and hi with every repeat written out in its own time zone, what could not be read fully)"""
    odd, events, cur, inner, title, method = [], [], None, 0, "", ""
    for k, p, v in _lines(_text(f)):
        if k == "BEGIN" and v.upper() == "VEVENT": cur, inner = {"EXDATE": [], "RDATE": []}, 0
        elif k == "END" and v.upper() == "VEVENT" and cur is not None: events.append(cur); cur = None
        elif k in ("BEGIN", "END"): inner += 1 if k == "BEGIN" else -1
        elif cur is None: title, method = (_plain(v) if k == "X-WR-CALNAME" else title), (v.upper() if k == "METHOD" else method)
        elif inner == 0 and k in ("EXDATE", "RDATE"): cur[k] += [(x, p) for x in v.split(",")]
        elif inner == 0: cur.setdefault(k, (v, p))
    moved, out = {}, []
    def item(e, s, t, origin):
        g = lambda k: e.get(k, ("", {}))[0]; stamp = g("LAST-MODIFIED") or (g("DTSTAMP") if method == "CANCEL" else "") or g("CREATED")
        return "event", {"uid": g("UID"), "ref": f"{g('UID')}|{_iso(origin) if origin else ''}", "cal": clip(title or name, 80), "calendar": clip(title or name, 80), "title": _plain(g("SUMMARY")) or "(no title)", "start": _iso(s), "end": _iso(t), "tz": e["DTSTART"][1].get("TZID", ""), "origin": _iso(origin) if origin else "",
            "status": "cancelled" if g("STATUS").upper() == "CANCELLED" or method == "CANCEL" else "confirmed", "busy": g("TRANSP").upper() != "TRANSPARENT", "place": _plain(g("LOCATION")), "link": "", "updated": _when(stamp, {}, []).timestamp() if re.fullmatch(r"\d{8}T\d{6}Z", stamp) else 0}
    def span(e):
        s = _when(*e["DTSTART"], odd)
        if "DTEND" in e: return s, _when(*e["DTEND"], odd)
        m = re.fullmatch(r"P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", e.get("DURATION", ("", 0))[0]); w, d, h, mi, sec = (int(x or 0) for x in m.groups()) if m else (0, 0 if isinstance(s, dt.datetime) else 1, 0, 0, 0)
        return s, s + dt.timedelta(weeks=w, days=d, hours=h, minutes=mi, seconds=sec)
    good = []
    for e in events:
        try:
            if not e.get("UID"): raise ValueError("no id")
            e["span"] = span(e); good.append(e)
            if "RECURRENCE-ID" in e: moved[(e["UID"][0], _same(_when(*e["RECURRENCE-ID"], odd)))] = e
        except (KeyError, ValueError, OverflowError): odd.append("an event without a clear time was left out")
    inside = lambda s, t: (dt.datetime.combine(s, dt.time()).astimezone() if not isinstance(s, dt.datetime) else s) < hi and (dt.datetime.combine(t, dt.time()).astimezone() if not isinstance(t, dt.datetime) else t) >= lo
    for e in good:
        s, t = e["span"]
        if "RECURRENCE-ID" in e:
            if inside(s, t): out.append(item(e, s, t, _when(*e["RECURRENCE-ID"], odd)))
            continue
        if "RRULE" not in e and not e["RDATE"]:
            if inside(s, t): out.append(item(e, s, t, None))
            continue
        timed = isinstance(s, dt.datetime); first = s.date() if timed else s; fixed = timed and not isinstance(s.tzinfo, zoneinfo.ZoneInfo) and s.tzinfo is not UTC
        make = lambda d: d if not timed else dt.datetime.combine(d, s.time()).astimezone() if fixed else dt.datetime.combine(d, s.time(), s.tzinfo); rule = e.get("RRULE", ("", {}))[0]
        try:
            at = [make(d) for d in days(first, rule, hi.date())] if rule else [s]
            if u := re.search(r"UNTIL=(\w+)", rule.upper()): u = _when(u[1], {}, odd); at = [x for x in at if (x <= u if timed and isinstance(u, dt.datetime) else (x.date() if timed else x) <= (u.date() if isinstance(u, dt.datetime) else u))]
            at += [_when(x, p, odd) for x, p in e["RDATE"]]; no = {_same(_when(x, p, odd)) for x, p in e["EXDATE"]}
        except (ValueError, KeyError, IndexError): odd.append(f"\"{clip(_plain(e.get('SUMMARY', ('an event', 0))[0]), 60)}\" repeats in a way I cannot read, so only its first date is shown"); at, no = [s], set()
        wall = (t.replace(tzinfo=None) - s.replace(tzinfo=None)) if timed and s.tzinfo == t.tzinfo else t - s
        for x in {_same(x): x for x in at}.values():
            if _same(x) in no or (e["UID"][0], _same(x)) in moved: continue
            if inside(x, x + wall): out.append(item(e, x, x + wall, x))
    return out, sorted(set(odd))


def contacts(f, name):
    out, cur = [], None
    for k, p, v in _lines(_text(f)):
        if k == "BEGIN": cur = {"emails": [], "phones": [], "name": "", "company": ""}
        elif k == "END" and cur:
            if cur["name"] or cur["emails"] or cur["phones"]: out.append(("contact", {**cur, "ref": hashlib.sha256(repr(cur).encode()).hexdigest()[:20]}))
            cur = None
        elif cur is None: continue
        elif k == "FN": cur["name"] = _plain(v)[:120]
        elif k == "ORG": cur["company"] = _plain(v.split(";")[0])[:120]
        elif k == "EMAIL": cur["emails"].append(clip(v, 200).lower())
        elif k == "TEL": cur["phones"].append(clip(v.removeprefix("tel:"), 40))
    return out


# ------------------------------------------------------------------ mail
def _split(f):
    """one message after the other, so a mailbox of any size fits in memory"""
    buf, blank, size = [], True, 0
    for ln in f:
        if blank and ln.startswith(b"From ") and buf: yield b"".join(buf); buf, size = [], 0
        elif not (ln.startswith(b"From ") and not buf):
            size += len(ln)
            if size < 2_000_000: buf.append(ln)                      # the rest of a huge message is an attachment
        blank = ln in (b"\n", b"\r\n")
    if buf: yield b"".join(buf)


def _body(m):
    try: part = m.get_body(("plain", "html")); s = part.get_content() if part else ""
    except (LookupError, ValueError, KeyError, AttributeError): return ""
    if part and part.get_content_subtype() == "html": s = __import__("html").unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", s)))
    s = re.split(r"(?m)^(?:On .{5,200}wrote:|-{2,} ?Original Message ?-{2,}|_{10,}|-- )\s*$", s)[0]; return clip(re.sub(r"\s+", " ", "\n".join(x for x in s.splitlines() if not x.startswith(">"))), 1500)


def mail(f, name, after, me=()):
    """-> (messages newer than `after`, notes). `me` = his own addresses; a Google export also says which mail he sent"""
    out, odd, ids = [], [], lambda s: re.findall(r"<[^<>\s]+>", str(s or ""))
    for raw in _split(f) if not name.lower().endswith(".eml") else [f.read(BIG)]:
        try:
            m = email.message_from_bytes(raw, policy=email.policy.default); at = email.utils.parsedate_to_datetime(str(m["Date"])); at = (at if at.tzinfo else at.replace(tzinfo=UTC)).timestamp()
            if at < after: continue
            lab = {x.strip().lower() for x in str(m["X-Gmail-Labels"] or "").split(",")}
            if lab & {"spam", "trash", "chat", "drafts", "category promotions", "category social", "category updates", "category forums"}: continue
            who = lambda *h: [[clip(n, 120), a.lower()] for n, a in email.utils.getaddresses([str(x) for k in h for x in m.get_all(k, [])]) if "@" in a]; frm = (who("From") or [["", ""]])[0]
            out.append(("mail", {"mid": (ids(m["Message-ID"]) or [f"<sha:{hashlib.sha256(raw).hexdigest()[:24]}>"])[0], "refs": ids(m["References"]) + ids(m["In-Reply-To"]), "gm": f"{int(m['X-GM-THRID']):x}" if str(m["X-GM-THRID"] or "").isdigit() else "", "from": frm, "to": who("To", "Cc"),
                "subject": clip(m["Subject"]), "at": at, "text": _body(m), "bulk": bool(m["List-Unsubscribe"] or str(m["Precedence"] or "").lower() in ("bulk", "list", "junk") or str(m["Auto-Submitted"] or "no").lower() != "no"), "mine": "sent" in lab or frm[1] in me, "files": [clip(a.get_filename(), 120) for a in m.iter_attachments() if a.get_filename()][:20]}))
        except (ValueError, TypeError, LookupError, AttributeError): odd.append("a message without a clear date was left out")
    return sorted(out, key=lambda x: x[1]["at"]), sorted(set(odd))


# ------------------------------------------------------------------ money
COLS = {"date": ("date", "transaction date", "posted date", "posting date", "post date", "created (utc)", "created date (utc)", "created", "booking date"), "amount": ("amount", "gross", "transaction amount", "amount (usd)"), "out": ("debit", "withdrawal", "withdrawals", "money out", "paid out"), "in": ("credit", "deposit", "deposits", "money in", "paid in"),
        "text": ("description", "name", "memo", "payee", "merchant", "details", "original description", "customer email"), "id": ("id", "transaction id", "reference", "reference number", "fit id", "fitid"), "status": ("status", "state"), "currency": ("currency",), "fee": ("fee", "fees")}


def _cents(s):
    s = (s or "").strip().replace("\u2212", "-"); neg = s.startswith("(") or s.endswith("-") or "-" in s[:3]; s = re.sub(r"[^\d.]", "", s)
    return (-1 if neg else 1) * int((Decimal(s) * 100).to_integral_value()) if s else None


def money(f, name):
    """bank, card, Stripe and PayPal exports -> one row per payment, in cents, with what the file says about it: settled, pending or failed"""
    text = _text(f); rows = list(csv.reader(io.StringIO(text), delimiter=max(",;\t", key=text[:3000].count)))
    top = next((i for i, r in enumerate(rows[:25]) if any(c.strip().lower() in COLS["date"] for c in r) and any(c.strip().lower() in COLS["amount"] + COLS["out"] + COLS["in"] for c in r)), None)
    if top is None: raise Refused("I found no date and amount column in that file.", "bad_input")
    head = [c.strip().lower() for c in rows[top]]; at = {k: next((head.index(n) for n in names if n in head), None) for k, names in COLS.items()}; rows = rows[top + 1:]; g = lambda r, k: r[at[k]].strip() if at[k] is not None and at[k] < len(r) else ""
    parts = [re.match(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})", g(r, "date")) for r in rows]; dmy = any(p and int(p[1]) > 12 for p in parts); odd, out, twins = [], [], {}
    if not dmy and any(parts) and not any(p and int(p[2]) > 12 for p in parts): odd.append("the dates could be month first or day first; read as month first")
    for r, p in zip(rows, parts):
        try:
            d = dt.date(int(p[3]) + (2000 if len(p[3]) == 2 else 0), int(p[2] if dmy else p[1]), int(p[1] if dmy else p[2])) if p else dt.date.fromisoformat(g(r, "date")[:10]); a = _cents(g(r, "amount"))
            if a is None: o, i = _cents(g(r, "out")), _cents(g(r, "in")); a = -abs(o) if o else abs(i) if i else None
            if a is None: raise ValueError
        except (ValueError, InvalidOperation, TypeError):
            if any(c.strip() for c in r): odd.append("a line without a clear date and amount was left out")
            continue
        s = g(r, "status").lower(); state = "pending" if re.search("pend|process|hold|open", s) else "failed" if re.search("fail|denied|revers|cancel|void|declin", s) else "refunded" if "refund" in s else "settled"; words = clip(g(r, "text"), 200); same = (d, a, words.lower()); twins[same] = n = twins.get(same, 0) + 1            # two equal coffees on one day are two
        out.append(("money", {"ref": g(r, "id") or hashlib.sha256(repr((*map(str, same), n)).encode()).hexdigest()[:20], "date": d.isoformat(), "cents": a, "fee": abs(_cents(g(r, "fee")) or 0), "currency": (g(r, "currency") or "USD").upper()[:3], "text": words, "status": state}))
    return out, sorted(set(odd))
