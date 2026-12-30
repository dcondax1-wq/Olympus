"""One file per strategy. Its rules stay in there; the shared code only knows this interface and finds the file by itself.

  NAME, BOT, VENUE, INSTRUMENT, READS    e.g. "ATLAS", "ATLAS", "futures", "MNQ", ["NQ"] (the price feeds it needs)
  decide(feed) -> [{"at", "exit_at", "side": "buy" | "sell", "entry", "stop", "target", "exit", "reason", "strategy", "inputs"}]
                  what the strategy wanted, on these bars, for ONE unit. feed = {"5m": DataFrame, "1m": DataFrame, "now": epoch seconds}

A bot without a price feed, a Kalshi rule for example, sets VENUE = "kalshi" and reads what it needs from feed under its own name."""
import importlib, pkgutil
def all(): return {m.NAME: m for m in (importlib.import_module(f"{__name__}.{i.name}") for i in pkgutil.iter_modules(__path__))}
