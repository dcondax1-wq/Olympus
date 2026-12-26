"""Meets new coins, saves what public pages say about them AT THAT MOMENT, then keeps looking to see what became of them.

python -m memelab.safe.collect --out FOLDER --until 1798328520     (stops by itself; read only: no wallet, no order)

Where the coins come from (this is the sample, say it on every result):
  solana            RugCheck's list of just made coins, asked every 6 s. It shows 10 at a time, so we meet many, not all.
  bsc, ethereum     the pair-made events of PancakeSwap v2/v3 and Uniswap v2/v3, read from a free public node. Every pair made in the window.
  base              the same for Uniswap v2/v3 on Base. Aerodrome and v4 pools are missed.
A coin enters when DexScreener shows a pool with a price for it, 4 minutes or more after it was made. Coins that never got a pool, or were already
empty (under $100 in the pool) at that first look, are only counted: they are never in the test of the score.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import struct
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "research-client/1.0", "Accept": "application/json", "Content-Type": "application/json"}
SOL_RPC = "https://api.mainnet-beta.solana.com"
PAIR2 = "0x0d3648bd0f6ba80134a33ba9275ac585d9d315f0ad8355cddefde31afa28d0e9"
PAIR3 = "0x783cca1c0412dd0d695e784568c96da2e9c22ff989357a2e8b1d9b2b4e6b7118"
EVM = {
    "bsc": {"id": 56, "rpc": "https://bsc-rpc.publicnode.com", "sec": 0.45, "fac": ["0xcA143Ce32Fe78f1f7019d7d551a6402fC5350c73", "0x0BFbCF9fa4f9C56B0F40a671Ad40E0805A091865"]},
    "ethereum": {"id": 1, "rpc": "https://ethereum-rpc.publicnode.com", "sec": 12, "fac": ["0x5C69bEe701ef814a2B6a3EDD4B1652CB9cc5aA6f", "0x1F98431c8aD98523631AE4a59f267346ea31F984"]},
    "base": {"id": 8453, "rpc": "https://base-rpc.publicnode.com", "sec": 2, "fac": ["0x8909Dc15e40173Ff4699343b6eB8132c65e18eC6", "0x33128a8fC17869897dcE68Ed026d694621f6FDfD"]},
}
MONEY = {a.lower() for a in (
    "0xbb4CdB9CBd36B01bD1cBaEBF2De08d9173bc095c", "0x55d398326f99059fF775485246999027B3197955", "0x8AC76a51cc950d9822D68b83fE1Ad97B32Cd580d", "0xe9e7CEA3DedcA5984780Bafc599bD69ADd087D56",
    "0x7130d2A12B9BCbFAe4f2634d864A1Ee1Ce3Ead9c", "0x2170Ed0880ac9A755fd29B2688956BD959F933F8", "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2", "0xdAC17F958D2ee523a2206206994597C13D831ec7",
    "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48", "0x6B175474E89094C44Da98b954EedeAC495271d0F", "0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599", "0x4200000000000000000000000000000000000006",
    "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", "0xcbB7C0000aB88B473b1f5aFd9ef808440eed33Bf", "0x8d0D000Ee44948FC98c9B98A4FA4921476f08B0d")}


def fetch(url, body=None, tries=2):
    """JSON or None. 429 = wait once, then give up. Never a login, never a key."""
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers=UA), timeout=20) as f:
                return json.load(f)
        except urllib.error.HTTPError as e:
            if e.code != 429 or n + 1 == tries:
                return None
            time.sleep(12)
        except Exception:
            if n + 1 == tries:
                return None
            time.sleep(1)


def rpc(url, method, params):
    r = fetch(url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    return r.get("result") if isinstance(r, dict) else None


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def curve_cash(dex, raw):
    """SOL that buyers really put in a launch curve (lamports), read from the pool's own account. None = we cannot read this kind."""
    try:
        b = base64.b64decode(raw)
        if dex == "pumpfun" and len(b) >= 49:
            return struct.unpack_from("<Q", b, 32)[0]
        if dex == "meteoradbc" and len(b) == 424:
            return struct.unpack_from("<Q", b, 240)[0]
    except Exception:
        return None
    return None


