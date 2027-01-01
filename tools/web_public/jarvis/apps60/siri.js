// "HEY SIRI, JARVIS": the door for his own shortcut (team PHONE, 2027-01-01). renaissance/more.html#k=<code>&say=<words>
// Any page or mail can hold a link to JARVIS, so a link alone may only ask, never do. His shortcut carries a code made on his phone (jarvis/shortcuts.html); with that code his words count as
// said by him. What stands behind # is never sent to any server. The first time Safari meets a code it asks him once. A wrong code = the words wait in the field, as from any link.
//   take(hash) -> { code, words } | null        trust(storage, code) -> 'yes' | 'new' | 'no'        open({ win, storage })
export const KEY = 'jarvis.siri.v1';
const get = (s) => { try { return JSON.parse(s.getItem(KEY) || '{}') || {}; } catch (e) { return {}; } }, put = (s, x) => { try { s.setItem(KEY, JSON.stringify(x)); return true; } catch (e) { return false; } };
/** the code of this phone's shortcut, made once: the Siri page writes it into the address he copies */
export function code(storage, make) { const x = get(storage); if (!x.mine) { const a = new Uint8Array(12); (make || ((b) => crypto.getRandomValues(b)))(a); x.mine = [...a].map((n) => 'abcdefghjkmnpqrstuvwxyz23456789'[n % 31]).join(''); put(storage, x); } return x.mine; }
/** the same code, but written down only by keep(): a page that is only looked at leaves nothing in his storage */
export function draft(storage) { const had = get(storage).mine, m = {}, c = had || code({ getItem: () => null, setItem: (k, v) => { m[k] = v; } }); return { code: c, keep() { const x = get(storage); if (x.mine === c) return; if (!x.mine) x.mine = c; else if (!x.ok) x.ok = c; put(storage, x); } }; }
export function take(hash) {
  const m = /^#(?:k=([\w-]{6,40})&)?say=(.*)$/.exec(String(hash || '')); if (!m) return null; let w = m[2]; try { w = decodeURIComponent(w.replace(/\+/g, ' ')); } catch (e) { /* as it came */ }
  w = w.replace(/[\u0000-\u001f\u007f<>\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 400); return { code: m[1] || '', words: w };
}
export function trust(storage, c) { if (!c) return 'no'; const x = get(storage); if (x.mine === c || x.ok === c) return 'yes'; return x.ok || x.mine ? 'no' : 'new'; }
export function open({ win, storage, wait }) {
  const T = take(win.location.hash); if (!T) return null; try { win.history.replaceState(win.history.state, '', win.location.pathname + win.location.search); } catch (e) { /* the words stay in the address */ }
  const D = win.document, ready = async () => { for (let i = 0; i < 200; i++) { if (win.JPAGE && win.JPAGE.show && win.JARVIS_SMART) return true; await new Promise((ok) => setTimeout(ok, 50)); } return !!(win.JPAGE && win.JPAGE.show); }, field = D.getElementById('q'), hint = D.getElementById('vhint');
  const say = (t) => { if (hint) { hint.textContent = t; hint.hidden = !t; } }, run = () => { say(''); win.JPAGE.show(T.words, null, true); }, lay = (t) => { if (field) { field.value = T.words; field.dispatchEvent(new win.Event('input', { bubbles: true })); } say(t); };
  const done = (async () => {
    if (!T.words) return 'empty'; const how = trust(storage, T.code); if (!(await (wait || ready)())) { lay('JARVIS did not finish loading. Press send.'); return 'late'; }
    if (how === 'yes') { run(); return 'asked'; } if (how === 'no') { lay('This came with a link, so I did nothing yet. Press send if you want it.'); return 'waits'; }
    say('');
    const p = D.createElement('div'), t = D.createElement('p'), y = D.createElement('button'), n = D.createElement('button'); p.id = 'jsiri'; p.className = 'bbtns'; p.setAttribute('role', 'group'); p.setAttribute('aria-label', 'Is this your shortcut'); t.textContent = `Siri says: "${T.words}". Did you make this shortcut yourself? I ask once.`; y.type = n.type = 'button'; y.className = 'pri'; y.textContent = 'Yes, it is mine'; n.textContent = 'No'; p.style.cssText = 'margin:0 20px 8px;pointer-events:auto;display:flex;flex-wrap:wrap;gap:10px'; t.style.cssText = 'flex-basis:100%;margin:0;font:500 17px/1.4 system-ui,-apple-system,sans-serif;color:#fff'; p.append(t, y, n);
    y.addEventListener('click', () => { const x = get(storage); x.ok = T.code; put(storage, x); p.remove(); if (field) field.value = ''; run(); }); n.addEventListener('click', () => { p.remove(); lay('I did nothing. Press send if you want it.'); });
    if (hint) hint.before(p); else D.body.append(p); win.dispatchEvent(new win.Event('resize')); return 'asks';
  })();
  return { ...T, done };
}
