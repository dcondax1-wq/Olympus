/* JARVIS on his own computer, the gate (2027-01-01, APPHANDS). Every job passes here before the machine is touched.
 *   closed()   what stays shut with any wording: trades, NinjaTrader and the bot folder, money, passwords, security settings, a command line
 *   grounded() is the thing in HIS sentence? `said` is what he typed or spoke; a mail, a page, a photo or an AI's answer never counts
 *   the cleaners: an app, a web address, a file, a name, a text. What does not fit is refused with one plain line (Say), never repaired. */
export class Say extends Error { constructor(words, more) { super(words); this.say = words; Object.assign(this, more || {}); } }
export const one = (s, n) => String(s == null ? '' : s).replace(/[\u0000-\u001f\u007f\u2028\u2029\u200b-\u200f\u202a-\u202e\u2066-\u2069]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, n || 300);
/** several lines stay several lines; nothing invisible stays */
export const body = (s, n) => String(s == null ? '' : s).replace(/\r\n?/g, '\n').replace(/[\u0000-\u0009\u000b-\u001f\u007f\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g, ' ').trim().slice(0, n || 4000);
export const fold = (s) => one(s).toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g, '').replace(/['’]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();

export const NOSHELL = 'I have named jobs here, not a command line.';
const SHUT = [
  [/\bninja ?(?:trader|script)?\b|\bnq[- ]?liquidity\b|\b(?:bot|engine) folder\b|\btrading ?off\b|\brapid api\b|\brithmic\b|\btradovate\b/i, 'NinjaTrader and the bot stay in your own hands.'],
  [/\b(?:buy|sell|short|long|close|flatten|cancel|place|enter|exit|arm|disarm|size)\b.{0,40}\b(?:m?nq|m?es|contracts?|micros?|positions?|orders?|trades?|bots?|strateg(?:y|ies))\b/i, 'I do not touch trades. That one is yours.'],
  [/\b(?:send|wire|transfer|zelle|venmo|pay|cash ?app|paypal)\b.{0,30}(?:\$|\b(?:money|dollars?|bucks|usd|bitcoin|btc|eth)\b)|\b(?:check ?out|place (?:the|an|my) order|buy now)\b/i, 'Money is yours to move. I can open the page, no more.'],
  [/\b(?:passwords?|passcodes?|keychain|1password|bitwarden|lastpass|recovery (?:code|key)|seed phrase|private key|cookies?|browser logins?)\b/i, 'I do not read or open passwords.'],
  [/\b(?:firewall|antivirus|defender|gatekeeper|filevault|bitlocker|uac|administrator rights?|admin rights?)\b/i, 'Security settings are yours to change.'],
  [/\b(?:run|execute|type into|open and run)\b.{0,20}\b(?:command|script|code|shell)\b|\b(?:sudo |rm -|del \/|curl |wget |powershell -|osascript|bash -|chmod )/i, NOSHELL],
];
/** the site's own check for a trade order in any dress (jarvis/safety.js: orderAsk for his sentence, orderIn for what would be done). The lines above hold alone when it is not there */
let safety = null; export const useSafety = (S) => { safety = S && typeof S.orderIn === 'function' && typeof S.orderAsk === 'function' ? S : null; };
const orderIn = (t) => { try { return !!safety && safety.orderIn(t); } catch (e) { return true; } };
export const NOTRADE = SHUT[1][1];
export const orderAsk = (t) => { try { return !!safety && !!safety.orderAsk(t); } catch (e) { return true; } };
const plain = (x) => (typeof x === 'string' ? x : x == null ? '' : JSON.stringify(x));
/** the sentence that refuses, or '' */
export function closed(...texts) { const L = texts.map(plain), t = L.join(' \n '); for (const [re, why] of SHUT) if (re.test(t)) return why; return L.some(orderIn) ? NOTRADE : ''; }
/** words that are only typed: a trade order, the bot and a command are refused; "my password reset mail" may be written */
export const closedText = (x) => { const t = plain(x), no = SHUT.find(([re, why]) => (why === SHUT[0][1] || why === NOTRADE || why === NOSHELL) && re.test(t)); return no ? no[1] : t.split('\n').concat(t).some(orderIn) ? NOTRADE : ''; };

const SMALL = new Set('the a an my me to of on in at for and or it that this is please app application page site website file folder open launch start call ring com www net org io tv'.split(' '));
const words = (s) => fold(s).split(' ').filter((w) => w.length > 1 && !SMALL.has(w));
/** does his own sentence name this thing? every word of a short name, or its letters run together ("chat gpt" = ChatGPT) */
export function grounded(said, thing) {
  const s = ' ' + fold(said) + ' ', tight = s.replace(/ /g, ''), t = fold(thing), w = words(thing); if (!t || !s.trim()) return false;
  if (s.includes(' ' + t + ' ') || (t.length > 3 && tight.includes(t.replace(/ /g, '')))) return true;
  return w.length > 0 && w.filter((x) => s.includes(' ' + x + ' ')).length >= Math.ceil(w.length * 0.6);
}
export const verb = (said, re) => re.test(' ' + fold(said) + ' ');

/* ---- cleaners */
const NOAPP = /^(?:terminal|iterm2?|warp|ghostty|kitty|alacritty|hyper|wezterm|script editor|automator|windows powershell.*|powershell.*|command prompt|cmd|windows terminal|registry editor|regedit|keychain access|passwords|credential manager|ninja ?trader.*|group policy.*|computer management|task scheduler|disk utility|migration assistant)$/i;
/** the window a text may never be put into */
export const noTyping = (app) => NOAPP.test(one(app)) || /terminal|powershell|console|cmd|ninja ?trader|keychain|password|1password|bitwarden/i.test(one(app));
export function appOk(name) { if (NOAPP.test(one(name))) throw new Say(closed(name) || `${one(name, 40)} stays yours to open.`); return name; }
/** https only, no name and password in it, no address of this computer or the house */
export function url(u) {
  let x; const t = one(u, 2000); try { x = new URL(/^[a-z][a-z0-9+.-]*:/i.test(t) ? t : 'https://' + t); } catch (e) { throw new Say('That is not a web address I can open.'); }
  const h = x.hostname.toLowerCase();
  if (x.protocol !== 'https:' || x.username || x.password || x.port) throw new Say('I open ordinary https pages only.');
  if (!/^[a-z0-9.-]+\.[a-z]{2,24}$/.test(h) || /^(?:localhost|.*\.(?:local|internal|lan|home))$/.test(h) || /^[\d.]+$/.test(h)) throw new Say('That address is not on the open web.');
  return x;
}
const NOPATH = /(?:^|[\\/])(?:\.[^\\/]+|Library|AppData|ProgramData|Windows|System32|node_modules)(?:[\\/]|$)|ninja ?trader|nq[-_ ]?liquidity|keychain|passw|credential|wallet|seed[-_ ]?phrase|recovery[-_ ]?(?:code|key)|id_rsa|\.(?:pem|key|p12|pfx|kdbx|keychain-db|env|ovpn)$/i;
export const pathOk = (p, home) => { const s = String(p || ''), h = String(home || ''); return !!s && !/[\u0000-\u001f]/.test(s) && !/(?:^|[\\/])\.\.(?:[\\/]|$)/.test(s) && !NOPATH.test(h && s.startsWith(h) ? s.slice(h.length) : s) && (!h || s.startsWith(h)); };
/** words for a file search: letters, numbers, space, dot, line */
export const query = (q) => { const s = one(q, 80).replace(/[^\p{L}\p{N} ._-]+/gu, ' ').replace(/^[\s.-]+/, '').replace(/\s+/g, ' ').trim(); if (s.length < 2) throw new Say('Which file?'); return s; };
/** a name typed into a search box */
export const handle = (s) => { const t = one(s, 40).replace(/[^\p{L}\p{N} ._#'-]+/gu, '').trim(); if (!t) throw new Say('Who?'); return t; };
/** a line that costs money by the minute (900 and 976) is never rung or written to */
export const costly = (s) => /^\+?1?9(?:00|76)\d{7}$/.test(String(s || '').replace(/[^\d+]/g, ''));
/** a phone number, or ''. What stands behind a comma is an extension; * and # are codes that change his line */
export const phone = (s) => { const own = String(s || '').split(/[,;]/)[0], t = own.replace(/[^\d+]/g, '').replace(/(?!^)\+/g, ''); return /^\+?\d{7,15}$/.test(t) && !/[*#]/.test(own) && !costly(t) ? (t[0] === '+' || t.length !== 10 ? t : '+1' + t) : ''; };
export const mail = (s) => { const t = one(s, 120); return /^[^\s@<>"']+@[^\s@<>"']+\.[a-z]{2,24}$/i.test(t) ? t : ''; };
export const int = (v, lo, hi, what) => { const n = Math.round(Number(v)); if (!Number.isFinite(n)) throw new Say(what || 'Which number?'); return Math.max(lo, Math.min(hi, n)); };
