"""Research hub.json (research/dol-engine-*/hub.json) -> the phone page's contract (tools/web_public/nq/dol_hub.json, see
nq/dol_core.js header). Pure reshaping: short bot names, pass % as {h1, h2}, live_vs_best keyed by bot. No account ids.
    python tools/dol_hub_export.py [research/dol-engine-2026-12-01/hub.json]"""
from __future__ import annotations
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "dol_hub.json")
SHORT = {"LIT (Zlarior)": "LIT", "ATLAS EMA": "EMA", "ATLAS MACD": "MACD", "ATLAS S/R": "S/R", "ATLAS all 3": "ATLAS"}


def short(b) -> str:
    return SHORT.get(str(b), str(b)[:12])


def convert(src: dict) -> dict:
    out = {k: src[k] for k in ("v", "asof", "data_last_bar", "verdict", "model") if k in src}
    out["sample"] = False
    prefix, vs = {}, []
    for v in src.get("variants") or []:
        w = dict(v)
        w["bot"] = short(v.get("bot"))
        p = v.get("pass_25k")
        if isinstance(p, (list, tuple)) and len(p) >= 2:
            w["pass_25k"] = {"h1": p[0], "h2": p[1]}
        if str(v.get("id", "")).endswith("_live"):
            prefix[w["bot"]] = str(v["id"])[: -len("_live")]
        vs.append(w)
    out["variants"] = vs
    lvb = {}
    for bot, L in (src.get("live_vs_best") or {}).items():
        b = short(bot)
        pre = prefix.get(b, b)
        best = str(L.get("best_jan_jun") or "")
        lvb[b] = {"live_id": f"{pre}_live", "live_pm": (L.get("live") or {}).get("Jan-Jun 2026"),
                  "best_id": f"{pre}_{best}" if best else None, "best_pm": (L.get("best") or {}).get("Jan-Jun 2026"),
                  "verdict": L.get("verdict")}
    out["live_vs_best"] = lvb
    out["draw_stats"] = src.get("draw_stats") or {}
    out["latest_map"] = src.get("latest_map") or {}
    return out


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    src = argv[0] if argv else sorted(glob.glob(os.path.join(ROOT, "research", "dol-engine-*", "hub.json")))[-1]
    d = convert(json.load(open(src, encoding="utf-8")))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, separators=(",", ":"))
    print(f"dol hub: {len(d['variants'])} variants, {len(d['latest_map'].get('pools') or [])} pools -> {os.path.relpath(OUT, ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
