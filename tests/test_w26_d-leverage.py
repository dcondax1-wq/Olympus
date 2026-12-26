"""d-leverage: the hubs margin + flood. python -X utf8 tests/test_w26_d-leverage.py   (no network, a few seconds)"""
import importlib.util, io, json, os, re, sys, tempfile, zipfile
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = os.path.join(ROOT, "tools", "web_public"); HU = os.path.join(W, "renaissance", "hubs")
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import margin_build as M, flood_build as F  # noqa: E402
J = {k: json.load(open(os.path.join(W, "nq", "hubs", k + ".json"), encoding="utf-8")) for k in ("margin", "flood")}


def xlsx(rows):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        cell = lambda c, r, v: "" if v is None else f'<c r="{c}{r}"><v>{v}</v></c>' if isinstance(v, (int, float)) else f'<c r="{c}{r}" t="inlineStr"><is><t>{v}</t></is></c>'
        z.writestr("xl/worksheets/sheet1.xml", '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>' + "".join(f'<row r="{i}">' + "".join(cell(c, i, v) for c, v in zip("ABCD", r)) + "</row>" for i, r in enumerate(rows, 1)) + "</sheetData></worksheet>")
    return b.getvalue()


HEAD = ["Year-Month", "Debit Balances in accounts", "Free Credit Balances in cash accounts", "Free Credit Balances in margin accounts"]


def test_finra_reader():
    d = M.finra(xlsx([HEAD, ["2010-02", 263657, 106131, 164624], ["2010-01", 266455, 281035, None]]))
    assert list(d.index.astype(str)) == ["2010-01", "2010-02"] and abs(d.cash.iloc[1] - 270.755) < 1e-9 and abs(d.cash.iloc[0] - 281.035) < 1e-9
    for bad in ([HEAD, ["2010-03", 1, 1, 1], ["2010-01", 1, 1, 1]], [["a", "b", "c", "d"], ["2010-01", 1, 1, 1]]):
        try: M.finra(xlsx(bad))
        except ValueError: continue
        raise AssertionError("a bad file went through")


def test_no_look_ahead():
    """a signal of month m is followed from month m + lag, never from m: a jump in the month itself or before it was public must not count."""
    ix = pd.period_range("2000-01", periods=80, freq="M"); nd = pd.Series(100.0, ix); nd[ix[31]:] = 200.0; s = pd.Series(np.arange(80.0) % 7, ix)
    assert M.followed(s, nd, 1, [3])["all"]["up"] == round(100 * sum(1 for i in range(80 - 13) if i + 1 < 31 <= i + 13) / 67)
    s2 = pd.Series(0.0, ix); s2[ix[30]] = 9
    assert M.followed(s2, nd, 1, [3])["rows"][1]["mean"] == 0 and M.followed(s2, nd, 0, [3])["rows"][1]["mean"] == 100


def test_busts_and_runs():
    ix = pd.period_range("2000-01", periods=8, freq="M"); d = pd.Series([50, 100, 80, 60, 90, 101, 90, 95.0], ix); b = M.busts(d, d)
    assert len(b) == 1 and (b[0]["top"], b[0]["low"], b[0]["fell"], b[0]["back"]) == ("2000-02", "2000-04", 40, "2000-06")
    assert M.runs(d, 90) == [["2000-02", "2000-02", 1], ["2000-05", "2000-08", 4]] and M.spells([1, 1, 0] + [0] * 12 + [1]) == 2


def test_files_hold_together():
    m, f = J["margin"], J["flood"]; n = len(m["debt"])
    assert n == len(m["cash"]) == len(m["yoy"]) == len(m["nasdaq"]) and round(m["debt"][-1]) == m["now"]["debt"] and round(max(m["debt"])) == m["record"]["debt"]
    assert abs(100 * (m["debt"][-1] / m["debt"][-13] - 1) - m["now"]["yoy"]) < .15 and all(b["fell"] >= 30 for b in m["busts"])
    i = lambda k: (int(k[:4]) - 1997) * 12 + int(k[5:]) - 1; h = m["hot"]; assert min(m["yoy"][i(h[0]):i(h[1]) + 1]) >= 29.9 and all(v < 30.1 for v in m["yoy"][i(h[1]) + 1:]) and i(h[1]) - i(h[0]) + 1 == h[2]
    y = f["years"]; assert [q["y"] for q in y] == list(range(1971, 1971 + len(y))) and y[-1]["m2"] == f["m2"][-1] and round(y[-1]["nq"]) == f["now"]["nq"]
    under = [a < b for a, b in zip(f["nq"], f["m2"])]; assert abs(100 * sum(under) / len(under) - f["under"]["pct"]) < 1.5 and sum(g < 0 for g in f["g"]) == f["shrank"]["n"]
    for d in (m, f): assert sum(r["n"] for r in d["followed"]["rows"]) == d["followed"]["all"]["n"] and 0 <= d["followed"]["luck"] <= 1
    for k in J: assert os.path.getsize(os.path.join(W, "nq", "hubs", k + ".json")) < 200_000


def test_failed_fetch_keeps_the_file():
    p = os.path.join(tempfile.mkdtemp(), "x.json"); open(p, "w").write('{"asof_et":"2026-01-01"}')
    def boom(): raise OSError("no network")
    assert M.run("x", p, boom, ["--out", p]) == 1 and M.run("x", p, lambda: {"asof_et": "2025-01-01"}, ["--out", p]) == 1 and "2026" in open(p).read()
    assert M.run("x", p, boom, ["--out", p, "--offline"]) == 0


def test_pages():
    for k in J:
        h = open(os.path.join(HU, k + ".html"), encoding="utf-8").read(); s = open(os.path.join(HU, "s_" + k + ".js"), encoding="utf-8").read()
        keys = set(re.findall(r'data-k="(\w+)"', h)) - {"big", "asof"}; missing = [q for q in keys if f"put('{q}'" not in s]
        assert not missing, (k, missing)
        for i in re.findall(r"\$\('(\w+)'\)", s): assert f'id="{i}"' in h, (k, i)
        assert "What it cannot tell" in h and "What it means for NQ" in h and "theme.js" in h and os.path.getsize(os.path.join(HU, f"poster-{k}.jpg")) > 20_000
        assert not re.search(r"https?://", s) and "Math.random" not in s
    assert F.OUT.endswith("flood.json")


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"): f(); print("ok", n)