def best_pair(pairs):
    def key(p):
        return (num((p.get("liquidity") or {}).get("usd")) or -1, num((p.get("volume") or {}).get("h24")) or 0)
    pairs = [p for p in pairs if num(p.get("priceUsd")) and num(p.get("priceUsd")) > 0]
    return max(pairs, key=key) if pairs else None


def dex_look(chain, tokens):
    """{token: look} for tokens DexScreener answers about; None when the source itself did not answer."""
    out, curves = {}, []
    for i in range(0, len(tokens), 30):
        got = fetch("https://api.dexscreener.com/tokens/v1/%s/%s" % (chain, ",".join(tokens[i:i + 30])))
        t = int(time.time())
        if not isinstance(got, list):
            for a in tokens[i:i + 30]:
                out[a] = None
            continue
        by = {}
        for p in got:
            by.setdefault(p["baseToken"]["address"].lower(), []).append(p)
        for a in tokens[i:i + 30]:
            p = best_pair(by.get(a.lower(), []))
            if p is None:
                out[a] = {"t": t, "found": False}
                continue
            tx = p.get("txns") or {}
            h1, m5, vol = tx.get("h1") or {}, tx.get("m5") or {}, p.get("volume") or {}
            out[a] = {"t": t, "found": True, "price": num(p["priceUsd"]), "liq": num((p.get("liquidity") or {}).get("usd")), "fdv": num(p.get("fdv")), "vol_h1": num(vol.get("h1")),
                      "vol_h24": num(vol.get("h24")), "buys_h1": h1.get("buys"), "sells_h1": h1.get("sells"), "buys_m5": m5.get("buys"), "sells_m5": m5.get("sells"),
                      "pool": p["pairAddress"], "dex": p["dexId"], "quote": p["quoteToken"]["symbol"], "symbol": p["baseToken"].get("symbol"), "name": p["baseToken"].get("name"),
                      "made": (p.get("pairCreatedAt") or 0) // 1000 or None, "boosts": (p.get("boosts") or {}).get("active"), "native": num(p.get("priceNative"))}
            if chain == "solana" and out[a]["liq"] is None and out[a]["quote"] == "SOL" and out[a]["native"]:
                curves.append(a)
    for i in range(0, len(curves), 100):
        part = curves[i:i + 100]
        r = rpc(SOL_RPC, "getMultipleAccounts", [[out[a]["pool"] for a in part], {"encoding": "base64"}])
        for a, v in zip(part, (r or {}).get("value") or []):
            cash = curve_cash(out[a]["dex"], v["data"][0]) if v else None
            if cash is not None:
                out[a]["liq"] = round(2 * cash / 1e9 * out[a]["price"] / out[a]["native"], 2)      # both sides together: twice the real cash
                out[a]["curve"] = True
    return out


def raw_facts(chain, token):
    """What public checkers say right now, kept as they said it."""
    out = {"t": int(time.time())}
    if chain == "solana":
        out["rugcheck"] = fetch("https://api.rugcheck.xyz/v1/tokens/%s/report" % token)
    else:
        out["goplus"] = fetch("https://api.gopluslabs.io/api/v1/token_security/%d?contract_addresses=%s" % (EVM[chain]["id"], token))
        out["honeypot"] = fetch("https://api.honeypot.is/v2/IsHoneypot?address=%s&chainID=%d" % (token, EVM[chain]["id"]))
    out["t_end"] = int(time.time())
    return out


def new_pairs(chain, start, end):
    """Tokens of the pairs made between two blocks."""
    out, step = [], 900
    for f in EVM[chain]["fac"]:
        for a in range(start, end + 1, step):
            logs = rpc(EVM[chain]["rpc"], "eth_getLogs", [{"fromBlock": hex(a), "toBlock": hex(min(end, a + step - 1)), "address": f, "topics": [[PAIR2, PAIR3]]}])
            for g in logs or []:
                two = ["0x" + g["topics"][n][-40:] for n in (1, 2)]
                coin = [x for x in two if x.lower() not in MONEY]
                if len(coin) == 1:
                    out.append((coin[0], int(g["blockNumber"], 16)))
    return out


class Run:
    def __init__(self, out, until):
        self.out, self.until, self.lock = out, until, threading.Lock()
        os.makedirs(os.path.join(out, "raw"), exist_ok=True)
        self.seen, self.track, self.asked, self.block = {}, {}, {}, {}

    def write(self, name, row):
        with self.lock, open(os.path.join(self.out, name), "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def meet(self, chain, token, made, symbol=None, name=None):
        if (chain, token) not in self.seen:
            self.seen[(chain, token)] = made
            self.write("seen.jsonl", {"chain": chain, "token": token, "made": made, "met": int(time.time()), "symbol": symbol})

    def poll_solana(self):
        for r in fetch("https://api.rugcheck.xyz/v1/stats/new_tokens") or []:
            self.meet("solana", r["mint"], int(time.time()), r.get("symbol"))

    def poll_evm(self):
        for chain, c in EVM.items():
            top = rpc(c["rpc"], "eth_blockNumber", [])
            if not top:
                continue
            top = int(top, 16)
            for token, block in new_pairs(chain, self.block.get(chain, top - int(3600 / c["sec"])), top):
                self.meet(chain, token, int(time.time() - (top - block) * c["sec"]))
            self.block[chain] = top + 1

    def facts(self, chain, token, look):
        raw = raw_facts(chain, token)
        with open(os.path.join(self.out, "raw", chain + "_" + token + ".json"), "w", encoding="utf-8") as f:
            json.dump({"chain": chain, "token": token, "made": self.seen[(chain, token)], "look": look, "raw": raw}, f, ensure_ascii=False)

    def enter(self, pool):
        now, todo = time.time(), {}
        for k, made in list(self.seen.items()):
            n = self.asked.get(k, 0)
            if k not in self.track and n < 4 and now - made > 240 * (n + 1) and now < self.until - 1900:
                todo.setdefault(k[0], []).append(k[1])
                self.asked[k] = n + 1
        for chain, tokens in todo.items():
            for token, look in dex_look(chain, tokens).items():
                if look and look["found"]:
                    self.write("looks.jsonl", dict(look, chain=chain, token=token))
                    if look["liq"] is not None and look["liq"] < 100:
                        continue                          # already empty when we met it: counted, not scored
                    self.track[(chain, token)] = look["t"]
                    pool.submit(self.facts, chain, token, look)

    def again(self):
        by = {}
        for (chain, token), t0 in self.track.items():
            by.setdefault(chain, []).append(token)
        for chain, tokens in by.items():
            for token, look in dex_look(chain, tokens).items():
                if look:
                    self.write("looks.jsonl", dict(look, chain=chain, token=token))

    def go(self):
        due = {"sol": 0, "evm": 0, "enter": 0, "again": time.time() + 240}
        with ThreadPoolExecutor(3) as pool:
            while time.time() < self.until:
                for name, every, job in (("sol", 6, self.poll_solana), ("evm", 180, self.poll_evm), ("enter", 45, lambda: self.enter(pool)), ("again", 300, self.again)):
                    if time.time() >= due[name]:
                        due[name] = time.time() + every
                        try:
                            job()
                        except Exception as e:            # one bad answer must not end the night
                            self.write("errors.jsonl", {"t": int(time.time()), "job": name, "why": repr(e)[:200]})
                time.sleep(1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--until", type=int, required=True, help="epoch seconds; at most 3 hours from now")
    a = ap.parse_args()
    Run(a.out, min(a.until, int(time.time()) + 3 * 3600)).go()
