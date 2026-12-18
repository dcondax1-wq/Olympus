/* THE APP-OPEN INTRO (owner 12-18 14:12 ET: "I'm gonna give you the song to have with it slowly fading in, anywhere in intros don't
   have the [skip words] showing, have a thing if I tap 3 times then it skips with no message on the screen showing. Also the sizing is
   wrong ... don't have any of my accounts through it, it just be data or design ... faded in and out sounding cool with the intro when
   I first click the app all the way through the end of the animations. Add more effects/ animation, pops to it").
   Owner 12-18 ~15:10 ET: "The intro doesn't come up after on my Home Screen whichever version I have fix it ASAP".
   One file for BOTH Homes (home.html and the classic today.html: <div id="forge"> + this script right after it, parser-blocking).

   ONE FILM, assets/olympus-intro.mp4 (36.5 s, tools/films/reel2.py): his opening film (intro 3 'Neural Cascade', 6.5 s), then the reel:
   the JARVIS reactor, the NQ signal ring, price levels as towers, order flow, price terrain, NQ yesterday as one line of light and the
   OLYMPUS core; cut and popped on the beat of his song. Data and design only: no account, no balance, no name of an account.
   1080 x 2348 = his iPhone 16 Pro's own shape (402 x 874), so it fills the screen with nothing cut.
   HIS SONG (assets/olympus-song.m4a, 40 s) plays over it IN STEP: the film's clock is the song's clock. An iPhone lets a page make sound
   only after a touch, so the song fades in (2.2 s) from his first touch anywhere, at the film's moment; where the phone allows sound at
   once (Android home-screen app, a desktop he clicked before) it fades in from the first frame. It fades out by itself after the last
   picture (baked into the file) or in 0.9 s when he skips. Web Audio (the only way an iPhone lets a page fade a sound). On an iPhone
   NOTHING about sound is made before his first touch (no AudioContext, no audioSession), so nothing can get in the way of the film
   starting by itself; the song file is only downloaded ahead.
   NOTHING IS WRITTEN ON IT: three quick taps skip it (each within 0.45 s, all within 1 s), with no message; Escape on a keyboard.

   WHEN IT PLAYS = EVERY TIME HE OPENS THE APP (12-18 fix; was "once per launch" by sessionStorage + "again after 30 min away", and an
   iPhone usually RESUMES a Home Screen app instead of reloading it, or restores it with its old session, so he saw no intro):
   - the page comes back on screen after 1+ s away (Home Screen icon, app switcher, screen unlocked), or it was cut short by
     the app going away: it plays again;
   - a page load that is an app start: no referrer / another site / an old start page that forwards here (jarvis/, the site root,
     hub/, atlas/), a start the other pages send here (sessionStorage 'ren.launch', set by fullscreen.js and olympus/a11y.js when they
     open Home for a fresh launch or after 10+ min away), or iOS reopening this page after it was put away on Home (localStorage
     'ren.forge.st' says it was hidden, not left, 1+ s ago);
   - NOT when he moves inside the app (Trading -> Home: a referrer from this site, the last thing Home did was leave), and not on a
     back/forward, or a reload inside a minute.
   The phone keeps one saved copy of the film, the song and the stand-in (Cache API 'le-film-v1', read as blob: URLs; the film is saved
   after a network play, also a skipped one, never while it plays; the worker leaves these files alone): the next open starts at once.
   Video refused (Low Power Mode): the opening film as an animated image (7 s); his first touch then starts the real film where the image
   is (a touch may start a video in Low Power Mode). Slow line and no saved copy: 6 s to start, else Home. Never with Reduce Motion,
   inside a frame or under automation; ?intro=1 plays it now, ?intro=0 never, ?reel=0 = the opening film only. Hard stop 1.5 s after the
   film's end. Guard: tests/test_open_film.py. */
