"""The opportunity report of the brief (section 13), as text."""
from __future__ import annotations

from .base import LEVELS

BAR = "━" * 28


def _c(x):
    return "n/a" if x is None else f"{100 * x:.2f}c"


def _p(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def opportunity(s) -> str:
    unit = "per $1 of payout" if s.get("legs") else "a contract"
    rows = [BAR, "KALSHI OPPORTUNITY REPORT", BAR,
            f"Market: {s['title']}", f"Contract: {s['contract']} ({s['ticker']})", f"Direction: {s['side']}", f"Strategy: {s['strategy']}", f"Timestamp: {s['at']}",
            f"Expiration: {s['closes']}", f"Official resolution source: {s['source']}", "", f"PRICING ({unit})",
            f"Executable entry price: {_c(s['price'])}", f"Estimated fair value: {_c(s['fair'])}", f"Probability confidence interval: {_p(s['lo'])} to {_p(s['hi'])}",
            f"Break-even probability: {_p(s['breakeven'])}", f"Gross edge: {_c(s['gross'])}", f"Estimated fees: {_c(s['fee'])}", f"Estimated slippage: {_c(s['slip'])}",
            f"Net expected value: {_c(s['net'])}", f"Net expected return: {_p(s['roi'])}", "", "RISK",
            f"Recommended bankroll exposure: {s['riskPct']:.2f}%", f"Recommended contract quantity: {s['qty']} (paper account of 100)", f"Maximum possible loss: {_c(s['maxLoss'])}",
            f"Maximum possible gain: {_c(s['maxGain'])}", f"Correlation group: {s['group']}", f"Expected settlement: {s['settles']}", f"Liquidity available: {s['liq']}", "", "EVIDENCE",
            f"Why the opportunity exists: {s['why']}", f"Historical evidence: {s['evidence']}", f"Potential failure conditions: {s['fails']}", f"Data freshness: book read {s['bookAt']}",
            f"Confidence level: {s['level']} ({LEVELS.get(s['level'], '?')})", "", "EXECUTION", f"Maximum acceptable entry price: {_c(s['maxPrice'])}", f"Preferred order type: {s['order']}",
            f"Conditions for cancellation: {s['cancel']}", "Exit or settlement plan: hold to settlement", "", "FINAL DECISION", f"{'PAPER TRADE' if s['decision'] == 'PAPER' else s['decision']}",
            f"Reasoning: {s['reason']}", BAR]
    return "\n".join(rows)
