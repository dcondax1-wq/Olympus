// WHERE HIS OWN FEATURES ARE KEPT (MAKE, 2027-01-01): on this device, one record (spec.js) in localStorage 'olympus.made'; the last changes beside it in 'olympus.made.back', so "undo that" and "redo" always work.
// Every change goes through change(): checked, kept, told to the screen ('olympus:made'), and it has a line that says what it was. A tap on a counter or a tick in a list is small: it is kept, but it never pushes a
// real change out of the undo list (small: true). Another tab or window of his hears it through 'storage'.
//   const S = createStore({ storage });   S.doc()   S.change(say, (doc) => { ... }, { small })  -> { ok, doc } | { ok: false, why }      S.undo()  S.redo()  -> the line of what came back, or ''
// Tests: node tests/test_p0101_make_spec.mjs
import { checkDoc, MAX } from './spec.js';
export const KEY = 'olympus.made', BACK = 'olympus.made.back', KEEP = 20;
export function createStore(o = {}) {
  const ls = o.storage || (() => { try { return globalThis.localStorage; } catch (e) { return null; } })(); let here = null, back = null, broke = false;          // no storage (a private tab): this visit only, and he is told
  const read = (k) => { try { return JSON.parse(ls.getItem(k)); } catch (e) { return null; } }, put = (k, v) => { try { ls.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } };
  const doc = () => { if (broke && here) return here; const d = checkDoc(ls ? read(KEY) : here); here = d; return d; };
  const hist = () => { const h = broke ? back : ls ? read(BACK) : back; return h && Array.isArray(h.was) && Array.isArray(h.next) ? h : { was: [], next: [] }; };
  const tell = (say) => { try { dispatchEvent(new CustomEvent('olympus:made', { detail: { say: say || '' } })); } catch (e) { /* no page */ } };
  function keep(d, h) { here = d; back = h; if (!ls) { broke = true; return false; } while (!put(BACK, h) && h.was.length) h.was.shift(); let ok = put(KEY, d); while (!ok && (h.was.length || h.next.length)) { h.next = []; h.was.shift(); put(BACK, h); ok = put(KEY, d); } broke = !ok; return ok; }
  function change(say, fn, op = {}) {
    const was = doc(), next = structuredClone(was); let r; try { r = fn(next); } catch (e) { return { ok: false, why: 'That did not work. Nothing changed.' }; } if (r === false || typeof r === 'string') return { ok: false, why: r || 'Nothing changed.' };
    if (next.things.length > MAX.things) return { ok: false, why: `${MAX.things} panels are as many as this screen holds. Take one off first.` }; if (next.cmds.length > MAX.cmds) return { ok: false, why: `${MAX.cmds} commands are as many as I keep. Drop one first.` };
    const d = checkDoc(next), h = hist(); if (op.small) for (const e of h.was) { const c = checkDoc(e.doc); try { const k = fn(c); if (k !== false && typeof k !== 'string') e.doc = c; } catch (e2) { /* the panel was not there yet */ } }          // forty push-ups tapped after a change survive taking that change back
    if (JSON.stringify(d) === JSON.stringify(was)) return { ok: true, doc: d, same: true };
    if (!op.small) { h.was = [...h.was, { say, at: Date.now(), doc: was }].slice(-KEEP); h.next = []; } const kept = keep(d, h); tell(say); return { ok: true, doc: d, kept };
  }
  function step(from, to) { const h = hist(), x = h[from].pop(); if (!x) return ''; h[to] = [...h[to], { say: x.say, at: Date.now(), doc: doc() }].slice(-KEEP); keep(checkDoc(x.doc), h); tell(x.say); return x.say || 'the last change'; }
  return { doc, change, undo: () => step('was', 'next'), redo: () => step('next', 'was'), get last() { const h = hist(); return h.was[h.was.length - 1] || null; }, get broke() { return broke; }, replace(d) { const h = hist(); keep(checkDoc(d), h); tell(''); } };
}
