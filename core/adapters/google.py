"""Google with the owner's own free client: the desktop sign-in (browser, back to 127.0.0.1, PKCE), read-only scopes, nothing that can send or change.

Rules checked 2026-12-29 on Google's pages (links in docs/os/CONNECTIONS.md): a loopback address with any free port is right for desktop apps; adding
scopes later is not supported for them, so all parts are asked for at once; a "Personal" project has no weekly sign-out, one left in "Testing" does."""
import base64, datetime as dt, hashlib, http.server, json, pathlib, re, secrets, threading, time, urllib.error, urllib.parse, webbrowser
from . import Refused, Revoked, clip, http as ask, vault

U = {"auth": "https://accounts.google.com/o/oauth2/v2/auth", "token": "https://oauth2.googleapis.com/token", "revoke": "https://oauth2.googleapis.com/revoke", "calendar": "https://www.googleapis.com/calendar/v3",
     "mail": "https://gmail.googleapis.com/gmail/v1/users/me", "drive": "https://www.googleapis.com/drive/v3", "contacts": "https://people.googleapis.com/v1"}
_S = "https://www.googleapis.com/auth/"
SCOPES = {"calendar": (_S + "calendar.events.readonly", _S + "calendar.calendarlist.readonly"), "mail": (_S + "gmail.readonly",), "drive": (_S + "drive.metadata.readonly",), "contacts": (_S + "contacts.readonly",)}
API = {"calendar": "Google Calendar API", "mail": "Gmail API", "drive": "Google Drive API", "contacts": "People API"}
NOISE = {"CATEGORY_PROMOTIONS", "CATEGORY_SOCIAL", "CATEGORY_FORUMS", "CATEGORY_UPDATES", "SPAM", "TRASH", "DRAFT", "CHAT"}
MAIL_MAX, LOGIN, _short = 300, {}, {}


def client(who):
    """the owner's client: from the safe place, or from the file Google let him download (it is read once and kept in the safe place)"""
    if c := vault.get(f"client:{who}"): return c
    other = (vault.get(f"client:{'agency' if who == 'personal' else 'personal'}") or {}).get("id")
    for f in sorted(pathlib.Path.home().joinpath("Downloads").glob("client_secret*.json"), key=lambda f: -f.stat().st_mtime):
        try: c = json.loads(f.read_text())["installed"]
        except (OSError, ValueError, KeyError, TypeError): continue
        if str(c.get("client_id", "")).endswith(".apps.googleusercontent.com") and c["client_id"] != other: vault.put(f"client:{who}", {"id": c["client_id"], "secret": c.get("client_secret", "")}); return vault.get(f"client:{who}")
    raise Refused(f"Make your free Google client first (console.cloud.google.com/auth/overview/personal, signed in as your {who} account, type Desktop app) and download its file. I pick it up from Downloads.", "not_ready")


