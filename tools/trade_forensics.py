#!/usr/bin/env python3
"""TRADE FORENSICS (night-aegis-autopsy 2026-12-10, PROJECT AEGIS Doc 1): the 25-field forensic record of every trade of one
trading day, assembled ON THE PC from the PC's own files, so the next autopsy has evidence instead of a 12-hour ntfy cache.

READ ONLY: it never places, changes or cancels an order, never writes into NinjaTrader's folders, never opens the network.
It writes one JSON file (research/aegis/forensics/<date>.json by default). Account names appear only as their last 4 characters.

    python -X utf8 tools/trade_forensics.py --date 2026-12-09                 every trade of that trading day
    python -X utf8 tools/trade_forensics.py --date 2026-12-09 --at 09:30      only the trade(s) that entered at 09:30 ET
    python -X utf8 tools/trade_forensics.py --date 2026-12-09 --pack logs/datapipe/days     from the PC's day packs instead
           (engine/datapipe: <pack>/<day>/trades.jsonl.gz, fills.jsonl.gz, bars/, gaps.json; in the cloud: data/pc_days after
           python tools/data_pull.py --latest). Packs of the days before <day> give the replay its history.
    options: --root PATH   the bot folder (default: this repo)      --nt PATH   Documents\\NinjaTrader 8 (default: the bot's own)
             --out PATH    output file                              --no-replay skip the strategy re-run (fields 5-10)
             --print       also print a short table                     --pack DIR  a folder of datapipe day folders

Sources (each optional: a field with no source is "insufficient" and names the file that would settle it):
  books    data/live_state*.json: the 50K bot's ledger (LIT + the ATLAS combo lane), ATLAS's account B, the Rapid / combo lanes,
           the extra accounts: entry rows (side, qty, model entry, stop, target, member, route time), exit rows (reason, $), closes
  fills    engine/datapipe.day_fills: logs/ninjatrader_oif*.log + logs/exec_audit (send / ack / fill times, fill price, the real
           stop / target fill, slippage in ticks)
  bars     <nt>\\le_feed\\<ROOT>_5m.csv + _1m.csv (what the bot decided on), else data/nt_bars/NQ_5m.csv, else data/NQ_5m.csv
  feed     the bar files themselves (is the signal bar there, missing 1m bars in the hour before) + le_feed\\le_feed_log.txt
  version  git HEAD of the root, the bot's start time from data/live_state.json, sha256 of second_model.json / live_model.json
  replay   the research code the bot runs (tools/second_md.md_cands, tools/second_ema.candidates) on the bars cut at the entry,
           fed the way the bot's 5m-open probe feeds it (closed bars + one flat bar at the open): the level swept, the sweep
           extreme, ATR, the CISD level, the EMA / MACD conditions. LIT trades: data/lit_journal.jsonl when it has the trade.

Fields (the AEGIS list): signal_time, candle_times, contract, strategy_version, liquidity_level, sweep_extreme, sweep_distance, atr,
cisd_level, conditions, intended_entry, fill, stop, target, risk_per_contract, qty_per_account, fees_slippage, mfe, mae,
exit_reason, account_loss, fleet_loss, feed_freshness, order_ack_latency, live_vs_backtest. Each is
{"value", "status": "evidence" | "computed" | "insufficient", "source", "settle"}. Per trade also: "not_filled" (entries sent but
never filled: an unbacked slot, a refused order; listed, never counted as exposure), "unbooked_fills" (broker entry fills on
a lane with no ledger row for that signal), "not_routed" (packs: the bot's own reason
a lane skipped this signal, e.g. a size-0 best-day cap). "flags" lists what a human should look at;
the classification itself (VALID STRATEGY LOSS / INVALID SIGNAL / EXECUTION ERROR / RISK ALLOCATION ERROR / INSUFFICIENT EVIDENCE)
stays a human call. Tests: python -X utf8 -m tests.test_trade_forensics
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
ET = ZoneInfo("America/New_York")
TICK, PV, COMM = 0.25, 2.0, 1.90          # MNQ: $2 a point, MFFU $1.90 a micro round trip (the research cost)
PROBE_MAX_S = 45                          # engine/account_b.MAX_AGE_S: an ATLAS entry goes out at most 45 s after its 5m open
FIELDS = ("signal_time", "candle_times", "contract", "strategy_version", "liquidity_level", "sweep_extreme", "sweep_distance", "atr",
          "cisd_level", "conditions", "intended_entry", "fill", "stop", "target", "risk_per_contract", "qty_per_account",
          "fees_slippage", "mfe", "mae", "exit_reason", "account_loss", "fleet_loss", "feed_freshness", "order_ack_latency",
          "live_vs_backtest")
MEMBER = {"ema_lon_vix": "EMA", "macd_sweep": "MACD", "sr_nyreclaim": "S/R", "lit": "LIT"}
KEY_OF = {v: k for k, v in MEMBER.items()}


# ------------------------------------------------------------------------------------------------ small helpers
def et_str(t, fmt="%Y-%m-%d %H:%M:%S") -> str | None:
    try:
        return dt.datetime.fromtimestamp(float(t), ET).strftime(fmt)
    except (TypeError, ValueError, OSError, OverflowError):
        return None


def trading_day(t) -> str:
    """18:00 ET opens the next trading day (engine/live.trading_day)."""
    return str((dt.datetime.fromtimestamp(int(t), ET) + dt.timedelta(hours=6)).date())


def num(x, d=None):
    try:
        v = float(x)
        return v if v == v and abs(v) != float("inf") else d
    except (TypeError, ValueError):
        return d


def mask(name) -> str:
    s = "".join(ch for ch in str(name or "") if ch.isalnum())
    return ("..." + s[-4:]) if s else ""


def F(value=None, status="insufficient", source=None, settle=None) -> dict:
    """One field. A value of None is always "insufficient"."""
    if value is None:
        status = "insufficient"
    out = {"value": value, "status": status}
    if source:
        out["source"] = source
    if settle and status == "insufficient":
        out["settle"] = settle
    return out


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def sha12(path) -> str | None:
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()[:12]
    except OSError:
        return None


# ------------------------------------------------------------------------------------------------ books (the bot's ledgers)
def _ledgers(blob, path=""):
    """Every (book path, ledger list, closes list, prov dict) inside a state blob (a lane file, or a file of several accounts)."""
    out = []
    if isinstance(blob, dict):
        if isinstance(blob.get("ledger"), list):
            prov = blob.get("prov") if isinstance(blob.get("prov"), dict) else blob.get("second_prov")
            out.append((path, blob["ledger"], blob.get("closes") if isinstance(blob.get("closes"), list) else [],
                        prov if isinstance(prov, dict) else {}))
        for k, v in blob.items():
            if k in ("ledger", "closes", "prov", "second_prov", "seen", "log"):
                continue
            if isinstance(v, (dict, list)) and path.count("/") < 3:
                out += _ledgers(v, f"{path}/{k}" if path else str(k))
    elif isinstance(blob, list) and path.count("/") < 3:
        for i, v in enumerate(blob[:50]):
            if isinstance(v, dict):
                out += _ledgers(v, f"{path}[{i}]")
    return out


def book_label(fname: str, sub: str) -> str:
    """A readable book name from the state file (never an account id): live_state.json = the 50K bot (LIT + its ATLAS combo
    lane), _acctb = ATLAS's account B, _acctr / r2 / r3 = a Rapid EOD's ATLAS lane, _acct<id>x = the combo lane on an extra
    account, live_state_accounts.json = the extra accounts' LIT lanes."""
    stem = os.path.basename(fname)[:-5]
    lab = {"live_state": "50K bot", "live_state_acctb": "ATLAS account B", "live_state_acctr": "Rapid EOD lane",
           "live_state_acctr2": "Rapid EOD #2 lane", "live_state_acctr3": "Rapid EOD #3 lane",
           "live_state_accounts": "extra accounts", "live_state_acctc": "BLITZ account C"}.get(stem)
    if lab is None and stem.startswith("live_state_acct") and stem.endswith("x"):
        lab = f"combo lane {stem[len('live_state_acct'):-1]}"
    lab = lab or stem
    return lab + (f" {sub}" if sub else "")


