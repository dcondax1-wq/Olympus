"""Does the new loader give the frozen code the same trades as the frozen CSV loader would? (needs a few ingested months in $MC)"""
import os, tempfile
import numpy as np, pandas as pd
import lab
L, F = lab.L, lab.F


def main(coin="BTCUSDT", lo="2020-03-02", hi="2020-04-10"):
    sc = lab.scale(); days = L.guard(lab.load_days(coin, "US", lo, hi, sc)); tmp = tempfile.mkdtemp()
    for D in days:
        d = f"{tmp}/ofx/NQ/{D.date[:7]}"; os.makedirs(d, exist_ok=True); nb = D.net_big
        pd.DataFrame({"t": D.t, "o": D.o, "h": D.h, "l": D.l, "c": D.c, "d": D.d, "vol": D.vol, "buy": D.buy, "sell": D.sell, "n": D.ntr, "vwap": D.vwap_px,
                      "v1b": np.maximum(nb, 0), "v1s": np.maximum(-nb, 0)}).to_csv(f"{d}/NQ_{D.date}_m1.csv.gz", index=False)
        pd.concat([pd.DataFrame({"t": D.t[i], "k": D.fp[i][0], "a": D.fp[i][1], "b": D.fp[i][2]}) for i in D.fp]).to_csv(f"{d}/NQ_{D.date}_fp1.csv.gz", index=False)
    ref = F.load(tmp, "NQ", False); assert [D.date for D in ref] == [D.date for D in days]; n = 0
    for sid in lab.S_IDS + lab.D_IDS:
        M = L if sid in L.STRATS else F; a, b = M.run_strategy(days, sid), M.run_strategy(ref, sid)
        assert len(a) == len(b), (sid, len(a), len(b)); n += len(a)
        if len(a): assert np.allclose(a[["row", "side", "entry", "stop", "exit", "r"]].astype(float), b[["row", "side", "entry", "stop", "exit", "r"]].astype(float), atol=1e-6), sid
    D = days[0]                                       # footprint sums back to the minute: no volume lost
    assert abs(sum(D.fp[i][1].sum() - D.fp[i][2].sum() for i in D.fp) - D.d.sum()) < 1e-2 * D.vol.sum() / 100
    # no look-ahead: hiding the rest of the day must not change the first signals
    for sid in ("S01", "S05", "D06", "D10"):
        M = L if sid in L.STRATS else F; full = M.run_strategy(days, sid)
        for r in full.head(5).itertuples():
            X = next(D for D in days if D.date == r.day); k = int(r.row) + 1
            cut = L.Day(X.date, "NQ", 1, *(getattr(X, q)[:k].copy() for q in ("hm", "t", "o", "h", "l", "c", "vol", "d", "vwap_px", "net_big")), None, {}); cut.ntr = X.ntr[:k]
            fn = M.STRATS[sid][1]; sg = list(fn(cut, M.STRATS[sid][3])); assert any(s[0] == r.row and s[1] == r.side for s in sg), sid
    print("ok: same", n, "trades through both loaders,", len(days), "days")


if __name__ == "__main__":
    main()
