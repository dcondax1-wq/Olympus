// THE DOOR OF THE SMALL TALK (2027-01-01): ./index.js and its banks are 920 KB in 19 files, and "how are my accounts" needs none of them. They come with the first sentence that could be small talk, or when the page is quiet (../later.js).
//   wake(text) -> Promise | null     the page awaits it before anybody hears the sentence; null = all is here, or the sentence is plainly everyday
//   wit() -> WIT | null              what is here now           up() -> Promise<WIT | null>     fetches it all           when(fn)     fn(WIT) the moment it is here
import { later, everyday } from '../later.js';
let W = null, p = null, full = false; const wants = [];
export const up = () => p || (p = import('./index.js?v=1').then(async (m) => { W = m.wit(); wants.splice(0).forEach((f) => f(W)); await W.ready; full = true; return W; }).catch(() => { p = null; return W; }));
export const wit = () => W, when = (f) => { if (W) f(W); else wants.push(f); }, wake = (text) => (full || everyday(text) ? null : Promise.race([up(), new Promise((ok) => setTimeout(ok, 5000))]));          // a bad signal: 5 s, then with the words that are here
if (typeof document === 'undefined') up(); else { later(up); try { window.JWITUP = wake; } catch (e) { /* no window */ } }
