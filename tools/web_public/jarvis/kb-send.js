/* THE KEYBOARD'S OWN MICROPHONE SENDS BY ITSELF (2027-01-01, owner: "I talk and it won't send"). Inside the installed iPhone app the page gets no dictation, so he talks with the microphone on the keyboard: the words appear in the
 * field and nothing ever sent them. Here a spoken text is told from a typed one, and when the words stop coming it is sent.
 *   createKeySend({ field, send(text), onclock(ms), ends?, now? }) -> { off(), now() = send what was spoken at once (-> was there anything), get live() }
 * Spoken = the words come in pieces without one key going down; the suggestion bar (one whole word and a space), a paste, an undo and a line break are not. One typed letter makes the whole text a typed one: he sends that himself.
 * Three words or more wait 2 s, one or two 2.6 s, a sentence that hangs in the air 3.5 s. Touching the field stops the clock: he wants to correct it. One switch: localStorage 'jarvis.kbsend' = 'off'. Test: tests/test_p0101_talk_send.cjs */
const SKIP = /^insertFrom|^history|^insertLineBreak|^insertParagraph|^delete/, KEYS = /^(?:Shift|Meta|Control|Alt|CapsLock|Dictation|Unidentified|Process)$/;
export const WAITS = { done: 2000, short: 2600, open: 3500 };
const words = (t) => String(t || '').trim().split(/\s+/).filter(Boolean);
export function createKeySend(o) {
  const f = o.field, now = o.now || (() => performance.now()); let typed = false, n = 0, val = '', seen = false, keyAt = -1e9, t = 0, ends = o.ends || null, dead = false;
  if (!ends) import('./live/endings.js?v=1').then((m) => { ends = m; }, () => { /* without it every text waits the same time */ });
  const on = () => { if (/Android/.test(navigator.userAgent)) return false; try { return localStorage.getItem('jarvis.kbsend') !== 'off'; } catch (e) { return true; } }, clock = (ms) => { if (o.onclock) o.onclock(ms); };
  const still = () => { if (t) { clearTimeout(t); t = 0; clock(0); } }, fresh = () => { typed = false; n = 0; };
  const go = () => { const x = f.value.trim(); still(); fresh(); val = ''; if (!x || document.hidden) return false; f.blur(); o.send(x); return true; };          // blur first: else the keyboard goes on dictating into the next question
  const key = (e) => { if (KEYS.test(e.key || '') || e.isComposing) return; if (e.key === 'Enter') { still(); fresh(); return; } keyAt = now(); typed = true; still(); };
  const before = (e) => {
    seen = true; val = f.value; if (!val && now() - keyAt > 80) fresh(); const d = e.data, ty = e.inputType || '';
    if ((ty === 'insertText' && typeof d === 'string' && d.length === 1 && !(/^[IiaA]$/.test(d) && !/\S$/.test(val))) || (SKIP.test(ty) && !/^delete/.test(ty))) { typed = true; still(); }
  };
  const input = (e) => {
    const v = f.value, was = val, more = words(v).length - words(was).length, ty = e.inputType || ''; val = v; if (!e.isTrusted && !o.untrusted) return;
    if (!v.trim()) { fresh(); still(); return; } if (!seen && !was.trim() && now() - keyAt > 80) fresh(); seen = false; if (/^insertFrom|^history|^insertLineBreak|^insertParagraph/.test(ty)) typed = true;
    if (typed || !on()) { still(); return; } if (more > 0 && !(more === 1 && (/\s$/.test(v) || ty === 'insertReplacementText'))) n += more; if (n < 1) { still(); return; }
    still(); const hangs = ends && ends.ending(v) === 'open', ms = hangs ? WAITS.open : n < 3 ? WAITS.short : WAITS.done; clock(ms); t = setTimeout(() => { t = 0; if (dead || f.value !== v) { clock(0); return; } go(); }, ms);
  };
  const touch = () => { if (t) { still(); typed = true; } }, L = [['keydown', key], ['beforeinput', before], ['input', input], ['pointerdown', touch]]; L.forEach(([k, fn]) => f.addEventListener(k, fn));
  return { off() { dead = true; still(); L.forEach(([k, fn]) => f.removeEventListener(k, fn)); }, now: () => (t ? go() : false), get live() { return !!t; } };
}
