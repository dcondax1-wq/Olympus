"""Turns what the public checkers answered into flat facts. None = could not be checked (never 'fine'). No network here."""
from __future__ import annotations

import unicodedata

BURNT = {"0x0000000000000000000000000000000000000000", "0x000000000000000000000000000000000000dead"}
POOL_OWNERS = {"FhVo3mqL8PW5pH5U2CN4XE33DokiyZnUwuGpH2hmHLuM", "HLnpSz9h2S4hiLQ43rnSD9XkcUThA7B8hQMKmDaiTLcC", "WLHv2UAZm6z4KyaaELi5pjdbJh6RESMva1Rnn8pJVVh",
               "5Q544fKrFoe6tsEbD7S8EmxGTJYAKtTVhAW5Q5pge4j1", "GpMZbSM2GgvTKHJirzeGfMFoaZ8UR2X7F4v8vHTvxFbL"}      # programs that hold coins for a pool: not a person
FAMOUS = {"BTC", "BITCOIN", "ETH", "ETHEREUM", "SOL", "SOLANA", "USDT", "TETHER", "USDC", "BNB", "XRP", "DOGE", "DOGECOIN", "SHIB", "SHIBAINU", "PEPE", "BONK", "WIF", "DOGWIFHAT", "FLOKI",
          "TRUMP", "OFFICIALTRUMP", "MELANIA", "FARTCOIN", "PENGU", "PUMP", "POPCAT", "BRETT", "MOG", "TURBO", "BOME", "GOAT", "PNUT", "MOODENG", "GIGA", "SPX6900", "SPX", "JUP", "JUPITER", "RAY"}
OLD_MIN = 90 * 1440
LOOKS = str.maketrans({"А": "A", "В": "B", "С": "C", "Е": "E", "Н": "H", "І": "I", "Ј": "J", "К": "K", "М": "M", "О": "O", "Р": "P", "Ѕ": "S", "Т": "T", "Х": "X", "У": "Y", "Α": "A", "Β": "B", "Ε": "E",
                       "Ζ": "Z", "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M", "Ν": "N", "Ο": "O", "Ρ": "P", "Τ": "T", "Υ": "Y", "Χ": "X", "Ս": "U", "Տ": "S", "Օ": "O", "Լ": "L", "Ꭰ": "D", "Ꭲ": "T", "Ꮪ": "S", "Ꮯ": "C",
                       "Ꭼ": "E", "Ᏼ": "B", "Ꮲ": "P", "Ꭺ": "A", "Ꮋ": "H", "Ꮶ": "K", "Ꮮ": "L", "Ꮇ": "M", "Ꮓ": "Z", "Ꮃ": "W", "Ꮩ": "V", "Ꮐ": "G", "Ꭻ": "J", "Ꮢ": "R"})


def clean(name):
    """Letters and digits only, upper case, wide and styled letters made plain."""
    s = unicodedata.normalize("NFKC", str(name or "")).upper()
    return "".join(c for c in s if c.isalnum())


def fake_letters(name):
    """Latin letters mixed with look-alikes of another alphabet, or a famous name written only in look-alikes. A name that is simply Russian, Greek or Chinese is not fake."""
    s = clean(name)
    plain = s.translate(LOOKS)
    if plain == s:
        return False
    return plain in FAMOUS or (any("A" <= c <= "Z" for c in s) and all(ord(c) < 128 for c in plain))


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _flag(v):
    return True if str(v) == "1" else False if str(v) == "0" else None


def _any(*v):
    """True when one is true; None when none is true and one is unknown."""
    return True if any(x is True for x in v) else None if any(x is None for x in v) else False


def _solana(r):
    if not isinstance(r, dict) or not r.get("token"):
        return {}
    tok, ext = r["token"], r.get("token_extensions") or {}
    known = r.get("knownAccounts") or {}
    skip = POOL_OWNERS | {a for a, k in known.items() if k.get("type") in ("AMM", "LOCKER")}
    for m in r.get("markets") or []:
        skip |= {m.get("pubkey"), m.get("liquidityA"), m.get("liquidityB")}
    out = {"mint_open": bool(tok.get("mintAuthority")), "freeze_open": bool(tok.get("freezeAuthority")), "seize": bool(ext.get("permanentDelegate")),
           "sell_tax": _f((r.get("transferFee") or {}).get("pct")), "tax_can_change": bool((ext.get("transferFeeConfig") or {}).get("transferFeeConfigAuthority")) if ext.get("transferFeeConfig") else False}
    if ext.get("nonTransferable"):
        out["cannot_sell"] = True
    top = r.get("topHolders")
    if top:
        pct = sorted((_f(h.get("pct")) or 0 for h in top if h.get("address") not in skip and h.get("owner") not in skip), reverse=True)
        out["top1_pct"], out["top10_pct"] = round(pct[0], 2) if pct else 0.0, round(sum(pct[:10]), 2)
    lock = [m["lp"] for m in r.get("markets") or [] if m.get("lp") and _f(m["lp"].get("lpLockedPct")) is not None]
    if lock:
        out["lp_locked_pct"] = round(max(lock, key=lambda x: (_f(x.get("quoteUSD")) or 0) + (_f(x.get("baseUSD")) or 0))["lpLockedPct"], 2)
    bad = any("rugged" in (x.get("name") or "").lower() for x in r.get("risks") or [])
    if bad or r.get("creatorTokens") is not None:         # an empty answer is "we do not know the maker's past", not "he has none"
        out["maker_rugs"] = bad
    if r.get("creatorTokens") is not None:
        out["maker_coins"] = len(r["creatorTokens"])
    if r.get("graphInsidersDetected") is not None:
        out["insiders"] = r["graphInsidersDetected"]
    return out


