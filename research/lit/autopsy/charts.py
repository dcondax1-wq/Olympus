"""Draw one chart per sampled LIT setup (research/lit/autopsy/tags.json -> charts/<set>/<day>_<hm>.png) and the phone copies.

    python research/lit/autopsy/charts.py            # all sets
Each chart: 5m candles from the prior 18:00 ET to the exit (+30 min), Asia (18-00) / London (02-05) boxes, PDH / PDL, the 18:00
open, the VIX band, 1H EMA20 / EMA50, the swept level(s), the inducement swing, the sweep extreme, the CISD level, entry / stop /
target / exit. Header = the facts; footer = the tags.
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import sys
from zoneinfo import ZoneInfo

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import autopsy as A  # noqa: E402

ET = ZoneInfo("America/New_York")
WEB = os.path.join(ROOT, "tools", "web_public", "research", "litautopsy")
BG, FG, GRID = "#0b0f14", "#e6edf3", "#1f2a36"
UP, DN = "#3fb6a8", "#e5534b"
C_SWEPT, C_IDM, C_CISD, C_ENTRY, C_STOP, C_TGT, C_BAND = "#f783ac", "#74c0fc", "#ced4da", "#ffffff", "#ff4d4f", "#40c057", "#4dabf7"
NAMES = {"asia18": "Asia 18-00", "asia19": "Tokyo 19-00", "asia20": "Asia 20-00", "lon23": "Frankfurt 02-03", "lon34": "London 03-04",
         "lon25": "London 02-05", "bu": "equal", "ny9301030": "NY 9:30-10:30", "ny930": "NY 9:30", "ny830": "NY 8:30", "ny89": "NY 8-9",
         "pre": "pre-market", "pdh": "PDH", "pdl": "PDL", "pwh": "PWH", "pwl": "PWL"}


def lvl_name(k):
    base, _, side = k.rpartition("_")
    if not base:
        return NAMES.get(k, k)
    nm = NAMES.get(base, base)
    return f"{nm} {'highs' if base == 'bu' and side == 'h' else 'lows' if base == 'bu' else 'high' if side == 'h' else 'low'}"


def usd1(r):
    """$ for 1 micro (exit vs entry, $2/pt, $1.40 round-trip commission)."""
    return round((r["exit_price"] - r["entry"]) * r["dir"] * A.PV - 1.4, 0)


def caption(r):
    t = r["tags"]
    hm = t["hm"]
    sw = ", ".join(dict.fromkeys(lvl_name(k) for k in r["swept"]))
    tr = "with" if t["with_4h"] else "against"
    lv = r.get("live")
    if lv:
        res = f"LIVE {'lost' if lv['usd'] < 0 else 'made'} ${abs(lv['usd'] / max(1, lv['n_acct'])):,.0f}" + (f" per account x{lv['n_acct']}" if lv["n_acct"] > 1 else "")
    else:
        u = usd1(r)
        res = f"{'lost' if u < 0 else 'made'} ${abs(u):,.0f} per micro"
    return (f"{r['day'][5:]} {hm} {r['side'].lower()}, swept {sw}, {tr} the 4H trend, stop {r['risk_pts']:.0f} pts, "
            f"{r['exit'].replace('CUT_T15', '15-min cut').replace('BE', 'breakeven').lower()} ({r['r']:+.2f}R), {res}")


def chips(r):
    t = r["tags"]
    c = [("4H " + ("with" if t["with_4h"] else "against"), bool(t["with_4h"])),
         ("1H " + ("with" if t["with_1h"] else "against"), bool(t["with_1h"])),
         ("daily " + ("with" if t["with_daily"] else "against"), bool(t["with_daily"]))]
    if t.get("pd_right_side") is not None:
        c.append(("PD " + ("discount" if t["pd_pos"] < 0.5 else "premium") + f" {t['pd_pos']:.2f}", bool(t["pd_right_side"])))
    c.append(("vs overnight " + ("with" if t["with_overnight"] else "fade"), None))
    c.append((t["tod"], None))
    if t["news"]:
        c.append((t["news"], None))
    c.append((f"stop {t['stop_pts']:.0f} pts / {t['stop_atr5']:.1f} ATR", None))
    c.append((f"target {t['target_R']:.1f}R", None))
    if t.get("first_liq_R") is not None:
        c.append((f"first pool {t['first_liq_R']:.1f}R", None))
    c.append((f"VIX {t['vix']:.1f}", None))
    if t["ext_retaken_30m"]:
        c.append(("sweep low/high retaken <30m", False))
    if t["stopped_then_tgt"]:
        c.append(("stopped, THEN hit target", False))
    if t["tgt_before_stop_nomgmt"]:
        c.append(("target before stop (no BE)", True))
    c.append((f"best +{t['mfe_R_16']:.1f}R by 16:00", None))
    if t.get("trend_day") is not None:
        c.append(("trend day " + ("with" if t["day_with_trade"] else "AGAINST") if t["trend_day"] else "range day", bool(t["day_with_trade"]) if t["trend_day"] else None))
    return c


def draw(r, path):
    df = A.bars5()
    d = r["dir"]
    day = dt.date.fromisoformat(r["day"])
    t_start = int(dt.datetime.combine(day - dt.timedelta(days=1), dt.time(18, 0), ET).timestamp())
    if day.weekday() == 0:
        t_start = int(dt.datetime.combine(day - dt.timedelta(days=3), dt.time(18, 0), ET).timestamp())
        t_start = max(t_start, int(dt.datetime.combine(day - dt.timedelta(days=1), dt.time(18, 0), ET).timestamp()))
    t_end = max(int(r["exit_t"]) + 1800, int(dt.datetime.combine(day, dt.time(16, 0), ET).timestamp()))   # to 16:00: what price did after
    b = df[(df["time"] >= t_start) & (df["time"] <= t_end)].reset_index(drop=True)
    if len(b) < 5:
        return False
    x = np.arange(len(b))
    T = b["time"].values

    def xi(t):
        return float(np.searchsorted(T, int(t), side="right") - 1)

    fig, ax = plt.subplots(figsize=(12, 8), dpi=100)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    fig.subplots_adjust(left=0.06, right=0.88, top=0.86, bottom=0.22)
    # sessions
    cx = r["ctx"]
    for k, nm, col in (("asia18", "Asia", "#1c2b3a"), ("lon25", "London", "#1d3029")):
        if k in r["boxes"]:
            lo, hi = r["boxes"][k]
            a, bb = A_box_times(day, k)
            i0, i1 = xi(a), xi(bb - 1)
            if i1 >= 0 and i0 <= len(b) - 1:
                i0 = max(i0, 0)
                ax.add_patch(Rectangle((i0 - 0.5, lo), i1 - i0 + 1, hi - lo, facecolor=col, edgecolor="#3a5068", lw=1, zorder=0))
                ax.text(i0, hi, f" {nm}", color="#8fb3d1", fontsize=11, va="bottom", zorder=5)
    # candles
    o, h, l, c = (b[k].values for k in ("open", "high", "low", "close"))
    col = np.where(c >= o, UP, DN)
    ax.vlines(x, l, h, color=col, lw=1, zorder=2)
    ax.bar(x, np.maximum(np.abs(c - o), 0.25), bottom=np.minimum(o, c), color=col, width=0.7, zorder=3, linewidth=0)
    # 1H EMAs
    H = A.htf()["1h"]
    hh = H[(H["t"] >= t_start - 3600) & (H["t"] <= t_end)]
    if len(hh):
        xs = [xi(t) + 1 for t in hh["t"].values]
        ax.step(xs, hh["e20"].values, where="post", color="#ffd8a8", lw=1.4, alpha=0.9, zorder=4, label="1H EMA20")
        ax.step(xs, hh["e50"].values, where="post", color="#a5d8ff", lw=1.4, alpha=0.9, zorder=4, label="1H EMA50")
    # y range
    core = [l.min(), h.max(), r["entry"], r["stop"], r["sweep_ext"]]
    lo_y, hi_y = min(core), max(core)
    span = hi_y - lo_y
    tgt_in = abs(r["target"] - r["entry"]) <= 1.6 * span
    if tgt_in:
        lo_y, hi_y = min(lo_y, r["target"]), max(hi_y, r["target"])
    span = hi_y - lo_y
    lo_y, hi_y = lo_y - 0.06 * span, hi_y + 0.06 * span
    ax.set_ylim(lo_y, hi_y)
    ax.set_xlim(-1, len(b) + 1)
    right = len(b) + 1

    def hline(y, color, ls, lw, label, x0=None, pos="right"):
        if y is None:
            return
        if lo_y <= y <= hi_y:
            ax.hlines(y, x0 if x0 is not None else -1, right, color=color, ls=ls, lw=lw, zorder=4)
            ax.text(1.005, (y - lo_y) / (hi_y - lo_y), f"{label} {y:,.2f}", transform=ax.transAxes, color=color, fontsize=10.5, va="center")
        else:
            up = y > hi_y
            ax.text(1.005, 0.995 if up else 0.005, f"{label} {y:,.0f} {'^' if up else 'v'}", transform=ax.transAxes, color=color,
                    fontsize=10.5, va="top" if up else "bottom")
    # context levels
    hline(cx.get("pdh"), "#adb5bd", (0, (6, 4)), 1.0, "PDH")
    hline(cx.get("pdl"), "#adb5bd", (0, (6, 4)), 1.0, "PDL")
    hline(cx.get("open18"), "#868e96", ":", 1.2, "18:00 open")
    if r.get("band") and abs(r["band"][1 if d == 1 else 0] - r["target"]) > 0.02 * (hi_y - lo_y):
        hline(r["band"][1 if d == 1 else 0], C_BAND, "-.", 1.0, "VIX band")
    # setup levels
    i_sw, i_ext, i_en, i_ex = xi(r["sweep_t"]), xi(r["ext_t"]), xi(r["entry_t"]), xi(r["exit_t"])
    grp = []
    for k, v in sorted(r["sw"].items(), key=lambda kv: kv[1]):
        if grp and abs(v - grp[-1][0]) < 0.025 * (hi_y - lo_y):
            grp[-1][1].append(lvl_name(k))
        else:
            grp.append([v, [lvl_name(k)]])
    for v, nms in grp:
        if lo_y <= v <= hi_y:
            ax.hlines(v, max(-1, i_sw - 60), i_en, color=C_SWEPT, lw=2.0, zorder=5)
            ax.text(max(0, i_sw - 60), v, "swept " + " + ".join(dict.fromkeys(nms)), color=C_SWEPT, fontsize=10.5,
                    va="bottom" if d == -1 else "top", zorder=6)
    if r.get("idm_px") is not None and lo_y <= r["idm_px"] <= hi_y:
        ax.hlines(r["idm_px"], max(-1, i_sw - 30), i_en, color=C_IDM, lw=1.4, ls=(0, (2, 2)), zorder=5)
        ax.text(max(0, i_sw - 30), r["idm_px"], "inducement", color=C_IDM, fontsize=10, va="top" if d == -1 else "bottom")
    ax.scatter([i_ext], [r["sweep_ext"]], marker="v" if d == -1 else "^", s=140, color=C_SWEPT, edgecolor="white", zorder=7)
    ax.text(i_ext, r["sweep_ext"], "  sweep extreme", color=C_SWEPT, fontsize=10, va="bottom" if d == -1 else "top", zorder=7)
    ax.hlines(r["cisd_level"], i_ext, i_en + 3, color=C_CISD, lw=1.4, ls="--", zorder=5)
    ax.text(i_en + 3, r["cisd_level"], " CISD", color=C_CISD, fontsize=10, va="center")
    hline(r["entry"], C_ENTRY, "-", 1.0, "entry", x0=i_en)
    hline(r["stop"], C_STOP, "-", 1.6, "stop", x0=i_en)
    hline(r["target"], C_TGT, "-", 1.6, "target", x0=i_en)
    ax.scatter([i_en], [r["entry"]], marker=">", s=150, color=C_ENTRY, zorder=8)
    win = r["r"] > 0.25
    ax.scatter([i_ex], [r["exit_price"]], marker="X", s=170, color=C_TGT if win else (C_STOP if r["r"] < -0.25 else "#ffe066"),
               edgecolor="black", zorder=8)
    ax.text(i_ex, r["exit_price"], f"  exit {r['exit'].replace('CUT_T15', '15m cut')} {r['r']:+.2f}R", color=FG, fontsize=11,
            va="bottom", zorder=8, fontweight="bold")
    # axes
    ticks = [i for i in range(len(b)) if dt.datetime.fromtimestamp(int(T[i]), ET).minute == 0 and dt.datetime.fromtimestamp(int(T[i]), ET).hour % 2 == 0]
    ax.set_xticks(ticks)
    ax.set_xticklabels([dt.datetime.fromtimestamp(int(T[i]), ET).strftime("%H:%M") for i in ticks], color=FG, fontsize=11)
    ax.tick_params(axis="y", colors=FG, labelsize=11)
    for s in ax.spines.values():
        s.set_color(GRID)
    ax.grid(color=GRID, lw=0.6)
    ax.legend(loc="upper left", fontsize=10, facecolor=BG, edgecolor=GRID, labelcolor=FG, framealpha=0.85)
    # header + tag footer
    t = r["tags"]
    lv = r.get("live")
    head = f"LIT {r['day']} {t['hm']} ET  {r['side']}  {r['exit'].replace('CUT_T15', '15-min cut')}  {r['r']:+.2f}R"
    u = lv["usd"] / max(1, lv["n_acct"]) if lv else usd1(r)
    head += ("  |  live " if lv else "  |  ") + ("-" if u < 0 else "+") + f"${abs(u):,.0f}" + ("" if lv else " / micro")
    fig.text(0.06, 0.955, head, color=FG, fontsize=17, fontweight="bold")
    sub = (f"swept {', '.join(dict.fromkeys(lvl_name(k) for k in r['swept']))}  ·  stop {r['risk_pts']:.0f} pts ({t['stop_atr5']:.1f} ATR)"
           f"  ·  target {r['plan_rr']:.1f}R (VIX band)  ·  VIX {t['vix']:.1f}" + (f"  ·  {t['news']} day" if t["news"] else ""))
    fig.text(0.06, 0.915, sub, color="#9fb3c8", fontsize=12.5)
    trend = (f"1H {'up' if (t['with_1h'] == (d == 1)) else 'down'}  ·  4H {'up' if (t['with_4h'] == (d == 1)) else 'down'}  ·  "
             f"daily {'up' if (t['with_daily'] == (d == 1)) else 'down'}  ->  trade is {'WITH' if t['with_4h'] else 'AGAINST'} the 4H")
    fig.text(0.06, 0.88, trend, color="#a5d8ff", fontsize=12.5)
    ch = chips(r)
    xx, yy = 0.02, 0.135
    for txt, good in ch:
        fc = "#163a2c" if good is True else "#3d1a1d" if good is False else "#1a2430"
        tt = fig.text(xx, yy, f" {txt} ", color=FG, fontsize=11, bbox=dict(boxstyle="round,pad=0.3", fc=fc, ec="#2f3f50"))
        fig.canvas.draw() if False else None
        xx += 0.0076 * (len(txt) + 3)
        if xx > 0.86:
            xx, yy = 0.02, yy - 0.045
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=100, facecolor=BG)
    plt.close(fig)
    return True


def A_box_times(day, k):
    rng = {"asia18": (18, 0, 0, 0), "asia20": (20, 0, 0, 0), "lon25": (2, 0, 5, 0), "lon23": (2, 0, 3, 0), "lon34": (3, 0, 4, 0)}[k]
    if k.startswith("asia"):
        a = dt.datetime.combine(day - dt.timedelta(days=1), dt.time(rng[0], 0), ET)
        b = dt.datetime.combine(day, dt.time(0, 0), ET)
    else:
        a = dt.datetime.combine(day, dt.time(rng[0], 0), ET)
        b = dt.datetime.combine(day, dt.time(rng[2], 0), ET)
    return int(a.timestamp()), int(b.timestamp())


def main():
    from PIL import Image
    D = json.load(open(os.path.join(HERE, "tags.json")))
    idx = []
    for r in D["recs"]:
        for s in r.get("sets") or []:
            nm = f"{r['day']}_{r['tags']['hm'].replace(':', '')}.png"
            p = os.path.join(HERE, "charts", s, nm)
            if draw(r, p):
                w = os.path.join(WEB, "charts", s, nm.replace(".png", ".webp"))
                os.makedirs(os.path.dirname(w), exist_ok=True)
                im = Image.open(p).convert("RGB")
                im.save(w, "WEBP", quality=72, method=6)
                # repo copy as a small palette PNG
                Image.open(p).convert("RGB").quantize(colors=96, method=Image.Quantize.MEDIANCUT).save(p, optimize=True)
                idx.append({"set": s, "file": f"charts/{s}/{nm}", "web": f"charts/{s}/{nm.replace('.png', '.webp')}",
                            "day": r["day"], "hm": r["tags"]["hm"], "side": r["side"], "exit": r["exit"], "r": r["r"],
                            "usd1": usd1(r), "live": r.get("live"), "caption": caption(r),
                            "chips": [[c, g] for c, g in chips(r)]})
    json.dump(idx, open(os.path.join(HERE, "charts_index.json"), "w"), indent=1)
    print("charts", len(idx))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "one":
        D = json.load(open(os.path.join(HERE, "tags.json")))
        r = [r for r in D["recs"] if r["day"] == sys.argv[2]][0]
        draw(r, sys.argv[3])
    else:
        main()
