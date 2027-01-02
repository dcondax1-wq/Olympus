/* THE ROOM (Claude-app JARVIS, 2027-01-01): what moves behind the words, and where everything stands. The reactor itself is the site's (renaissance/jarvis-reactor.js, in face3d.js
 * with three.js); this file tells it what he does and where, and keeps the places:
 *   home    October 7: the core in the middle, his line under it, the panels beside (computer) or below (phone)
 *   think   the core stays, the question and the steps under it
 *   answer  short = the core small, the words under it (computer); the core stays and the words stand at the foot (phone)
 *           long  = the core to the left and the words on wide glass beside it (computer); the core small above, the words under it (phone)
 * Short or long is measured, not guessed: words that do not fit where they stand move once to the long place (never back while they are read). */
const D = document, W = window, R = D.documentElement, $ = (id) => D.getElementById(id), cl = (v, a, b) => Math.min(b, Math.max(a, v));
const PC = R.dataset.oct === '1', WORD = { idle: 'idle', listening: 'listen', thinking: 'think', speaking: 'speak', alert: 'alert' };

/** three.js and the reactor are a file of their own, fetched after the first picture; a frame that refuses the tag gets the text */
function load3d() {
  return new Promise((ok, no) => {
    const s = D.createElement('script'); s.src = 'face3d.js'; s.onload = () => (W.ROOM ? ok(W.ROOM) : no(new Error('no room')));
    s.onerror = () => fetch('face3d.js').then((r) => (r.ok ? r.text() : Promise.reject(new Error('http ' + r.status)))).then((t) => { const x = D.createElement('script'); x.textContent = t; D.body.append(x); if (W.ROOM) ok(W.ROOM); else throw new Error('no room'); }).catch(no);
    D.head.append(s);
  });
}

