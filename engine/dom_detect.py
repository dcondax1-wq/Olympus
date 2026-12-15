r"""Order-book (DOM) event detectors for the LE_DepthRec rows (day-1215-flow 2026-12-15). RESEARCH ONLY, READ-ONLY.

Written before a single day of depth exists (0 days recorded on 2026-12-15): these run on the day ninjatrader/LE_DepthRec.cs has
recorded some. Pure functions on pandas DataFrames: nothing is written, nothing is fetched, nothing here can place, change or cancel
an order (this module imports only numpy / pandas, and engine.depthrec lazily inside load_depth()). No bot module imports it.

Input
  depth   one LE_DepthRec day as engine.depthrec.read_csv returns it (load_depth(path) does that):
          t_ms,bp,bd1..bd10,bs1..bs10,ad1..ad10,as1..as10[,ba,br,aa,ar,ne,k]
          bp = best bid price; bdN / adN = ticks below / above bp of bid / ask level N (-1 = no level); bsN / asN = size there;
          ba / br = bid contracts added / removed in the top 10 since the previous row, aa / ar the same on the ask side.
  trades  t_ms (or engine.tickrec's t_ns), price, size, side (+1 buy aggressor lifted the ask, -1 sell aggressor hit the bid,
          0 unknown). Optional for pull_stack / spoofs, required (else empty) for icebergs.
  Prices are handled as integer NQ ticks (TICK = 0.25). Empty, torn or column-short input returns empty results; nothing raises.

Rules (thresholds are the module constants below)
1. icebergs(depth, trades)   iceberg / reload (Bookmap "resistance", Jigsaw "reload"). An episode = consecutive rows while price P
   stays the best bid (best ask), cut at ICE_WINDOW_MS (60 s). Volume traded at P by the aggressor hitting that side (sells at the
   bid, buys at the ask) from the episode's first row to the row where P stops being best must be >= ICE_MULT (1.5x) the largest
   size ever displayed at P in the episode AND >= ICE_MIN (20 lots), and the displayed size must reload >= ICE_RELOADS (2) times.
   A reload = a row whose size at P is above (previous row's size - volume traded at P between the two rows) with a trade at P in
   the last REFILL_MS (1,000 ms): the queue came back after a fill instead of shrinking by it. (A sure read needs CME market-by-order
   data; this is the snapshot proxy, and other traders joining the queue also count as a reload.)
   -> t_start, t_end, price, side ('bid' / 'ask'), traded, max_shown, reloads
2. pull_stack(depth, levels, trades=None)   size resting AT each named level (dict name -> price, e.g. {"PDH": 21000.25}) on its
   proper side (at or below the best bid = 'bid', at or above the best ask = 'ask'; any of the 10 levels; 0 when the price is inside
   the recorded range but empty) while it is inside the recorded top 10 (= price approaching). 'pull' = the size drops by
   >= PULL_FRAC (50%) and >= PULL_MIN (20 lots) from its max within the last PULL_MS (3,000 ms), with no trade at that price in that
   time. Without trades the evidence is the flow columns: contracts removed on that side (br / ar) over the drop >= the drop (when the
   file has flow), and the level was never the best on its side in that time (so it could not have been filled). 'stack' = the size
   grows by >= PULL_MIN and to >= (1 + PULL_FRAC) x its min within PULL_MS. After an event the reference restarts at that row.
   -> t_ms, level, price, side, before, after, kind
3. spoofs(depth, trades=None)   a wall = size >= SPOOF_MULT (3x) the median top-10 level size on that side over the prior
   SPOOF_MED_MS (5 min; median of the per-row medians of the non-empty levels) and >= SPOOF_MIN (50 lots), shown within SPOOF_TICKS
   (4 ticks) of the best price on its side. It is "off" when its size falls under the threshold it was born with (or price crosses
   it). Flagged "probable spoof (pulled before touch)" when it lived < SPOOF_LIFE_MS (10,000 ms) and nothing traded at its price
   between on and off (+ SPOOF_SLACK_MS for the snapshot lag). Without trades a wall counts as touched when it was ever the best on
   its side. A wall that was traded at, or that scrolled out of the recorded top 10 as price left, is not a spoof.
   -> t_on, t_off, price, side, size, life_ms, note
4. summary(depth, trades=None, levels=None)   {"rows", "icebergs", "pulls", "stacks", "spoofs"} counts for a future nightly line.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

TICK = 0.25                 # NQ
LEVELS = 10

ICE_MULT = 1.5              # traded at P >= 1.5x the max displayed at P
ICE_MIN = 20                # ... and >= 20 lots
ICE_RELOADS = 2             # displayed size refilled at least twice
REFILL_MS = 1_000           # a refill counts when it shows within 1 s of a trade at P
ICE_WINDOW_MS = 60_000      # one iceberg window = while P stays best, at most 60 s

PULL_FRAC = 0.50            # pull: size at the level drops >= 50% ... (stack: grows to >= 150%)
PULL_MIN = 20               # ... and >= 20 lots
PULL_MS = 3_000             # ... within 3 s

SPOOF_MULT = 3.0            # wall >= 3x the median top-10 level size on that side (prior 5 min)
SPOOF_MIN = 50              # ... and >= 50 lots
SPOOF_TICKS = 4             # ... within 4 ticks of the best price on its side
SPOOF_LIFE_MS = 10_000      # pulled within 10 s
SPOOF_MED_MS = 300_000      # median window: prior 5 minutes
SPOOF_SLACK_MS = 250        # a trade up to one snapshot after the wall vanished still counts as a touch
SPOOF_NOTE = "probable spoof (pulled before touch)"

ICE_COLS = ["t_start", "t_end", "price", "side", "traded", "max_shown", "reloads"]
PS_COLS = ["t_ms", "level", "price", "side", "before", "after", "kind"]
SPOOF_COLS = ["t_on", "t_off", "price", "side", "size", "life_ms", "note"]
FLOW = ["ba", "br", "aa", "ar", "ne", "k"]


# ------------------------------------------------------------------------------------------------------------ input
def load_depth(path: str) -> pd.DataFrame:
    """One LE_DepthRec CSV through engine.depthrec.read_csv (torn last line dropped); empty frame when it cannot be read."""
    try:
        from engine import depthrec
        return depthrec.read_csv(path)
    except Exception:  # noqa: BLE001
        return pd.DataFrame()


class _Book:
    """Depth rows as arrays: t (ms), per side the price (ticks, -1 = no level) and size of the 10 levels, best tick, flow."""

    def __init__(self, depth):
        x = depth if isinstance(depth, pd.DataFrame) else pd.DataFrame()
        if not len(x) or "t_ms" not in x.columns or "bp" not in x.columns:
            x = pd.DataFrame(columns=["t_ms", "bp"])
        x = x.copy()
        for c in ("t_ms", "bp"):
            x[c] = pd.to_numeric(x[c], errors="coerce")
        x = x.dropna(subset=["t_ms", "bp"])
        x = x[x["bp"] > 0].sort_values("t_ms", kind="stable").reset_index(drop=True)
        self.n = n = len(x)
        self.t = x["t_ms"].to_numpy(np.int64) if n else np.zeros(0, np.int64)
        bpt = np.rint(x["bp"].to_numpy(float) / TICK).astype(np.int64) if n else np.zeros(0, np.int64)

        def mat(pref, fill):
            m = np.full((n, LEVELS), fill, np.int64)
            for k in range(LEVELS):
                c = f"{pref}{k + 1}"
                if c in x.columns:
                    m[:, k] = pd.to_numeric(x[c], errors="coerce").fillna(fill).to_numpy(float).astype(np.int64)
            return m
        bd, bs, ad, as_ = mat("bd", -1), mat("bs", 0), mat("ad", -1), mat("as", 0)
        ok_b, ok_a = (bd >= 0) & (bs > 0), (ad >= 0) & (as_ > 0)
        self.px = {"bid": np.where(ok_b, bpt[:, None] - bd, -1), "ask": np.where(ok_a, bpt[:, None] + ad, -1)}
        self.sz = {"bid": np.where(ok_b, bs, 0), "ask": np.where(ok_a, as_, 0)}
        big = np.iinfo(np.int64).max
        self.best = {"bid": np.where(ok_b, self.px["bid"], -1).max(axis=1, initial=-1),
                     "ask": np.where(ok_a, self.px["ask"], big).min(axis=1, initial=big)}
        self.best["ask"] = np.where(self.best["ask"] == big, -1, self.best["ask"])
        self.deep = {"bid": np.where(ok_b, self.px["bid"], big).min(axis=1, initial=big),
                     "ask": np.where(ok_a, self.px["ask"], -1).max(axis=1, initial=-1)}
        self.deep["bid"] = np.where(self.deep["bid"] == big, -1, self.deep["bid"])
        self.flow = {}
        for c in FLOW:
            v = pd.to_numeric(x[c], errors="coerce").fillna(0).to_numpy(float).astype(np.int64) if c in x.columns else np.zeros(n, np.int64)
            self.flow[c] = v
        self.has_flow = bool(n and (self.flow["ne"].any() or self.flow["br"].any() or self.flow["ar"].any()))

    def size_at(self, side: str, tk: int) -> tuple[np.ndarray, np.ndarray]:
        """(size at tick tk on that side per row, visible mask: tk inside the recorded range of that side)."""
        if not self.n:
            return np.zeros(0, np.int64), np.zeros(0, bool)
        s = np.where(self.px[side] == tk, self.sz[side], 0).sum(axis=1)
        b, d = self.best[side], self.deep[side]
        vis = (b >= 0) & (d >= 0) & ((tk <= b) & (tk >= d) if side == "bid" else (tk >= b) & (tk <= d))
        return s, vis


class _Trades:
    def __init__(self, trades):
        x = trades if isinstance(trades, pd.DataFrame) else pd.DataFrame()
        self.given = trades is not None and isinstance(trades, pd.DataFrame)
        t = None
        if len(x):
            if "t_ms" in x.columns:
                t = pd.to_numeric(x["t_ms"], errors="coerce")
            elif "t_ns" in x.columns:
                t = pd.to_numeric(x["t_ns"], errors="coerce") // 1_000_000
        if t is None or "price" not in x.columns:
            self.t, self.tk, self.size, self.side = (np.zeros(0, np.int64),) * 2 + (np.zeros(0, float), np.zeros(0, np.int64))
            return
        sz_col = next((c for c in ("size", "qty", "volume") if c in x.columns), None)
        d = pd.DataFrame({"t": t, "p": pd.to_numeric(x["price"], errors="coerce"),
                          "s": pd.to_numeric(x[sz_col], errors="coerce") if sz_col else 1.0,
                          "sd": pd.to_numeric(x["side"], errors="coerce") if "side" in x.columns else 0})
        d = d.dropna(subset=["t", "p", "s"])
        d = d[(d.p > 0) & (d.s > 0)].sort_values("t", kind="stable")
        self.t = d.t.to_numpy(float).astype(np.int64)
        self.tk = np.rint(d.p.to_numpy(float) / TICK).astype(np.int64)
        self.size = d.s.to_numpy(float)
        self.side = d.sd.fillna(0).to_numpy(float).astype(np.int64)

    def vol(self, tk: int, t0: int, t1: int, lo_closed=True, side: int = 0) -> float:
        """Volume traded at tick tk in [t0, t1] ((t0, t1] when lo_closed is False); side +1 / -1 = only that aggressor
        (unknown-side prints count for either)."""
        a = np.searchsorted(self.t, t0, "left" if lo_closed else "right")
        b = np.searchsorted(self.t, t1, "right")
        if b <= a:
            return 0.0
        m = self.tk[a:b] == tk
        if side:
            m &= self.side[a:b] != -side
        return float(self.size[a:b][m].sum())

    def last_t(self, tk: int, t0: int, t1: int, side: int = 0):
        a, b = np.searchsorted(self.t, t0, "left"), np.searchsorted(self.t, t1, "right")
        m = self.tk[a:b] == tk
        if side:
            m &= self.side[a:b] != -side
        return int(self.t[a:b][m][-1]) if m.any() else None


def _px(tk) -> float:
    return round(int(tk) * TICK, 2)


# ------------------------------------------------------------------------------------------------------------ 1. icebergs
def icebergs(depth, trades) -> pd.DataFrame:
    try:
        return _icebergs(_Book(depth), _Trades(trades))
    except Exception:  # noqa: BLE001  (a research read never takes the nightly down)
        return pd.DataFrame(columns=ICE_COLS)


def _icebergs(bk: _Book, tr: _Trades) -> pd.DataFrame:
    out = []
    if not bk.n or not len(tr.t):
        return pd.DataFrame(out, columns=ICE_COLS)
    t = bk.t
    for side, agg in (("bid", -1), ("ask", 1)):
        best = bk.best[side]
        s_best = np.where(bk.px[side] == best[:, None], bk.sz[side], 0).sum(axis=1)
        i, n = 0, bk.n
        while i < n:
            if best[i] < 0:
                i += 1
                continue
            P, a, j = int(best[i]), i, i
            while j + 1 < n and best[j + 1] == P and t[j + 1] - t[a] < ICE_WINDOW_MS:
                j += 1
            t_stop = int(t[j + 1]) if j + 1 < n else int(t[j]) + REFILL_MS
            t_stop = min(t_stop, int(t[a]) + ICE_WINDOW_MS)
            traded = tr.vol(P, int(t[a]), t_stop - 1, side=agg)
            if traded >= ICE_MIN:
                shown = int(s_best[a:j + 1].max())
                reloads = 0
                for r in range(a + 1, j + 1):
                    between = tr.vol(P, int(t[r - 1]), int(t[r]), lo_closed=False, side=agg)
                    lt = tr.last_t(P, int(t[r]) - REFILL_MS + 1, int(t[r]), side=agg)
                    if lt is not None and s_best[r] > s_best[r - 1] - between:
                        reloads += 1
                if traded >= ICE_MULT * shown and reloads >= ICE_RELOADS:
                    lt = tr.last_t(P, int(t[a]), t_stop - 1, side=agg)
                    out.append([int(t[a]), max(int(t[j]), lt or 0), _px(P), side, float(traded), shown, reloads])
            i = j + 1
    return pd.DataFrame(out, columns=ICE_COLS)


# ------------------------------------------------------------------------------------------------------------ 2. pull / stack
def pull_stack(depth, levels, trades=None) -> pd.DataFrame:
    try:
        return _pull_stack(_Book(depth), levels, _Trades(trades))
    except Exception:  # noqa: BLE001
        return pd.DataFrame(columns=PS_COLS)


def _level_items(levels):
    if isinstance(levels, dict):
        items = list(levels.items())
    else:
        items = [(lv[0], lv[1]) for lv in (levels or []) if isinstance(lv, (tuple, list)) and len(lv) >= 2]
    out = []
    for name, p in items:
        try:
            p = float(p)
        except (TypeError, ValueError):
            continue
        if np.isfinite(p) and p > 0:
            out.append((str(name), int(round(p / TICK))))
    return out


def _pull_stack(bk: _Book, levels, tr: _Trades) -> pd.DataFrame:
    out = []
    if not bk.n:
        return pd.DataFrame(out, columns=PS_COLS)
    t = bk.t
    for name, L in _level_items(levels):
        per = {}
        for side in ("bid", "ask"):
            per[side] = bk.size_at(side, L)
        # proper side per row: bid when L <= best bid, ask when L >= best ask; '' = inside the spread / not recorded
        sd = np.where(per["bid"][1], 1, np.where(per["ask"][1], 2, 0))
        size = np.where(sd == 1, per["bid"][0], np.where(sd == 2, per["ask"][0], 0))
        start = 0
        for i in range(bk.n):
            if sd[i] == 0:
                continue
            side = "bid" if sd[i] == 1 else "ask"
            lo = max(start, int(np.searchsorted(t, t[i] - PULL_MS, "left")))
            ref = [r for r in range(lo, i) if sd[r] == sd[i]]
            if not ref:
                continue
            rs = size[ref]
            hi_r, lo_r = ref[int(np.argmax(rs))], ref[int(np.argmin(rs))]
            hi, lo_v, now = int(size[hi_r]), int(size[lo_r]), int(size[i])
            kind = None
            if hi - now >= PULL_MIN and now <= (1 - PULL_FRAC) * hi:
                drop = hi - now
                if tr.given:
                    ok = tr.vol(L, int(t[hi_r]), int(t[i])) == 0
                else:
                    at_best = bool((bk.best[side][hi_r:i + 1] == L).any())
                    rem = int(bk.flow["br" if side == "bid" else "ar"][hi_r + 1:i + 1].sum())
                    ok = not at_best and (rem >= drop if bk.has_flow else True)
                if ok:
                    kind, before = "pull", hi
            if kind is None and now - lo_v >= PULL_MIN and now >= (1 + PULL_FRAC) * lo_v:
                kind, before = "stack", lo_v
            if kind:
                out.append([int(t[i]), name, _px(L), side, before, now, kind])
                start = i
    return pd.DataFrame(out, columns=PS_COLS).sort_values("t_ms", kind="stable").reset_index(drop=True)


# ------------------------------------------------------------------------------------------------------------ 3. spoofs
def spoofs(depth, trades=None) -> pd.DataFrame:
    try:
        return _spoofs(_Book(depth), _Trades(trades))
    except Exception:  # noqa: BLE001
        return pd.DataFrame(columns=SPOOF_COLS)


def _side_median(bk: _Book, side: str) -> np.ndarray:
    """Per row: median over the prior SPOOF_MED_MS of the per-row median of the non-empty top-10 sizes on that side."""
    sz = bk.sz[side].astype(float)
    sz[sz <= 0] = np.nan
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            m = np.nanmedian(sz, axis=1)
    s = pd.Series(m, index=pd.to_datetime(bk.t, unit="ms"))
    return s.rolling(f"{SPOOF_MED_MS}ms", closed="left", min_periods=1).median().to_numpy(float)


def _spoofs(bk: _Book, tr: _Trades) -> pd.DataFrame:
    out = []
    if not bk.n:
        return pd.DataFrame(out, columns=SPOOF_COLS)
    t = bk.t
    for side in ("bid", "ask"):
        med = _side_median(bk, side)
        px, sz, best, deep = bk.px[side], bk.sz[side], bk.best[side], bk.deep[side]
        sgn = 1 if side == "bid" else -1        # bid: price below best = further away
        active: dict = {}

        def close(tk, w, t_off, i):
            life = t_off - w["t_on"]
            if tr.given:
                touched = tr.vol(tk, w["t_on"], t_off + SPOOF_SLACK_MS) > 0
            else:
                touched = w["at_best"]
            if not touched and life < SPOOF_LIFE_MS:
                out.append([w["t_on"], int(t_off), _px(tk), side, int(w["peak"]), int(life), SPOOF_NOTE])

        for i in range(bk.n):
            b, d = int(best[i]), int(deep[i])
            row = {int(p): int(s) for p, s in zip(px[i], sz[i]) if p >= 0 and s > 0}
            for tk in list(active):
                w = active[tk]
                if b < 0:
                    continue
                crossed = (tk > b) if side == "bid" else (tk < b)
                scrolled = (tk < d) if side == "bid" else (tk > d)
                if scrolled:                     # price walked away: the wall left the recorded top 10, no read
                    del active[tk]
                    continue
                if crossed:                      # price went through it: a spoof only if nothing traded there
                    if tr.given:
                        close(tk, w, int(t[i]), i)
                    del active[tk]
                    continue
                s = row.get(tk, 0)
                if s >= w["thr"]:
                    w["peak"] = max(w["peak"], s)
                    w["at_best"] = w["at_best"] or tk == b
                    continue
                close(tk, w, int(t[i]), i)
                del active[tk]
            if b < 0 or not np.isfinite(med[i]):
                continue
            thr = max(SPOOF_MIN, SPOOF_MULT * med[i])
            for tk, s in row.items():
                if tk in active or s < thr or sgn * (b - tk) > SPOOF_TICKS or sgn * (b - tk) < 0:
                    continue
                active[tk] = {"t_on": int(t[i]), "thr": thr, "peak": s, "at_best": tk == b}
    return pd.DataFrame(out, columns=SPOOF_COLS).sort_values("t_on", kind="stable").reset_index(drop=True)


# ------------------------------------------------------------------------------------------------------------ 4. summary
def summary(depth, trades=None, levels=None) -> dict:
    """Counts per detector (for a future nightly line). Never raises."""
    try:
        rows = _Book(depth).n
    except Exception:  # noqa: BLE001
        rows = 0
    ice, ps, sp = icebergs(depth, trades), pull_stack(depth, levels or {}, trades), spoofs(depth, trades)
    return {"rows": int(rows), "icebergs": int(len(ice)), "pulls": int((ps["kind"] == "pull").sum()) if len(ps) else 0,
            "stacks": int((ps["kind"] == "stack").sum()) if len(ps) else 0, "spoofs": int(len(sp))}