def lane_label(acct: str) -> str:
    """A day pack's trades.jsonl lane (its "acct" field) as the same book names."""
    a = str(acct or "?")
    lab = {"zlarior": "50K bot", "main": "50K bot", "atlas": "ATLAS account B", "acctb": "ATLAS account B", "rapid": "Rapid EOD lane",
           "acctr": "Rapid EOD lane", "acctr2": "Rapid EOD #2 lane", "acctr3": "Rapid EOD #3 lane", "blitz": "BLITZ account C",
           "b25k_2": "LIT on 25K #2"}.get(a)
    if lab is None and a.startswith("acct") and a.endswith("x"):
        lab = f"combo lane {a[4:-1]}"
    return lab or f"lane {a}"


def fill_lane(book) -> str | None:
    """A fills.jsonl "book" (datapipe.day_fills) as the ledger's lane name: "b25k_2x" is the ledger's "acctb25k_2x"."""
    b = str(book or "")
    if not b:
        return None
    if b.endswith("x") and not b.startswith("acct") and lane_label(b).startswith("lane "):
        return lane_label("acct" + b)
    return lane_label(b)


def load_books(root: str) -> list:
    """[{book, file, ledger, closes, prov}] from data/live_state*.json (backups .bak / .tmp and the eval_ archives skipped)."""
    books = []
    for p in sorted(glob.glob(os.path.join(root, "data", "live_state*.json"))):
        b = os.path.basename(p)
        if ".eval_" in b or b.endswith((".tmp", ".bak")):
            continue
        blob = read_json(p)
        if blob is None:
            continue
        for sub, led, closes, prov in _ledgers(blob):
            books.append({"book": book_label(p, sub), "file": os.path.relpath(p, root), "ledger": led, "closes": closes, "prov": prov})
    return books


def entries_of_day(books: list, day: str) -> list:
    """Every routed entry of the trading day across the books: one row per book and entry_t."""
    rows = []
    for bk in books:
        seen = set()
        for r in bk["ledger"]:
            if not isinstance(r, dict) or r.get("side") not in ("buy", "sell") or r.get("entry_t") is None:
                continue
            et_ = int(num(r["entry_t"], 0))
            if not et_ or trading_day(et_) != day or et_ in seen:
                continue
            seen.add(et_)
            res = r.get("result") if isinstance(r.get("result"), dict) else {}
            legs = [lg for lg in (res.get("legs") or []) if isinstance(lg, dict)]
            filled = sum(int(num(lg.get("filled"), 0)) for lg in legs)
            priced = [(num(lg.get("fill_px")), int(num(lg.get("filled"), 0))) for lg in legs if num(lg.get("fill_px"))]
            pq = sum(q for _, q in priced)
            fpx = (sum(px * q for px, q in priced) / pq) if pq else None      # a leg without a fill price never counts as 0
            ex = next((x for x in reversed(bk["ledger"]) if isinstance(x, dict) and x.get("side") == "exit"
                       and int(num(x.get("entry_t"), -1)) == et_), None)
            cl = next((c for c in bk["closes"] if isinstance(c, list) and len(c) > 3 and int(num(c[3], -1)) == et_), None)
            pv = bk["prov"].get(str(et_)) or {}
            short = str(r.get("strategy") or pv.get("short") or "").split(" (")[0].strip() or None
            src = (pv.get("key") or (r.get("src") if r.get("src") in MEMBER else None) or KEY_OF.get(short)
                   or ("lit" if bk["book"].startswith(("50K bot", "extra accounts")) and not r.get("combo") else None))
            rows.append({"book": bk["book"], "file": bk["file"], "entry_t": et_, "dir": 1 if r["side"] == "buy" else -1,
                         "qty": int(num(r.get("qty"), 0)), "model_entry": num(r.get("entry")), "stop": num(r.get("stop")),
                         "target": num(r.get("target")), "src": src, "member": short or MEMBER.get(src),
                         "route_t": num(r.get("t")), "ok": res.get("ok"), "error": res.get("error"),
                         "account": mask(res.get("account") or r.get("account")), "instrument": r.get("instrument") or r.get("sym"),
                         "filled": filled or None, "fill_px": round(fpx, 4) if fpx is not None else None,
                         "model_fill": num(pv.get("fill")), "exit_reason": (ex or {}).get("reason"),
                         "exit_t": num((ex or {}).get("exit_t")) or (num(cl[1]) if cl else None),
                         "pnl": num(cl[2]) if cl else num((ex or {}).get("pnl")),
                         # the bots book the MODEL's exit $ (engine/account_b.manage, LiveBot._second_route_tick, LIT's exit row);
                         # only a hand close is read back from NinjaTrader (engine/hand_truth)
                         "pnl_model": "HAND" not in str((ex or {}).get("reason") or "").upper(),
                         "not_placed": bool(pv.get("not_placed")) or bool((ex or {}).get("void"))})
    return sorted(rows, key=lambda x: (x["entry_t"], x["book"]))


