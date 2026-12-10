"""tools/trade_forensics.py (night-aegis-autopsy 2026-12-10): the 25-field trade record from the PC's own files, on FAKE PC files.

Never the real network, never this machine's NinjaTrader folder, never the bot's real state files: a temp root with fake ledgers,
fake OIF audit lines (written with engine/ninjatrader.place_line, the real format), a fake exec_audit store and a fake le_feed folder.
Account names are obvious fakes and must never appear whole in the output.
  a. books     every routed entry of the day across the books (the 50K bot + ATLAS account B + a Rapid lane), grouped per signal;
               another day's entry and a never-placed entry left out; book labels never carry an account id
  b. fills     fill price, entry slippage vs the model, ack latency, the real stop fill and the price-based $ per account (day_fills)
  c. record    all 25 fields always present; a missing source says "insufficient" and names the file that settles it; the
               booked $ is flagged as the model's; no account name in the JSON (last 4 only)
  d. flags     one signal on 3 accounts -> the fleet $ at the stop; an order out > 45 s after its open; a big entry slippage
  e. bars      MFE / MAE from 1m bars when they cover the trade, else 5m; the signal bar present / missing 1m bars before the entry
  f. cli       main() writes research/aegis/forensics/<date>.json under --root, atomically; --at narrows to one entry time
  g. timing    the bar-time audit of the Dec 9 autopsy on the REAL engine code: NinjaTraderBars refuses a 5m file stamped at the
               bar CLOSE (shifted one bar) and reads the OPEN-stamped one; live.clean_bars drops the bar still forming
  i. packs     the PC's datapipe day packs (--pack): trades, fills + latency, why a lane did not trade, the PC's code, the bars
  h. replay    (needs data/NQ_5m.csv + research/aegis/autopsy/pc_bars_mnq_5m_2026-12-09.csv, else SKIP) the real research code on
               the PC's own Dec 9 bars: the 09:30 MACD short comes from the 09:25-09:30 bar (CISD 26,602.50 -> stop 26,665.50),
               nothing at the 09:25 or 09:35 opens; the 03:05 EMA short = entry 26,460.00, stop 26,519.00

  python -X utf8 -m tests.test_trade_forensics
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools import trade_forensics as TF  # noqa: E402
from engine.ninjatrader import place_line  # noqa: E402

ET = ZoneInfo("America/New_York")
FAIL: list = []
ACCT_50K, ACCT_ATLAS, ACCT_RAPID = "FAKEEVAL50K0001", "FAKEFUND25K0002", "FAKERAPID25K0003"
DAY = "2026-12-09"
T_EMA = int(dt.datetime(2026, 12, 9, 3, 5, tzinfo=ET).timestamp())      # 03:05 ET open
T_MD = int(dt.datetime(2026, 12, 9, 9, 30, tzinfo=ET).timestamp())      # 09:30 ET open
T_OLD = int(dt.datetime(2026, 12, 8, 3, 5, tzinfo=ET).timestamp())      # another trading day


def check(name, ok, info=""):
    print(f"  [{'OK' if ok else 'FAIL'}] {name}" + (f"  ({str(info)[:300]})" if info and not ok else ""))
    if not ok:
        FAIL.append(name)


def entry_row(t_route, et_, side, qty, entry, stop, target, acct, src=None, short=None, fill=None, filled=None, ok=True):
    legs = [{"instrument": "MNQ 12-26", "qty": qty, "filled": filled if filled is not None else (qty if fill else 0), "fill_px": fill, "ok": True}]
    r = {"t": t_route, "sym": "NQ", "side": side, "qty": qty, "entry": entry, "stop": stop, "target": target, "entry_t": et_,
         "result": {"ok": ok, "adapter": "ninjatrader", "account": acct, "legs": legs}}
    if src:
        r.update(src=src, strategy=short)
    return r


def exit_row(t, et_, qty, reason, pnl, exit_t):
    return {"t": t, "sym": "NQ", "side": "exit", "qty": qty, "reason": reason, "pnl": pnl, "entry_t": et_, "exit_t": exit_t,
            "result": {"ok": True}}


def oif(stamp_t, acct, tag, ms, line):
    stamp = dt.datetime.fromtimestamp(stamp_t, ET).strftime("%Y-%m-%d %H:%M:%S")
    return f"{stamp} ET  {acct}  oif_le_{tag}{ms}_3.txt  {line}\n"


def bars_5m(t0, t1, base=26500.0):
    """Synthetic open-stamped 5m bars on the grid: a gentle zigzag (never flat, never 17:00-17:59 ET on a weekday)."""
    rows, px, k = [], base, 0
    for t in range(t0 - t0 % 300, t1, 300):
        e = dt.datetime.fromtimestamp(t, ET)
        if e.weekday() == 5 or (e.weekday() == 6 and e.hour < 18) or (e.weekday() == 4 and e.hour >= 17) or e.hour == 17:
            continue
        step = (3.0 if (k // 6) % 2 == 0 else -3.0)
        o, c = px, px + step
        rows.append((t, o, max(o, c) + 2.0, min(o, c) - 2.0, c, 100))
        px, k = c, k + 1
    return rows


def write_bars(path, rows, header=True):
    with open(path, "w", encoding="utf-8") as fh:
        if header:
            fh.write("time,open,high,low,close,volume\n")
        for r in rows:
            fh.write(",".join(str(x) for x in r) + "\n")


def fake_pc(tmp):
    """A fake PC: the bot folder (data/, logs/) + a NinjaTrader folder (le_feed/). Returns (root, nt)."""
    root, nt = os.path.join(tmp, "bot"), os.path.join(tmp, "nt")
    os.makedirs(os.path.join(root, "data"))
    os.makedirs(os.path.join(root, "logs", "exec_audit"))
    os.makedirs(os.path.join(nt, "le_feed"))
    # the 50K bot: the ATLAS combo lane's EMA short (2 micros, filled 9.5 ticks worse) + the MACD short (filled 85 ticks better),
    # an old day's trade, and a never-filled LIT entry refused by the broker
    led = [dict(entry_row(T_EMA + 4, T_EMA, "sell", 2, 26460.0, 26519.0, 26325.25, ACCT_50K, "main", "EMA (ATLAS on Zlarior 50K)",
                          fill=26457.625), combo="atlas50k"),
           exit_row(T_EMA + 3300, T_EMA, 2, "STOP", -240.79, T_EMA + 3300),
           dict(entry_row(T_MD + 4, T_MD, "sell", 1, 26610.25, 26665.5, 26325.25, ACCT_50K, "main", "MACD (ATLAS on Zlarior 50K)",
                          fill=26610.25), combo="atlas50k"),
           exit_row(T_MD + 60, T_MD, 1, "STOP", -155.40, T_MD + 60),
           entry_row(T_OLD + 4, T_OLD, "buy", 1, 26000.0, 25950.0, 26200.0, ACCT_50K, "ema_lon_vix", "EMA", fill=26000.25)]
    json.dump({"version": 9, "started_at": T_EMA - 7300, "ledger": led, "second_prov": {}}, open(os.path.join(root, "data", "live_state.json"), "w"))
    # ATLAS account B: both shorts, the EMA one routed 50 s after its open (late), closes booked from the model
    ledb = [entry_row(T_EMA + 50, T_EMA, "sell", 1, 26460.0, 26519.0, 26325.25, ACCT_ATLAS, "ema_lon_vix", "EMA", fill=26455.0),
            exit_row(T_EMA + 3303, T_EMA, 1, "STOP", -120.39, T_EMA + 3303),
            entry_row(T_MD + 3, T_MD, "sell", 1, 26589.0, 26665.5, 26325.25, ACCT_ATLAS, "macd_sweep", "MACD", fill=26618.0),
            exit_row(T_MD + 304, T_MD, 1, "STOP", -155.40, T_MD + 304)]
    closes = [[DAY, T_EMA + 3303, -120.39, T_EMA], [DAY, T_MD + 304, -155.40, T_MD]]
    prov = {str(T_EMA): {"key": "ema_lon_vix", "short": "EMA", "fill": 26460.0}, str(T_MD): {"key": "macd_sweep", "short": "MACD", "fill": 26589.0}}
    json.dump({"ledger": ledb, "closes": closes, "prov": prov}, open(os.path.join(root, "data", "live_state_acctb.json"), "w"))
    # a Rapid lane: the EMA short only, plus an entry the broker never took (not_placed)
    ledr = [entry_row(T_EMA + 6, T_EMA, "sell", 1, 26460.0, 26519.0, 26325.25, ACCT_RAPID, "ema_lon_vix", "EMA", fill=26458.0),
            exit_row(T_EMA + 3300, T_EMA, 1, "STOP", -120.39, T_EMA + 3300),
            entry_row(T_MD + 5, T_MD, "sell", 1, 26589.0, 26665.5, 26325.25, ACCT_RAPID, "macd_sweep", "MACD", ok=False)]
    json.dump({"ledger": ledr, "closes": [[DAY, T_EMA + 3300, -120.39, T_EMA]], "prov": {str(T_MD): {"key": "macd_sweep", "not_placed": True}}},
              open(os.path.join(root, "data", "live_state_acctr.json"), "w"))
    json.dump({"ledger": [], "junk": 1}, open(os.path.join(root, "data", "live_state.json.bak"), "w"))   # a backup: never read
    # OIF audit lines + order states: the 50K's EMA entry and its stop fill (1 tick worse), ATLAS's MACD entry
    e50 = f"LE{T_EMA}ab12E"
    eat = f"LE{T_MD}cd34E"
    with open(os.path.join(root, "logs", "ninjatrader_oif.log"), "w", encoding="utf-8") as fh:
        fh.write(oif(T_EMA + 4, ACCT_50K, "", (T_EMA + 4) * 1000 + 120, place_line(ACCT_50K, "MNQ 12-26", "SELL", 2, "MARKET", order_id=e50)))
        fh.write(oif(T_EMA + 5, ACCT_50K, "", (T_EMA + 5) * 1000, place_line(ACCT_50K, "MNQ 12-26", "BUY", 2, "STOPMARKET", stop=26519.0,
                                                                              oco="O1", order_id=e50[:-1] + "S", tif="GTC")))
    with open(os.path.join(root, "logs", "ninjatrader_oif_acctb.log"), "w", encoding="utf-8") as fh:
        fh.write(oif(T_MD + 3, ACCT_ATLAS, "acctb_", (T_MD + 3) * 1000 + 500, place_line(ACCT_ATLAS, "MNQ 12-26", "SELL", 1, "MARKET", order_id=eat)))
    with open(os.path.join(root, "logs", "exec_audit", "orders.jsonl"), "w", encoding="utf-8") as fh:
        for r in ({"id": e50, "state": "FILLED", "filled": 2, "avg": 26457.625, "mtime": T_EMA + 4.5},
                  {"id": e50[:-1] + "S", "state": "FILLED", "filled": 2, "avg": 26519.25, "mtime": T_EMA + 3290},
                  {"id": eat, "state": "FILLED", "filled": 1, "avg": 26618.0, "mtime": T_MD + 3.9}):
            fh.write(json.dumps(r) + "\n")
    json.dump({e50: {"entry_id": e50, "entry_t": T_EMA, "sent_at": T_EMA + 4.1, "send_at": T_EMA + 4.12, "ack_at": T_EMA + 4.2,
                     "fill_seen_at": T_EMA + 4.6, "fill_mtime": T_EMA + 4.5, "fill_px": 26457.625, "filled": 2, "ref": 26460.25,
                     "dir": -1, "stop": 26519.0, "target": 26325.25}},
              open(os.path.join(root, "logs", "exec_audit", "legs.json"), "w"))
    # NinjaTrader's le_feed: 5 days of 5m bars, 1m bars only around the MACD trade, the chart's contract
    rows5 = bars_5m(T_EMA - 5 * 86400, T_MD + 4 * 3600)
    write_bars(os.path.join(nt, "le_feed", "MNQ_5m.csv"), rows5)
    rows1 = []
    for t in range(T_MD - 3600, T_MD + 1800, 60):
        if t == T_MD - 1200:
            continue                                            # one missing minute 20 min before the entry
        o = 26600.0 if t < T_MD else 26600.0 + (t - T_MD) / 60 * 10
        h = o + (70.0 if t == T_MD else 2.0)
        rows1.append((t, o, h, o - (12.0 if t == T_MD else 2.0), o + 1.0, 10))
    write_bars(os.path.join(nt, "le_feed", "MNQ_1m.csv"), rows1, header=False)
    open(os.path.join(nt, "le_feed", "MNQ_instrument.txt"), "w").write("MNQ 12-26\n")
    open(os.path.join(nt, "le_feed", "le_feed_log.txt"), "w").write(f"{DAY} 09:21:07 MNQ 12-26 1m: stale 180 s, re-subscribed\n")
    return root, nt


def main():
    tmp = tempfile.mkdtemp(prefix="forensics_")
    try:
        root, nt = fake_pc(tmp)
        books = TF.load_books(root)
        ents = TF.entries_of_day(books, DAY)
        names = {b["book"] for b in books}
        check("a. 3 books read (the .bak skipped): 50K bot, ATLAS account B, a Rapid lane",
              names == {"50K bot", "ATLAS account B", "Rapid EOD lane"}, names)
        check("a. the other day's entry is left out; the day's 6 entry rows kept (the refused one still listed here)",
              len(ents) == 6 and all(TF.trading_day(e["entry_t"]) == DAY for e in ents), [(e["book"], e["entry_t"]) for e in ents])
        check("a. book labels never carry an account name", not any(a in json.dumps(sorted(names)) for a in (ACCT_50K, ACCT_ATLAS, ACCT_RAPID)))
        res = TF.build(DAY, root=root, nt=nt, do_replay=False)
        tr = {t["entry_t"]: t for t in res["trades"]}
        check("a. two signals: EMA 03:05 on 3 accounts, MACD 09:30 on 2 (the never-placed Rapid entry dropped)",
              set(tr) == {T_EMA, T_MD} and tr[T_EMA]["accounts"] == 3 and tr[T_MD]["accounts"] == 2
              and tr[T_EMA]["member"] == "EMA" and tr[T_MD]["member"] == "MACD", {k: (v["accounts"], v["member"]) for k, v in tr.items()})
        E, M = tr[T_EMA]["fields"], tr[T_MD]["fields"]
        check("c. all 25 fields on every record, in the AEGIS order", all(list(t["fields"]) == list(TF.FIELDS) for t in res["trades"])
              and len(TF.FIELDS) == 25)
        fe = E["fill"]["value"]
        check("b. fills per book: 50K 26,457.625 (2 micros), ATLAS 26,455, Rapid 26,458",
              fe == {"50K bot": 26457.625, "ATLAS account B": 26455.0, "Rapid EOD lane": 26458.0}, fe)
        sl = E["fees_slippage"]["value"]
        check("b. entry slippage vs the model in ticks (+ = worse for the short): 50K +9.5, ATLAS +20; fees $1.90 a micro",
              sl["50K bot"]["entry_slip_ticks_vs_model"] == 9.5 and sl["ATLAS account B"]["entry_slip_ticks_vs_model"] == 20.0
              and sl["50K bot"]["fees_usd"] == 3.8, sl)
        check("b. the 50K's real stop fill (26,519.25, 1 tick past the stop) from exec_audit",
              sl["50K bot"]["exit_fill_px"] == 26519.25 and sl["50K bot"]["exit_slip_ticks"] == 1.0, sl["50K bot"])
        al = E["account_loss"]["value"]
        check("b. account $: booked -240.79 (the model's) next to the price $ from the fills: (26,457.625 - 26,519.25) x 2 x $2 - $3.80 = -250.30",
              al["50K bot"]["booked_usd"] == -240.79 and al["50K bot"]["booked_is_model"] is True and al["50K bot"]["fills_usd"] == -250.3, al)
        lat = E["order_ack_latency"]["value"]
        k50 = TF.mask(ACCT_50K)
        check("b. latency chain of the 50K's entry: sent 4.12 s after the open, acked 0.08 s later",
              lat.get(k50, {}).get("sent_s_after_open") == 4.12 and lat[k50].get("ack_s_after_send") == 0.08, lat)
        check("b. the contract from the OIF lines", E["contract"]["value"] == ["MNQ 12-26"] and E["contract"]["status"] == "evidence", E["contract"])
        for k in ("liquidity_level", "sweep_extreme", "cisd_level", "conditions"):
            check(f"c. {k}: insufficient with --no-replay, and it names how to settle it",
                  E[k]["status"] == "insufficient" and "le_feed" in (E[k].get("settle") or ""), E[k])
        check("c. stop / target / qty per account are evidence", E["stop"]["value"] == 26519.0 and E["target"]["value"] == 26325.25
              and E["qty_per_account"]["value"]["50K bot"]["qty"] == 2 and E["stop"]["status"] == "evidence", E["qty_per_account"])
        flt = E["fleet_loss"]["value"]
        check("c. fleet: 3 accounts, 4 micros, booked -$481.57 (-240.79 - 120.39 - 120.39)",
              flt["accounts"] == 3 and flt["micros"] == 4 and flt["booked_usd"] == -481.57, flt)
        txt = json.dumps(res)
        check("c. no account name anywhere in the record (last 4 only)", not any(a in txt for a in (ACCT_50K, ACCT_ATLAS, ACCT_RAPID))
              and TF.mask(ACCT_ATLAS) in txt, txt[:200])
        lv = " | ".join(E["live_vs_backtest"]["value"])
        check("c. live vs backtest lists the fill vs model gap (+9.5 ticks worse for the short) and the model-booked $",
              "fill 26,457.62" in lv and "+9.5 ticks, + = worse" in lv and "MODEL" in lv, lv)
        nofill = TF.entries_of_day([{"book": "x", "file": "f", "closes": [], "prov": {},
                                     "ledger": [entry_row(T_EMA + 3, T_EMA, "sell", 1, 26460.0, 26519.0, 26325.25, ACCT_ATLAS, filled=1)]}], DAY)
        check("b. a leg marked filled but without a fill price never reads as a fill at 0", nofill[0]["fill_px"] is None, nofill)
        fg = " | ".join(tr[T_EMA]["flags"])
        check("d. flags: one signal on 3 accounts with its $ at the stop; ATLAS's order out 50 s after the open; big slippage",
              "3 accounts" in fg and "$" in fg and "45 s" in fg and "ticks vs the model" in fg, fg)
        check("d. the MACD trade (2 accounts) has no fleet flag", not any("accounts:" in x for x in tr[T_MD]["flags"]), tr[T_MD]["flags"])
        mf, ma = M["mfe"]["value"], M["mae"]["value"]
        check("e. MFE / MAE of the MACD short from 1m bars (fill 26,610.25): MFE 22.25 pts; the stop reached in the 09:30 minute, "
              "so MAE is capped at the stop (55.25 pts = 1R), never the bar's whole 70-pt range",
              mf and mf["tf"] == "1m" and mf["mfe_pts"] == 22.25 and ma["mae_pts"] == 55.25 and ma["mae_r"] == 1.0
              and ma["stop_reached_bar_et"] == "09:30", (mf, ma))
        check("e. the EMA trade's MFE / MAE fall back to the 5m bars (no 1m file there)", E["mfe"]["value"]["tf"] == "5m", E["mfe"])
        fr = M["feed_freshness"]["value"]
        check("e. feed: the signal bar is in the 5m file, 1 missing 1m bar in the hour before, the LE_Feed log line, order out 4 s / 3 s",
              fr["signal_bar_in_5m_file"] is True and fr["missing_1m_last_hour"] == 1 and len(fr["le_feed_log_lines_that_day"]) == 1
              and fr["order_out_s_after_open"] == {"50K bot": 4.0, "ATLAS account B": 3.0}, fr)
        out = os.path.join(root, "research", "aegis", "forensics", f"{DAY}.json")
        rc = TF.main(["--date", DAY, "--root", root, "--nt", nt, "--no-replay", "--at", "09:30"])
        back = json.load(open(out)) if os.path.exists(out) else {}
        check("f. CLI writes research/aegis/forensics/<date>.json under --root; --at 09:30 keeps the MACD trade only",
              rc == 0 and [t["entry_t"] for t in back.get("trades", [])] == [T_MD] and not os.path.exists(out + ".tmp"), back.get("trades"))
        empty = TF.build("2026-12-01", root=root, nt=nt, do_replay=False)
        check("f. a day without trades -> an empty list, never an error", empty["trades"] == [])
        check("f. the tool has no order / network code", not any(w in open(TF.__file__).read() for w in
                                                                    ("place_bracket", "urlopen", "requests.", "socket", "_route(")))
        check("a. the strategy key from a lane-style row: 'EMA (ATLAS on Zlarior 50K)' -> ema_lon_vix, never 'main'",
              tr[T_EMA]["strategy"] == "ema_lon_vix" and tr[T_MD]["strategy"] == "macd_sweep", (tr[T_EMA]["strategy"], tr[T_MD]["strategy"]))
        packs(tmp)
        timing(tmp)
        replay_real()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{'ALL OK' if not FAIL else str(len(FAIL)) + ' FAILED'}")
    return 1 if FAIL else 0


def packs(tmp):
    """i. The PC's datapipe day packs (<pack>/<day>/trades.jsonl.gz, fills.jsonl.gz, bars/, gaps.json, manifest.json)."""
    import gzip
    pk = os.path.join(tmp, "packs")
    for day, t0, t1 in (("2026-12-08", T_EMA - 86400 - 9 * 3600, T_EMA - 9 * 3600), (DAY, T_EMA - 9 * 3600, T_MD + 4 * 3600)):
        os.makedirs(os.path.join(pk, day, "bars"))
        with gzip.open(os.path.join(pk, day, "bars", "MNQ_5m.csv.gz"), "wt") as fh:
            fh.write("time,open,high,low,close,volume\n" + "".join(",".join(str(x) for x in r) + "\n" for r in bars_5m(t0, t1)))
    led = [{"acct": "atlas", "src": "acctb", "strategy": "MACD", "side": "sell", "qty": 1, "entry": 26589.0, "stop": 26665.5,
            "target": 26325.25, "entry_t": T_MD, "t": T_MD + 5,
            "result": {"ok": True, "account": "...0002", "legs": [{"fill_px": 26618.0, "filled": 1, "qty": 1}]}},
           {"acct": "atlas", "src": "acctb", "strategy": "MACD", "side": "exit", "qty": 1, "reason": "STOP", "pnl": -155.4,
            "entry_t": T_MD, "exit_t": T_MD + 60},
           {"acct": "acctr3", "src": "acctr3", "strategy": "MACD", "side": "sell", "qty": 1, "entry": 26589.0, "stop": 26665.5,
            "target": 26325.25, "entry_t": T_MD, "t": T_MD + 7,
            "result": {"ok": False, "account": "...0009", "error": "fill not reported yet", "legs": [{"ok": False, "qty": 1, "state": None}]}},
           {"acct": "acctr3", "src": "acctr3", "side": "exit", "qty": 1, "reason": "STOP", "pnl": -155.4, "entry_t": T_MD,
            "exit_t": T_MD + 60, "void": "not placed"},
           {"acct": "atlas_v2", "mode": "paper", "strategy": "MACD", "side": "sell", "qty": 5, "entry": 26589.0, "stop": 26665.5,
            "entry_t": T_MD, "t": T_MD + 5, "result": {"ok": True, "legs": [{"fill_px": 26589.0, "filled": 5}]}}]
    with gzip.open(os.path.join(pk, DAY, "trades.jsonl.gz"), "wt") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in led))
    with gzip.open(os.path.join(pk, DAY, "fills.jsonl.gz"), "wt") as fh:
        fh.write(json.dumps({"account": "...0002", "leg": "entry", "entry_t": T_MD, "instrument": "MNQ 12-26", "fill_px": 26618.0,
                             "sent_s_after_open": 5.115, "ack_s_after_send": 0.0, "fill_s_after_sent": 0.081}) + "\n")
    json.dump({"not_routed": [{"t": T_MD + 5, "text": "[ATLAS Rapid ...0007] MACD SHORT NOT routed: size 0 (best-day rule)"},
                              {"t": T_MD - 3600, "text": "an older one"}],
               "uptime": [{"t": T_MD - 200, "et": "09:27", "running": True, "blocked": False, "feed_block": None, "kill": False}]},
              open(os.path.join(pk, DAY, "gaps.json"), "w"))
    json.dump({"code": "abc1234", "chart": {"MNQ": "MNQ 12-26"}}, open(os.path.join(pk, DAY, "manifest.json"), "w"))
    empty = os.path.join(tmp, "emptyroot")
    os.makedirs(os.path.join(empty, "data"))
    res = TF.build(DAY, root=empty, pack=pk, do_replay=False)
    t = res["trades"][0] if len(res["trades"]) == 1 else {}
    f = t.get("fields") or {}
    check("i. pack: the day's live trades from trades.jsonl.gz (a paper book skipped); the never-filled unbacked slot listed under "
          "not_filled, not in the fleet",
          t.get("accounts") == 1 and t.get("member") == "MACD" and [x["book"] for x in t.get("not_filled", [])] == ["Rapid EOD #3 lane"]
          and f["fleet_loss"]["value"]["micros"] == 1, t.get("not_filled"))
    check("i. pack: fill 26,618 and its latency from fills.jsonl.gz; $ if the stop filled at its price = (26,618 - 26,665.5) x $2 - $1.90",
          f["fill"]["value"] == {"ATLAS account B": 26618.0} and f["order_ack_latency"]["value"]["...0002"]["sent_s_after_open"] == 5.115
          and f["account_loss"]["value"]["ATLAS account B"]["fill_to_stop_usd"] == -96.9, (f["fill"], f["account_loss"]))
    check("i. pack: why a lane did not trade (gaps.json not_routed near this open), the bot's uptime, the PC's code, the chart contract",
          t.get("not_routed") == ["[ATLAS Rapid ...0007] MACD SHORT NOT routed: size 0 (best-day rule)"]
          and f["feed_freshness"]["value"]["bot_uptime_near_entry"][0]["running"] is True
          and f["strategy_version"]["value"].get("pc_code_at_pack") == "abc1234" and "head" not in f["strategy_version"]["value"]
          and f["contract"]["value"] == ["MNQ 12-26"], {k: f[k] for k in ("contract", "strategy_version", "feed_freshness")} | {"nr": t.get("not_routed")})
    # 2026-12-04: hand closes of live entries were written with mode "paper"; a hand-moved stop is not the routed stop
    pk2 = os.path.join(tmp, "packs2")
    os.makedirs(os.path.join(pk2, DAY))
    led2 = [{"acct": "rapid", "src": "acctr", "strategy": "S/R", "mode": "live", "side": "buy", "qty": 1, "entry": 26956.25,
             "stop": 26883.0, "target": 27102.75, "entry_t": T_MD, "t": T_MD + 6,
             "result": {"ok": True, "legs": [{"fill_px": 26948.0, "filled": 1, "qty": 1}]}},
            {"acct": "rapid", "src": "acctr", "strategy": "S/R", "mode": "paper", "side": "exit", "qty": 1,
             "reason": "STOP (moved by hand)", "pnl": -15.9, "entry_t": T_MD, "exit_t": T_MD + 1800},
            {"acct": "atlas_v2", "mode": "paper", "strategy": "S/R", "side": "exit", "qty": 5, "reason": "STOP", "pnl": -500.0,
             "entry_t": T_MD, "exit_t": T_MD + 60}]
    with gzip.open(os.path.join(pk2, DAY, "trades.jsonl.gz"), "wt") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in led2))
    with gzip.open(os.path.join(pk2, DAY, "fills.jsonl.gz"), "wt") as fh:
        fh.write(json.dumps({"account": "...0003", "book": "b25k_2", "leg": "entry", "entry_t": T_MD, "fill_px": 26950.0, "filled": 2}) + "\n"
                 + json.dumps({"account": "...0004", "book": "acctr", "leg": "entry", "entry_t": T_MD, "fill_px": 26948.0, "filled": 1}) + "\n")
    r2 = TF.build(DAY, root=empty, pack=pk2, do_replay=False)
    t2 = r2["trades"][0] if len(r2["trades"]) == 1 else {}
    f2 = t2.get("fields") or {}
    lo2 = ((f2.get("account_loss") or {}).get("value") or {}).get("Rapid EOD lane") or {}
    check("i. pack: a live entry's exit row labelled mode 'paper' is still booked (-$15.90); a paper book's exit is not; a stop "
          "moved by hand gets no fill-to-stop $",
          t2.get("accounts") == 1 and lo2.get("booked_usd") == -15.9 and lo2.get("fill_to_stop_usd") is None, (t2.get("accounts"), lo2))
    check("i. pack: a broker fill on a lane with no ledger row (the 25K #2 LIT lane, 2 micros) is listed as unbooked exposure; "
          "the booked lane's own fill is not",
          [(x["book"], x["qty"]) for x in t2.get("unbooked_fills", [])] == [("LIT on 25K #2", 2)]
          and any("no ledger row" in x for x in t2.get("flags", [])), t2.get("unbooked_fills"))
    check("i. pack: 5m bars of every pack day up to the date are joined (the replay's history)",
          res["sources"]["bars_5m"] and f["feed_freshness"]["value"].get("signal_bar_in_5m_file") is True, res["sources"])