def sign_in(who, parts, done):
    """opens Google in the browser and waits up to 5 minutes for the answer; done(granted parts, email) runs when it worked. Returns at once."""
    c, state, proof = client(who), secrets.token_urlsafe(24), secrets.token_urlsafe(48)
    if LOGIN.get(who, {}).get("state") == "waiting": raise Refused("Google is already open for this account. Finish it in the browser.", "limit")
    class Back(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query)); mine = secrets.compare_digest(q.get("state", ""), state)
            if mine: self.server.got = q
            self.send_response(200 if mine else 404); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Referrer-Policy", "no-referrer"); self.end_headers()
            self.wfile.write(b"<meta name=viewport content='width=device-width'><body style='font:20px system-ui;padding:40px'>You can close this tab and go back to Olympus." if mine else b"")
    srv = http.server.HTTPServer(("127.0.0.1", 0), Back); srv.got, srv.timeout, home = None, 1, f"http://127.0.0.1:{srv.server_port}"
    LOGIN[who] = {"state": "waiting", "say": "Waiting for you in the browser.", "at": time.time()}
    def wait():
        try:
            end = time.time() + 300
            while not srv.got and time.time() < end: srv.handle_request()
            if not srv.got: raise Refused("Nobody finished the Google sign-in within 5 minutes. Tap Connect to try again.")
            if not srv.got.get("code"): raise Refused("Google did not give access. Tap Connect and press Allow.", "denied")
            t = ask(U["token"], form=urllib.parse.urlencode({"client_id": c["id"], "client_secret": c["secret"], "code": srv.got["code"], "code_verifier": proof, "grant_type": "authorization_code", "redirect_uri": home}))
            got = [p for p in parts if set(SCOPES[p]) <= set(t.get("scope", "").split())]
            if not t.get("refresh_token") or not got: raise Refused("Google gave no lasting access. Tap Connect and tick every box.", "denied")
            _short[who] = (t["access_token"], time.time() + t.get("expires_in", 3600) - 60); mail = whoami(who, got)
            if mail and mail == (vault.get(f"google:{'agency' if who == 'personal' else 'personal'}") or {}).get("mail"): _short.pop(who); raise Refused(f"That is the account you already use on the other side. Sign in with your {who} account.", "denied")
            vault.put(f"google:{who}", {"refresh": t["refresh_token"], "parts": got, "mail": mail}); done(got, mail); LOGIN[who] = {"state": "ok", "say": "Signed in.", "at": time.time()}
        except Refused as e: LOGIN[who] = {"state": "error", "say": str(e), "at": time.time()}
        except Exception as e: LOGIN[who] = {"state": "error", "say": f"The Google sign-in did not finish ({type(e).__name__}).", "at": time.time()}
        finally: srv.server_close()
    threading.Thread(target=wait, daemon=True).start()
    webbrowser.open(U["auth"] + "?" + urllib.parse.urlencode({"client_id": c["id"], "redirect_uri": home, "response_type": "code", "scope": " ".join(s for p in parts for s in SCOPES[p]), "state": state, "access_type": "offline",
        "prompt": "consent select_account", "code_challenge": base64.urlsafe_b64encode(hashlib.sha256(proof.encode()).digest()).rstrip(b"=").decode(), "code_challenge_method": "S256"}))


def _key(who):
    k = _short.get(who)
    if k and k[1] > time.time(): return k[0]
    v, c = vault.get(f"google:{who}"), vault.get(f"client:{who}")
    if not v or not c: raise Refused(f"Sign in to your {who} Google account first.", "not_ready")
    try: t = ask(U["token"], form=urllib.parse.urlencode({"client_id": c["id"], "client_secret": c["secret"], "refresh_token": v["refresh"], "grant_type": "refresh_token"}))
    except urllib.error.HTTPError as e:
        if "invalid_grant" in e.body: raise Revoked(f"Google ended the sign-in of your {who} account. Tap Connect to sign in again.") from None
        raise Refused(f"Google refused the sign-in ({e.code}).") from None
    _short[who] = (t["access_token"], time.time() + t.get("expires_in", 3600) - 60); return t["access_token"]


def _get(who, part, path, **q):
    url = f"{U[part]}/{path}" + ("?" + urllib.parse.urlencode({k: v for k, v in q.items() if v is not None}, doseq=True) if q else "")
    for again in (True, False):
        try: return ask(url, _key(who))
        except urllib.error.HTTPError as e:
            if e.code == 401 and again: _short.pop(who, None); continue
            if e.code == 401: raise Revoked(f"Google no longer accepts your {who} sign-in. Tap Connect to sign in again.") from None
            if e.code == 403 and re.search("imitExceeded|uotaExceeded", e.body): raise                          # a limit is not a no
            if e.code == 403 and re.search("SERVICE_DISABLED|accessNotConfigured", e.body): raise Refused(f"Turn on the {API[part]} in your Google project (console.cloud.google.com, APIs & Services, Library).", "not_ready") from None
            if e.code == 403: raise Refused(f"Google did not allow this for the {who} account. Tap Connect and tick every box.", "denied") from None
            raise


