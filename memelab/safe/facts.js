// What the public checkers answered -> flat facts. The same reading as facts.py (memelab/tests/test_safe.py runs both). null = could not be checked, never "fine".
// Also the live check: checkCoin(address) asks four free public pages straight from the phone. It only reads: no wallet, no order, no key.
import { score } from './score.js?v=1';

const BURNT = new Set(['0x0000000000000000000000000000000000000000', '0x000000000000000000000000000000000000dead']);
const POOL_OWNERS = new Set(["5Q544fKrFoe6tsEbD7S8EmxGTJYAKtTVhAW5Q5pge4j1", "FhVo3mqL8PW5pH5U2CN4XE33DokiyZnUwuGpH2hmHLuM", "GpMZbSM2GgvTKHJirzeGfMFoaZ8UR2X7F4v8vHTvxFbL", "HLnpSz9h2S4hiLQ43rnSD9XkcUThA7B8hQMKmDaiTLcC", "WLHv2UAZm6z4KyaaELi5pjdbJh6RESMva1Rnn8pJVVh"]);
const FAMOUS = new Set(["BITCOIN", "BNB", "BOME", "BONK", "BRETT", "BTC", "DOGE", "DOGECOIN", "DOGWIFHAT", "ETH", "ETHEREUM", "FARTCOIN", "FLOKI", "GIGA", "GOAT", "JUP", "JUPITER", "MELANIA", "MOG", "MOODENG", "OFFICIALTRUMP", "PENGU", "PEPE", "PNUT", "POPCAT", "PUMP", "RAY", "SHIB", "SHIBAINU", "SOL", "SOLANA", "SPX", "SPX6900", "TETHER", "TRUMP", "TURBO", "USDC", "USDT", "WIF", "XRP"]);
const LOOKS = {"А": "A", "В": "B", "С": "C", "Е": "E", "Н": "H", "І": "I", "Ј": "J", "К": "K", "М": "M", "О": "O", "Р": "P", "Ѕ": "S", "Т": "T", "Х": "X", "У": "Y", "Α": "A", "Β": "B", "Ε": "E", "Ζ": "Z", "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M", "Ν": "N", "Ο": "O", "Ρ": "P", "Τ": "T", "Υ": "Y", "Χ": "X", "Ս": "U", "Տ": "S", "Օ": "O", "Լ": "L", "Ꭰ": "D", "Ꭲ": "T", "Ꮪ": "S", "Ꮯ": "C", "Ꭼ": "E", "Ᏼ": "B", "Ꮲ": "P", "Ꭺ": "A", "Ꮋ": "H", "Ꮶ": "K", "Ꮮ": "L", "Ꮇ": "M", "Ꮓ": "Z", "Ꮃ": "W", "Ꮩ": "V", "Ꮐ": "G", "Ꭻ": "J", "Ꮢ": "R"};
const CHAIN_ID = { bsc: 56, ethereum: 1, base: 8453 };

export const clean = name => [...String(name || '').normalize('NFKC').toUpperCase()].filter(c => /[\p{L}\p{N}]/u.test(c)).join('');
const plain = s => [...s].map(c => LOOKS[c] || c).join('');
export function fakeLetters(name) {
  const s = clean(name), p = plain(s);
  if (p === s) return false;
  return FAMOUS.has(p) || (/[A-Z]/.test(s) && /^[\x00-\x7f]*$/.test(p));
}
const f = v => { if (v === null || v === undefined || v === '' || typeof v === 'boolean') return null; const n = Number(v); return Number.isFinite(n) ? n : null; };
const r2 = v => Math.round(v * 100) / 100;
const flag = v => String(v) === '1' ? true : String(v) === '0' ? false : null;
const any = (...v) => v.includes(true) ? true : v.includes(null) ? null : false;
const holders = (pct, out) => { pct.sort((a, b) => b - a); out.top1_pct = pct.length ? r2(pct[0]) : 0; out.top10_pct = r2(pct.slice(0, 10).reduce((a, b) => a + b, 0)); };

