"""The 12 markets of research/markets1229 (PREREG.md). Prices in the units TradingView shows. pv = $ per 1.00 of price for ONE MICRO.
Margins: NinjaTrader's public list 'as of 2026-08-31' (maintenance / initial), read 2026-12-28; they change, look again before use."""
from dataclasses import dataclass


@dataclass(frozen=True)
class M:
    key: str; name: str; micro: str; pv: float; tick: float; slip: int; rolls: int; margin: float; tv: str
    comm: float = 2.50
    kind: str = "cmdty"

    @property
    def rt(self):                        # $ a round trip: commission + slippage ticks each side
        return self.comm + 2 * self.slip * self.tick * self.pv


ALL = [
    M("GC", "gold", "MGC", 10., .10, 1, 6, 2472.80, "COMEX:GC1!"),
    M("CL", "crude oil", "MCL", 100., .01, 1, 12, 884.53, "NYMEX:CL1!"),
    M("NG", "natural gas", "MNG", 1000., .001, 2, 12, 311.83, "NYMEX:NG1!"),
    M("HG", "copper", "MHG", 2500., .0005, 2, 5, 1320.00, "COMEX:HG1!"),
    M("6E", "euro", "M6E", 12500., .0001, 1, 4, 231.00, "CME:6E1!", kind="fx"),
    M("6J", "yen", "MJY", 1250000., .000001, 2, 4, 264.00, "CME:6J1!", kind="fx"),
    M("6B", "pound", "M6B", 6250., .0001, 2, 4, 187.00, "CME:6B1!", kind="fx"),
    M("ZN", "10-year note", "MTN", 135., .015625, 1, 4, 280.50, "CBOT:ZN1!", kind="bond"),
    M("ZC", "corn", "MZC", 5., .5, 2, 5, 110.00, "CBOT:ZC1!"),
    M("ZS", "soybeans", "MZS", 5., .5, 2, 7, 247.50, "CBOT:ZS1!"),
    M("NQ", "Nasdaq", "MNQ", 2., .25, 1, 4, 4647.32, "CME_MINI:NQ1!", kind="eq"),
    M("ES", "S&P 500", "MES", 5., .25, 1, 4, 2863.17, "CME_MINI:ES1!", kind="eq"),
]
BY = {m.key: m for m in ALL}
ALIAS = {**{m.key: m.key for m in ALL}, **{m.micro: m.key for m in ALL if m.key != "ZN"}}
# day test (B): root -> session (open, close) minutes ET, tick, $ a point, commission a round trip (MFFU)
DAY = {"GC": dict(sym="MGC", name="gold", o=500, c=810, tick=.10, pv=10., comm=2.20),
       "CL": dict(sym="MCL", name="crude oil", o=540, c=870, tick=.01, pv=100., comm=1.16)}
