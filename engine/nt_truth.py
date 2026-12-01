"""NINJATRADER TRUTH (day-nttruth 2026-12-01; owner's #1 complaint 11-30: the phone said "IN TRADE · SHORT · +$420 open" and "$0 today"
while NinjaTrader was flat and he was up ~$1,100). The phone only saw the BOT's record. This is NinjaTrader's own word, per account, for
the PC's core status post (tools/pc_report.py key "nt"; the NQ pages show it next to the bot's view and say so when the two differ).

Read only (never sends, arms, routes or sizes). Two NinjaTrader files, nothing else:
  le_feed/accounts.csv            LE_BarFeed, once a minute: cash, realized (NinjaTrader's RealizedProfitLoss = today's session), unrealized
  outgoing/<inst>_<acct>_Position.txt   NinjaTrader's ATI position files: LONG;2;25020.25 / SHORT;1;... / FLAT;0;0

tiny(folder, now, ids) -> {"t": newest row time, "a": [[l4, id, p, u, c, r, dt], ...]} or None
  l4  the account's last 4 digits (never the full name; engine/mffu_view.last4), None only when the PC id names it
  id  the PC account id this NinjaTrader account trades (mffu50k_eval, b25k_2, atlas, rapid ...) or None
  p   "F" flat | "L<n>" / "S<n>" long / short n contracts | "MIX" both sides on two contracts | None = unknown
      (a non-flat position file wins; else unrealized $0 on a fresh row or a FLAT file = "F"; a fresh row with unrealized money
      and no position file = None: there is a position, its side is not reported. No file never proves flat on its own.)
  u   unrealized $ (whole dollars) | c real cash balance (whole dollars) | r today's realized $ (whole dollars); None = not given
  dt  seconds this row is older than "t" (0 = written with the newest row); None = no accounts.csv row (position file only)
Sim / Playback / Backtest accounts are left out. At most MAX_ROWS rows, <= MAX_BYTES (~45 bytes a row). Never raises.

  python -m engine.nt_truth        what the PC would post now
"""
from __future__ import annotations

import json
import os
import sys
import time

MAX_ROWS = 6
MAX_BYTES = 360


def _d(x) -> dict:
    return x if isinstance(x, dict) else {}


def _usd(v):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return int(round(x)) if x == x and abs(x) != float("inf") else None


def _size(o) -> int:
    return len(json.dumps(o, separators=(",", ":")).encode("utf-8"))


def positions(folder: str) -> dict:
    """{account name: [{"side", "qty"}, ...]} from NinjaTrader's outgoing/*_<account>_Position.txt (every account). Never raises."""
    from .ninjatrader import parse_position
    out: dict = {}
    og = os.path.join(folder, "outgoing")
    try:
        names = os.listdir(og)
    except OSError:
        return out
    for n in names:
        low = n.lower()
        if not low.endswith("_position.txt"):
            continue
        stem = n[:-len("_position.txt")]
        if "_" not in stem:
            continue
        inst, acct = stem.split("_", 1)             # instrument names have no "_" (engine/ninjatrader.positions)
        if not inst or not acct:
            continue
        try:
            with open(os.path.join(og, n), encoding="utf-8", errors="replace") as fh:
                pos = parse_position(fh.read())
        except OSError:
            continue
        if pos:
            out.setdefault(acct.strip(), []).append({"side": pos["side"], "qty": int(pos.get("qty") or 0)})
    return out


def side_of(files: list | None, row: dict | None) -> str | None:
    """The p field (module doc): files = this account's position files, row = its accounts.csv row (with "fresh") or None."""
    files = files or []
    live = [f for f in files if f.get("side") in ("LONG", "SHORT") and int(f.get("qty") or 0) > 0]
    if live:
        sides = {f["side"] for f in live}
        if len(sides) > 1:
            return "MIX"
        return ("L" if "LONG" in sides else "S") + str(sum(int(f["qty"]) for f in live))
    u = _usd(_d(row).get("unrealized")) if row and row.get("fresh") else None
    if u is not None and u != 0:
        return None                                  # money is open on the account but no position file says which side
    if (row and row.get("fresh") and u == 0) or any(f.get("side") == "FLAT" for f in files):
        return "F"
    return None


def tiny(folder: str | None = None, now=None, ids: dict | None = None, max_bytes: int = MAX_BYTES) -> dict | None:
    """The "nt" block (module doc). ids = {NinjaTrader account name: PC account id}. None when NinjaTrader reports nothing."""
    try:
        from . import broker_balance as bb
        from .mffu_view import last4
        if folder is None:
            from .ninjatrader import default_folder
            folder = default_folder()
        if not folder or not os.path.isdir(folder):
            return None
        now = int(now if now is not None else time.time())
        rows = bb.read(folder=folder, now=now).get("rows") or {}
        pos = positions(folder)
        ids = {str(k).strip(): str(v)[:24] for k, v in _d(ids).items() if k and v}
        names = [n for n in list(rows) + [n for n in pos if n not in rows] if not bb.SIM.match(str(n).strip())]
        if not names:
            return None
        t = max((int(r["t"]) for n, r in rows.items() if n in names), default=None)
        out = []
        for n in names:
            pid = ids.get(n)
            if pid is None:                          # the same last 4 digits (the PC may know the name with another prefix)
                l4n = last4(n)
                pid = next((v for k, v in ids.items() if l4n and last4(k) == l4n), None)
            l4 = last4(n)
            if not l4 and not pid:
                continue                             # nothing safe to name it by: never the full name
            r = rows.get(n)
            out.append([l4, pid, side_of(pos.get(n), r), _usd(_d(r).get("unrealized")), _usd(_d(r).get("cash")),
                        _usd(_d(r).get("realized")), (t - int(r["t"])) if (r and t) else None])
        if not out:
            return None
        out.sort(key=lambda x: (x[1] is None, x[6] if x[6] is not None else 10 ** 9))   # the bot's own accounts first, then the freshest
        blk = {"t": t, "a": out[:MAX_ROWS]}
        while len(blk["a"]) > 1 and _size(blk) > max_bytes:
            blk["a"].pop()
        return blk
    except Exception:  # noqa: BLE001
        return None


def broker_ids(L: dict | None) -> dict:
    """{NinjaTrader account name: PC account id} from the PC's full live.json (engine/live_publish.build, BEFORE the privacy pass):
    every account's broker_account, ATLAS's account B (board.atlas.broker / pc.second's route). Never raises."""
    out: dict = {}
    try:
        L = _d(L)
        for a in L.get("accounts") or []:
            a = _d(a)
            if a.get("id") and a.get("broker_account") and a.get("source") not in ("cloud", "pc_blitz"):
                out.setdefault(str(a["broker_account"]).strip(), str(a["id"]))
        S = _d(_d(L.get("pc")).get("second"))
        ab = _d(_d(S.get("route")).get("account_b")) or _d(S.get("account_b"))
        nb = _d(_d(L.get("board")).get("atlas")).get("broker") or ab.get("account")
        if nb:
            out.setdefault(str(nb).strip(), "atlas")
    except Exception:  # noqa: BLE001
        pass
    return out


def main(argv=None) -> int:
    print(json.dumps(tiny(), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
