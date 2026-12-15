"""ONE-MINUTE order-flow summaries (night-1215-ofdata 2026-12-15, READ-ONLY, OFF unless switched on).

Why: every order-flow file the cloud gets is per 5 minutes (engine/ofsum: NQ_bars5m + NQ_fp5m). Execution studies, a calibrated
bar-based delta proxy (research/night-1215/ofdata) and any "inside the 5 minutes" rule need the flow per MINUTE. The PC holds
the whole tick year (data/ticks, engine/tickrec), so it writes one more small file per ET day next to the 5m summaries:

  logs/datapipe/days/<day>/of/NQ_of1m.csv.gz   one row per minute with trades:
      t     minute open (unix s)            o h l c   prices
      vol   contracts                        buy sell  aggressor buy / sell volume (ofsum's side; unk = vol - buy - sell)
      n     trades                           dmax dmin running delta (buy - sell) inside the minute: highest / lowest
      hb ha sell / buy volume AT the minute's high     lb la   sell / buy volume AT the minute's low
  ~1,380 rows a full CME day; ~25-40 KB gzip, ~10-15 KB inside an OFP2 page (engine/ofpack). Market data only.

How it travels: the cloud's ask {"what": "of1m", "since", "until"} (tools/data_pull.py --of1m) on the same ntfy data topic;
the PC answers ONE ask a night (engine/datafeed.maybe_answer, outside 01:50-16:00 ET, within DAILY_CAP minus OF_RESERVE) with up
to PAGES pages, each ONE OFP2 blob <= 1.85 MB, newest days first (a year ~ 2-4 pages). The cloud keeps them in data/pc_days/<day>/of/
and tools/of_backfill.save() packs them into the store with the 5m files.

SWITCH (OFF by default): `LE_OF1M=1` (env) or the file data/of1m.on (tracked: the lead commits it, the PC's auto-update brings
it) turns ON both the nightly build (engine/tickrec.autopilot, after the 5m summaries, budget-bound) and the answers.
`LE_OF1M=0` wins over the file. OFF = this module does nothing at all (no build, no message).
SAFETY: builds only in tickrec.in_window (never 02:00-16:05 ET on a weekday), time-boxed, writes only <root>/<day>/of/NQ_of1m.csv.gz
(atomic), imports nothing that can trade (no engine.ninjatrader / live / lit_live / tradovate), never raises into a caller.

    python -X utf8 -m engine.of1m status | build [--budget 600] | selftest
"""
from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import io
import json
import os
import re
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "NQ_of1m.csv.gz"
COLS = ("t", "o", "h", "l", "c", "vol", "buy", "sell", "n", "dmax", "dmin", "hb", "ha", "lb", "la")
TICK = 0.25
FLAG_FILE = os.path.join(ROOT, "data", "of1m.on")
BUDGET_S = 600              # one autopilot kick (the year ~ 2-3 kicks)
PAGES = 4                   # pages per answered ask (each one ntfy message)
KIND = "of1m"
_DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_PAGE_FILE = re.compile(r"^days/(\d{4}-\d{2}-\d{2})/of/NQ_of1m\.csv\.gz$")


def enabled(env=None, flag_file: str | None = None) -> bool:
    """The switch: LE_OF1M=0 off, =1 on, else on only when data/of1m.on exists. Never raises."""
    try:
        e = os.environ if env is None else env
        v = str(e.get("LE_OF1M", "")).strip()
        if v == "0":
            return False
        if v == "1":
            return True
        return os.path.exists(flag_file or FLAG_FILE)
    except Exception:  # noqa: BLE001
        return False


def _gz(raw: bytes) -> bytes:
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0, compresslevel=9) as g:
        g.write(raw)
    return buf.getvalue()


