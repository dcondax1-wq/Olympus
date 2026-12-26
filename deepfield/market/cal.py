"""Exchange calendar by rule: NYSE holidays, early closes, expiry weeks, release days. Everything here is known in advance."""
from __future__ import annotations

import csv
import datetime as dt
import functools
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = dt.date
ONE = dt.timedelta(days=1)
APP = "Deep Field"                       # the name on screen; "ATLAS" is only ever the trading bot
PKG = __name__.split(".")[0]             # the one place the folder name comes from: rename the package and every path below follows

# BLS release days before the repo's calendar starts (Oct 2023). Typed from memory of the public BLS schedule and then checked
# against the data: health.py measures the 08:30 bar on each of these days against ordinary days.
CPI_OLD = """2021-11-10 2021-12-10 2022-01-12 2022-02-10 2022-03-10 2022-04-12 2022-05-11 2022-06-10 2022-07-13 2022-08-10
2022-09-13 2022-10-13 2022-11-10 2022-12-13 2023-01-12 2023-02-14 2023-03-14 2023-04-12 2023-05-10 2023-06-13 2023-07-12
2023-08-10 2023-09-13""".split()
NFP_OLD = """2021-11-05 2021-12-03 2022-01-07 2022-02-04 2022-03-04 2022-04-01 2022-05-06 2022-06-03 2022-07-08 2022-08-05
2022-09-02 2022-10-07 2022-11-04 2022-12-02 2023-01-06 2023-02-03 2023-03-10 2023-04-07 2023-05-05 2023-06-02 2023-07-07
2023-08-04 2023-09-01""".split()


def _nth(y, m, wd, n):
    d = D(y, m, 1)
    d += ONE * ((wd - d.weekday()) % 7)
    return d + dt.timedelta(weeks=n - 1)


def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mo = (h + l - 7 * m + 114) // 31
    return D(y, mo, (h + l - 7 * m + 114) % 31 + 1)


@functools.lru_cache(None)
def holidays(y: int) -> dict:
    """Days the NYSE cash market is shut all day."""
    def obs(d):
        return d + ONE if d.weekday() == 6 else d - ONE if d.weekday() == 5 else d
    lm = D(y, 5, 31)
    lm -= ONE * lm.weekday()
    out = {_nth(y, 1, 0, 3): "Martin Luther King Jr. Day", _nth(y, 2, 0, 3): "Presidents Day",
           _easter(y) - 2 * ONE: "Good Friday", lm: "Memorial Day", obs(D(y, 7, 4)): "Independence Day",
           _nth(y, 9, 0, 1): "Labor Day", _nth(y, 11, 3, 4): "Thanksgiving", obs(D(y, 12, 25)): "Christmas"}
    ny = D(y, 1, 1)
    if ny.weekday() != 5:                       # a Saturday New Year is not made up on the Friday
        out[obs(ny)] = "New Year"
    if y >= 2022:
        out[obs(D(y, 6, 19))] = "Juneteenth"
    if y == 2025:
        out[D(2025, 1, 9)] = "Day of mourning (Carter)"
    return out


def is_trading(d: D) -> bool:
    return d.weekday() < 5 and d not in holidays(d.year)


def is_half(d: D) -> bool:
    """13:00 ET cash close: day after Thanksgiving, Christmas Eve, July 3 before a weekday July 4."""
    if not is_trading(d):
        return False
    if d == _nth(d.year, 11, 3, 4) + ONE or (d.month, d.day) == (12, 24):
        return True
    return (d.month, d.day) == (7, 3) and D(d.year, 7, 4).weekday() < 5


def prev_trading(d: D) -> D:
    d -= ONE
    while not is_trading(d):
        d -= ONE
    return d


def next_trading(d: D) -> D:
    d += ONE
    while not is_trading(d):
        d += ONE
    return d


def month_pos(d: D):
    """(trading day of the month from the start 1.., trading days left after this one)."""
    a = b = 0
    x = d
    while x.month == d.month:
        a += is_trading(x)
        x -= ONE
    x = d + ONE
    while x.month == d.month:
        b += is_trading(x)
        x += ONE
    return a, b


def third_friday(y, m):
    return _nth(y, m, 4, 3)


def opex_week(d: D) -> int:
    f = third_friday(d.year, d.month)
    return int(0 <= (f - d).days <= 4)


def quad_week(d: D) -> int:
    return int(d.month in (3, 6, 9, 12) and opex_week(d))


def roll_week(d: D) -> int:
    """The week the front NQ contract hands over: the 8 days up to the Tuesday before the quarterly expiry Friday."""
    if d.month not in (3, 6, 9, 12):
        return 0
    f = third_friday(d.year, d.month)
    return int(3 <= (f - d).days <= 10)


@functools.lru_cache(None)
def events() -> tuple:
    """((date, time, kind, title, impact, source), ...) sorted. Official schedules, plus the typed older CPI / jobs days."""
    out = []
    p = os.path.join(ROOT, "data", "news", "events.csv")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            table = list(csv.DictReader(f))
        for r in table:
            t = r["event"]
            k = ("fomc" if t.startswith("FOMC rate") else "fomc_press" if t.startswith("FOMC press") else
                 "minutes" if "minutes" in t else "cpi" if t.startswith("CPI") else "nfp" if t.startswith("Non-Farm") else
                 "ppi" if t.startswith("PPI") else "pce" if "PCE" in t else "gdp" if t.startswith("GDP") else "other")
            out.append((r["date"], r["time_et"], k, t, r["impact"], r["source"]))
    for ds, k, t in ((CPI_OLD, "cpi", "CPI (consumer inflation)"), (NFP_OLD, "nfp", "Non-Farm Payrolls (jobs report)")):
        out += [(d, "08:30", k, t, "high", "BLS schedule, typed by hand, checked on the 08:30 bar") for d in ds]
    return tuple(sorted(set(out)))


@functools.lru_cache(None)
def event_days() -> dict:
    d = {}
    for e in events():
        d.setdefault(e[0], []).append(e)
    return d