def _evm(token, gp, hp):
    out = {}
    g = next(iter(((gp or {}).get("result") or {}).values()), None) or {}
    if g:
        opened = _flag(g.get("is_open_source"))
        out["closed_source"] = None if opened is None else not opened
        out["mint_open"] = _flag(g.get("is_mintable"))
        out["freeze_open"] = _any(_flag(g.get("is_blacklisted")), _flag(g.get("is_whitelisted")))
        out["seize"], out["take_back"], out["hidden_owner"] = _flag(g.get("owner_change_balance")), _flag(g.get("can_take_back_ownership")), _flag(g.get("hidden_owner"))
        out["pausable"], out["tax_can_change"] = _flag(g.get("transfer_pausable")), _any(_flag(g.get("slippage_modifiable")), _flag(g.get("personal_slippage_modifiable")))
        out["maker_rugs"] = _flag(g.get("honeypot_with_same_creator"))
        if g.get("sell_tax") not in (None, ""):
            out["sell_tax"] = round(100 * float(g["sell_tax"]), 2)
        out["cannot_sell"] = _any(_flag(g.get("is_honeypot")), _flag(g.get("cannot_sell_all")))
        skip = BURNT | {(d.get("pair") or "").lower() for d in g.get("dex") or []}
        # a holder list from before the first trade (one or two holders) says nothing about who holds it now
        if g.get("holders") and (_f(g.get("holder_count")) or 0) >= 3:
            pct = sorted((100 * (_f(h.get("percent")) or 0) for h in g["holders"] if h["address"].lower() not in skip and str(h.get("is_locked")) != "1"), reverse=True)
            out["top1_pct"], out["top10_pct"] = round(pct[0], 2) if pct else 0.0, round(sum(pct[:10]), 2)
        if g.get("lp_holders"):
            out["lp_locked_pct"] = round(100 * sum(_f(h.get("percent")) or 0 for h in g["lp_holders"] if h["address"].lower() in BURNT or str(h.get("is_locked")) == "1"), 2)
    if isinstance(hp, dict):
        sim = hp.get("simulationResult") or {}
        if hp.get("simulationSuccess") and isinstance((hp.get("honeypotResult") or {}).get("isHoneypot"), bool):       # a pretend sale run by a public checker, nothing is sent
            out["cannot_sell"] = hp["honeypotResult"]["isHoneypot"] or out.get("cannot_sell") is True
            if _f(sim.get("sellTax")) is not None:
                out["sell_tax"] = round(max(_f(sim["sellTax"]), out.get("sell_tax") or 0), 2)
    return out


def facts(chain, token, look, raw, made=None, copies=None):
    """look = one DexScreener look, raw = collect.raw_facts() taken with it. Uses nothing newer than `raw['t_end']`."""
    f = _solana(raw.get("rugcheck")) if chain == "solana" else _evm(token, raw.get("goplus"), raw.get("honeypot"))
    liq, buys, sells, vol = look.get("liq"), look.get("buys_h1"), look.get("sells_h1"), look.get("vol_h1")
    f["liq_usd"] = liq
    if look.get("curve"):
        f["lp_locked_pct"] = 100.0                  # a launch curve is held by the site's program, the maker cannot pull it
    if buys is not None and sells is not None:
        f["buys_no_sell"] = buys if sells == 0 else 0
        f["mirror"] = buys + sells >= 100 and abs(buys - sells) / (buys + sells) < 0.04
        if f.get("cannot_sell") is None and sells >= 3:
            f["cannot_sell"] = False                # others did sell; it does not prove that you can
    if liq and vol is not None:
        f["turnover"] = round(vol / liq, 2)
    if liq and look.get("fdv") is not None:
        f["paper_ratio"] = round(look["fdv"] / liq, 2)
    born = made or look.get("made")
    if born:
        f["age_min"] = max(0, round((look["t"] - born) / 60, 1))
    if look.get("symbol") is not None:
        names = (look["symbol"], look.get("name"))
        f["fake_letters"] = any(fake_letters(n) for n in names)
        famous = any(clean(n).translate(LOOKS) in FAMOUS for n in names)
        f["famous_name"] = None if famous and f.get("age_min", 0) > OLD_MIN else famous        # an old one may be the real one: we cannot tell
    if copies is not None:
        f["copies"] = copies
    return f