def timing(tmp):
    """g. The bar-time audit on the real engine code."""
    from engine.ninjatrader import NinjaTraderBars
    from engine.live import clean_bars
    import pandas as pd
    now = int(dt.datetime(2026, 12, 9, 9, 30, 20, tzinfo=ET).timestamp())
    rows = bars_5m(now - 4 * 86400, now - 300)                  # the last bar = 09:25 (closed at 09:30:00)
    for name, shift in (("open", 0), ("close", 300)):
        folder = os.path.join(tmp, f"nt_{name}")
        os.makedirs(os.path.join(folder, "le_feed"))
        write_bars(os.path.join(folder, "le_feed", "MNQ_5m.csv"), [(r[0] + shift, *r[1:]) for r in rows])
    ok_df, ok_why, _ = NinjaTraderBars(folder=os.path.join(tmp, "nt_open"), roots={"NQ": ["MNQ"]}, stale_s=420).recent_bars("NQ", "5m", "3d", now=now)
    bad_df, bad_why, _ = NinjaTraderBars(folder=os.path.join(tmp, "nt_close"), roots={"NQ": ["MNQ"]}, stale_s=420).recent_bars("NQ", "5m", "3d", now=now)
    check("g. bar-OPEN stamped 5m file read; its last bar is 09:25 (= the 09:25-09:30 candle, closed at 09:30:00)",
          ok_df is not None and int(ok_df["time"].iloc[-1]) == now - 20 - 300, ok_why)
    check("g. the same bars stamped at bar CLOSE (one bar late) are REFUSED by the 17:00-17:59 ET guard: no entry on shifted stamps",
          bad_df is None and "17:00-17:59" in str(bad_why), bad_why)
    df = pd.DataFrame(rows + [(now - 20, 26600.0, 26610.0, 26590.0, 26605.0, 5)], columns=["time", "open", "high", "low", "close", "volume"])
    cl, drops = clean_bars(df, 300, now)
    check("g. live.clean_bars drops the 09:30 bar still forming at 09:30:20; the 09:25 bar is the last decision bar",
          drops["forming"] == 1 and int(cl["time"].iloc[-1]) == now - 20 - 300, drops)


