/* IS THE IPHONE'S DICTATION DEAF? On iOS 27 a web page usually gets his words ONCE after the app was opened; every later dictation starts, shows the orange light and never brings a word, without an error (bugs.webkit.org 321436 and
 * 326069; a reload does not help, closing the app fully does). Nothing a page does brings it back, so it is noticed and he is sent to the keyboard's own microphone, which keeps working (kb-send.js sends by itself) or to the live voice.
 *   words()  a word came: this ear works           silent()  an ear was open and nothing came -> true = it must be taken for deaf           mark()  he says he talked and nothing came: deaf
 *   deaf()   go to the keyboard at once: seen in this launch, or in two launches of this version of iOS
 * sessionStorage 'jarvis.ear' { n: ears that worked in this launch, deaf } and localStorage 'jarvis.deaf' { v: version, n }. Only an iPhone or iPad; everywhere else all of it says "fine". Test: tests/test_p0101_talk_send.mjs */
const safe = (f, d) => { try { return f(); } catch (e) { return d; } };
export function createEarState(o = {}) {
  const nav = o.nav || (typeof navigator !== 'undefined' ? navigator : {}), S = o.session || safe(() => sessionStorage, null), L = o.local || safe(() => localStorage, null), ua = String(nav.userAgent || ''), ios = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && (nav.maxTouchPoints || 0) > 1), v = (ua.match(/Version\/([\d.]+)/) || ua.match(/OS ([\d_]+)/) || [])[1] || '?';
  const get = (s, k) => safe(() => JSON.parse(s.getItem(k) || '{}'), {}) || {}, put = (s, k, x) => safe(() => s.setItem(k, JSON.stringify(x)));
  let open = 0;          // did the ear that is open now bring a word already
  return {
    ios, opened() { open = 0; }, words() { if (!ios || open) return; open = 1; const x = get(S, 'jarvis.ear'); x.n = (x.n || 0) + 1; x.deaf = 0; put(S, 'jarvis.ear', x); if (x.n > 1) safe(() => L.removeItem('jarvis.deaf')); },
    /** the first ear of a launch may only be a quiet man; one that worked twice is healthy */
    silent() { return ios && (get(S, 'jarvis.ear').n || 0) === 1 && !open; },
    mark() { if (!ios) return false; const x = get(S, 'jarvis.ear'), y = get(L, 'jarvis.deaf'); if (!x.deaf) put(L, 'jarvis.deaf', { v, n: (y.v === v ? y.n || 0 : 0) + 1 }); x.deaf = 1; put(S, 'jarvis.ear', x); return true; },
    deaf() { if (!ios) return false; const y = get(L, 'jarvis.deaf'); return !!get(S, 'jarvis.ear').deaf || (y.v === v && y.n >= 2); },
  };
}
export const EAR = createEarState();
