"""CHART LINK (night-1225-chart-live): the owner's own NQ price for the chart in the normal Olympus app on his phone, over his private
Tailscale link. Market data only: no account, no position, no order, no bot name. docs/CHART_LIVE_LINK.md (setup, red team).

The Olympus app is a page of SITE_ORIGIN; this server is https://<pc>.<tailnet>.ts.net (tailscale serve). A browser lets a page read
another site's answer only when that answer names the page's site, so these two routes, and nothing else on this server, name it:

  GET /api/chartlink/bars            the start of a chart: 5-minute bars of the last ~33 h from the bot's memory (prices only) and today's
                                     bars with volume at each 2-point price (engine/livefp's child wrote them), plus "building"
  GET /api/chartlink/now?epoch=&n=   about once a second: the last 3 bars, last price and its time; cells only where something traded
                                     since row n of this epoch, as totals (a lost answer costs nothing, a repeated one changes nothing)

Who may ask (refuse()): engine/live_site.private_why (the PC itself or a device signed in to the owner's Tailscale; never Funnel, another
tunnel or the home WiFi) AND the asking page is exactly SITE_ORIGIN or this server's own page. No credentials, no preflight answer, GET
only, no parameter reaches a file name.

Never slows the bot: no thread, nothing scheduled, no work unless a phone asked in that second. One ask reads only the new end of today's
le_ticks file (READ_MAX bytes at most; the first one finds the start of the previous bar by binary search), answers inside CACHE_S share
one read, and a reader that is busy is not waited for. It opens files for reading only, imports nothing that trades and never raises.

OFF until the owner's double-click: tools/bat/LIVE_LINK.bat writes ~/.olympus/chartlink.json {"enabled": true}, UNDO_LIVE_LINK.bat removes it.
LE_CHARTLINK=0 switches it off whatever the file says (=1 on: tests). Tests: tests/test_chartlink.py.
"""
from __future__ import annotations

import datetime as dt
import itertools
import json
import math
import os
import threading
import time

from fastapi import Request
from fastapi.responses import Response

from engine import livefp as F

ENV = "LE_CHARTLINK"
SITE_ORIGIN = "https://dcondax1-wq.github.io"
BARS_PATH, NOW_PATH = "/api/chartlink/bars", "/api/chartlink/now"
TF = 300
KEEP = 3                         # bars in one light answer
CACHE_S = 0.7
READ_MAX = 1 << 20               # bytes one ask may read; the rest on the next one ("behind")
JUMP = 3 << 20                   # further behind than this (nobody looked for a while): start again at the previous bar
SEEKS = 40
LOOK_BACK_D = 4                  # no file today (weekend): the newest one of the last days
CHART_MAX = 6_000_000
_EPOCH = itertools.count(1)


def cfg_path() -> str:
    """The switch, outside the repo with LIVE_LINK's other settings (%USERPROFILE%\\.olympus, OLYMPUS_HOME overrides)."""
    return os.path.join(os.environ.get("OLYMPUS_HOME") or os.path.join(os.path.expanduser("~"), ".olympus"), "chartlink.json")


def enabled() -> bool:
    v = os.environ.get(ENV, "").strip()
    if v in ("0", "1"):
        return v == "1"
    try:
        with open(cfg_path(), encoding="utf-8-sig") as fh:
            return json.load(fh).get("enabled") is True
    except Exception:  # noqa: BLE001
        return False


# ------------------------------------------------------------------------------------------------ who may ask
def refuse(client, headers) -> str | None:
    """None = answer; else why not. Pure."""
    from engine import live_site
    h = {str(k).lower(): str(v) for k, v in headers.items()}
    why = live_site.private_why(client, h)
    if why:
        return why
    o = h.get("origin", "").strip()
    if o:
        host = (h.get("x-forwarded-host") or h.get("host", "")).strip().lower()
        if o == SITE_ORIGIN or (host and o.lower() in ("https://" + host, "http://" + host)):
            return None
        return "refused: only the Olympus app may read this"
    if h.get("sec-fetch-site", "").strip().lower() in ("cross-site", "same-site"):
        return "refused: asked by another web site"
    return None


def reply_headers(headers) -> dict:
    """The one cross-origin permission this server gives: SITE_ORIGIN, by name, never *, never with credentials."""
    out = {"Cache-Control": "no-store", "Vary": "Origin", "X-Content-Type-Options": "nosniff"}
    if str(headers.get("origin") or "").strip() == SITE_ORIGIN:
        out["Access-Control-Allow-Origin"] = SITE_ORIGIN
    return out


