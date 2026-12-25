"""Daily high / low temperature: normal curve around a public forecast. Tested Nov 11 - Dec 24 2026 on 20 cities: the market's own price is the better
forecaster (Brier 0.079 against 0.112), so WEIGHT, the share of this model in the fair price, is 0. The model is kept to measure that, not to bet on."""
from statistics import NormalDist

WEIGHT = 0.0                            # picked on Nov 11 - Dec 4, confirmed on Dec 5 - 24: any weight above zero made the forecast worse
SD = {"evening": 2.6, "morning": 2.4}   # degrees F, from the average miss of the archived National Weather Service guidance
VERSION = "weather-1"
_N = NormalDist()


def bounds(m):
    """whole degrees a market pays on -> (lowest, highest)"""
    kind = m.get("strike_type")
    if kind == "less":
        return -99.0, float(m["cap_strike"]) - 1
    if kind == "greater":
        return float(m["floor_strike"]) + 1, 199.0
    if kind == "between":
        return float(m["floor_strike"]), float(m["cap_strike"])
    raise ValueError("not a temperature market")


def prob(mean, sd, lo, hi):
    return _N.cdf((hi + 0.5 - mean) / sd) - _N.cdf((lo - 0.5 - mean) / sd)


def fair(market_mid, model_p, weight=WEIGHT):
    return (1 - weight) * market_mid + weight * model_p
