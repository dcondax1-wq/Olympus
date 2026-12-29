"""Contract table for the quant harness: tick, $ per point, MFFU commission, sessions, roll months (paper research only).

    from tools.quant import instruments as I
    m = I.get("GC")          # any alias: GC / MGC / GC1! / CL / ZN / 6E / RTY / YM / NQ / ES ...
    m.tick, m.pv, m.comm, m.data, m.rth, m.flat
    I.table()                # one plain row per market (python -X utf8 -m tools.quant.instruments prints it)

The numbers live in instruments.json next to this file; every field carries its source / "unconfirmed" status there.
Prices of the micro and the full-size contract are the same (GC = MGC, CL = MCL, 6E = M6E, RTY = M2K, YM = MYM), so a
TradingView GC1! export is stored as data/MGC_*.csv and priced per MGC micro.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(ROOT, "data")
_DOC = None


def doc() -> dict:
    global _DOC
    if _DOC is None:
        with open(os.path.join(HERE, "instruments.json"), encoding="utf-8") as fh:
            _DOC = json.load(fh)
    return _DOC


@dataclass(frozen=True)
class Instrument:
    key: str            # table key = the micro we would trade (MNQ, MES, MGC, MCL, M6E, M2K, MYM, 10Y)
    name: str
    data: str           # data/<data>_<tf>.csv prefix (NQ, ES, MGC, MCL, 6E, M2K, MYM, ZN)
    tv: str             # TradingView continuous symbol to export
    tick: float
    pv: float           # $ per point per micro
    comm: float | None  # MFFU round trip per micro (None = not offered)
    rth: tuple          # (start, end) ET minutes: cash / pit session
    flat: int           # research flat time, ET minutes (bots: equity 15:55, gold 13:25, crude 14:25)
    months: str         # contract months (CME codes)
    roll_rule: str      # equity | gold | crude | fx | bond
    mffu: str
    extra: dict = field(default_factory=dict, compare=False, hash=False)

    @property
    def tick_usd(self) -> float:
        return round(self.tick * self.pv, 6)

    @property
    def offered(self) -> bool:
        return self.comm is not None

    def cost_rt(self, slip_ticks: int = 1) -> float:
        """$ per micro round trip: commission + slip_ticks on entry and on exit."""
        return round((self.comm or 0.0) + 2 * slip_ticks * self.tick_usd, 4)


def key_of(sym: str) -> str:
    """'GC1!' / 'COMEX:GC1!' / 'gc' / 'MGC' -> 'MGC'; 'NQ' -> 'MNQ'; data prefixes 'ZN' / '6E' work too."""
    s = sym.upper().split(":")[-1]
    s = re.sub(r"1!$|!$", "", s)
    d = doc()
    if s in d["instruments"]:
        return s
    if s in d["tv_alias"]:
        return d["tv_alias"][s]
    for k, v in d["instruments"].items():
        if v["data"].upper() == s:
            return k
    raise KeyError(f"unknown instrument {sym!r}: known {sorted(d['tv_alias'])}")


def get(sym: str) -> Instrument:
    k = key_of(sym)
    v = doc()["instruments"][k]
    core = {"name", "data", "tv", "tick", "pv", "comm", "rth", "flat", "months", "roll_rule", "mffu"}
    return Instrument(k, v["name"], v["data"], v["tv"], float(v["tick"]), float(v["pv"]),
                      None if v["comm"] is None else float(v["comm"]), tuple(v["rth"]), int(v["flat"]), v["months"],
                      v["roll_rule"], v["mffu"], {a: b for a, b in v.items() if a not in core})


def all_keys() -> list:
    return list(doc()["instruments"])


def typical_range_ticks(sym: str, a: str = "2026-01-01", z: str = "2026-12-31"):
    """Median daily (18:00-17:00 ET) high-low in ticks from data/<data>_5m.csv, or None if there is no file."""
    import pandas as pd
    m = get(sym)
    p = os.path.join(DATA, f"{m.data}_5m.csv")
    if not os.path.exists(p):
        return None
    df = pd.read_csv(p, usecols=["time", "high", "low"])
    et = pd.to_datetime(df["time"], unit="s", utc=True).dt.tz_convert("America/New_York")
    day = (et + pd.Timedelta(hours=6)).dt.strftime("%Y-%m-%d")
    g = df.groupby(day.values).agg(h=("high", "max"), l=("low", "min"))
    g = g[(g.index >= a) & (g.index <= z)]
    if g.empty:
        return None
    return int(round(float((g["h"] - g["l"]).median()) / m.tick))


def lit_spec(sym: str, comm: float | None = None):
    """An engine.lit_markets.Spec for this market (research only: lit_markets.use swaps engine/lit.py's market numbers
    inside one with-block and puts NQ's back). Equity indices use the VIX band as NQ; others their own 20-day realized vol."""
    from engine import lit_markets as LM   # imported late: engine/ is read-only for this lane, never edited
    m = get(sym)
    pit = None if m.roll_rule == "equity" else (m.rth[0], m.rth[1])
    c = m.comm if comm is None else comm
    if c is None:
        c = 0.0
    return LM.Spec(m.data, m.key, m.name, "", m.tick, m.pv, float(c), "tools/quant/instruments.json",
                   "VIX" if m.roll_rule == "equity" else "rv20", m.months, pit=pit)


def fmt_time(mod: int) -> str:
    return f"{mod // 60:02d}:{mod % 60:02d}"


def table() -> list:
    out = []
    for k in all_keys():
        m = get(k)
        rng = typical_range_ticks(k)
        out.append({"micro": k, "tv": m.tv, "tick": m.tick, "tick_$": m.tick_usd, "$/pt": m.pv,
                    "mffu_rt": m.comm, "cost_rt_1tick": m.cost_rt() if m.offered else None,
                    "rth_et": f"{fmt_time(m.rth[0])}-{fmt_time(m.rth[1])}", "eth_et": "18:00-17:00",
                    "flat_et": fmt_time(m.flat), "months": m.months,
                    "range_ticks": rng if rng is not None else "unconfirmed (no data yet)", "mffu": m.mffu})
    return out


if __name__ == "__main__":
    import pandas as pd
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 60)
    print(pd.DataFrame(table()).to_string(index=False))
