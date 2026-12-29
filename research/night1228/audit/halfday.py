"""Which stored research results used exit_time on a half day, and by how much they move once the exit is the day's last close.

    python -X utf8 research/night1228/audit/halfday.py      (~10 s) -> halfday.json + halfday.md

tools/quant/harness.simulate() sent an exit_time after an early close (13:00 / 13:15 ET) to the open of the 18:00 reopening. A stored
trade caught by it has reason TIME and exit_t = the first bar of a new session whose previous session shut early. Its stop and target
were already checked on every bar up to the close, so the right exit is exactly that last close (same slippage): each row is re-priced
from the bars, nothing is re-run. Gate = the Foundry's own: net > 0 and PF >= 1.15 in all four periods."""
import json, os, re, subprocess, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
from tools.quant import harness as H  # noqa: E402

SKIP = ("data/", "research/night1228/", "tools/web")
P = [(n, pd.Timestamp(a), pd.Timestamp(b)) for n, a, b in H.PERIODS]
BARS = {s: H.arrays(s) for s in ("NQ", "ES")}


def pf(x):
    l = -x[x < 0].sum()
    return round(float(x[x > 0].sum() / l), 3) if l > 0 else None


def per(day, usd):
    out = []
    for n, a, b in P:
        q = usd[((day >= a) & (day <= b)).to_numpy()]
        out.append({"name": n, "trades": int(len(q)), "net": round(float(q.sum()), 2), "pf": pf(q)})
    return out


def gate(p):
    return all(x["net"] > 0 and (x["pf"] or (9 if x["trades"] else 0)) >= 1.15 for x in p)


def look(f):
    d = pd.read_csv(os.path.join(ROOT, f))
    if not {"reason", "exit_t", "entry_t", "side"} <= set(d.columns) or not {"usd", "usd250"} & set(d.columns):
        return None
    sym = "ES" if re.search(r"(^|_)(ES|es)|ES(\.|_)|_es", os.path.basename(f)) else "NQ"
    T, O, _, _, C, _, MOD, DAY = BARS[sym]
    x = pd.to_numeric(d["exit_t"], errors="coerce").fillna(0).to_numpy(np.int64)
    j = np.clip(np.searchsorted(T, x), 1, len(T) - 1)
    reopen = (d["reason"].astype(str) == "TIME").to_numpy() & (T[j] == x) & (DAY[j] != DAY[j - 1])
    early = reopen & (MOD[j - 1] < 16 * 60 + 45)                 # the session before it shut early
    if not len(d):
        return None
    usdc = "usd250" if "usd250" in d and "usd" not in d else "usd"
    usd = d[usdc].to_numpy(float)
    pts = d["side"].to_numpy(float) * (C[j - 1] - O[j])          # new exit minus old exit, in the trade's favour (same slippage)
    if "qty" in d:
        move = pts * H.pv_of(sym) * d["qty"].to_numpy(float)
    else:                                                        # equal-risk books: usd = r x 250
        move = pts / d["risk_pts"].to_numpy(float) * 250.0
    new = np.where(early, usd + move, usd)
    ent = pd.to_datetime(pd.to_numeric(d["entry_t"], errors="coerce"), unit="s", utc=True).dt.tz_convert(H.ET)
    day = (pd.to_datetime(d["day"].astype(str).str[:10]) if "day" in d else (ent + pd.Timedelta(hours=6)).dt.tz_localize(None).dt.normalize())
    if "pts" in d and early.any():                               # the stored exit really is the reopening's open (1 tick slippage)
        bad = np.abs(d["exit"].to_numpy(float) - (O[j] - d["side"].to_numpy(float) * 0.25))[early] > 0.02
        assert not bad.any(), (f, "stored exit is not the reopening open")
    return dict(file=f, sym=sym, trades=len(d), reopen_exits=int(reopen.sum()), half_day=int(early.sum()),
                move_usd=round(float((new - usd).sum()), 2), biggest=round(float(np.abs(new - usd).max()), 2),
                net_old=round(float(usd.sum()), 2), net_new=round(float(new.sum()), 2), old=per(day, usd), new=per(day, new),
                days=sorted(set(d.loc[early, "exit_t"].map(lambda t: str(pd.Timestamp(t, unit="s", tz="UTC").tz_convert(H.ET).date())))))


def main():
    fs = subprocess.run(["git", "-C", ROOT, "ls-files", "*.csv"], capture_output=True, text=True).stdout.split("\n")
    rows, n = [], 0
    for f in fs:
        if not f or f.startswith(SKIP):
            continue
        head = open(os.path.join(ROOT, f), encoding="utf-8", errors="replace").readline()
        if "reason" not in head or "exit_t" not in head:
            continue
        r = look(f)
        if r:
            n += 1
            r["gate_old"], r["gate_new"] = gate(r["old"]), gate(r["new"])
            r["sign_flips"] = [a["name"] for a, b in zip(r["old"], r["new"]) if (a["net"] > 0) != (b["net"] > 0)]
            r["pf_line_flips"] = [a["name"] for a, b in zip(r["old"], r["new"]) if ((a["pf"] or 0) >= 1.15) != ((b["pf"] or 0) >= 1.15)]
            rows.append(r)
    hit = sorted((r for r in rows if r["half_day"]), key=lambda r: -abs(r["move_usd"]))
    out = dict(files_read=n, files_hit=len(hit), rows_hit=sum(r["half_day"] for r in hit),
               gate_changes=[r["file"] for r in hit if r["gate_old"] != r["gate_new"]],
               other_reopen_exits={r["file"]: r["reopen_exits"] - r["half_day"] for r in rows if r["reopen_exits"] > r["half_day"]}, hit=hit)
    json.dump(out, open(os.path.join(HERE, "halfday.json"), "w"), indent=1)
    md = [f"{n} stored trade files read, {len(hit)} have a half-day exit at the 18:00 reopening ({out['rows_hit']} trade rows). "
          f"Pass / fail changes: {len(out['gate_changes'])}.", "",
          "| Stored file | Trades | Half-day trades | Net before | Net after | Move | Any period changing sign or crossing PF 1.15 |", "|---|---|---|---|---|---|---|"]
    for r in hit:
        fl = sorted(set(r["sign_flips"] + r["pf_line_flips"]))
        md.append(f"| {r['file'].replace('research/', '')} | {r['trades']} | {r['half_day']} | {r['net_old']:+,.0f} | {r['net_new']:+,.0f} | "
                  f"{r['move_usd']:+,.0f} | {', '.join(fl) or 'none'} |")
    open(os.path.join(HERE, "halfday.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md)); print("other reopen exits:", out["other_reopen_exits"]); print("GATE CHANGES", out["gate_changes"])


if __name__ == "__main__":
    main()
