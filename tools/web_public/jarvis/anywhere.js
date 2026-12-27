/* JARVIS ON EVERY PAGE (owner 2026-12-25). Loaded by renaissance/theme.js after the page is idle. This file = the round button and the sheet
 * (with anywhere.css and renaissance/jarvis-mini.js, the small machine, under 12 KB); on the tap: anywhere-ask.js (what he answers) and
 * anywhere-stage.js (the slice of the command room). No numbers and no network here.
 * window.JARVIS_ANY = { never(path), path, face(el, state), open(), close(), place(), point(), root }
 *   face(el, state): the machine in el, states idle | listen | think | answer | speak | alert. el.jm = what draws it (the small machine or the stage).
 *   point(x, y): tap any number (anywhere-point.js, loaded then); also a finger held on a number. busy = that is on, the button stays away
 *   sel = the words he had marked when he opened it. At rest the button draws nothing.
 *   NEVER: the one list of pages without him (films, full-screen 3D, client pages, his own page). Test: tests/test_jarvis_anywhere.py */
(function () {
  'use strict';
  var W = window, D = document, H = D.documentElement;
  if (W.JARVIS_ANY) return;
  var me = D.currentScript, BASE = new URL('./', (me && me.src) || location.href).href, ROOT = new URL('../', BASE).href;
  var NEVER = [
    /^$/, /^(gate|hub|jarvis)\//,                                                                        // the opening film, the old doors, JARVIS
    /^renaissance\/(|(more|super)\.html|dataroom(\.html|\/.*)|brainview\.html|graph\.html|(intros|preview)\/.*)$/,   // his page, films, full-screen 3D
    /^deepfield\//, /^renaissance\/(hub|observatory|hubs\/giant)\.html$/,                                              // their own ask bar / full-screen 3D (12-25)
    /^agency\/((demos|audit|showcase|factory|portal|f|launch|intake|ads)\/|(reviews\/show|seo\/(report|sample)|kit\/film\/hero|leads\/audit)\.html)/                                   // what a client may see (chrome.js PUBLIC)
  ];
  function clean(p) { return String(p).split(/[?#]/)[0].replace(/index\.html$/, ''); }
  function never(p) { p = clean(p); return NEVER.some(function (r) { return r.test(p); }); }
  var path = location.href.indexOf(ROOT) ? '' : clean(location.href.slice(ROOT.length));
  var A = W.JARVIS_ANY = { never: never, path: path, face: function (el, s) { el.setAttribute('data-s', s); if (el.jm) el.jm.set(s); } };
  var framed = true; try { framed = W.top !== W; } catch (e) { /* another site's frame */ }
  if (framed || never(path)) return;

  function el(tag, cls, text) { var n = D.createElement(tag); if (cls) n.className = cls; if (text) n.textContent = text; return n; }
  function icon(d) { return '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">' + d + '</svg>'; }
  var host = el('div'), root = A.root = host.attachShadow({ mode: 'open' }), css = el('link'), btn = el('button', 'b'), ring = el('i', 'face');
  host.id = 'jarvis-any'; host.setAttribute('data-oc-keep', '');   // chrome.css: shown as drawn on a page that is its own negative
  host.hidden = true;                                              // until the stylesheet is there
  css.rel = 'stylesheet'; css.href = BASE + 'anywhere.css?v=3'; css.onload = function () { host.hidden = false; look(); place(); };
  btn.type = 'button'; btn.setAttribute('aria-label', 'Ask JARVIS about this page'); btn.setAttribute('aria-haspopup', 'dialog');
  btn.appendChild(ring); A.face(ring, 'idle');
  var ms = el('script'), woke = 0;   // the small machine; without it the plain ring of anywhere.css stays
  ms.src = ROOT + 'renaissance/jarvis-mini.js?v=1';
  ms.onload = function () { if (W.JARVIS_MINI) { ring.jm = W.JARVIS_MINI.mount(ring, { size: 56 }); ring.setAttribute('data-m', ''); wake(); } };
  function wake() { var n = Date.now(); if (ring.jm && !host.hidden && !host.hasAttribute('data-away') && n - woke > 12000) { woke = n; ring.jm.wake(); } }
  root.appendChild(css); root.appendChild(btn); H.appendChild(host); D.head.appendChild(ms);

  /* ---- the page's own accent (never a gold one) and its light / dark */
  function look() {
    var cs = getComputedStyle(D.body), names = ['--hs-acc', '--accent', '--ice', '--wc-blue'], i, v, c;
    for (i = 0; i < names.length; i++) {
      v = cs.getPropertyValue(names[i]).trim(); if (!v || !CSS.supports('color', v)) continue;
      ring.style.color = v; c = (getComputedStyle(ring).color.match(/[\d.]+/g) || []).map(Number); ring.style.color = '';
      if (c[0] > c[2] + 40 && c[1] > c[2] + 20) continue;
      host.style.setProperty('--a', v); break;
    }
    host.setAttribute('data-l', H.getAttribute('data-scheme') === 'light' ? '1' : '0');
  }

  /* ---- the place: bottom right, above the tab bar; up to the first free spot when it would cover a control, words, a chart or a map; else away */
  var CTRL = 'a[href],button,input,select,textarea,summary,label,canvas,video,iframe,[onclick],[role=button],[role=tab],[role=switch],[role=slider],[contenteditable=true],[draggable=true],.hub-sheet';
  function wordsIn(n, x, y) {
    for (var c = n.firstChild; c; c = c.nextSibling) {
      if (c.nodeType !== 3 || !c.data.trim()) continue;
      var r = D.createRange(), l, i; r.selectNodeContents(c); l = r.getClientRects();
      for (i = 0; i < l.length; i++) if (l[i].right > x - 4 && l[i].left < x + 60 && l[i].bottom > y - 4 && l[i].top < y + 60) return true;
    }
    return false;
  }
  function text(n, x, y) {   // the words of n itself, and of the small parts in it (a point grid can fall between two lines)
    if (wordsIn(n, x, y)) return true;
    var l = n.getElementsByTagName('*'), i; if (l.length > 40) return false;
    for (i = 0; i < l.length; i++) if (wordsIn(l[i], x, y)) return true;
    return false;
  }
  function under(x, y) {   // 0 free, 1 a control, 2 a sheet or a film of the page's own lies over everything
    var seen = [], i, j, k, l, n, c, r, vw = W.innerWidth, vh = W.innerHeight, hubPage = /\bhub\b/.test(D.body.className);
    for (i = 0; i < 4; i++) for (j = 0; j < 4; j++) {
      l = D.elementsFromPoint(x + 1 + i * 18, y + 1 + j * 18); k = l[0] === host ? 1 : 0; n = l[k];
      if (!n || seen.indexOf(n) >= 0) continue; seen.push(n);
      c = n.closest(CTRL);
      if (c && !n.closest('.hub-stage,#crawl')) {
        r = c.getBoundingClientRect();
        if (c.tagName !== 'A' || r.width < 200 || r.height < 84 || n !== c && /^(svg|path|img)$/i.test(n.tagName) || wordsIn(n, x, y)) return 1;   // a big card that is a link: only its empty edge
      }
      if (!hubPage && text(n, x, y)) return 1;   // 12-26 (Money home): never on a number or on words either
      for (c = n; c && c !== H; c = c.parentElement) {
        if (!/^hub-/.test(c.className) && c.id !== 'crawl' && getComputedStyle(c).position === 'fixed') { r = c.getBoundingClientRect(); if (r.width > vw * .6 && r.height > vh * .3) return 2; }
      }
    }
    return 0;
  }
  var timer = 0, opened = false, cardTop = null, cardH = 0, still = true;
  function away(on) { host.toggleAttribute('data-away', on); btn.tabIndex = on ? -1 : 0; }
  function place() {
    if (opened || A.busy || host.hidden) return;
    still = true; put();
    if (host.hasAttribute('data-away') && /\bhub\b/.test(D.body.className)) soon(still ? 900 : 220);   // a hub: something passed over its place or the card still moves, look again
  }
  function put() {
    var f = D.activeElement, y, s = 1, up = 0, vh = W.innerHeight, cs = getComputedStyle(btn), x = H.clientWidth - parseFloat(cs.right) - 56, y0 = vh - parseFloat(cs.bottom) - 56;
    if (/\b(forge-on|oly-intro-on)\b/.test(H.className) || D.fullscreenElement || (f && f.matches('input,textarea,select,[contenteditable=true]'))) return away(true);
    D.querySelectorAll('.tabbar').forEach(function (t) {
      var r = t.getBoundingClientRect(); if (r.height && r.top > vh * .7 && r.top < vh && r.right > x) up = Math.max(up, y0 + 64 - r.top);
    });
    /* a data hub: above its card, short or tall, More open or shut (the card may still be on its way in, so its box counts, not what lies under a point) */
    var hub = /\bhub\b/.test(D.body.className), card = hub && D.querySelector('.hub-sheet .hub-card');
    if (card && !(W.HUB && W.HUB.ready) && performance.now() < 15000) return away(true);   // not before the card has its place
    if (card) {
      var q = card.getBoundingClientRect(), qt = Math.round(q.top);
      if (qt !== cardTop && q.right > x - 4) { cardTop = qt; still = false; return away(true); }   // still growing or shrinking: wait until it stands still
      if (q.height && q.right > x - 4 && q.top < y0 + 64) up = Math.max(up, y0 + 68 - q.top);
    }
    for (y = up; y < vh * (hub ? .8 : .42); y += 8) { s = under(x, y0 - y); if (s !== 1) break; }
    if (hub) btn.style.transition = 'opacity .2s';   // it appears in its place, it never slides over the card
    if (!s) host.style.setProperty('--y', -y + 'px');
    away(!!s); wake();
  }
  if (/\bhub\b/.test(D.body ? D.body.className : '')) { away(true); soon(220); }   // a hub: never seen before it has its place
  A.place = place;
  A.card = function (c) {   // hubs.js says it the moment a hub's card changes size: out of the way at once, back when it stands still
    var h = Math.round(c.getBoundingClientRect().height); if (opened || host.hidden || Math.abs(h - cardH) < 3) return;   // a changed word is not a growing card
    cardH = h;
    if (c.getBoundingClientRect().right > W.innerWidth - 76) away(true);
    soon(280);
  };
  function soon(ms) { clearTimeout(timer); timer = setTimeout(place, ms || 180); }
  W.addEventListener('scroll', function (e) { if (e.target === D && !opened) { away(true); soon(); } }, { passive: true, capture: true });   // nothing is ever covered while the page moves
  W.addEventListener('resize', function () { soon(); });
  D.addEventListener('click', function (e) { if (!opened && e.target.closest && e.target.closest('.hub-more')) away(true); soon(450); }, true);   // a hub's card is about to grow or shrink
  D.addEventListener('focusin', function () { soon(60); }); D.addEventListener('focusout', function () { soon(300); });
  D.addEventListener('fullscreenchange', function () { soon(60); });
  if (W.ResizeObserver) new ResizeObserver(function () { soon(); }).observe(D.body);
  new MutationObserver(function () { look(); soon(120); }).observe(H, { attributes: true, attributeFilter: ['class', 'data-scheme'] });

  /* ---- the sheet */
  var ui = null, mind = null, y1 = 0, was = false;
  function brain() {
    if (!mind) mind = import(BASE + 'anywhere-ask.js?v=10').then(function (m) { return m.start(A, ui, { base: BASE, root: ROOT }); });
    return mind.catch(function () { mind = null; ui.a.textContent = 'I could not load. Check the signal and try again.'; ui.box.hidden = false; return null; });
  }
  /* the slice of the room; until it is there (or if it never comes) the words work without it */
  function stage() {
    import(BASE + 'anywhere-stage.js?v=1').then(function (m) {
      if (ui.face.jm) return; ui.face.jm = m.createStage(ui.face, { root: ROOT, calm: W.matchMedia('(prefers-reduced-motion: reduce)').matches });
      A.face(ui.face, ui.face.getAttribute('data-s')); if (opened) ui.face.jm.open();
    }).catch(function () { /* the plain dark header stays */ });
  }
  function build() {
    var s = el('div', 'w');
    s.innerHTML = '<div class="v"></div><section class="s" role="dialog" aria-modal="true" aria-labelledby="t" tabindex="-1">'
      + '<div class="st face"></div><i class="g"></i><header><div><h2 id="t">JARVIS</h2><span class="p"></span></div>'
      + '<a class="x o" aria-label="Open the JARVIS page">' + icon('<path d="M14 5h5v5M19 5l-7 7M10 19H5v-5M5 19l5-5"/>') + '</a>'
      + '<button class="x" type="button" aria-label="Close">' + icon('<path d="m6 6 12 12M18 6 6 18"/>') + '</button></header>'
      + '<div class="m"><p class="n" role="status"></p><div class="r" hidden><p class="q"></p><p class="a" aria-live="polite"></p><p class="f"></p><p class="l"></p></div><div class="c"></div></div>'
      + '<form><input type="text" aria-label="Ask JARVIS" placeholder="Ask anything" autocomplete="off" enterkeyhint="send" maxlength="300">'
      + '<button class="mic" type="button" aria-label="Talk to JARVIS" aria-pressed="false">' + icon('<rect x="9" y="3" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>') + '</button></form></section>';
    root.appendChild(s);
    var $ = function (q) { return s.querySelector(q); };
    ui = { w: s, s: $('.s'), face: $('.face'), page: $('.p'), note: $('.n'), box: $('.r'), q: $('.q'), a: $('.a'), from: $('.f'), links: $('.l'), chips: $('.c'), form: $('form'), input: $('input'), mic: $('.mic'), more: $('.o') };
    ui.more.href = ROOT + 'renaissance/more.html'; A.face(ui.face, 'idle');
    $('.v').addEventListener('click', close); $('button.x').addEventListener('click', close);
    stage();
    ui.form.addEventListener('submit', function (e) { e.preventDefault(); var q = ui.input.value.trim(); if (q) { ui.input.value = ''; brain().then(function (m) { if (m) m.ask(q); }); } });
    ui.mic.addEventListener('click', function () { brain().then(function (m) { if (m) m.mic(); }); });
  }
  /* the iPhone keyboard: the sheet stands on top of it */
  var vv = W.visualViewport;
  function fit() {
    if (!opened || !vv) return;
    var k = Math.max(0, W.innerHeight - vv.height - vv.offsetTop);
    ui.w.style.setProperty('--k', -k + 'px'); ui.w.style.setProperty('--h', vv.height + 'px'); ui.w.toggleAttribute('data-k', k > 80);
  }
  if (vv) { vv.addEventListener('resize', fit); vv.addEventListener('scroll', fit); }
  function open() {
    if (opened) return;
    if (!ui) build();
    A.sel = String(W.getSelection()); opened = true; y1 = W.scrollY; was = D.body.inert; D.body.inert = true;
    fit(); ui.w.offsetWidth; host.setAttribute('data-open', ''); ui.s.focus({ preventScroll: true });
    if (ui.face.jm) ui.face.jm.open();
    brain().then(function (m) { if (m && opened) m.opened(); });
  }
  function close() {
    if (!opened) return;
    opened = false; D.body.inert = was; host.removeAttribute('data-open'); woke = 0;
    if (ui.face.jm) setTimeout(function () { if (!opened) ui.face.jm.close(); }, 320);   // after the sheet is down: the GPU is given back
    if (mind) mind.then(function (m) { if (m) m.closed(); }, function () { /* never loaded */ });
    if (W.scrollY !== y1) W.scrollTo({ top: y1, behavior: 'instant' });
    place(); btn.focus({ preventScroll: true });
  }
  A.open = open; A.close = close;
  /* ---- tap a number, anywhere: a finger held on one (not on a control: those have their own hold), or "Tap a number" in the sheet */
  var pt = null, held = 0;
  A.point = function (x, y) {
    if (!pt) pt = import(BASE + 'anywhere-point.js?v=1').then(function (m) { return m.start(A, { root: ROOT, sheet: function () { if (!ui) build(); return brain(); } }); });
    return pt.then(function (p) { return x == null ? p.on() : p.at(x, y); }, function () { pt = null; });
  };
  if (!/planner|terminal|replay|trainer|^kalshi\/$/.test(path)) D.addEventListener('touchstart', function (e) {
    var t = e.touches[0], n = e.target, txt = n.textContent || '', c, off; clearTimeout(held);
    if (A.busy || opened || e.touches[1] || txt.length > 300 || !/\d/.test(txt) || (c = n.closest(CTRL)) && (!/^(A|BUTTON|SUMMARY)$/.test(c.tagName) || c.offsetWidth < 200 || c.offsetHeight < 60)) return;
    n.style.webkitUserSelect = n.style.userSelect = 'none'; if (c) c.style.webkitTouchCallout = 'none';
    held = setTimeout(function () { off(); A.point(t.clientX, t.clientY); }, 430);
    off = function (m) { if (m && m.type === 'touchmove' && Math.hypot(m.touches[0].clientX - t.clientX, m.touches[0].clientY - t.clientY) < 9) return; clearTimeout(held); n.style.webkitUserSelect = n.style.userSelect = ''; ['touchmove', 'touchend', 'touchcancel'].forEach(function (k) { W.removeEventListener(k, off, true); }); };
    ['touchmove', 'touchend', 'touchcancel'].forEach(function (k) { W.addEventListener(k, off, { passive: true, capture: true }); });
  }, { passive: true });
  btn.addEventListener('pointerdown', function () { if (!ui) build(); brain(); }, { passive: true });   // he answers sooner: loading starts with the finger
  btn.addEventListener('click', open);
  W.addEventListener('keydown', function (e) { if (opened && e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); close(); } }, true);
})();