function solana(r) {
  if (!r || !r.token) return {};
  const tok = r.token, ext = r.token_extensions || {}, markets = r.markets || [], skip = new Set(POOL_OWNERS);
  for (const [a, k] of Object.entries(r.knownAccounts || {})) if (k.type === 'AMM' || k.type === 'LOCKER') skip.add(a);
  for (const m of markets) for (const a of [m.pubkey, m.liquidityA, m.liquidityB]) skip.add(a);
  const out = {
    mint_open: !!tok.mintAuthority, freeze_open: !!tok.freezeAuthority, seize: !!ext.permanentDelegate, sell_tax: f((r.transferFee || {}).pct),
    tax_can_change: !!(ext.transferFeeConfig && ext.transferFeeConfig.transferFeeConfigAuthority),
  };
  if (ext.nonTransferable) out.cannot_sell = true;
  if (r.topHolders && r.topHolders.length) holders(r.topHolders.filter(h => !skip.has(h.address) && !skip.has(h.owner)).map(h => f(h.pct) || 0), out);
  const lock = markets.map(m => m.lp).filter(lp => lp && f(lp.lpLockedPct) !== null), usd = x => (f(x.quoteUSD) || 0) + (f(x.baseUSD) || 0);
  if (lock.length) out.lp_locked_pct = r2(lock.reduce((a, b) => usd(b) > usd(a) ? b : a).lpLockedPct);
  const bad = (r.risks || []).some(x => (x.name || '').toLowerCase().includes('rugged')), made = r.creatorTokens;
  if (bad || made) out.maker_rugs = bad;
  if (made) out.maker_coins = made.length;
  if (f(r.graphInsidersDetected) !== null) out.insiders = r.graphInsidersDetected;
  return out;
}

function evm(gp, hp) {
  const out = {}, g = Object.values((gp || {}).result || {})[0] || {};
  if (Object.keys(g).length) {
    const open = flag(g.is_open_source);
    out.closed_source = open === null ? null : !open;
    out.mint_open = flag(g.is_mintable);
    out.freeze_open = any(flag(g.is_blacklisted), flag(g.is_whitelisted));
    out.seize = flag(g.owner_change_balance); out.take_back = flag(g.can_take_back_ownership); out.hidden_owner = flag(g.hidden_owner);
    out.pausable = flag(g.transfer_pausable); out.tax_can_change = any(flag(g.slippage_modifiable), flag(g.personal_slippage_modifiable));
    out.maker_rugs = flag(g.honeypot_with_same_creator);
    if (f(g.sell_tax) !== null) out.sell_tax = r2(100 * f(g.sell_tax));
    out.cannot_sell = any(flag(g.is_honeypot), flag(g.cannot_sell_all));
    const skip = new Set([...BURNT, ...(g.dex || []).map(d => (d.pair || '').toLowerCase())]), locked = h => String(h.is_locked) === '1';
    if (g.holders && g.holders.length && (f(g.holder_count) || 0) >= 3) holders(g.holders.filter(h => !skip.has(h.address.toLowerCase()) && !locked(h)).map(h => 100 * (f(h.percent) || 0)), out);
    if (g.lp_holders && g.lp_holders.length) out.lp_locked_pct = r2(100 * g.lp_holders.filter(h => BURNT.has(h.address.toLowerCase()) || locked(h)).reduce((a, h) => a + (f(h.percent) || 0), 0));
  }
  const pot = hp && (hp.honeypotResult || {}).isHoneypot;
  if (hp && hp.simulationSuccess && typeof pot === 'boolean') {        // a pretend sale run by a public checker: nothing is sent
    out.cannot_sell = pot || out.cannot_sell === true;
    const tax = f((hp.simulationResult || {}).sellTax);
    if (tax !== null) out.sell_tax = r2(Math.max(tax, out.sell_tax || 0));
  }
  return out;
}

/** look = {t, liq, fdv, vol_h1, buys_h1, sells_h1, symbol, name, made, curve}; raw = {rugcheck} or {goplus, honeypot}. */
export function facts(chain, look, raw, made = null, copies = null) {
  const o = chain === 'solana' ? solana(raw.rugcheck) : evm(raw.goplus, raw.honeypot), n = v => typeof v === 'number';
  const { liq, buys_h1: b, sells_h1: s, vol_h1: vol } = look;
  o.liq_usd = n(liq) ? liq : null;
  if (look.curve) o.lp_locked_pct = 100;               // a launch curve is held by the site's program, the maker cannot pull it
  if (n(b) && n(s)) {
    o.buys_no_sell = s === 0 ? b : 0;
    o.mirror = b + s >= 100 && Math.abs(b - s) / (b + s) < 0.04;
    if ((o.cannot_sell ?? null) === null && s >= 3) o.cannot_sell = false;      // others did sell; it does not prove that you can
  }
  if (liq && n(vol)) o.turnover = r2(vol / liq);
  if (liq && n(look.fdv)) o.paper_ratio = r2(look.fdv / liq);
  const born = made || look.made;
  if (born) o.age_min = Math.max(0, Math.round((look.t - born) / 6) / 10);
  if (look.symbol !== null && look.symbol !== undefined) {
    const names = [look.symbol, look.name];
    o.fake_letters = names.some(fakeLetters);
    const famous = names.some(x => FAMOUS.has(plain(clean(x))));
    o.famous_name = famous && (o.age_min || 0) > 90 * 1440 ? null : famous;     // an old one may be the real one: we cannot tell
  }
  if (copies !== null) o.copies = copies;
  return o;
}