# ------------------------------------------------------------------------------------------------ day packs (engine/datapipe)
def _gz_lines(path):
    import gzip
    try:
        with (gzip.open(path, "rt", encoding="utf-8") if path.endswith(".gz") else open(path, encoding="utf-8")) as fh:
            for ln in fh:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(r, dict):
                    yield r
    except OSError:
        return


def pack_books(pack: str, day: str) -> list:
    """The day pack's trades.jsonl as books (one per lane), the same shape as load_books."""
    books = {}
    rows = list(_gz_lines(os.path.join(pack, day, "trades.jsonl.gz")))
    live = lambda r: str(r.get("mode") or "live").lower() == "live"
    # lanes with a live ENTRY that day: their exit rows count whatever mode they are labelled with (2026-12-04: the hand
    # closes of four live S/R entries were written with mode "paper"; dropping them hid $66 of booked results)
    live_lanes = {lane_label(r.get("acct") or r.get("src")) for r in rows if live(r) and str(r.get("side")) != "exit"}
    for r in rows:
        lab = lane_label(r.get("acct") or r.get("src"))
        if not live(r):
            if not (str(r.get("side")) == "exit" and lab in live_lanes):
                continue                               # the pack also carries paper books (ATLAS v2, BLITZ): never exposure
            r = dict(r, exit_mode_label=r.get("mode"), mode="live")
        books.setdefault(lab, {"book": lab, "file": f"{day}/trades.jsonl.gz", "ledger": [], "closes": [], "prov": {}})["ledger"].append(r)
    return list(books.values())


def pack_bars(pack: str, day: str, root: str) -> dict:
    """{"5m": (label, frame), "1m": ...} from bars/MNQ_* (else NQ_*) of every pack day up to `day`, older history from data/NQ_5m.csv."""
    import pandas as pd
    out = {"5m": (None, None), "1m": (None, None), "instrument": None, "feed_log": None}
    try:
        days = sorted(d for d in os.listdir(pack) if len(d) == 10 and d <= day)
    except OSError:
        return out
    man = read_json(os.path.join(pack, day, "manifest.json"), {}) or {}
    out["instrument"] = (man.get("chart") or {}).get("MNQ") or (man.get("chart") or {}).get("NQ")
    for tf in ("5m", "1m"):
        parts = []
        for d in days:
            for r in ("MNQ", "NQ"):
                p = os.path.join(pack, d, "bars", f"{r}_{tf}.csv.gz")
                if os.path.exists(p):
                    df = read_bars(p)
                    if df is not None and len(df):
                        parts.append(df)
                    break
        if not parts:
            continue
        df = pd.concat(parts, ignore_index=True)
        if tf == "5m":
            h = read_bars(os.path.join(root, "data", "NQ_5m.csv"))
            if h is not None and len(h):
                h = h[(h["time"] < int(df["time"].min())) & (h["time"] >= int(df["time"].min()) - 40 * 86400)]
                df = pd.concat([h, df], ignore_index=True)
        df = df.drop_duplicates("time", keep="last").sort_values("time").reset_index(drop=True)
        out[tf] = (f"pack {days[0]}..{days[-1]} bars/MNQ_{tf}", df)
    return out


def pack_gaps(pack: str, day: str) -> dict:
    g = read_json(os.path.join(pack, day, "gaps.json"), {}) or {}
    return g if isinstance(g, dict) else {}


# ------------------------------------------------------------------------------------------------ fills, bars, feed
def day_fills(day: str, root: str) -> list:
    try:
        from engine import datapipe as DP
        return DP.day_fills(day, root=root) or []
    except Exception:  # noqa: BLE001
        return []


def nt_folder(nt: str | None) -> str | None:
    if nt:
        return nt
    try:
        from engine.ninjatrader import default_folder
        return default_folder()
    except Exception:  # noqa: BLE001
        return None


def read_bars(path):
    """A bar file (time,open,high,low,close[,volume], header optional, time = bar OPEN unix s) as a sorted frame, or None."""
    import pandas as pd
    try:
        df = pd.read_csv(path, header=None, comment="#", dtype=str, on_bad_lines="skip", engine="python")
    except Exception:  # noqa: BLE001
        return None
    if df is None or df.shape[1] < 5:
        return None
    df = df.iloc[:, :6].copy()
    df.columns = ["time", "open", "high", "low", "close", "volume"][:df.shape[1]]
    for c in df.columns:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["time", "open", "high", "low", "close"])
    if "volume" not in df:
        df["volume"] = 1.0
    df["volume"] = df["volume"].fillna(1.0)
    df["time"] = df["time"].astype("int64")
    return df.drop_duplicates("time", keep="last").sort_values("time").reset_index(drop=True)