def replay_real():
    """h. The real research code on the PC's own Dec 9 bars (skipped without the data)."""
    pc = os.path.join(ROOT, "research", "aegis", "autopsy", "pc_bars_mnq_5m_2026-12-09.csv")
    hist = os.path.join(ROOT, "data", "NQ_5m.csv")
    if not (os.path.exists(pc) and os.path.exists(hist)):
        print("  [SKIP] h. replay: data/NQ_5m.csv or the Dec 9 PC bars missing")
        return
    sys.path.insert(0, os.path.dirname(pc))
    import replay_dec9 as R
    df, _, _ = R.frame()
    m = TF.replay_macd(df, T_MD, -1, {"gen": {"tf": 5, "osc": "line", "lv": "all"}, "flt": {"depth": 0.5}})
    check("h. 09:30 MACD short: CISD close on the 09:25-09:30 bar, CISD 26,602.50, stop 26,665.50 (1 tick over the 09:15 high)",
          m.get("found") and m["signal_bar_open"] == T_MD - 300 and m["cisd"] == 26602.5 and m["stop"] == 26665.5
          and m["extreme"] == 26665.25 and TF.et_str(m["extreme_bar_open"], "%H:%M") == "09:15" and m["entry_model"] == 26589.0, m)
    check("h. its sweep: a level taken at 07:35 ET, 2 h before the CISD (the research window W = 24 bars); MACD line lower at the higher high",
          m.get("found") and TF.et_str(m["sweep_bar_open"], "%H:%M") == "07:35"
          and m["macd"]["line_at_extreme"] < m["macd"]["line_at_prior_swing"] and m["depth_atr"] >= 0.5, m)
    early = TF.replay_macd(df, T_MD - 300, -1, {"gen": {"tf": 5, "osc": "line", "lv": "all"}})
    late = TF.replay_macd(df, T_MD + 300, -1, {"gen": {"tf": 5, "osc": "line", "lv": "all"}})
    check("h. no MACD short at the 09:25 open (CISD not closed yet) nor at 09:35 (the 09:30 bar is no CISD signal)",
          early.get("found") is False and late.get("found") is False, (early, late))
    e = TF.replay_ema(df, T_EMA, -1, {"entry": {"win": "lon", "trend": "t15_60", "pull": "e50", "sweep": 1, "disp": 0.0, "reg": "nomon"}})
    check("h. 03:05 EMA short candidate: entry 26,460.00, stop 26,519.00 (02:50 high + 1 tick), CISD 26,479.25 on the 03:00 bar, swing swept",
          e.get("found") and e["entry_model"] == 26460.0 and e["stop"] == 26519.0 and e["cisd"] == 26479.25
          and e["signal_bar_open"] == T_EMA - 300 and e["conditions"]["swing_swept"] is True
          and e["extreme"] == 26518.75 and TF.et_str(e["extreme_bar_open"], "%H:%M") == "02:50", e)
    if not os.path.exists(R.PACK_BARS):
        print("  [SKIP] h. replay on the PC's day packs: pc_pack_mnq_5m_2026-12-03_09.csv missing")
        return
    dp, _, _ = R.frame(pack=True)
    e = TF.replay_ema(dp, T_EMA, -1, {"entry": {"win": "lon", "trend": "t15_60", "pull": "e50", "sweep": 1, "disp": 0.0, "reg": "nomon"}})
    c = e.get("conditions") or {}
    check("h. on the PC's complete Dec 3-9 bars (day packs) EVERY EMA rule passes at 03:05: 15m and 1h trend down, the pullback "
          "reached the 5m EMA50, swing swept, CISD; entry 26,460.00, stop 26,519.00",
          e.get("found") and c.get("trend_15m_with_trade") and c.get("trend_1h_with_trade") and c.get("pullback_reached_ema50")
          and c.get("all_entry_rules_pass") is True and e["entry_model"] == 26460.0 and e["stop"] == 26519.0, e)
    none = [TF.replay_ema(dp, t, -1, {"entry": {"win": "lon", "trend": "t15_60", "pull": "e50", "sweep": 1, "disp": 0.0, "reg": "nomon"}})
            for t in (T_EMA - 300, T_EMA + 300)]
    m = TF.replay_macd(dp, T_MD, -1, {"gen": {"tf": 5, "osc": "line", "lv": "all"}, "flt": {"depth": 0.5}})
    check("h. day packs: no EMA short at 03:00 or 03:10; the MACD short again at 09:30 (stop 26,665.50, the revised open 26,589.00 "
          "-> 26,588.75)", all(x.get("found") is False for x in none) and m.get("found") and m["stop"] == 26665.5
          and m["entry_model"] == 26588.75, (none, m))


if __name__ == "__main__":
    sys.exit(main())