/** Which kind of address is this? 'solana', 'evm' or null. Only a real address is ever put in a web address. */
export const kind = a => /^0x[0-9a-fA-F]{40}$/.test(a) ? 'evm' : /^[1-9A-HJ-NP-Za-km-z]{32,44}$/.test(a) ? 'solana' : null;

async function ask(url, get) {
  try {
    const r = await get(url, { signal: AbortSignal.timeout(15000), credentials: 'omit', referrerPolicy: 'no-referrer' });
    return r.ok ? await r.json() : null;
  } catch { return null; }
}

/**
 * Check one coin, live. Resolves to {ok, empty, say, chain, symbol, name, look, facts, result, asked: [{who, ok}]} or {ok: false, say}.
 * symbol and name are text written by strangers: textContent only, never a link.
 */
export async function checkCoin(address, rules, get = (...a) => fetch(...a)) {
  const a = String(address || '').trim(), k = kind(a);
  if (!k) return { ok: false, say: 'That is not a coin address. Paste the long address, not the name: names can be copied.' };
  const got = await ask('https://api.dexscreener.com/latest/dex/tokens/' + a, get);
  if (!got) return { ok: false, say: 'The price page did not answer. Try again in a minute.' };
  const usd = p => f((p.liquidity || {}).usd) ?? -1;
  const mine = (got.pairs || []).filter(p => p.baseToken.address.toLowerCase() === a.toLowerCase() && f(p.priceUsd) > 0 && (p.chainId === 'solana' || CHAIN_ID[p.chainId])).sort((x, y) => usd(y) - usd(x));
  if (!mine.length) return { ok: false, say: 'No pool found for this address. Nobody could sell it there today.' };
  const p = mine[0], chain = p.chainId, h1 = (p.txns || {}).h1 || {};
  const look = {
    t: Math.floor(Date.now() / 1000), price: f(p.priceUsd), liq: f((p.liquidity || {}).usd), fdv: f(p.fdv), vol_h1: f((p.volume || {}).h1), buys_h1: h1.buys ?? null, sells_h1: h1.sells ?? null,
    symbol: p.baseToken.symbol, name: p.baseToken.name, made: Math.floor(Math.min(...mine.map(x => x.pairCreatedAt || Infinity)) / 1000),
  };
  if (!Number.isFinite(look.made)) look.made = null;
  const raw = {}, asked = [{ who: 'DexScreener', ok: true }];
  if (chain === 'solana') {
    raw.rugcheck = await ask('https://api.rugcheck.xyz/v1/tokens/' + a + '/report', get);
    asked.push({ who: 'RugCheck', ok: !!raw.rugcheck });
    const m = ((raw.rugcheck || {}).markets || []).find(x => x.pubkey === p.pairAddress);
    if (look.liq === null && m && m.lp && f(m.lp.quoteUSD) !== null) { look.liq = r2(2 * m.lp.quoteUSD); look.curve = true; }     // the real cash only, both sides together
  } else {
    [raw.goplus, raw.honeypot] = await Promise.all([ask('https://api.gopluslabs.io/api/v1/token_security/' + CHAIN_ID[chain] + '?contract_addresses=' + a, get),
      ask('https://api.honeypot.is/v2/IsHoneypot?address=' + a + '&chainID=' + CHAIN_ID[chain], get)]);
    asked.push({ who: 'GoPlus', ok: !!(raw.goplus && raw.goplus.result && Object.keys(raw.goplus.result).length) }, { who: 'honeypot.is', ok: !!(raw.honeypot && raw.honeypot.simulationSuccess) });
  }
  const fx = facts(chain, look, raw), result = score(fx, rules), empty = look.liq !== null && look.liq < 100;
  return {
    ok: true, empty, say: empty ? 'The pool is empty. Nobody gets money out of this coin any more.' : result.say, chain, symbol: look.symbol, name: look.name, look, facts: fx, result, asked,
  };
}