def whoami(who, parts):
    if "mail" in parts: return _get(who, "mail", "profile").get("emailAddress", "")
    if "drive" in parts: return _get(who, "drive", "about", fields="user(emailAddress)")["user"].get("emailAddress", "")
    if "calendar" in parts: return next((c["id"] for c in _get(who, "calendar", "users/me/calendarList").get("items", []) if c.get("primary")), "")
    return ""


def sign_out(who):
    """tells Google to end the access, then forgets it here; the client stays so that signing in again is one tap"""
    v = vault.get(f"google:{who}"); vault.drop(f"google:{who}"); _short.pop(who, None); LOGIN.pop(who, None)
    if not v: return True
    try: ask(U["revoke"], form=urllib.parse.urlencode({"token": v["refresh"]})); return True
    except (Refused, urllib.error.HTTPError): return False


def ready(conn):
    v = vault.get(f"google:{conn['who']}")
    if not v: return f"Sign in to your {conn['who']} Google account."
    return True if conn["part"] in v["parts"] else "This part was not ticked at the sign-in. Tap Connect and tick every box."


def check(conn):
    who, part = conn["who"], conn["part"]
    _get(who, part, *{"calendar": ("users/me/calendarList",), "mail": ("profile",), "drive": ("files",), "contacts": ("people/me/connections",)}[part], **{"calendar": {"maxResults": 1}, "drive": {"pageSize": 1, "fields": "files(id)"}, "contacts": {"pageSize": 1, "personFields": "names"}}.get(part, {}))
    return {"account": (vault.get(f"google:{who}") or {}).get("mail", ""), "missing": "", "name": name(who) if part == "drive" else ""}


def name(who):
    """the name on the Google account; two accounts may have the same one"""
    try: return clip(_get(who, "drive", "about", fields="user(emailAddress,displayName)").get("user", {}).get("displayName"), 80)
    except Exception: return ""


def sharing(who, id):
    """who can open one Drive file, as Google shows it to this account: [{who, role, by}], or Refused with what it hides"""
    try: r = [x for p in _pages(who, "drive", f"files/{id}/permissions", pageSize=100, supportsAllDrives="true", fields="nextPageToken,permissions(type,role,emailAddress,domain,displayName,permissionDetails)") for x in p.get("permissions", [])]
    except Refused as e:
        if e.kind == "denied": raise Refused("Google shows the sharing of this file only to its owner or an editor.", "denied") from None
        raise
    return [{"who": clip({"anyone": "anybody with the link", "domain": f"everybody at {x.get('domain')}"}.get(x["type"]) or x.get("emailAddress") or x.get("displayName") or "somebody without a name", 160), "role": {"reader": "can read", "commenter": "can comment", "writer": "can change it", "fileOrganizer": "can change it", "organizer": "manages it", "owner": "owns it"}.get(x["role"], x["role"]), "by": "through the folder above" if any(d.get("inherited") for d in x.get("permissionDetails") or []) else ""} for x in r]


def _pages(who, part, path, **q):
    while True:
        r = _get(who, part, path, **q); yield r
        if not r.get("nextPageToken"): return
        q["pageToken"] = r["nextPageToken"]


