"""Finds sets of contracts whose prices cannot all be true, whatever the combination of steps and ranges.

Let F(x) be the price of "the result is at least x". Every quote is a limit on F(a) - F(b), and so is common sense: F falls as x rises, F = $1
below everything and $0 above everything. If the limits contradict each other, the chain that contradicts is a set of contracts that must pay more
than it costs. That is a loop with a negative sum in a graph, and when there is no such loop there is no such set."""


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def fee1(p, mult=1.0, rate=.07):
    """fee of one contract, not rounded (rounding is applied to the whole order when a set is sized)"""
    return rate * mult * p * (1 - p)


# ------------------------------------------------------------------ number ladders as a graph of limits
def cut(m):
    """The market as limits on F: (kind, low node, high node). node = (value, 0) for 'at or above value', (value, 1) for 'above value'."""
    t, f, c = m.get("strike_type"), num(m.get("floor_strike")), num(m.get("cap_strike"))
    if t in ("less", "greater") and f is not None and c is not None:         # Kalshi files "exactly 9" as "less" with both ends set: not a step
        return None
    if t == "greater" and f is not None:
        return (f, 1), "HI"
    if t == "greater_or_equal" and f is not None:
        return (f, 0), "HI"
    if t == "less" and c is not None:
        return "LO", (c, 0)
    if t == "less_or_equal" and c is not None:
        return "LO", (c, 1)
    if t == "between" and f is not None and c is not None:
        return (f, 0), (c, 1)
    return None


def merge_nodes(points, grid):
    """(a, above) and (a + grid, at or above) are the same line when results only come in steps of `grid`."""
    if not grid:
        return {p: p for p in points}
    out = {}
    for v, s in points:
        out[(v, s)] = (round(v + grid, 6), 0) if s else (round(v, 6), 0)
    return out


def bucket_grid(ms):
    """The step between two neighbouring ranges, if they show one."""
    b = sorted((num(m["floor_strike"]), num(m["cap_strike"])) for m in ms if m.get("strike_type") == "between" and num(m.get("floor_strike")) is not None and num(m.get("cap_strike")) is not None)
    d = {round(y[0] - x[1], 6) for x, y in zip(b, b[1:])}
    return d.pop() if len(d) == 1 and 0 < min(d | {9}) <= 1 else 0


def cycles(legs, grid=0, mid=False, flip=False):
    """legs: [(market id, low node, high node, bid, ask, fee mult)]. Returns the best set as (edge per set, [(id, side)]) or None.
    Bellman-Ford over limits F(u) - F(v) <= w."""
    pts = {n for x in legs for n in x[1:3] if n not in ("LO", "HI")}
    mg = merge_nodes(pts, grid)
    order = ["LO"] + sorted(set(mg.values())) + ["HI"]
    ix = {n: i for i, n in enumerate(order)}
    E = [(ix["HI"], 0, 1.0, None), (0, ix["HI"], -1.0, None)]                 # F(LO) - F(HI) = 1 exactly
    for i in range(len(order) - 1):                                          # F never rises
        E.append((i, i + 1, 0.0, None))                                      # F(i+1) - F(i) <= 0 : edge i -> i+1
    for t, lo, hi, bid, ask, mult in legs:
        u, v = ix[mg.get(lo, lo)], ix[mg.get(hi, hi)]
        if u == v:
            continue
        if ask is not None:
            E.append((v, u, ask + fee1(ask, mult), (t, "YES")))              # F(u) - F(v) <= ask + fee
        if bid is not None:
            E.append((u, v, -bid + fee1(bid, mult), (t, "NO")))              # F(v) - F(u) <= -bid + fee
    n = len(order)
    d, pre = [0.0] * n, [None] * n
    x = None
    for _ in range(n + 1):
        x = None
        for k, (a, b, w, _l) in enumerate(E):
            if d[a] + w < d[b] - 1e-9:
                d[b], pre[b], x = d[a] + w, k, b
        if x is None:
            return None
    for _ in range(n):
        x = E[pre[x]][0]
    cyc, y = [], x
    while True:
        k = pre[y]
        cyc.append(E[k])
        y = E[k][0]
        if y == x:
            break
    return -sum(e[2] for e in cyc), [e[3] for e in cyc if e[3]]
