"""Chance that a fixed clock bet wins, pulled halfway back to the price paid: the win rate comes from few days, so it is not believed in full.
Numbers = settled windows AFTER the idea was found (Nov 19 - Dec 24 2026, research/kalshilab/k8_forward.json), all three legs pooled."""
import math

WON, N, PRICE = 45, 69, 0.533          # 65% won at 53c; the months before discovery (72-76%) are not used on purpose
VERSION = "clock-1"


def prob():
    """-> (fair, lo, hi). lo / hi = 95% range of the shrunk rate (bets of one day move together, so the count is cut by a third)."""
    raw = WON / N
    fair = (raw + PRICE) / 2
    se = math.sqrt(raw * (1 - raw) / (N * 2 / 3))
    return round(fair, 4), round(max(0.0, fair - 1.96 * se), 4), round(min(1.0, fair + 1.96 * se), 4)