# ------------------------------------------------------------------------------------------------ ticks -> minutes
def minutes(x: pd.DataFrame) -> pd.DataFrame:
    """One ET day of ticks (engine.tickrec columns: t_ns, root, price, size, side[, bid, ask]) -> the per-minute frame (COLS)."""
    from .ofsum import pick_root
    x = pick_root(x)
    if x.empty:
        return pd.DataFrame(columns=list(COLS))
    x = x.sort_values("t_ns", kind="stable")
    t = (x.t_ns.to_numpy(np.int64) // 10**9) // 60 * 60
    px = x.price.to_numpy(float)
    pk = np.rint(px / TICK).astype(np.int64)
    sz = x["size"].to_numpy(np.int64)
    sd = np.sign(x.side.to_numpy(np.int64))
    um, bi = np.unique(t, return_inverse=True)
    nb = len(um)
    idx = np.arange(len(px))
    first = np.full(nb, len(px), np.int64)
    np.minimum.at(first, bi, idx)
    last = np.zeros(nb, np.int64)
    np.maximum.at(last, bi, idx)
    hi = np.full(nb, np.iinfo(np.int64).min)
    np.maximum.at(hi, bi, pk)
    lo = np.full(nb, np.iinfo(np.int64).max)
    np.minimum.at(lo, bi, pk)
    sv = sz * sd
    buy = np.bincount(bi, weights=sz * (sd > 0), minlength=nb)
    sell = np.bincount(bi, weights=sz * (sd < 0), minlength=nb)
    vol = np.bincount(bi, weights=sz, minlength=nb)
    n = np.bincount(bi, minlength=nb)
    cs = np.cumsum(sv)
    base = cs[first] - sv[first]                       # the running delta just before each minute's first trade
    run = cs - base[bi]                                # running delta inside the minute
    dmax = np.full(nb, np.iinfo(np.int64).min)
    np.maximum.at(dmax, bi, run)
    dmin = np.full(nb, np.iinfo(np.int64).max)
    np.minimum.at(dmin, bi, run)
    at_h, at_l = pk == hi[bi], pk == lo[bi]
    hb = np.bincount(bi, weights=sz * (sd < 0) * at_h, minlength=nb)
    ha = np.bincount(bi, weights=sz * (sd > 0) * at_h, minlength=nb)
    lb = np.bincount(bi, weights=sz * (sd < 0) * at_l, minlength=nb)
    la = np.bincount(bi, weights=sz * (sd > 0) * at_l, minlength=nb)
    i = lambda a: np.asarray(a).astype(np.int64)  # noqa: E731
    return pd.DataFrame({"t": um, "o": px[first], "h": hi * TICK, "l": lo * TICK, "c": px[last], "vol": i(vol), "buy": i(buy),
                         "sell": i(sell), "n": i(n), "dmax": i(dmax), "dmin": i(dmin), "hb": i(hb), "ha": i(ha), "lb": i(lb), "la": i(la)})


def to_bytes(m: pd.DataFrame) -> bytes:
    return _gz(m[list(COLS)].to_csv(index=False, lineterminator="\n").encode("ascii"))


def write_1m(day: str, out_root: str, x: pd.DataFrame | None = None, force: bool = False) -> dict:
    """<out_root>/<day>/of/NQ_of1m.csv.gz (atomic). -> {"day", "ok", ...}; never raises."""
    try:
        p = os.path.join(out_root, day, "of", NAME)
        if os.path.exists(p) and not force:
            return {"day": day, "ok": True, "skipped": True}
        if x is None:
            from . import tickrec
            x = tickrec.read_day(day)
        if x is None:
            return {"day": day, "ok": False, "why": "no tick file"}
        m = minutes(x)
        if m.empty:
            return {"day": day, "ok": False, "why": "no NQ trades"}
        b = to_bytes(m)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".tmp", "wb") as fh:
            fh.write(b)
        from . import fsutil
        fsutil.replace(p + ".tmp", p)
        return {"day": day, "ok": True, "rows": int(len(m)), "bytes": len(b)}
    except Exception as e:  # noqa: BLE001
        return {"day": day, "ok": False, "why": f"{e.__class__.__name__}: {str(e)[:120]}"}


def build_1m(budget_s: float = BUDGET_S, out_root: str | None = None, now: dt.datetime | None = None, env=None,
             days: list | None = None, reader=None) -> dict:
    """The nightly step (engine/tickrec.autopilot): NQ_of1m for every finished tick day that lacks it (or whose tick file is newer),
    NEWEST first (the cloud asks newest first), until budget_s. Only when enabled() and tickrec.in_window. Never raises."""
    try:
        if not enabled(env):
            return {"ran": False, "why": "off (LE_OF1M=1 or data/of1m.on turns it on)"}
        from . import tickrec
        et = (now or dt.datetime.now(tickrec.ET)).astimezone(tickrec.ET)
        if not tickrec.in_window(et):
            return {"ran": False, "why": "trading hours"}
        root = out_root or os.path.join(ROOT, "logs", "datapipe", "days")
        today = et.date().isoformat()
        t0, made, failed, left = time.time(), 0, 0, 0
        for d in sorted(days if days is not None else tickrec.nq_days(), reverse=True):
            if d >= today:
                continue
            p = os.path.join(root, d, "of", NAME)
            stale = False
            if os.path.exists(p):
                if days is not None:
                    continue
                try:
                    tp = tickrec._day_path(d, ".parquet")
                    tp = tp if os.path.exists(tp) else tickrec._day_path(d, ".csv.gz")
                    stale = os.path.getmtime(tp) > os.path.getmtime(p) + 1
                except OSError:
                    stale = False
                if not stale:
                    continue
            if time.time() - t0 > budget_s:
                left += 1
                continue
            r = write_1m(d, root, x=reader(d) if reader else None, force=stale)
            made += 1 if r.get("ok") else 0
            failed += 0 if r.get("ok") else 1
        return {"ran": True, "made": made, "failed": failed, "left": left}
    except Exception as e:  # noqa: BLE001
        return {"ran": False, "error": f"{e.__class__.__name__}: {str(e)[:80]}"}