export function createRoom({ field, onTap }) {
  const host = $('jhud'), ans = $('ans'), stand = $('stand'), view = $('jview'), pre = $('pre'); let room = null, place = 'home', state = 'idle', long = false, work = '', kb = 0, nap = false, napT = 0, lv = 0, seen = null;
  const k = () => +getComputedStyle(R).getPropertyValue('--ok') || 1, tall = () => innerHeight >= innerWidth || innerHeight >= 560;

  /* the workshop (workshop.js): while a plan is being made the core hangs over it; then it is small, beside the thing (computer) or in its head (phone) */
  function workAt(cw, ch) {
    if (!work) return null; if (PC) { const s = k(), w = (cw / s - 68) / 3.2, d = Math.min(w * s * .62, ch * .27); return { x: (19 + w / 2) * s, y: 84 * s + d * .55, d, o: 0, p: 0, f: .35, c: 0, g: .6 }; }
    const side = !tall(); if (work === 'scene') { const d = side ? Math.min(ch * .5, cw * .28) : cl(ch * .24, 120, 230); return { x: side ? cw * .17 : cw / 2, y: side ? ch * .42 : 64 + d * .56, d, o: 0, p: 0, f: .5, c: 0, g: .8 }; } return { x: cw - 31, y: 32 + safeTop(), d: 40, o: 0, p: 0, f: 0, c: 0, g: 0 };
  }
  const safeTop = () => parseFloat(getComputedStyle(R).getPropertyValue('--st')) || 0;
  /* the core's place for a long answer; every other place is the reactor's own October rule */
  W.JROOM_AT = (T, m, cw, ch) => {
    const a = workAt(cw, ch); if (a) return a;
    if (!PC && !tall() && (m === 'answer' || m === 'think')) return { x: cw * .18, y: ch * .44, d: Math.min(ch * .6, cw * .3), o: 0, p: 0, f: .6, c: 0, g: .7 };      // a phone on its side: he stands left of the words
    if (m !== 'answer' || !long) return null;
    if (PC) { const s = k(), w = (cw / s - 68) / 3.2; return { x: (19 + w / 2) * s, y: ch * .43, d: Math.min(w * s * .98, ch * .5), o: 1, p: 0, f: .9, c: 0, g: .9 }; }
    const st = parseFloat(getComputedStyle($('toDesk')).height) || 48, d = cl(ch * .17, 84, 168), top = $('toDesk').getBoundingClientRect().bottom || st; return { x: cw / 2, y: top + d * .46, d, o: 0, p: 0, f: .12, c: 0, g: .25 };
  };

  function put() {                                                       // where the words stand
    const h = innerHeight, s = k(), st = R.style; if (work) { putWork(h, s, st); return; }
    if (PC) {
      const oh = +getComputedStyle(R).getPropertyValue('--oh') || 1, w = (innerWidth / s - 68) / 3.2, mid = innerWidth / s - 2 * (w + 34), foot = (15 + 49 + 14) * s;
      if (place === 'answer' && long) { st.setProperty('--fx', `${(19 + w + 18) * s}px`); st.setProperty('--fr', `${19 * s}px`); st.setProperty('--ft', `${140 * s}px`); }
      else { const x = (w + 34) * s; st.setProperty('--fx', `${x}px`); st.setProperty('--fr', `${x}px`); st.setProperty('--ft', `${place === 'think' ? 700 * oh * s : h * .472}px`); }
      st.setProperty('--fb', `${foot}px`); st.setProperty('--fs', s.toFixed(4)); st.setProperty('--fw', `${mid * s}px`);
    } else {
      const dock = $('dock').getBoundingClientRect(), bar = Math.round(h - dock.top + 10), head = $('toDesk').getBoundingClientRect().bottom || 56, d = cl(h * .17, 84, 168);
      st.setProperty('--dock', `${bar}px`); st.setProperty('--fx', '0px'); st.setProperty('--fr', '0px'); st.setProperty('--fb', `${Math.max(bar, 74)}px`); st.setProperty('--fs', Math.max(1, Math.min(1.12, innerWidth / 390)).toFixed(3));
      const word = D.querySelector('#oct .st'), wr = word && word.getClientRects().length ? word.getBoundingClientRect() : null, at = wr && wr.top + scrollY > h * .3 ? (seen = { w: innerWidth, h, top: wr.top + scrollY, bottom: wr.bottom + scrollY }) : seen && seen.w === innerWidth && seen.h === h ? seen : null, under = at ? (place === 'think' ? at.bottom + 8 : at.top - 4) : h * .58;      // the word under the globe, and right below it the words
      if (place === 'answer' && !long && tall() && h - bar - under < 170) long = true;                                       // no room under the globe (a wide, low window): the small core at once
      if (!tall()) { st.setProperty('--fx', `${Math.round(innerWidth * .36)}px`); st.setProperty('--fr', '0px'); }
      st.setProperty('--ft', long && place === 'answer' && tall() ? `${Math.round(head + d * 1.02)}px` : tall() ? `${Math.round(Math.min(under, h - bar - 64))}px` : `${head + 2}px`);
    }
    if (room) { const low = !PC && tall() && place !== 'home' && !(place === 'answer' && long), head = PC ? h * .15 : 60; R.toggleAttribute('data-plain', low); room.space({ top: Math.round(head), full: low, bottom: Math.round(PC ? 120 : 190) }); }
    else R.toggleAttribute('data-plain', !PC && tall() && place !== 'home' && !(place === 'answer' && long));
  }
  function putWork(h, s, st) {                                           // the thing takes the wide place; an answer meanwhile stands under the core (computer) or over the lower half (phone)
    if (PC) { const w = (innerWidth / s - 68) / 3.2, d = Math.min(w * s * .62, h * .27), foot = (15 + 49 + 14) * s, l = (19 + w + 18) * s, t = Math.round(88 * s + d * 1.1); for (const [a, v] of [['--wx', l], ['--wr', 19 * s], ['--wt', 84 * s], ['--wb', foot], ['--wl', 19 * s], ['--ww', w * s], ['--wy', t], ['--fx', 19 * s], ['--fr', innerWidth - (19 + w) * s], ['--ft', t], ['--fb', foot]]) st.setProperty(a, `${Math.round(v)}px`); st.setProperty('--fs', s.toFixed(4)); }
    else { const dock = $('ask').getBoundingClientRect(), bar = Math.round(h - dock.top + 8 - kb); st.setProperty('--dock', `${bar}px`); for (const [a, v] of [['--wx', 0], ['--wr', 0], ['--wt', 0], ['--wb', bar], ['--fx', 8], ['--fr', 8], ['--ft', Math.round((h - kb) * (tall() ? .46 : .2))], ['--fb', bar + 4]]) st.setProperty(a, `${v}px`); st.setProperty('--fs', Math.max(1, Math.min(1.12, innerWidth / 390)).toFixed(3)); }
    R.removeAttribute('data-plain'); if (room) room.space({ top: 60, full: false, bottom: 120 });
  }
  const fits = () => { const s = ans.querySelector('.fa-s') || ans; return s.scrollHeight <= s.clientHeight + 6; };
  function draw() { host.dataset.state = state; const jm = work ? 'answer' : place; host.dataset.mode = jm; R.dataset.jm = jm; if (work) { R.dataset.work = work; R.dataset.say = place === 'home' ? '' : place; } else { delete R.dataset.work; delete R.dataset.say; } put(); R.toggleAttribute('data-long', !work && long && place === 'answer' && (PC || tall())); if (room) { try { room.set(state === 'idle' && place === 'answer' ? 'answer' : WORD[state] || 'idle'); } catch (e) { /* the still */ } } wake(); }
  function wake() { clearTimeout(napT); napT = setTimeout(() => { if (state !== 'idle') { wake(); return; } nap = true; run(); }, 75e3); if (nap) { nap = false; run(); } }
  function run() { if (room) try { if (D.hidden || nap || R.hasAttribute('data-sheet') || work === 'full') room.stop(); else room.start(); } catch (e) { /* its own business */ } }

  /* the iPhone keeps the page's size and slides it when the keyboard opens: the field is lifted by what it covers */
  const keys = () => { const v = W.visualViewport; if (!v) return; const on = v.scale < 1.05 && innerHeight - v.height > 120 && D.activeElement === field; kb = on ? Math.max(0, Math.round(innerHeight - v.height - v.offsetTop)) : 0; R.classList.toggle('kb', on); R.style.setProperty('--kb', kb + 'px'); R.style.setProperty('--vt', (on ? Math.round(v.offsetTop) : 0) + 'px'); put(); };
  if (W.visualViewport) { visualViewport.addEventListener('resize', keys); visualViewport.addEventListener('scroll', keys); } field.addEventListener('focus', () => setTimeout(keys, 60)); field.addEventListener('blur', () => setTimeout(keys, 60));
  addEventListener('resize', () => { put(); pre1(); }); D.addEventListener('visibilitychange', run); for (const e of ['pointerdown', 'keydown', 'scroll']) addEventListener(e, wake, { passive: true });
  addEventListener('scroll', () => { const h = innerHeight; R.style.setProperty('--dim', PC ? 0 : cl(scrollY / (h * .5), 0, 1).toFixed(3)); }, { passive: true });

  /* the first picture stands exactly where the reactor will */
  function pre1() { if (!pre || !pre.isConnected) return; const a = W.JOCT_AT || {}, w = innerWidth, h = innerHeight, d = PC ? Math.min(h * .5456, w * .341) : a.d || Math.min(w * .875, h * .5), y = PC ? h * .4583 : a.y || 180 + d * .42; pre.style.cssText = `width:${d}px;height:${d}px;transform:translate(${w / 2 - d / 2}px,${y - d / 2}px)`; }
  pre1(); setTimeout(pre1, 0); wake();

  const ready = load3d().then((ROOM) => new Promise((ok) => {
    try {
      room = ROOM.mount($('room'), { still: !!(W.OlyMotion && W.OlyMotion.still), onTap, onReady: () => { view.dataset.on = '1'; host.dataset.gl = '1'; if (pre) { pre.classList.add('out'); setTimeout(() => pre.remove(), 600); } ok(true); } });
      if (!room) { ok(false); return; } W.JHOME = W.JHOME || {}; dispatchEvent(new Event('resize')); draw(); setTimeout(() => ok(!!room), 4000);
    } catch (e) { room = null; ok(false); }
  })).catch(() => false);

  return {
    ready, get room() { return room; }, get place() { return place; }, get state() { return state; }, get long() { return long; }, run, put, wake,
    /** idle | listening | thinking | speaking | alert */
    state1(s) { if (s === state) return; state = s; draw(); },
    go(p) { if (p === place) return; place = p; if (p !== 'answer') long = false; if (p !== 'home') scrollTo(0, 0); draw(); ans.dataset.empty = p === 'home' ? '1' : '0'; },
    /** the words grew: still room where they stand? force = it is a long one, seen from its first lines */
    fit(force) { if (work || place !== 'answer' || long || !(force || !fits())) return; long = true; stand.animate && !(W.OlyMotion && W.OlyMotion.still) && stand.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 260, easing: 'ease-out' }); draw(); },
    /** '' | 'scene' (being planned) | 'show' (the thing stands there) | 'full' (it has the whole screen, the reactor rests) */
    work(p) { if (p === work) { if (p) put(); return; } work = p; long = false; if (p) scrollTo(0, 0); draw(); run(); }, get working() { return work; }, spot: () => workAt(innerWidth, innerHeight),
    level(v) { lv = v; if (room) try { room.level(v); } catch (e) { /* the still */ } },
    /** a step of his work lights the core up */
    step(text, page) { dispatchEvent(new CustomEvent('jarvis:step', { detail: { text, page: page || '' } })); },
  };
}
