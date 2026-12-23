"""MFFU rules simulator (s-prop lane, night 12-23). Research only.

Accounts: Builder 50K eval, Builder 25K eval, Rapid EOD 25K eval, and their sim-funded accounts (Builder 50K / 25K funded,
Rapid EOD 25K funded). Numbers come from research/lit/mffu_rules.json (checked in tests_mffu_sim.py) and the owner's payout plan
in docs/ACCOUNT_RULES.md. Balances are kept as PROFIT from the start ($0 = start), like MFFU shows a funded account.

A day is a list of trades (pnl_usd, mae_usd) in entry order; mae_usd <= 0 is the worst open loss of that trade.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# ---------------------------------------------------------------- account specs
@dataclass(frozen=True)
class Spec:
    name: str
    mll: float                 # max loss, EOD trailing
    lock: float = 100.0        # floor stops at start + lock
    dll: float | None = None   # soft daily loss: rest of the day skipped
    micros: int = 20
    # eval
    target: float | None = None
    consistency: float | None = None   # eval: best day <= c x profit
    min_days: int = 1
    # funded payouts
    kind: str = "eval"         # eval | builder | rapid
    buffer: float = 0.0
    first_min: float = 0.0     # first request needs profit - buffer >= first_min
    pay_max: float | None = None
    later_at: float | None = None  # builder: later requests wait for profit >= later_at (owner plan: the max request)
    cycle_cons: float | None = None  # builder: best day <= c x cycle profit
    cycle_days: int = 0
    wait_days: int = 1         # first request on trading day >= wait_days + 1 after the first trade
    cushion: float = 0.0       # rapid: bot keeps this above the buffer
    since_last: float = 0.0
    split: float = 0.8
    max_payouts: int | None = None   # owner: stop after #4 on Builders
    price: float = 0.0


B50_EVAL = Spec("Builder 50K eval", mll=2000, dll=1000, micros=40, target=3000, price=91.80)
B25_EVAL = Spec("Builder 25K eval", mll=1000, dll=600, micros=20, target=1500, price=63.0)
R25_EVAL = Spec("Rapid EOD 25K eval", mll=1000, dll=500, micros=20, target=1500, consistency=0.30, min_days=4, price=97.20)
B50_FUND = Spec("Builder 50K funded", mll=2000, dll=1000, micros=40, kind="builder", buffer=2100, first_min=500, pay_max=2000,
                later_at=4100, cycle_cons=0.5, cycle_days=2, wait_days=2, split=0.8, max_payouts=4)
B25_FUND = Spec("Builder 25K funded", mll=1000, dll=600, micros=20, kind="builder", buffer=1100, first_min=250, pay_max=1000,
                later_at=2100, cycle_cons=0.5, cycle_days=2, wait_days=2, split=0.8, max_payouts=4)
R25_FUND = Spec("Rapid EOD 25K funded", mll=1000, dll=500, micros=20, kind="rapid", buffer=1100, first_min=500, cushion=500,
                since_last=250, wait_days=1, split=0.9)

CHAINS = {"B50": (B50_EVAL, B50_FUND, 500.0), "B25": (B25_EVAL, B25_FUND, 250.0), "R25": (R25_EVAL, R25_FUND, 250.0)}


# ---------------------------------------------------------------- one account's state
@dataclass
class Acct:
    spec: Spec
    bal: float = 0.0
    peak: float = 0.0
    floor: float = 0.0
    blown: bool = False
    days: int = 0            # trading days seen since the first trade
    traded_days: int = 0
    best_day: float = 0.0    # eval: best day overall; builder: best day in the cycle
    cycle_start: float = 0.0
    cycle_traded: int = 0
    payouts: list = field(default_factory=list)   # gross requests
    last_pay_bal: float | None = None
    started: bool = False
    done: bool = False       # passed (eval) or closed after the last payout (builder)

    def __post_init__(self):
        self.peak = self.bal
        self.floor = min(self.bal - self.spec.mll, self.spec.lock)

    # one trading day; returns the day's realized P&L
    def day(self, trades) -> float:
        if self.blown or self.done:
            return 0.0
        s = self.spec
        pnl = 0.0
        n = 0
        for p, mae in trades:
            if s.dll is not None and pnl <= -s.dll:
                break
            if self.bal + min(mae, 0.0, p) <= self.floor + 1e-9:   # open losses count, real time
                pnl += self.floor - self.bal
                self.bal = self.floor
                self.blown = True
                return pnl
            self.bal += p
            pnl += p
            n += 1
        if n:
            self.started = True
            self.traded_days += 1
            self.cycle_traded += 1
            self.best_day = max(self.best_day, pnl)
        if self.started:
            self.days += 1
        # end of day: trail the floor (up only, stops at the lock)
        self.peak = max(self.peak, self.bal)
        self.floor = max(self.floor, min(self.peak - s.mll, s.lock))
        if self.bal <= self.floor + 1e-9 and n:
            self.blown = True
        return pnl

    # eval: passed at this close?
    def passed(self) -> bool:
        s = self.spec
        if self.blown or s.target is None:
            return False
        if self.bal < s.target or self.traded_days < s.min_days:
            return False
        if s.consistency is not None and self.best_day > s.consistency * self.bal + 1e-9:
            return False
        return True

    # funded: request a payout at this close? returns the gross amount (0 = none)
    def payout(self) -> float:
        s = self.spec
        if self.blown or self.done or not self.started or self.days < s.wait_days + 1:
            return 0.0
        amt = 0.0
        if s.kind == "builder":
            first = not self.payouts
            cyc = self.bal - self.cycle_start
            if self.cycle_traded < s.cycle_days or cyc <= 0 or self.best_day > s.cycle_cons * cyc + 1e-9:
                return 0.0
            if first:
                avail = self.bal - s.buffer
                if avail >= s.first_min:
                    amt = min(s.pay_max, avail)
            elif self.bal >= s.later_at:
                amt = min(s.pay_max, self.bal - s.buffer)
        elif s.kind == "rapid":
            avail = self.bal - s.buffer - s.cushion
            ok_since = self.last_pay_bal is None or self.bal - self.last_pay_bal >= s.since_last
            if avail >= s.first_min and ok_since:
                amt = avail
        if amt <= 0:
            return 0.0
        self.bal -= amt
        self.payouts.append(amt)
        self.last_pay_bal = self.bal
        self.cycle_start = self.bal
        self.cycle_traded = 0
        self.best_day = 0.0
        self.peak = max(self.peak, self.bal)
        self.floor = max(self.floor, s.lock) if s.kind == "builder" else self.floor
        if s.max_payouts and len(self.payouts) >= s.max_payouts:
            self.done = True
        return amt


# ---------------------------------------------------------------- whole life: eval -> funded
def run_chain(day_iter, eval_spec: Spec | None, fund_spec: Spec, eval_days=60, fund_days=126):
    """day_iter yields day trade-lists. Returns a dict with the outcome of one account bought today."""
    out = {"passed": eval_spec is None, "pass_day": 0 if eval_spec is None else None, "first_pay_day": None,
           "blown_first": False, "blown": False, "owner_usd": 0.0, "payouts": 0, "gross": 0.0}
    t = 0
    if eval_spec is not None:
        a = Acct(eval_spec)
        for _ in range(eval_days):
            a.day(next(day_iter)); t += 1
            if a.blown:
                out["blown_first"] = out["blown"] = True
                return out
            if a.passed():
                out["passed"], out["pass_day"] = True, t
                break
        if not out["passed"]:
            return out
        next(day_iter); t += 1          # activation day, no trade
    f = Acct(fund_spec)
    for _ in range(fund_days):
        f.day(next(day_iter)); t += 1
        if f.blown:
            out["blown"] = True
            if out["first_pay_day"] is None:
                out["blown_first"] = True
            break
        amt = f.payout()
        if amt:
            out["payouts"] += 1
            out["gross"] += amt
            out["owner_usd"] += amt * fund_spec.split
            if out["first_pay_day"] is None:
                out["first_pay_day"] = t
        if f.done:
            break
    return out