def bar_sources(root: str, nt: str | None, roots=("MNQ", "NQ")) -> dict:
    """{"5m": (path, frame), "1m": (path, frame), "instrument": text} from the bot's own feed first."""
    out = {"5m": (None, None), "1m": (None, None), "instrument": None, "feed_log": None}
    cands5, cands1 = [], []
    if nt:
        fd = os.path.join(nt, "le_feed")
        for r in roots:
            cands5.append(os.path.join(fd, f"{r}_5m.csv"))
            cands1.append(os.path.join(fd, f"{r}_1m.csv"))
            if out["instrument"] is None:
                try:
                    with open(os.path.join(fd, f"{r}_instrument.txt"), encoding="utf-8") as fh:
                        out["instrument"] = fh.read().strip().splitlines()[0].strip() or None
                except (OSError, IndexError):
                    pass
        lp = os.path.join(fd, "le_feed_log.txt")
        out["feed_log"] = lp if os.path.exists(lp) else None
    cands5 += [os.path.join(root, "data", "nt_bars", "NQ_5m.csv"), os.path.join(root, "data", "NQ_5m.csv")]
    cands1 += [os.path.join(root, "data", "nt_bars", "NQ_1m.csv")]
    for key, cands in (("5m", cands5), ("1m", cands1)):
        for p in cands:
            if os.path.exists(p):
                df = read_bars(p)
                if df is not None and len(df):
                    out[key] = (p, df)
                    break
    return out


def covers(df, t0, t1) -> bool:
    return df is not None and len(df) and int(df["time"].iloc[0]) <= t0 and int(df["time"].iloc[-1]) >= t1


def excursions(df, secs, t_in, t_out, d, entry, risk, stop=None):
    """MFE / MAE in points from the bars holding t_in .. t_out; with a stop, the window ends at the first bar that reaches it and
    MAE is capped at the stop (the trade was out there). None when the bars do not cover it."""
    if df is None or entry is None or t_in is None:
        return None
    t_out = t_out or t_in + secs
    w = df[(df["time"] + secs > t_in) & (df["time"] <= t_out)]
    if not len(w):
        return None
    hit = None
    if stop is not None:
        touch = w[(w["high"] >= stop) if d < 0 else (w["low"] <= stop)]
        if len(touch):
            hit = int(touch["time"].iloc[0])
            w = w[w["time"] <= hit]
    hi, lo = float(w["high"].max()), float(w["low"].min())
    mfe = (entry - lo) if d < 0 else (hi - entry)
    mae = (hi - entry) if d < 0 else (entry - lo)
    if hit is not None:
        mae = min(mae, abs(stop - entry))
    r = {"mfe_pts": round(mfe, 2), "mae_pts": round(mae, 2), "bars": int(len(w)), "tf": f"{secs // 60}m"}
    if hit is not None:
        r["stop_reached_bar_et"] = et_str(hit, "%H:%M")
    if risk:
        r["mfe_r"], r["mae_r"] = round(mfe / risk, 3), round(mae / risk, 3)
    return r


def feed_check(src: dict, entry_t: int, signal_open: int) -> dict:
    """Was the signal bar in the bar file, how many 1m bars are missing in the hour before the entry, LE_Feed log lines near it."""
    try:
        from engine.live import market_open
    except Exception:  # noqa: BLE001
        def market_open(t):
            m = dt.datetime.fromtimestamp(int(t), ET)
            return m.weekday() < 5 and not (17 <= m.hour < 18)
    out = {}
    p5, d5 = src["5m"]
    if d5 is not None:
        out["signal_bar_in_5m_file"] = bool((d5["time"] == signal_open).any())
        out["bar_file_5m"] = os.path.basename(str(p5))
    p1, d1 = src["1m"]
    if d1 is not None and covers(d1, entry_t - 3600, entry_t - 60):
        have = set(int(x) for x in d1["time"].values)
        slots = [t for t in range(entry_t - 3600, entry_t, 60) if market_open(t)]
        miss = [t for t in slots if t not in have]
        out["missing_1m_last_hour"] = len(miss)
        if miss:
            out["missing_1m_examples_et"] = [et_str(t, "%H:%M") for t in miss[:5]]
    lp = src.get("feed_log")
    if lp:
        near = []
        try:
            with open(lp, encoding="utf-8", errors="replace") as fh:
                lines = fh.read().splitlines()[-400:]
            day = et_str(entry_t, "%Y-%m-%d")
            for ln in lines:
                if day and day in ln and any(w in ln.lower() for w in ("resub", "stale", "request", "lost", "connect")):
                    near.append(ln[:160])
        except OSError:
            pass
        out["le_feed_log_lines_that_day"] = near[-8:]
    return out


# ------------------------------------------------------------------------------------------------ strategy replay (fields 5-10)
def _probe_frame(d5, entry_t):
    import pandas as pd
    closed = d5[d5["time"] + 300 <= entry_t][["time", "open", "high", "low", "close", "volume"]]
    real = d5[d5["time"] == entry_t]
    px = float(real["open"].iloc[0]) if len(real) else float(closed["close"].iloc[-1])
    bar = pd.DataFrame([{"time": entry_t, "open": px, "high": px, "low": px, "close": px, "volume": 1.0}])
    return pd.concat([closed, bar], ignore_index=True), px


def replay_macd(d5, entry_t, d, cfg):
    from engine import lit as L, lit_live
    from engine import second as S
    from engine.data import from_frame
    from tools import second_md as SM
    w, px = _probe_frame(d5, entry_t)
    w = lit_live._clean5(S._window(w))
    X = SM.Ctx(L.Market(bars=from_frame("NQ", "5m", w)), "none")
    gen = dict(cfg.get("gen") or {"tf": 5, "osc": "line", "lv": "all"})
    flt = dict(cfg.get("flt") or {"depth": 0.5})
    z = next((z for z in SM.md_cands(X, **gen) if int(X.t[z["j"]]) == entry_t - 300 and int(z["dir"]) == d), None)
    if z is None:
        return {"found": False, "why": "no MACD candidate with its CISD close on the bar before this entry in the replay"}
    j = z["j"]
    return {"found": True, "signal_bar_open": int(X.t[j]), "level": round(z["level"], 2), "sweep_bar_open": int(X.t[z["sweep_i"]]),
            "extreme": round(z["ext"], 2), "extreme_bar_open": int(X.t[z["x"]]), "cisd": round(z["cisd"], 2),
            "stop": round(z["stops"]["ext"], 2), "atr_5m": round(float(X.atr[j]), 2), "atr_at_sweep": round(float(X.atr[z["sweep_i"]]), 2),
            "depth_atr": round(z["f"]["depth"], 3), "depth_min": flt.get("depth"),
            "sweep_distance_pts": round(abs(z["ext"] - z["level"]), 2),
            "macd": {"line_at_extreme": round(z["div"]["osc_ext"], 3), "line_at_prior_swing": round(z["div"]["osc_prior"], 3),
                     "prior_swing_px": round(z["div"]["px_prior"], 2), "prior_swing_open": int(X.t[z["div"]["qp"]]),
                     "divergence": "bearish" if d < 0 else "bullish"},
            "entry_model": round(px + d * TICK, 2)}