def _stamp(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() if s else 0


def event(e, cal):
    if e.get("status") == "cancelled" and not e.get("iCalUID"): return "gone", {"kind": "event", "cal": cal["id"], "ref": e["id"], "updated": _stamp(e.get("updated"))}
    s, t = e.get("start") or e.get("originalStartTime") or {}, e.get("end") or e.get("start") or e.get("originalStartTime") or {}; o = e.get("originalStartTime") or {}
    if not (s.get("dateTime") or s.get("date")): return "gone", {"kind": "event", "cal": cal["id"], "ref": e["id"], "updated": _stamp(e.get("updated"))}
    return "event", {"uid": e["iCalUID"], "ref": e["id"], "cal": cal["id"], "calendar": clip(cal.get("summary"), 80), "title": clip(e.get("summary")) or "(no title)", "start": s.get("dateTime") or s["date"], "end": t.get("dateTime") or t.get("date") or s["date"],
        "tz": s.get("timeZone", ""), "origin": (o.get("dateTime") or o.get("date") or "") if e.get("recurringEventId") else "", "status": e.get("status", "confirmed"), "busy": e.get("transparency") != "transparent", "place": clip(e.get("location")), "link": clip(e.get("htmlLink"), 600), "updated": _stamp(e.get("updated"))}


def read_calendar(conn, since):
    """the first read takes 30 days back to 180 ahead, later reads only what changed; once a week everything again, so the window moves with the days"""
    who, now = conn["who"], time.time(); fresh = not since or now - since["full"] > 6.5 * 86400; keys = {} if fresh else dict(since["cals"]); lo, hi = now - 30 * 86400, now + 180 * 86400
    iso = lambda t: dt.datetime.fromtimestamp(t, dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    for cal in [c for r in _pages(who, "calendar", "users/me/calendarList") for c in r.get("items", [])]:
        if cal.get("selected") is False or cal["id"] in conn.get("skip", []): continue
        path = f"calendars/{urllib.parse.quote(cal['id'], safe='')}/events"
        for key in (keys.get(cal["id"]), None):
            before = []
            try:
                for r in _pages(who, "calendar", path, singleEvents="true", maxResults=250, **({"syncToken": key} if key else {"timeMin": iso(lo), "timeMax": iso(hi)})):
                    done, items = r.get("nextSyncToken"), [event(e, cal) for e in r.get("items", [])]; yield {"items": items, "whole": {"cal": cal["id"], "lo": lo, "hi": hi, "before": before} if done and not key else None}; before += items
                    if done: keys[cal["id"]] = done
                break
            except urllib.error.HTTPError as e:
                if e.code != 410 or not key: raise                    # 410 = the bookmark is too old: read this calendar from the start
    yield {"items": [], "next": {"full": now if fresh else since["full"], "cals": keys}}


def _people(s):
    import email.utils
    return [[clip(n, 120), a.lower()] for n, a in email.utils.getaddresses([s or ""]) if "@" in a]


def message(m):
    h = {x["name"].lower(): x["value"] for x in m.get("payload", {}).get("headers", [])}; lab = set(m.get("labelIds", [])); frm = _people(h.get("from")) or [["", ""]]; ids = lambda s: re.findall(r"<[^<>\s]+>", s or "")
    return "mail", {"mid": (ids(h.get("message-id")) or [f"<gm:{m['id']}>"])[0], "refs": ids(h.get("references")) + ids(h.get("in-reply-to")), "gm": m["threadId"], "from": frm[0], "to": _people(h.get("to")) + _people(h.get("cc")), "subject": clip(h.get("subject")), "at": int(m["internalDate"]) / 1000,
        "text": clip(__import__("html").unescape(m.get("snippet", "")), 600), "bulk": bool("list-unsubscribe" in h or h.get("precedence", "").lower() in ("bulk", "list", "junk") or h.get("auto-submitted", "no").lower() != "no"), "mine": "SENT" in lab, "files": []}


def read_mail(conn, since):
    """the first read takes the last 30 days of the main inbox tab and what he sent (at most MAIL_MAX of each), later reads only new mail. Headers and Google's short preview, never whole messages"""
    who = conn["who"]; mark, ids = _get(who, "mail", "profile")["historyId"], None
    if since:
        try: ids = [m["message"]["id"] for r in _pages(who, "mail", "history", startHistoryId=since, historyTypes="messageAdded", maxResults=500) for h in r.get("history", []) for m in h.get("messagesAdded", []) if not NOISE & set(m["message"].get("labelIds", []))]
        except urllib.error.HTTPError as e:
            if e.code != 404: raise                                  # 404 = the bookmark is too old (Google keeps about a week)
            yield {"items": [], "note": "The last bookmark was too old for Google, so I read the last 30 days again; nothing is doubled."}
    if ids is None: ids = [m["id"] for q in ("in:inbox category:primary newer_than:30d", "in:sent newer_than:30d") for m in _get(who, "mail", "messages", q=q, maxResults=MAIL_MAX).get("messages", [])]
    ids = list(dict.fromkeys(ids))
    for i in range(0, len(ids), 50):
        page = []
        for x in ids[i:i + 50]:
            try: page.append(message(_get(who, "mail", f"messages/{x}", format="metadata", metadataHeaders=["From", "To", "Cc", "Subject", "Message-ID", "References", "In-Reply-To", "List-Unsubscribe", "Precedence", "Auto-Submitted"])))
            except urllib.error.HTTPError as e:
                if e.code != 404: raise                              # deleted since
        yield {"items": sorted(page, key=lambda p: p[1]["at"])}
    yield {"items": [], "next": mark}


_FILE = "id,name,mimeType,modifiedTime,webViewLink,trashed,size,ownedByMe,shared,parents,owners(emailAddress)"
def _file(f): return ("gone", {"kind": "file", "ref": f"drive:{f['id']}"}) if f.get("trashed") else ("file", {"ref": f"drive:{f['id']}", "title": clip(f["name"]), "type": f["mimeType"].rsplit(".", 1)[-1], "changed": f.get("modifiedTime", ""), "link": clip(f.get("webViewLink"), 600), "size": int(f.get("size") or 0), "shared": bool(f.get("shared")), "up": (f.get("parents") or [""])[0], "owner": clip((f.get("owners") or [{}])[0].get("emailAddress"), 160)})


def read_drive(conn, since):
    """names, dates and links, not the contents: the 300 newest first, then only what changed"""
    who = conn["who"]
    if not since:
        since = _get(who, "drive", "changes/startPageToken")["startPageToken"]
        for n, r in enumerate(_pages(who, "drive", "files", orderBy="modifiedTime desc", pageSize=100, q="trashed=false", fields=f"nextPageToken,files({_FILE})")):
            yield {"items": [_file(f) for f in r.get("files", [])]}
            if n == 2: break
        yield {"items": [], "next": since}; return
    try: yield from _changes(who, since)
    except urllib.error.HTTPError as e:
        if e.code not in (400, 404, 410): raise
        yield {"items": [], "note": "Google no longer knew where I had stopped, so I read the newest 300 again; nothing is doubled."}; yield from read_drive(conn, None)
def _changes(who, since):
    for r in _pages(who, "drive", "changes", pageToken=since, pageSize=200, fields=f"nextPageToken,newStartPageToken,changes(fileId,removed,file({_FILE}))"):
        yield {"items": [("gone", {"kind": "file", "ref": f"drive:{c['fileId']}"}) if c.get("removed") or not c.get("file") else _file(c["file"]) for c in r.get("changes", []) if c.get("fileId")], "next": r.get("newStartPageToken")}


def read_contacts(conn, since):
    q = {"personFields": "names,emailAddresses,phoneNumbers,organizations,metadata", "pageSize": 500, "requestSyncToken": "true"}
    for key in (since, None):
        try:
            for r in _pages(conn["who"], "contacts", "people/me/connections", **q, **({"syncToken": key} if key else {})):
                yield {"items": [("contact", {"ref": p["resourceName"], "name": clip((p.get("names") or [{}])[0].get("displayName"), 120), "emails": [clip(e.get("value"), 200).lower() for e in p.get("emailAddresses", [])], "phones": [clip(t.get("value"), 40) for t in p.get("phoneNumbers", [])],
                    "company": clip((p.get("organizations") or [{}])[0].get("name"), 120)}) for p in r.get("connections", []) if not p.get("metadata", {}).get("deleted")], "next": r.get("nextSyncToken")}
            return
        except urllib.error.HTTPError as e:
            if not key or not (e.code == 410 or "EXPIRED_SYNC_TOKEN" in e.body): raise
