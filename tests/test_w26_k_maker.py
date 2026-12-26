"""k-maker: the queue, the fees and the reward share of a resting order (no network).   python -X utf8 -m tests.test_w26_k_maker"""
import json, os
from kalshilab.models import maker as mk
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tr(taker, yes, n):
    return {"taker_side": taker, "yes_price_dollars": str(yes), "no_price_dollars": str(round(1 - yes, 4)), "count_fp": str(n)}


def main():
    f = lambda t, **k: mk.fill([(i + 1, x) for i, x in enumerate(t)], "yes", .40, 10, 30, **k)       # noqa: E731
    assert not f([tr("yes", .40, 500)])["fills"], "a buyer of my own side never fills me"
    assert not f([tr("no", .41, 500)])["fills"], "a trade above my bid went to somebody better"
    assert not f([tr("no", .40, 30)])["fills"], "the queue ahead trades first"
    assert f([tr("no", .40, 25), tr("no", .40, 9)])["fills"] == [(2, 4)]
    assert f([tr("no", .39, 3)])["fills"] == [(1, 3)], "through my price: only that trade's size"
    assert f([tr("no", .40, 8)], books=[(.5, 5)])["fills"] == [(1, 3)], "less shown than was ahead: they cancelled"
    assert f([tr("no", .40, 8)], books=[(1.5, 5)])["ahead"] == 5, "a later book never helps an earlier trade"
    assert mk.fill([(1, tr("yes", .40, 40))], "no", .60, 10, 30)["fills"] == [(1, 10)]
    assert mk.maker_fee(.5, 100) == 0 and mk.maker_fee(.5, 100, "quadratic_with_maker_fees") == .4375
    book, far = [(.40, 100), (.39, 300), (.38, 900), (.37, 5000)], [(.55, 2000)]
    assert mk.side_state(book, 1000, .5) == (.39, .38, 100 + 300 + 450)
    assert mk.reward_day(book, far, .37, 100, 1000, .5, 20) == 0, "deeper than Target earns nothing"
    assert mk.reward_day(book, [(.55, 900)], .40, 100, 1000, .5, 20) == 0, "a thin other side pays nobody"
    assert abs(mk.reward_day(book, far, .39, 100, 1000, .5, 20) - 10 * 100 / 950) < 1e-9
    assert mk.paid(.99) == 0 and mk.paid(1.239) == 1.23
    p = os.path.join(ROOT, "research/kalshi26/k-maker/bets.json")
    if os.path.exists(p):
        b = json.load(open(p)); assert len(b) <= 1500
        for r in b: assert r["filled"] > r["placed"] and 0 < r["price"] < 1 and r["result"] in (0, 1, None) and r["count"] <= 10
    print("k-maker: all good")


if __name__ == "__main__":
    main()
