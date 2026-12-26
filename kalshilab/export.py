"""Write the page's files. Every number comes from the ledger, the last scan or a labelled simulation; a part with no data says so."""
from __future__ import annotations

import json
import os

from . import VERSION, config, metrics
from .base import LEVELS

RESEARCH = os.path.join(config.ROOT, "research", "kalshilab")


def write(name, obj, out=None):
    out = out or config.OUT_DIR
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, name)
    with open(p + ".tmp", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        fh.write("\n")
    os.replace(p + ".tmp", p)
    return p


def _read(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def read(name, out=None):
    return _read(os.path.join(out or config.OUT_DIR, name))


def _r(x, n=4):
    if isinstance(x, float):
        return round(x, n)
    if isinstance(x, dict):
        return {k: _r(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_r(v, n) for v in x]
    return x


def thin(curve, k=400):
    if len(curve) <= k:
        return curve
    step = (len(curve) - 1) / (k - 1)
    return [curve[round(i * step)] for i in range(k)]


def state(paper, cfg, at, sources, warnings):
    st = paper.state()
    dd = 1 - st["equity"] / st["peak"] if st["peak"] else 0.0
    pf = paper.portfolio(st)
    share = lambda d: {str(k): 100 * v / st["equity"] for k, v in sorted(d.items(), key=lambda kv: -kv[1]) if v} if st["equity"] else {}  # noqa: E731
    p = cfg["policy"]
    used = 100 * st["deployed"] / st["equity"] if st["equity"] else 0.0
    return _r({"v": 1, "version": VERSION, "at": at, "mode": "paper", "live": False, "execution": "off: this build has no way to send an order", "sources": sources, "warnings": warnings,
               "policy": {"kellyFraction": p["kelly_fraction"], "uncertaintyWeight": p["uncertainty"], "maxPerTradePct": 100 * p["max_trade"], "maxPerTradeUnprovenPct": 100 * p["max_trade_unproven"], "maxPerEventPct": 100 * p["max_event"],
                          "maxCorrelatedPct": 100 * p["max_group"], "maxCategoryPct": 100 * p["max_category"], "maxTotalPct": 100 * p["max_total"], "minCashPct": 100 * p["min_cash"],
                          "shrinkFromDrawdownPct": 100 * p["dd_start"], "stopDrawdownPct": 100 * p["dd_stop"], "maxShareOfBookPct": 100 * p["max_depth"], "minEdgeCents": 100 * p["min_net_edge"], "status": "provisional"},
               "account": {"start": st["start"], "equity": st["equity"], "cash": st["cash"], "deployed": st["deployed"], "realized": st["realized"],
                           "unrealized": st["equity"] - st["start"] - st["realized"], "dd": 100 * dd, "maxDd": 100 * st["maxDd"], "halted": st["halted"], "fees": st["fees"],
                           "growth": 100 * (st["equity"] / st["start"] - 1)},
               "risk": {"usedPct": used, "budgetPct": 100 * p["max_total"], "leftPct": max(0.0, 100 * p["max_total"] - used), "worstCasePct": -used, "byEvent": share(pf.by_event),
                        "byGroup": share(pf.by_group), "byCategory": share(pf.by_category)},
               "ledger": {"rows": len(paper.led.rows), "head": paper.led.rows[-1]["hash"] if paper.led.rows else "", "signals": len(paper.led.kind("signal")), "misses": len(paper.led.kind("miss"))}}, 6)


def paper_json(paper, at):
    st = paper.state()
    keep = ("pos", "strategy", "level", "event", "title", "contract", "category", "group", "side", "qty", "cost", "fee", "ev", "fair", "settles", "at", "legs", "version")
    per = lambda p: {"price": (p["cost"] - p["fee"]) / p["qty"], "slip": p.get("slip", 0.0) / p["qty"]}  # noqa: E731
    pos = [{**{k: p.get(k) for k in keep}, **per(p), "mark": paper.marks.get(p["pos"]), "id": p["sid"], "riskPct": 100 * p["cost"] / st["equity"]} for p in st["open"].values()]
    tr = [{**{k: p.get(k) for k in keep}, **per(p), "id": p["sid"], "pnl": p["pnl"], "paid": p["paid"], "closedAt": p["closedAt"], "results": p["results"]} for p in st["closed"]]

    vers = paper.cfg.get("versions") or {}

    def name(p, key):                                    # an older version of a rule keeps its own line: "metals_clock (before clock-2)"
        now = vers.get(p.get("strategy")) if key == "strategy" else None
        return str(p.get(key)) if not now or p.get("version") == now else f"{p['strategy']} (before {now})"

    def by(key):
        g = {}
        for p in st["closed"]:
            g.setdefault(name(p, key), []).append(p)
        out = {k: metrics.trades(v) for k, v in g.items()}
        for p in st["open"].values():
            k = name(p, key)
            out.setdefault(k, {"n": 0, "events": 0, "net": 0.0, "fees": 0.0})
            out[k]["open"] = out[k].get("open", 0) + 1
        return out
    opened, miss = len(st["open"]) + len(st["closed"]), len(paper.led.kind("miss"))
    s = {**metrics.trades(st["closed"]), "opened": opened, "missed": miss, "fillRate": opened / (opened + miss) if opened + miss else None, "drawdown": metrics.drawdown(st["curve"], st["start"]),
         "forecast": metrics.forecast([r for r in paper.led.kind("outcome") if r.get("version") == vers.get(r.get("strategy"), r.get("version"))]), "feesPaid": st["fees"]}
    return _r({"at": at, "kind": "paper", "positions": pos, "trades": tr[-400:], "equity": thin(st["curve"]), "byStrategy": by("strategy"), "byCategory": by("category"), "stats": s,
               "note": "Paper only. Fills are made on a second look at the real book, with half its size, exact fees in. Open positions are valued at the bid. 100 = the start."}, 6)


def strategies_json(strats, problems, at, research=None):
    """Every loaded strategy's own words + the research lane's ranked list (research/kalshilab/strategies.json) when it is there."""
    base = _read(os.path.join(research or RESEARCH, "strategies.json")) or {}
    rows = {r["id"]: dict(r) for r in (base.get("strategies") if isinstance(base, dict) else base) or [] if isinstance(r, dict) and r.get("id")}
    for s in strats:
        info = getattr(s, "info", None) or {}
        rows[s.id] = {"id": s.id, "name": s.name, **info, **rows.get(s.id, {}), "level": rows.get(s.id, {}).get("level", s.level), "running": True}
    out = sorted(rows.values(), key=lambda r: (r.get("rank") or 999, r["id"]))
    for r in out:
        r["levelName"] = LEVELS.get(r.get("level"), "")
        r.setdefault("numbers", {})
    return {"at": at, "strategies": out, "problems": [{"id": p["id"], "error": p["error"]} for p in problems]}


def calib_json(paper, at, research=None):
    """Calibration of our own recorded forecasts; the research lane's historical calibration (calib.json) rides along under `history`."""
    rows = paper.led.kind("outcome")
    cat = {}
    for r in rows:
        cat.setdefault(str(r.get("category")), []).append(r)
    old = _read(os.path.join(research or RESEARCH, "calib.json"))
    own = metrics.bins(rows)
    return _r({"at": at, "source": "paper" if own else ("history" if old else "none"), "n": len(rows), "bins": own or (old or {}).get("bins", []),
               "byCategory": {k: metrics.bins(v) for k, v in cat.items()} or (old or {}).get("byCategory", {}), "history": old,
               "note": "Our recorded forecasts against what happened." if own else "No forecast has settled yet." + (" Showing the historical study." if old else "")})