# ------------------------------------------------------------------------------------------------ the page (PC) / extract (cloud)
def days_held(root: str) -> list:
    try:
        return sorted(d for d in os.listdir(root) if _DAY.match(d) and os.path.exists(os.path.join(root, d, "of", NAME)))
    except OSError:
        return []


def build_page(since: str, until: str | None, root: str, max_bytes: int, now: int | None = None) -> tuple:
    """(OFP2 blob, meta) of the NQ_of1m files since..until, NEWEST first, blob <= max_bytes; "more" = older days wait."""
    from . import ofpack
    now = int(now if now is not None else time.time())
    days = [d for d in days_held(root) if since <= d and (not until or d <= until)]
    days.sort(reverse=True)
    files, est, more = {}, 0, False
    for d in days:
        b = open(os.path.join(root, d, "of", NAME), "rb").read()
        if files and est + int(len(b) * 0.6) > max_bytes:          # gzip -> OFP2 is ~0.3-0.5: a safe guess, trimmed below
            more = True
            break
        files[f"days/{d}/of/{NAME}"] = b
        est += int(len(b) * 0.6)
    blob = ofpack.pack(files) if files else b""
    while len(blob) > max_bytes and len(files) > 1:
        files.pop(min(files))
        more = True
        blob = ofpack.pack(files)
    got = sorted(p.split("/")[1] for p in files)
    meta = {"v": 1, "kind": "le-data", "what": KIND, "enc": "ofp2", "made_t": now, "since": since, "days": len(got),
            "from": got[0] if got else None, "to": got[-1] if got else None, "more": bool(more), "partial": [],
            "bytes": len(blob), "sha256": hashlib.sha256(blob).hexdigest() if blob else None, "bars": {}, "trades": 0}
    if until:
        meta["until"] = until
    return blob, meta


def extract(blob: bytes, out_dir: str) -> list:
    """An of1m page -> out_dir/<day>/of/NQ_of1m.csv.gz. Only that name (engine/ofpack checks every sha256); every file must
    gunzip to a CSV with the COLS header. -> days written. Raises ValueError (nothing written) on anything else."""
    from . import ofpack
    files = ofpack.unpack(blob)
    ok = {}
    head = (",".join(COLS) + "\n").encode()
    for p, b in files.items():
        m = _PAGE_FILE.match(p)
        if not m:
            raise ValueError(f"unexpected file in the of1m page: {p[:80]}")
        try:
            raw = gzip.decompress(b)
        except (OSError, EOFError) as e:
            raise ValueError(f"{p}: not gzip") from e
        if not raw.startswith(head):
            raise ValueError(f"{p}: not an of1m table")
        ok[m.group(1)] = b
    for d, b in sorted(ok.items()):
        fp = os.path.join(out_dir, d, "of", NAME)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp + ".tmp", "wb") as fh:
            fh.write(b)
        from . import fsutil
        fsutil.replace(fp + ".tmp", fp)
    return sorted(ok)