(function () {
  var d = document, H = d.documentElement, el = d.getElementById('forge'), q = location.search, W = window;
  if (!el) return;
  var FILM = 'assets/olympus-intro.mp4?v=1', ANIM = 'assets/olympus-cascade-anim.webp?v=2', SONG = 'assets/olympus-song.m4a?v=1', BOX = 'le-film-v1';
  var OLD = ['assets/olympus-cascade.mp4?v=1', 'assets/olympus-cascade.mp4?v=2', 'assets/olympus-cascade-anim.webp?v=1', 'assets/olympus-reel.mp4?v=1', 'assets/olympus-reel.mp4?v=2'];
  var FILM_END = 6.52, END_S = 36.5, ANIM_S = 7, FADE_IN = 2.2, FADE_SKIP = 0.9, WAIT_MS = 6000, IMG_WAIT_MS = 6000, BACK_MS = 1000;
  var ST = 'ren.forge.st';
  var force = /[?&]intro=1(&|$)/.test(q), noReel = /[?&]reel=0(&|$)/.test(q);
  var IOS = false;
  try { IOS = /iPhone|iPad|iPod/.test(navigator.userAgent || '') || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1); } catch (e) {}
  var v = el.querySelector('video'), img = el.querySelector('img'), done = true, timers = [], urls = [], net = false;
  var clock = null, A = null, songAB = null, songGet = false, taps = [], refused = false, hiddenAt = 0, leaving = false;
  try {
    if (/[?&]intro=0(&|$)/.test(q) || W.top !== W) return;
    if (W.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    if (navigator.webdriver && !force) return;
  } catch (e) { return; }
  function abs(u) { try { return new URL(u, location.href).href; } catch (e) { return u; } }
  function later(f, ms) { timers.push(setTimeout(f, ms)); }
  function stopTimers() { for (var i = 0; i < timers.length; i++) clearTimeout(timers[i]); timers = []; }
  function note(s) { try { localStorage.setItem(ST, JSON.stringify({ s: s, t: Date.now() })); } catch (e) {} }
  function kept(u) {                 /* the phone's saved copy -> a blob: URL (null = none) */
    try {
      if (!W.caches || !W.URL || !URL.createObjectURL) return Promise.resolve(null);
      return caches.open(BOX).then(function (c) { return c.match(abs(u)); }).then(function (r) {
        return r && r.ok ? r.blob().then(function (b) { if (!b || !b.size) return null; var x = URL.createObjectURL(b); urls.push(x); return x; }) : null;
      }).catch(function () { return null; });
    } catch (e) { return Promise.resolve(null); }
  }
  function keep(u) {                 /* save one full copy for the next open (a plain GET, after the cover is gone) */
    try {
      if (!W.caches) return;
      caches.open(BOX).then(function (c) {
        for (var i = 0; i < OLD.length; i++) c['delete'](abs(OLD[i]));       /* the files this one replaced */
        return c.match(abs(u)).then(function (r) { return r || c.add(abs(u)); });
      }).catch(function () {});
    } catch (e) {}
  }
  /* ---- the song (Web Audio: decoded once, started at the film's moment, faded with a gain) */
  function now() { try { return clock ? clock() : null; } catch (e) { return null; } }
  function au(touch) {               /* the sound engine; on an iPhone only from his first touch */
    if (A) return A;
    if (IOS && !touch) return null;
    A = { ctx: null, buf: null, src: null, g: null, t0: 0, off: 0, decoding: false };
    var AC = W.AudioContext || W.webkitAudioContext;
    if (!AC) return A;
    try { if (navigator.audioSession) navigator.audioSession.type = 'playback'; } catch (e) {}   /* the silent switch treats it like a video's sound */
    try { A.ctx = new AC(); A.out = A.ctx.createGain(); A.out.connect(A.ctx.destination); } catch (e) { A.ctx = null; }
    return A;
  }
  function songBytes() {             /* the saved copy, else the network (then saved: it is small) */
    var u = abs(SONG);
    function net2() {
      return fetch(SONG).then(function (r) {
        if (!r.ok) throw new Error('song ' + r.status);
        try { var c2 = r.clone(); if (W.caches) caches.open(BOX).then(function (c) { return c.put(u, c2); }).catch(function () {}); } catch (e) {}
        return r.arrayBuffer();
      });
    }
    try {
      if (!W.caches) return net2();
      return caches.open(BOX).then(function (c) { return c.match(u); }).then(function (r) { return r && r.ok ? r.arrayBuffer() : net2(); }, net2);
    } catch (e) { return net2(); }
  }
  function getSong() {               /* download (or read) the song once, ahead of any touch */
    if (songGet) return;
    songGet = true;
    songBytes().then(function (ab) { songAB = ab; decode(); }, function () { songGet = false; });
  }
  function decode() {                /* decode it once there is a sound engine */
    var a = A;
    if (!a || !a.ctx || a.buf || a.decoding || !songAB) return;
    a.decoding = true;
    var ab = songAB; songAB = null;
    try {
      new Promise(function (ok, no) { a.ctx.decodeAudioData(ab, ok, no); }).then(function (buf) { a.buf = buf; a.decoding = false; go(); },
        function () { a.decoding = false; songGet = false; });
    } catch (e) { a.decoding = false; songGet = false; }
  }
  function voice(t, fade) {          /* one playing copy of the song from t s, its gain rising to 1 in `fade` s */
    var a = A, c = a.ctx, s = c.createBufferSource(), g = c.createGain(), n = c.currentTime;
    s.buffer = a.buf; s.connect(g); g.connect(a.out);
    g.gain.setValueAtTime(0, n); g.gain.linearRampToValueAtTime(1, n + fade);
    s.start(n, Math.max(0, t));
    a.src = s; a.g = g; a.t0 = n; a.off = Math.max(0, t);
  }
  function go() {                    /* start the song when it is decoded, the phone allows sound and the film runs */
    var a = A;
    if (!a || !a.ctx || !a.buf || a.src || done || a.ctx.state !== 'running') return;
    var t = now();
    if (t === null || t > a.buf.duration - 1) return;
    try { voice(t, FADE_IN); } catch (e) {}
  }
  function sync() {                  /* the picture stalled or jumped: cross-fade the song to the film's moment */
    var a = A;
    if (!a || !a.src || done) return;
    var t = now();
    if (t === null || t > a.buf.duration - 1) return;
    var at = a.off + (a.ctx.currentTime - a.t0);
    if (Math.abs(at - t) < 0.25) return;
    hush(0.12); try { voice(t, 0.15); } catch (e) {}
  }
  function hush(fade) {              /* the song out in `fade` s */
    var a = A;
    if (!a || !a.src) return;
    var s = a.src, g = a.g, n = a.ctx.currentTime;
    a.src = null;
    try { g.gain.cancelScheduledValues(n); g.gain.setValueAtTime(g.gain.value, n); g.gain.linearRampToValueAtTime(0, n + fade); s.stop(n + fade + 0.05); }
    catch (e) { try { s.stop(); } catch (e2) {} }
  }
  function unlock() {                /* a touch: the phone may make sound now (resume() must run inside the touch's own handler) */
    if (done) return;
    if (refused && el.classList.contains('fb')) {        /* Low Power Mode: a touch may start the real film, where the image is */
      refused = false;
      try {
        var t0 = now() || 0;
        if (t0 > 0.3 && t0 < FILM_END - 0.3) v.currentTime = t0;
        var pv = v.play(); if (pv && pv.catch) pv.catch(function () {});
      } catch (e) {}
    }
    var a = au(true);
    if (!a || !a.ctx) return;
    try { if (a.ctx.state !== 'running') { var p = a.ctx.resume(); if (p && p.then) p.then(go, function () {}); } } catch (e) {}
    decode(); getSong(); go();
  }
  function tap() {                   /* three quick taps = skip; nothing on screen says so */
    if (done) return;
    var n = Date.now();
    if (taps.length && n - taps[taps.length - 1] > 450) taps = [];
    taps = taps.filter(function (x) { return n - x < 1000; });
    taps.push(n);
    if (taps.length >= 3) { taps = []; hush(FADE_SKIP); end(); }
  }
  /* ---- the film */
  function unload() {
    v.onplaying = v.onended = v.onerror = v.ontimeupdate = null;
    try { v.pause(); v.removeAttribute('src'); v.load(); } catch (e) {}
  }
  function end() {
    if (done) return;
    var t = now();
    if (t === null || t < END_S - 1) hush(1.6);   /* cut short (or the stand-in / ?reel=0 ended): fade the song; at the real end it fades by itself */
    done = true; refused = false; stopTimers(); clock = null; el.classList.add('out');
    setTimeout(function () {
      if (!done) return;                            /* it was started again meanwhile */
      unload();
      if (net) { net = false; keep(FILM); }        /* played from the network (to the end, skipped or cut short): save one full copy now */
      if (img) { img.onload = img.onerror = null; img.removeAttribute('src'); }
      for (var i = 0; i < urls.length; i++) { try { URL.revokeObjectURL(urls[i]); } catch (e) {} }
      urls = []; el.hidden = true; el.classList.remove('out', 'fb'); el.setAttribute('aria-hidden', 'true'); H.classList.remove('forge-on');
    }, 460);
  }
  function fallback(why) {           /* the video will not play by itself here: the opening film as an animated image */
    if (done || el.classList.contains('fb')) return;
    stopTimers();
    if (why === 'refused') refused = true; else { unload(); net = false; }   /* refused: keep the film loaded, a touch can start it */
    if (!img) { end(); return; }
    el.classList.add('fb');
    later(end, IMG_WAIT_MS);         /* the copy did not show in time: give Home back */
    kept(ANIM).then(function (x) {
      if (done) return;
      img.onload = function () {
        if (done || !el.classList.contains('fb')) return;
        stopTimers();
        var t0 = Date.now(); clock = function () { return (Date.now() - t0) / 1000; };
        go(); later(end, ANIM_S * 1000 + 300);
        if (!x) keep(ANIM);
      };
      img.onerror = function () { if (el.classList.contains('fb')) end(); };
      img.src = x || ANIM;
    });
  }
  function play() {
    if (!done) return;
    done = false; stopTimers(); clock = null; taps = []; refused = false; net = false;
    el.classList.remove('out', 'fb'); el.hidden = false; el.setAttribute('aria-hidden', 'false'); H.classList.add('forge-on');
    var a = au(false);               /* not on an iPhone: may already be allowed to sound (decoded as soon as it is here) */
    getSong(); decode();
    try { if (a && a.ctx && a.ctx.state !== 'running') { var p0 = a.ctx.resume(); if (p0 && p0.then) p0.then(go, function () {}); } } catch (e) {}
    var started = false, srcs = [], n = 0;
    later(function () { if (!started && n <= 1 && !el.classList.contains('fb')) end(); }, WAIT_MS);   /* slow line: Home now (end() saves the film for next time) */
    function load(i) {               /* try srcs[i]; the saved copy first, then the network file (twice: a phone waking up can refuse once) */
      var k = ++n;
      function fail(e) {
        if (k !== n || started || done) return;
        if (e && e.name === 'NotAllowedError') { fallback('refused'); return; }   /* Low Power Mode: the image, a touch starts the film */
        if (i + 1 < srcs.length) load(i + 1); else fallback('error');
      }
      net = srcs[i] === FILM;
      v.onerror = function () { fail(null); };
      v.src = srcs[i];
      if (i > 0) later(function () { if (k === n && !started && !el.classList.contains('fb')) end(); }, WAIT_MS);
      if (!net) later(function () { if (k === n && !started && !done && !el.classList.contains('fb')) load(i + 1); }, 2500);   /* the saved copy did not start */
      try { var p = v.play(); if (p && p.catch) p.catch(fail); } catch (e) { fail(e); }
    }
    kept(FILM).then(function (x) {
      if (done) return;
      srcs = x ? [x, FILM, FILM] : [FILM, FILM];
      v.onplaying = function () {
        if (started || done) return;
        started = true; stopTimers(); refused = false;
        el.classList.remove('fb');
        clock = function () { return v.currentTime || 0; };
        go(); later(end, ((noReel ? FILM_END : END_S) + 1.5 - (v.currentTime || 0)) * 1000);
      };
      v.ontimeupdate = function () { if (noReel && v.currentTime >= FILM_END) end(); else sync(); };
      v.onended = end;
      load(0);
    });
  }
  /* ---- when: every app open (see the top) */
  function launch() {
    if (force) return true;
    var s = null;
    try { if (sessionStorage.getItem('ren.launch')) { sessionStorage.removeItem('ren.launch'); return true; } } catch (e) {}
    try { s = JSON.parse(localStorage.getItem(ST) || 'null'); } catch (e) { s = null; }
    var nav = '';
    try { var ne = performance.getEntriesByType('navigation')[0]; nav = ne ? ne.type : ''; } catch (e) {}
    var away = s && s.t ? Date.now() - s.t : Infinity;
    if (s && s.s === 'hidden' && away >= BACK_MS) return true;          /* iOS reopened this page after it was put away */
    if (nav === 'back_forward' || (nav === 'reload' && away < 60e3)) return false;   /* back inside the app / a quick reload */
    var own = false;                 /* came from a page of this app (an old start page that only forwards a person here does not count) */
    try {
      var r = new URL(d.referrer || '');
      own = r.origin === location.origin && !/^\/(?:index\.html)?$/.test(r.pathname) && !/\/(?:jarvis|hub|atlas)\//.test(r.pathname);
    } catch (e) { own = false; }
    return !own;                     /* no referrer / another site / an old start page = the app was just opened */
  }
  el.addEventListener('touchend', unlock, { passive: true });
  el.addEventListener('click', unlock);
  if (W.PointerEvent) el.addEventListener('pointerup', function () { unlock(); tap(); });
  else el.addEventListener('click', tap);
  d.addEventListener('keydown', function (e) {
    if (done) return;
    if (e.key === 'Escape') { hush(FADE_SKIP); end(); } else unlock();
  });
  var cut = false;                   /* the intro was cut short by the app going away */
  W.addEventListener('pagehide', function () { leaving = true; note('left'); });
  W.addEventListener('pageshow', function (e) { if (e.persisted) { leaving = false; hiddenAt = 0; cut = false; note('shown'); } });   /* back from the page cache: moved inside the app */
  d.addEventListener('visibilitychange', function () {
    if (d.hidden) {
      if (!leaving) { hiddenAt = Date.now(); note('hidden'); }
      if (!done) { cut = true; hush(0.05); end(); }
      return;
    }
    if (leaving) return;
    var back = cut || (hiddenAt && Date.now() - hiddenAt >= BACK_MS);
    cut = false; hiddenAt = 0; note('shown');
    if (back) play();                /* the app opened again (Home Screen icon, app switcher, unlocked), or the intro was cut: again */
  });
  var go1 = launch();
  note('shown');
  if (go1) play();
})();