def replay_ema(d5, entry_t, d, cfg):
    from engine import second as S
    from tools import retail_standalone as RS
    from tools import second_ema as SE
    w, px = _probe_frame(d5, entry_t)
    w = S._window(w)
    with S._LOCK:
        saved = dict(RS.D)
        try:
            RS.D.clear()
            RS.load_frame(w, live_cut=True)
            dd = SE.load()
            c = SE.candidates()
            ei = int(dd["n"]) - 1
            rows = c[(c["ei"] == ei) & (c["dir"] == d)]
            if not len(rows):
                return {"found": False, "why": "no EMA candidate entering at this open in the replay"}
            row = rows.iloc[0]
            E = dict(cfg.get("entry") or {})
            m = bool(SE.entry_mask(rows.iloc[:1], E)[0]) if E else None
            i = int(row["sig"])
            ext = d * float(row["stop"]) + d * TICK                  # the stop is 1 tick beyond the pullback extreme
            col = dd["h"] if d < 0 else dd["l"]
            xb = next((k for k in range(i, max(-1, i - 48), -1) if abs(float(col[k]) - ext) < TICK / 2), None)
            return {"found": True, "signal_bar_open": int(dd["t"][i]), "entry_model": round(d * float(row["e"]), 2),
                    "stop": round(d * float(row["stop"]), 2), "risk_pts": round(float(row["risk"]), 2), "atr_5m": round(float(dd["atr"][i]), 2),
                    "cisd": round(d * float(row["lvl"]), 2), "extreme": round(ext, 2),
                    "extreme_bar_open": int(dd["t"][xb]) if xb is not None else None,
                    "conditions": {"trend_15m_with_trade": float(row["t15"]) > 0, "trend_1h_with_trade": float(row["t60"]) > 0,
                                   "pullback_reached_ema50": bool(row["touch50"]), "swing_swept": bool(row["swept"]),
                                   "sweep_depth_atr": round(float(row["sdepth"]), 3), "cisd_body_atr": round(float(row["disp"]), 3),
                                   "weekday": int(row["dow"]), "all_entry_rules_pass": m},
                    "ema50_5m_at_signal": round(float(dd["e50"][i]), 2)}
        finally:
            RS.D.clear()
            RS.D.update(saved)


def replay(key, d5, entry_t, d):
    if d5 is None or not covers(d5, entry_t - 3 * 86400, entry_t - 300):
        return None, "no 5m bars covering the 3 days before the entry"
    try:
        from engine import second as S
        cfg = (S.load_cfg().get("strategies") or {}).get(key) or {}
        if key == "macd_sweep":
            return replay_macd(d5, entry_t, d, cfg), None
        if key == "ema_lon_vix":
            return replay_ema(d5, entry_t, d, cfg), None
        return None, f"no replay for {key or 'this strategy'} (LIT: data/lit_journal.jsonl; S/R: tools/second_sr)"
    except Exception as e:  # noqa: BLE001
        return None, f"replay failed: {e.__class__.__name__}: {e}"[:200]


def lit_journal(root, entry_t):
    for p in (os.path.join(root, "data", "lit_journal.jsonl"),):
        try:
            with open(p, encoding="utf-8") as fh:
                for ln in fh:
                    try:
                        r = json.loads(ln)
                    except ValueError:
                        continue
                    if int(num(r.get("entry_t"), -1)) == int(entry_t) and r.get("source") != "backtest":
                        return r
        except OSError:
            pass
    return None