def read(day_dir: str) -> pd.DataFrame | None:
    """<day>/of/NQ_of1m.csv.gz (or <day>) -> DataFrame, or None."""
    d = day_dir if os.path.basename(day_dir.rstrip("/\\")) == "of" else os.path.join(day_dir, "of")
    try:
        return pd.read_csv(os.path.join(d, NAME))
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------------------------------------ the answer (PC child)
def answer(req: dict, now: int, w: str, env, http_fn, dp_work, max_zip: int, also: list, sleep=None) -> dict:
    """ONE "of1m" ask -> up to PAGES pages (each one ntfy message), newest days first, never past DAILY_CAP - OF_RESERVE
    answers today. Sent rows carry "p1m" (not "page"), so the 5m "of" ask of the same night is not held back. Never raises."""
    from . import datafeed as DF
    sleep = sleep or time.sleep
    out = {"ok": False, "req": req.get("id"), "days": 0, "pages": 0}
    if not enabled(env):
        out["why"] = "off"
        return out
    root = os.path.join(dp_work or os.path.join(ROOT, "logs", "datapipe"), "days")
    since, until = str(req.get("since")), req.get("until")
    day = DF._et(now).date().isoformat()
    used = sum(1 for s_ in (DF._state(w).get("sent") or []) if s_.get("day") == day)
    budget = max(1, min(PAGES, DF.DAILY_CAP - DF.OF_RESERVE - used))
    for page in range(1, budget + 1):
        try:
            blob, meta = build_page(since, until, root, max_zip, now)
            meta.update(req=str(req.get("id")), page=page, code=DF._code(ROOT))
            if also:
                meta["also"] = also
            if meta["more"] and page == budget:
                meta["more_tomorrow"] = True
            ok, why, _j = DF.send(blob, meta, env, http_fn)
        except Exception as e:  # noqa: BLE001
            ok, why, meta = False, f"{e.__class__.__name__}: {str(e)[:160]}", {"days": 0, "more": False}
        po = {"ok": ok, "why": why, "req": req.get("id"), "days": meta.get("days", 0), "bytes": meta.get("bytes"),
              "first": meta.get("from"), "last": meta.get("to"), "more": meta.get("more")}
        DF._record_sent(w, now, po, [req.get("id"), *also])
        if ok:                                                       # mark the row: an of1m page, not an "of" page
            st = DF._state(w)
            if st.get("sent"):
                st["sent"][-1]["p1m"] = page
                DF._write_json(os.path.join(w, "state.json"), st)
        DF.log(f"of1m answer {req.get('id')} page {page}: ok {ok} days {po['days']} ({po['first']}..{po['last']}) more {po['more']} "
               f"{'' if ok else why}", w)
        if not ok:
            out["why"] = why
            break
        out.update(ok=True, pages=page, days=out["days"] + int(po["days"] or 0), more=bool(po["more"]))
        if not po["more"] or not po["first"]:
            break
        until = (dt.date.fromisoformat(str(po["first"])) - dt.timedelta(days=1)).isoformat()
        sleep(DF.OF_PAGE_GAP_S)
    return out


def answered_tonight(st: dict, now) -> bool:
    """An of1m page went out this answering night (datafeed.of_night): a second of1m ask waits for tomorrow."""
    from . import datafeed as DF
    try:
        n = DF.of_night(now)
        return any("p1m" in s_ and DF.of_night(int(DF._num(s_.get("t")))) == n for s_ in (st.get("sent") or []))
    except Exception:  # noqa: BLE001
        return True


# ------------------------------------------------------------------------------------------------ selftest / CLI
def selftest() -> bool:
    from . import ofsum, ofpack
    x = ofsum.synth_day(n=60_000)
    m = minutes(x)
    sd = np.sign(x.side.to_numpy())
    assert int(m.vol.sum()) == int(x["size"].sum())
    assert int(m.buy.sum()) == int(x["size"][sd > 0].sum()) and int(m.sell.sum()) == int(x["size"][sd < 0].sum())
    assert (m.dmax >= m.dmin).all() and (m.h >= m.l).all()
    assert ((m.buy - m.sell) <= m.dmax).all() and ((m.buy - m.sell) >= m.dmin).all()
    assert (m.hb + m.ha <= m.vol).all() and (m.lb + m.la <= m.vol).all()
    b = to_bytes(m)
    files = {f"days/2026-11-02/of/{NAME}": b}
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        assert extract(ofpack.pack(files), td) == ["2026-11-02"]
        back = read(os.path.join(td, "2026-11-02"))
        assert back is not None and len(back) == len(m)
    print(f"of1m selftest ok: {len(m)} minutes, {len(b):,} B gzip, {len(ofpack.pack(files)):,} B OFP2")
    return True


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="python -m engine.of1m")
    ap.add_argument("cmd", choices=("status", "build", "selftest"), nargs="?", default="status")
    ap.add_argument("--budget", type=float, default=BUDGET_S)
    a = ap.parse_args(argv)
    if a.cmd == "selftest":
        return 0 if selftest() else 1
    root = os.path.join(ROOT, "logs", "datapipe", "days")
    if a.cmd == "build":
        print(json.dumps(build_1m(a.budget, root)))
        return 0
    held = days_held(root)
    print(json.dumps({"enabled": enabled(), "flag_file": os.path.exists(FLAG_FILE), "days": len(held),
                      "first": held[0] if held else None, "last": held[-1] if held else None}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
