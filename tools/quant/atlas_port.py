"""ATLAS's 3 members (EMA ema_lon_vix, MD macd_sweep, SR sr_nyreclaim as second_model.json) on any market of
tools/quant/instruments.json (paper research only; PREREG (ii)).

    python -X utf8 tools/quant/atlas_port.py MGC            # writes research/quant/markets/atlas_MGC.json (trades + scores)
    python -X utf8 tools/quant/atlas_port.py parity          # ES with the 2026-11-20 settings = research/second/atlas_es_trades.json

Route: tools/atlas_es.members (the 2026-11-20 ES port: the research generators fed the market's 5m bars) run in a child process
with the market's numbers patched in: the tick of tools/second_ema / second_md / second_sr (stop buffers, 1-tick slippage), their
$ per point and commission, atlas_es K = the market's median 5m ATR / NQ's on common 2026 Jan-Jun days (ONE k, no grid), and the
EMA breakeven offset = 1 tick + the commission in whole ticks (engine/lit_markets.be_off). Unchanged: ATR / R / bar-count
settings and the VIX band (VIX% x the market's own price). Read-only use of engine/ and tools/second_*.py: nothing is edited.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from tools.quant import harness as H  # noqa: E402
from tools.quant import instruments as I  # noqa: E402

OUT = os.path.join(ROOT, "research", "quant", "markets")


def k_of(sym: str) -> dict:
    from tools import other_markets as OM
    b5, _ = OM.load_bars(I.get(sym).data, H.DATA)
    return OM.k_ratio(b5)


def child(sym: str, k: float, beo: float, path: str):
    """Runs in its own process (the generators keep module-level state)."""
    from engine import lit_markets as LM
    from tools import atlas_es as A
    from tools import second_ema as SE
    from tools import second_md as SM
    from tools import second_sr as SR
    m = I.get(sym)
    for mod in (SE, SM, SR):
        mod.TICK, mod.PV, mod.COMM = m.tick, m.pv, m.comm
    SM.SLIP = m.tick
    SE.CPTS = m.comm / m.pv
    A.K, A.COMM, A.BEO_ES = k, m.comm, beo
    A.PVI = {**A.PVI, m.data: m.pv}
    _ = LM
    return A.members(m.data, path)


def run_child(sym: str, k: float, beo: float) -> dict:
    tmp = tempfile.mkdtemp(prefix="atlas_port_")
    p = os.path.join(tmp, "out.json")
    code = (f"import sys; sys.path.insert(0, {ROOT!r}); from tools.quant import atlas_port as P; "
            f"P.child({sym!r}, {k!r}, {beo!r}, {p!r})")
    subprocess.run([sys.executable, "-X", "utf8", "-c", code], check=True, cwd=ROOT)
    return json.load(open(p))


def to_frame(rows: list, sym: str) -> pd.DataFrame:
    """atlas_es rows (pts already carry the slippage, commission not) -> harness rows, $ per 1 micro."""
    m = I.get(sym)
    tr = pd.DataFrame(rows)
    if tr.empty:
        return tr
    tr["usd"] = tr["pts"] * m.pv - m.comm
    tr["side"] = tr["dir"]
    tr["day"] = pd.to_datetime(tr["day"])
    return tr.sort_values("entry_t").reset_index(drop=True)


def score(sym: str, member: str, rows: list, n_variants: int = 43, n_placebo: int = 200) -> dict:
    tr = to_frame(rows, sym)
    st = H.stats(tr, "usd", sym=sym)
    sig = pd.DataFrame({"time": tr["entry_t"], "side": tr["dir"], "stop": tr["stop"], "target": tr["target"],
                        "exit_time": tr["exit_t"]})
    kw = {"eod_mod": H.flat_mod(sym)}
    pdir = H.placebo(sig, sym, n_placebo, "direction", sim_kw=kw)
    ptim = H.placebo(sig, sym, n_placebo, "time", sim_kw=kw)
    first = str(H.load_bars(sym, "5m")["day"].min().date())
    ds = H.deflated_sharpe(H.daily(tr, sym=sym, start=first), n_variants)
    p = st.loc[[n for n, _, _ in H.PERIODS]]
    tpw = bool(((p["tr_wk"] >= 2) & (p["tr_wk"] <= 4)).all())
    surv = bool(st.attrs["survivor_periods"]) and pdir["p"] < 0.05 and ptim["p"] < 0.05 and ds.get("dsr", 0) >= 0.95 and tpw
    return {"member": member, "trades": int(len(tr)),
            "per_micro": [{"period": i, **r} for i, r in st.to_dict("index").items()],
            "placebo_direction": pdir, "placebo_time": ptim, "dsr": ds,
            "corr_daily_vs_bots": H.corr_with_current(H.daily(tr, sym=sym, start=first)), "survivor": surv}


def run(sym: str) -> dict:
    from engine import lit_markets as LM
    m = I.get(sym)
    kk = k_of(sym)
    beo = LM.be_off(I.lit_spec(sym))
    T = run_child(sym, kk["k"], beo)
    res = {"sym": sym, "k": kk, "beo": beo, "members": {nm: score(sym, nm, rows) for nm, rows in T.items() if nm != "MD_1m"}}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, f"atlas_{m.data}.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    return res


def parity() -> dict:
    """ES with the stored port's own settings (k 0.28, BE 0.75): the trades must match research/second/atlas_es_trades.json."""
    st = json.load(open(os.path.join(ROOT, "research", "second", "atlas_es_trades.json")))["trades"]
    T = run_child("MES", 0.28, 0.75)
    out = {}
    for nm in ("EMA", "MD", "SR"):
        a = {(t["day"], int(t["entry_t"]), int(t["dir"])) for t in st[nm] if t["day"] <= "2026-10-16"}
        b = {(t["day"], int(t["entry_t"]), int(t["dir"])) for t in T[nm] if t["day"] <= "2026-10-16"}
        out[nm] = {"stored": len(a), "now": len(b), "same": len(a & b)}
    print(out)
    return out


if __name__ == "__main__":
    s = sys.argv[1]
    if s == "parity":
        parity()
    else:
        r = run(s)
        for nm, v in r["members"].items():
            print(nm, v["trades"], "survivor", v["survivor"])
            print(pd.DataFrame(v["per_micro"]).set_index("period").to_string())