# ------------------------------------------------------------------------------------------------ the newest bars
class Reader:
    """Reads the end of the recorder's NQ file on request. look() is one bounded step."""

    def __init__(self, nd=None, clock=time.time):
        self.nd, self.clock = nd, clock
        self.lock = threading.Lock()
        self.path = None
        self._fresh("")

    def _fresh(self, sym):
        self.epoch = "%x-%d" % (int(self.clock() * 1000), next(_EPOCH))
        self.st, self.touch, self.n, self.off, self.first = F.new_state("", ""), {}, 0, 0, 0
        self.last_ms, self.behind, self.at, self.sym = None, False, 0.0, sym

    def _dir(self):
        nd = self.nd or F.nt_dir()
        return os.path.join(nd, "le_ticks") if nd else None

    def _file(self, d, now):
        for back in range(LOOK_BACK_D + 1):
            day = dt.datetime.fromtimestamp(now, F.ET).date() - dt.timedelta(days=back)
            p = os.path.join(d, f"NQ_{day:%Y-%m-%d}.csv")
            if os.path.isfile(p):
                return p
        return None

    def _sym(self, d):
        try:
            with open(os.path.join(d, "instruments.txt"), encoding="utf-8") as fh:
                for ln in fh.read(4096).splitlines():
                    if ln.strip().upper().startswith("NQ "):
                        return ln.strip()[:24]
        except OSError:
            pass
        return "NQ"

    @staticmethod
    def _seek(path, size, t_ms):
        """The offset of the first line at or after t_ms (a line start), by binary search."""
        lo, hi = 0, size
        with open(path, "rb") as fh:
            for _ in range(SEEKS):
                if hi - lo < 4096:
                    break
                mid = (lo + hi) // 2
                fh.seek(mid)
                fh.readline()
                r = F._parse(fh.readline().decode("ascii", "replace"))
                if r is None or r[0] >= t_ms:
                    hi = mid
                else:
                    lo = mid
            fh.seek(lo)
            if lo:
                fh.readline()
            while True:
                at = fh.tell()
                ln = fh.readline()
                if not ln:
                    return at
                r = F._parse(ln.decode("ascii", "replace"))
                if r and r[0] >= t_ms:
                    return at

    def _last_ms(self, path, size):
        with open(path, "rb") as fh:
            fh.seek(max(0, size - 4096))
            for ln in reversed(fh.read().split(b"\n")[:-1]):
                r = F._parse(ln.decode("ascii", "replace"))
                if r and r[0] < (self.clock() + 600) * 1000:
                    return r[0]
        return None

    def _open(self, path, size, sym):
        rolled = self.sym and sym != self.sym
        self._fresh(sym)
        self.path = path
        if rolled:                                                       # never one bar of two contracts: only trades after the roll
            self.off = size
            return
        last = self._last_ms(path, size)
        if last is None:
            return
        self.first = last // 1000 // TF * TF - (KEEP - 1) * TF
        self.off = self._seek(path, size, self.first * 1000)

    def look(self):
        """Read what is new. Never raises; a file that cannot be read keeps the last answer (its own time says how old)."""
        now = self.clock()
        if 0 <= now - self.at < CACHE_S:
            return
        try:
            d = self._dir()
            path = self._file(d, now) if d else None
            if not path:
                return
            sym, size = self._sym(d), os.path.getsize(path)
            if self.path and path != self.path and sym == self.sym and path > self.path and size < JUMP and os.path.isfile(self.path) \
                    and os.path.getsize(self.path) - self.off < JUMP:
                self._read(self.path, os.path.getsize(self.path))       # midnight: yesterday's last trades, then the new file, same epoch
                if not self.behind:
                    self.path, self.off = path, 0
                    self._read(path, size)
            else:
                if path != self.path or sym != self.sym or size < self.off or size - self.off > JUMP or (self.last_ms is None and not self.off):
                    self._open(path, size, sym)
                self._read(path, size)
            self.at = now
        except OSError:
            return

    def _read(self, path, size):
        self.behind = False
        if size <= self.off:
            return
        with open(path, "rb") as fh:
            fh.seek(self.off)
            raw = fh.read(min(READ_MAX, size - self.off))
        end = raw.rfind(b"\n") + 1
        if not end:
            return                                                       # a line still being written
        ahead = (self.clock() + 600) * 1000
        rows = [r for r in map(F._parse, raw[:end].decode("ascii", "replace").splitlines())
                if r and self.first * 1000 <= r[0] < ahead and abs(r[1] / F.TICK - round(r[1] / F.TICK)) < 1e-6]
        self.off += end
        self.behind = size - self.off > 4096
        F.feed(self.st, rows)
        for t_ms, px, _sz, _b, _a in rows:
            self.n += 1
            self.touch.setdefault(t_ms // 1000 // TF * TF, {})[px // 2 * 2] = self.n
            if self.last_ms is None or t_ms > self.last_ms:
                self.last_ms = t_ms
        keys = sorted(self.st["bars"], key=int)
        for k in keys[:-KEEP - 1]:
            self.st["bars"].pop(k)
            self.touch.pop(int(k), None)

    def answer(self, epoch="", n=0) -> dict:
        if self.last_ms is None:
            return {"ok": False, "why": "no NQ trade recorded yet"}
        since = n if epoch == self.epoch and 0 <= n <= self.n else 0
        bars = []
        for r in F.chart_rows(self.st)[-KEEP:]:
            t = self.touch.get(r[0], {})
            bars.append(r[:7] + [[c for c in r[7] if t.get(c[0], 0) > since]])
        return {"ok": True, "v": 1, "epoch": self.epoch, "n": self.n, "sym": self.sym, "last": self.st["last_px"], "last_ms": self.last_ms,
                "behind": self.behind, "server_ms": int(self.clock() * 1000), "bars": bars}


READER = Reader()
_S: dict = {"bot": None, "out": F.OUT_DIR, "spawn": None}


def now_body(epoch="", n=0) -> dict:
    if not READER.lock.acquire(timeout=0.5):
        return {"ok": False, "why": "busy"}
    try:
        READER.look()
        return READER.answer(str(epoch)[:40], n)
    finally:
        READER.lock.release()


def bot_rows(bot) -> list:
    """The bot's own closed 5-minute bars, prices only (engine/live.BOT.bars_tail: a list it replaces whole, never edits)."""
    out = []
    for b in list(getattr(bot, "bars_tail", None) or [])[-400:]:
        try:
            r = [int(b["time"]), float(b["open"]), float(b["high"]), float(b["low"]), float(b["close"])]
            if all(map(math.isfinite, r)):
                out.append(r)
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
    return out


def bars_body(now=None) -> bytes:
    """The answer as bytes: chart.json goes out as the child wrote it, never parsed in the trading process."""
    now = time.time() if now is None else now
    raw, made, tick, building = b'{"rows":[]}', 0.0, 0.0, False
    p = os.path.join(_S["out"], "chart.json")
    try:
        if os.path.getsize(p) <= CHART_MAX:
            with open(p, "rb") as fh:
                got = fh.read()
            if F.chart_whole(got):                                       # damaged (a power cut) = as if it were not there: built again, never sent
                raw, made = got, os.path.getmtime(p)
    except OSError:
        pass
    f = F.tick_file(F.et_day(now), READER.nd or F.nt_dir())
    if f:
        tick = os.path.getmtime(f)
    behind = b'"behind":true' in raw[:64]
    if tick and (behind or tick > made + F.REFRESH_S):
        F.kick(now, _S["out"], _S["spawn"], refresh=2.0 if behind else F.REFRESH_S)
        building = True
    head = json.dumps({"ok": True, "v": 1, "server_ms": int(now * 1000), "building": building, "bars": bot_rows(_S["bot"])}, separators=(",", ":"))
    return head[:-1].encode() + b',"fp":' + raw + b"}"


def install(app, bot=None):
    """server.py, inside a try: the two GET routes. text/plain on purpose: engine/hidden_bots re-reads every JSON answer, and there is no
    bot in these."""
    _S["bot"] = bot

    def answer(request, make):
        h = request.headers
        why = refuse(getattr(request.client, "host", "") or "", h)
        if why:
            code, body = 403, json.dumps({"ok": False, "why": why})
        elif not enabled():
            code, body = 503, json.dumps({"ok": False, "why": "off: double-click tools\\bat\\LIVE_LINK.bat on the PC once"})
        else:
            try:
                code, body = 200, make()
            except Exception as e:  # noqa: BLE001
                code, body = 200, json.dumps({"ok": False, "why": e.__class__.__name__})
        return Response(body, status_code=code, media_type="text/plain", headers=reply_headers(h) if code != 403 else {"Cache-Control": "no-store", "Vary": "Origin"})

    @app.get(BARS_PATH)
    def chartlink_bars(request: Request):
        return answer(request, bars_body)

    @app.get(NOW_PATH)
    def chartlink_now(request: Request, epoch: str = "", n: str = "0"):
        return answer(request, lambda: json.dumps(now_body(epoch, int(n) if n.isdigit() and len(n) < 12 else 0), separators=(",", ":")))