# ------------------------------------------------------------------------------------------------ the record
def version_info(root: str) -> dict:
    out = {"second_model_sha": sha12(os.path.join(root, "second_model.json")), "live_model_sha": sha12(os.path.join(root, "live_model.json"))}
    try:
        r = subprocess.run(["git", "-C", root, "log", "-1", "--format=%h %cI"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and r.stdout.strip():
            h, when = r.stdout.strip().split(" ", 1)
            out.update(head=h, head_time=when)
    except Exception:  # noqa: BLE001
        pass
    st = read_json(os.path.join(root, "data", "live_state.json"), {}) or {}
    if num(st.get("started_at")):
        out["bot_started_et"] = et_str(st["started_at"])
    return out


def build(day: str, root: str = ROOT, nt: str | None = None, at: str | None = None, do_replay: bool = True,
          pack: str | None = None) -> dict:
    if pack:
        books = pack_books(pack, day)
        fills = list(_gz_lines(os.path.join(pack, day, "fills.jsonl.gz")))
        src = pack_bars(pack, day, root)
        gaps = pack_gaps(pack, day)
        code = (read_json(os.path.join(pack, day, "manifest.json"), {}) or {}).get("code")
        # the PC's code when it packed the day; this machine's git HEAD says nothing about the PC
        ver = {"pc_code_at_pack": code} if code else {}
    else:
        books, fills, src, gaps, ver = load_books(root), day_fills(day, root), bar_sources(root, nt_folder(nt)), {}, version_info(root)
    allr = entries_of_day(books, day)
    if at:
        allr = [e for e in allr if et_str(e["entry_t"], "%H:%M") == at]
    # an entry the broker never filled (an unbacked slot, a refused order) is no exposure: listed, never counted
    ents = [e for e in allr if not e["not_placed"] and not (e["ok"] is False and not e["filled"])]
    unfilled = [e for e in allr if e not in ents]
    groups = {}
    for e in ents:
        groups.setdefault((e["entry_t"], e["dir"]), []).append(e)
    trades = []
    for k, rows in sorted(groups.items()):
        t = record(k, rows, fills, src, ver, root, do_replay)
        nf = [{"book": e["book"], "qty": e["qty"], "account": e["account"] or None, "why": e["error"] or "not placed"}
              for e in unfilled if e["entry_t"] == k[0]]
        nr = [x.get("text") for x in (gaps.get("not_routed") or []) if isinstance(x, dict)
              and 0 <= int(num(x.get("t"), 0)) - k[0] <= 120]
        if nf:
            t["not_filled"] = nf
            t["flags"].append(f"{len(nf)} more entr{'y' if len(nf) == 1 else 'ies'} sent but never filled ({', '.join(x['book'] for x in nf)})")
        if nr:
            t["not_routed"] = nr
        # a broker fill on a lane with no ledger row for this signal (2026-12-03: the LIT trade also filled 2 micros on the
        # 25K #2, whose book is not in the pack): real exposure the books do not show
        have = {e["book"] for e in rows}
        uf = [{"book": fill_lane(x.get("book") or x.get("lane")), "qty": int(num(x.get("filled"), 0)), "fill_px": num(x.get("fill_px")),
               "account": x.get("account")} for x in fills
              if x.get("leg") == "entry" and int(num(x.get("entry_t"), -1)) == k[0] and num(x.get("filled"), 0) > 0
              and fill_lane(x.get("book") or x.get("lane")) not in (None, *have)]
        if uf:
            t["unbooked_fills"] = uf
            t["flags"].append(f"{len(uf)} filled entr{'y' if len(uf) == 1 else 'ies'} with no ledger row in these books "
                              f"({', '.join(x['book'] for x in uf)}): real exposure the books do not show")
        up = [u for u in (gaps.get("uptime") or []) if isinstance(u, dict) and k[0] - 600 <= int(num(u.get("t"), 0)) <= k[0] + 300]
        if up:
            t["fields"]["feed_freshness"]["value"] = dict(t["fields"]["feed_freshness"]["value"] or {},
                                                          bot_uptime_near_entry=[{x: u.get(x) for x in ("et", "running", "blocked", "feed_block", "kill")} for u in up])
            t["fields"]["feed_freshness"]["status"] = "computed"
        trades.append(t)
    return {"v": 1, "kind": "aegis-forensics", "date": day, "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "root": os.path.basename(os.path.abspath(root)), "pack": bool(pack), "sources": {
                "books": sorted({b["file"] for b in books}), "fills": len(fills),
                "bars_5m": os.path.basename(str(src["5m"][0])) if src["5m"][0] else None,
                "bars_1m": os.path.basename(str(src["1m"][0])) if src["1m"][0] else None},
            "trades": trades}


def record(key, rows, fills, src, ver, root, do_replay=True) -> dict:
    entry_t, d = key
    sig_open = entry_t - 300
    srcs = [r["src"] for r in rows if r["src"]]
    strat = max(set(srcs), key=srcs.count) if srcs else None
    my_fills = [f for f in fills if int(num(f.get("entry_t"), -1)) == entry_t and f.get("leg") == "entry"]
    f: dict = {}
    f["signal_time"] = F(et_str(entry_t), "computed", "the signal is the close of the 5m bar before the entry open "
                         "(engine/account_b.entry: tb = last closed 5m bar + 300; LIT 1m entries: see candle_times)")
    f["candle_times"] = F({"signal_bar_open_et": et_str(sig_open), "signal_bar_close_et": et_str(entry_t),
                           "entry_bar_open_et": et_str(entry_t)}, "computed", "bar times = bar OPEN (LE_BarFeed / LE_Feed)")
    insts = sorted({x.get("instrument") for x in my_fills if x.get("instrument")})
    f["contract"] = F(insts or None, "evidence", "logs/ninjatrader_oif*.log PLACE lines", "logs/ninjatrader_oif*.log") if insts else \
        F(src.get("instrument"), "computed", "le_feed <ROOT>_instrument.txt (today's chart, not necessarily that day's)",
          "logs/ninjatrader_oif*.log")
    f["strategy_version"] = F({"strategy": strat, "member": MEMBER.get(strat, strat), **ver},
                              "evidence" if (ver.get("head") or ver.get("pc_code_at_pack")) else "computed",
                              "git HEAD + sha256 of second_model.json / live_model.json; the bot runs what it imported at its start")
    d5 = src["5m"][1]
    rp, why = (replay(strat, d5, entry_t, d) if do_replay else (None, "replay skipped (--no-replay)"))
    settle_rp = (why or "") + "; settle: re-run on the PC's le_feed MNQ_5m.csv (29 days) with this tool"
    if rp and rp.get("found"):
        f["liquidity_level"] = F({"level": rp.get("level"), "swept_at_et": et_str(rp["sweep_bar_open"]) if rp.get("sweep_bar_open") else None}
                                 if strat == "macd_sweep" else {"swing_swept": rp["conditions"]["swing_swept"]}, "computed",
                                 "replay of the bot's research code on the bot's bars")
        f["sweep_extreme"] = F({"price": rp.get("extreme"), "bar_open_et": et_str(rp["extreme_bar_open"]) if rp.get("extreme_bar_open") else None},
                               "computed", "replay")
        f["sweep_distance"] = F({"pts": rp.get("sweep_distance_pts"), "atr": rp.get("depth_atr"), "min_atr": rp.get("depth_min")}
                                if strat == "macd_sweep" else {"atr": rp["conditions"]["sweep_depth_atr"]}, "computed", "replay")
        f["atr"] = F(rp.get("atr_5m"), "computed", "ATR(14) 5m at the signal bar, replay")
        f["cisd_level"] = F(rp.get("cisd"), "computed", "replay")
        f["conditions"] = F(rp.get("macd") or rp.get("conditions"), "computed", "replay")
    else:
        lj = lit_journal(root, entry_t) if strat in (None, "lit") else None
        if lj:
            ff = lj.get("f") or {}
            f["liquidity_level"] = F({"swept": lj.get("swept")}, "evidence", "data/lit_journal.jsonl")
            f["sweep_extreme"] = F(None, settle="data/lit_journal.jsonl has no extreme price")
            f["sweep_distance"] = F({"depth_atr": ff.get("depth")}, "evidence", "data/lit_journal.jsonl")
            f["atr"] = F({"stop_atr": ff.get("stop_atr")}, "evidence", "data/lit_journal.jsonl")
            f["cisd_level"] = F(None, settle="data/lit_journal.jsonl has no CISD price")
            f["conditions"] = F({k: ff.get(k) for k in ("disp", "idm_n", "cisd_run", "rr")}, "evidence", "data/lit_journal.jsonl")
        else:
            for k in ("liquidity_level", "sweep_extreme", "sweep_distance", "atr", "cisd_level", "conditions"):
                f[k] = F(None, settle=settle_rp if not rp else f"{rp.get('why')}; {settle_rp}")
    model = [r["model_entry"] for r in rows if r["model_entry"] is not None]
    f["intended_entry"] = F({r["book"]: r["model_entry"] for r in rows}, "evidence", "ledger entry rows (model price at the probe)") \
        if model else F(None, settle="data/live_state*.json ledger")
    fl = {}
    for r in rows:
        px = r["fill_px"]
        if px is None:
            m = next((x for x in my_fills if x.get("account") and x.get("account") == r["account"] and x.get("fill_px") is not None), None)
            px = num((m or {}).get("fill_px"))
        fl[r["book"]] = px
    f["fill"] = F(fl if any(v is not None for v in fl.values()) else None, "evidence", "ledger legs fill_px / logs/exec_audit",
                  "logs/exec_audit/orders.jsonl or NinjaTrader's Executions tab export")
    stops = sorted({r["stop"] for r in rows if r["stop"] is not None})
    tgts = sorted({r["target"] for r in rows if r["target"] is not None})
    f["stop"] = F(stops[0] if len(stops) == 1 else (stops or None), "evidence", "ledger entry rows (the routed stop)")
    f["target"] = F(tgts[0] if len(tgts) == 1 else (tgts or None), "evidence", "ledger entry rows (the routed target)")
    risk = {}
    for r in rows:
        e = fl.get(r["book"]) or r["model_entry"]
        if e is not None and r["stop"] is not None:
            risk[r["book"]] = {"pts": round(abs(e - r["stop"]), 2), "usd_per_micro": round(abs(e - r["stop"]) * PV + COMM, 2),
                               "from": "fill" if fl.get(r["book"]) else "model"}
    f["risk_per_contract"] = F(risk or None, "computed", "|entry - stop| x $2 + $1.90")
    f["qty_per_account"] = F({r["book"]: {"qty": r["qty"], "account": r["account"] or None} for r in rows}, "evidence", "ledger entry rows")
    fs = {}
    for r in rows:
        e_fill, e_mod = fl.get(r["book"]), r["model_entry"]
        x = next((x for x in my_fills if x.get("account") and x.get("account") == r["account"]), None) or {}
        fs[r["book"]] = {"fees_usd": round(COMM * r["qty"], 2),
                         "entry_slip_ticks_vs_model": round((e_mod - e_fill) * r["dir"] * -1 / TICK, 1) if e_fill is not None and e_mod is not None else None,
                         "exit_slip_ticks": num(x.get("exit_slip_ticks")), "exit_fill_px": num(x.get("exit_fill_px"))}
    f["fees_slippage"] = F(fs, "computed", "+ ticks = worse than the model; exit from logs/exec_audit stop / target fills")
    exit_t = max([r["exit_t"] for r in rows if r["exit_t"]] or [0]) or None
    e_ref = next((v for v in fl.values() if v is not None), None) or (model[0] if model else None)
    rk = abs(e_ref - stops[0]) if (e_ref is not None and stops) else None
    p1, d1 = src["1m"]
    st0 = stops[0] if stops else None
    ex = excursions(d1, 60, entry_t, exit_t, d, e_ref, rk, st0) if covers(d1, entry_t, exit_t or entry_t) else None
    if ex is None:
        ex = excursions(d5, 300, entry_t, exit_t, d, e_ref, rk, st0) if covers(d5, entry_t, exit_t or entry_t) else None
    f["mfe"] = F({k: v for k, v in (ex or {}).items() if k.startswith("mfe") or k in ("bars", "tf", "stop_reached_bar_et")} or None,
                 "computed", f"bars from the entry to the stop / exit, from the first fill {e_ref} (the order of high / low inside the "
                 "first and last bar is unknown)", "le_feed MNQ_1m.csv")
    f["mae"] = F({k: v for k, v in (ex or {}).items() if k.startswith("mae") or k in ("bars", "tf", "stop_reached_bar_et")} or None,
                 "computed", "bars from the entry to the stop / exit (capped at the stop once a bar reaches it)", "le_feed MNQ_1m.csv")
    reasons = {r["book"]: r["exit_reason"] for r in rows if r["exit_reason"]}
    f["exit_reason"] = F(reasons or None, "evidence", "ledger exit rows", "data/live_state*.json ledger exit rows")
    loss = {}
    for r in rows:
        x = next((x for x in my_fills if x.get("account") and x.get("account") == r["account"]), None) or {}
        e_fill, x_fill = fl.get(r["book"]), num(x.get("exit_fill_px"))
        price_usd = round((x_fill - e_fill) * r["dir"] * PV * r["qty"] - COMM * r["qty"], 2) if (e_fill is not None and x_fill is not None) else None
        at_stop = None
        why = str(r["exit_reason"] or "").upper()
        # a stop the owner moved by hand ("STOP (moved by hand)", 2026-12-04) did not fill at the routed stop: no stop $
        if e_fill is not None and r["stop"] is not None and "STOP" in why and "MOVED" not in why and "HAND" not in why:
            at_stop = round((r["stop"] - e_fill) * r["dir"] * PV * r["qty"] - COMM * r["qty"], 2)   # the stop filled at its price
        loss[r["book"]] = {"booked_usd": r["pnl"], "booked_is_model": r["pnl_model"], "fills_usd": price_usd,
                           "fill_to_stop_usd": at_stop}
    f["account_loss"] = F(loss or None, "evidence", "closes / exit rows (booked) + entry / exit fills (price x qty - fees)",
                          "NinjaTrader Account Performance for that day")
    bk = [v["booked_usd"] for v in loss.values() if v["booked_usd"] is not None]
    fx = [v["fills_usd"] for v in loss.values() if v["fills_usd"] is not None]
    at_stop = sum((risk.get(r["book"], {}).get("usd_per_micro") or 0) * r["qty"] for r in rows)
    f["fleet_loss"] = F({"accounts": len(rows), "micros": sum(r["qty"] for r in rows), "risk_at_stop_usd": round(at_stop, 2),
                         "booked_usd": round(sum(bk), 2) if bk else None, "fills_usd": round(sum(fx), 2) if len(fx) == len(rows) else None,
                         "fill_to_stop_usd": round(sum(v["fill_to_stop_usd"] for v in loss.values()), 2)
                         if all(v["fill_to_stop_usd"] is not None for v in loss.values()) else None},
                        "computed", "sum over every book that took this signal")
    fr = feed_check(src, entry_t, sig_open) if (src["5m"][1] is not None or src["1m"][1] is not None) else {}
    ages = {r["book"]: round(r["route_t"] - entry_t, 1) for r in rows if r["route_t"]}
    if ages:
        fr["order_out_s_after_open"] = ages
    f["feed_freshness"] = F(fr or None, "computed", "bar files + ledger route times", "le_feed MNQ_1m.csv / MNQ_5m.csv, le_feed_log.txt")
    lat = {(x.get("account") or x.get("book") or "?"): {k: x.get(k) for k in ("sent_s_after_open", "ack_s_after_send", "fill_s_after_sent")}
           for x in my_fills}
    f["order_ack_latency"] = F(lat or None, "evidence", "engine/datapipe.day_fills (OIF audit log + exec_audit)",
                               "logs/ninjatrader_oif*.log + logs/exec_audit/orders.jsonl, or NinjaTrader's log\\log.<date>.txt")
    diffs = []
    for r in rows:
        e_fill = fl.get(r["book"])
        if e_fill is not None and r["model_entry"] is not None and abs(e_fill - r["model_entry"]) >= TICK:
            diffs.append(f"{r['book']}: fill {e_fill:,.2f} vs model {r['model_entry']:,.2f} "
                         f"({(r['model_entry'] - e_fill) * r['dir'] * -1 / TICK:+.1f} ticks, + = worse than the model)")
        if r["model_fill"] is not None and r["model_entry"] is not None and abs(r["model_fill"] - r["model_entry"]) >= TICK:
            diffs.append(f"{r['book']}: the model's entry moved {r['model_entry']:,.2f} -> {r['model_fill']:,.2f} once the fill bar closed "
                         "(probe price vs the real bar open)")
        if r["pnl_model"]:
            diffs.append(f"{r['book']}: booked $ is the MODEL's exit, not the broker's")
    if rp and rp.get("found"):
        if stops and rp.get("stop") is not None and abs(rp["stop"] - stops[0]) >= TICK:
            diffs.append(f"replay stop {rp['stop']:,.2f} vs routed {stops[0]:,.2f}: the bars changed since the decision (revision?)")
    elif rp is not None:
        diffs.append(f"replay did not reproduce the signal: {rp.get('why')}")
    f["live_vs_backtest"] = F(diffs or ["none found in the sources read"], "computed", "fills vs model, replay vs routed levels")
    flags = []
    if any(a > PROBE_MAX_S for a in ages.values()):
        flags.append(f"an order went out more than {PROBE_MAX_S} s after its open (the probe rule): check the ledger")
    for b, v in fs.items():
        s = v.get("entry_slip_ticks_vs_model")
        if s is not None and abs(s) >= 8:
            flags.append(f"{b}: entry {s:+.1f} ticks vs the model, + = worse (execution)")
    if len(rows) >= 3:
        flags.append(f"one signal on {len(rows)} accounts: ${at_stop:,.0f} at the stop across the fleet (risk allocation)")
    if rp and rp.get("found") and strat == "macd_sweep" and rp.get("depth_atr") and rp["depth_atr"] > 2.5:
        flags.append(f"the 'sweep' ran {rp['depth_atr']:.1f} ATR past the level: a trend leg more than a stop run")
    return {"entry_t": entry_t, "entry_et": et_str(entry_t), "day": trading_day(entry_t), "dir": d,
            "strategy": strat, "member": MEMBER.get(strat, strat), "accounts": len(rows),
            "fields": {k: f.get(k, F(None)) for k in FIELDS},
            "insufficient": [k for k in FIELDS if f.get(k, {}).get("status") == "insufficient"], "flags": flags,
            "replay": rp if rp else {"found": None, "why": why}}


def default_out(day: str, root: str = ROOT) -> str:
    return os.path.join(root, "research", "aegis", "forensics", f"{day}.json")


def write(res: dict, path: str) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    os.replace(tmp, path)
    return path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="25-field forensic record of a day's trades from the PC's own files (read only)")
    ap.add_argument("--date", required=True, help="trading day yyyy-mm-dd (18:00 ET opens the next one)")
    ap.add_argument("--at", help="only the trade(s) entered at this ET time, HH:MM")
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--nt", default=None, help="Documents\\NinjaTrader 8 (default: the bot's own folder)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-replay", action="store_true")
    ap.add_argument("--pack", default=None, help="a folder of datapipe day folders (PC: logs/datapipe/days; cloud: data/pc_days)")
    ap.add_argument("--print", action="store_true")
    a = ap.parse_args(argv)
    res = build(a.date, root=a.root, nt=a.nt, at=a.at, do_replay=not a.no_replay, pack=a.pack)
    p = write(res, a.out or default_out(a.date, a.root))
    print(f"{len(res['trades'])} trade(s) of {a.date} -> {p}")
    if a.print:
        for t in res["trades"]:
            fl = t["fields"]["fleet_loss"]["value"] or {}
            print(f"  {t['entry_et']}  {t['member'] or '?'} {'LONG' if t['dir'] > 0 else 'SHORT'}  accounts {t['accounts']}  "
                  f"at stop ${fl.get('risk_at_stop_usd', 0):,.0f}  booked ${fl.get('booked_usd') or 0:,.2f}  "
                  f"insufficient: {', '.join(t['insufficient']) or 'none'}")
            for x in t["flags"]:
                print(f"     ! {x}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
