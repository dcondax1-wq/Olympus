/* THE APP-OPEN INTRO (owner 12-18 14:12 ET: "I'm gonna give you the song to have with it slowly fading in, anywhere in intros don't
   have the [skip words] showing, have a thing if I tap 3 times then it skips with no message on the screen showing. Also the sizing is
   wrong ... don't have any of my accounts through it, it just be data or design ... faded in and out sounding cool with the intro when
   I first click the app all the way through the end of the animations. Add more effects/ animation, pops to it").
   Owner 12-18 ~15:10 ET: "The intro doesn't come up after on my Home Screen whichever version I have fix it ASAP".
   Owner 12-18 ~16:00 ET: "I don't hear the sound".
   One file for BOTH Homes (home.html and the classic today.html: <div id="forge"> + this script right after it, parser-blocking).

   ONE FILM WITH HIS SONG IN IT, 'SIXTEEN MILLION' (owner 12-27 ~00:00 ET, his pick of five: "go with 1, the 16 million, and make sure the
   mountain looks as real as possible. All the quality is to its maximum tier for both my computer, my MacBook, and my phone. I want all the
   spacing perfect"): one grain of ice splits 24 times, 16.7 million grains pour down as a river and land as the mountain, first light runs
   down it, the wind takes snow off the top. 10.2 s, 60 fps, nothing written on it. Before: 'Ascent' (12-24, pink, 21.9 s).
   TWO SHAPES, each drawn for itself: tall 1206 x 2622 = his iPhone 16 Pro's own pixels (phone, upright iPad), wide 16:10 (Mac, PC, iPad on
   its side). Each as HEVC 10 bit (no steps in the dark; Apple and most new screens) and H.264 (every other browser and the way back).
   THE SONG IS THE FILM'S OWN SOUND TRACK (11.72 to 21.92 s of his song: the turn at 5.2 s is the landing, the answer at 7.8 s the first light; it ends with the last picture):
   one file = one clock, and an iPhone plays a video's sound even on silent (the old Web Audio song was muted by the silent switch and
   needed its own touch). The rules an iPhone sets: a page's video may start by itself only without sound, and a touch lets it sound.
   So: the film starts silent by itself; his first touch anywhere turns its sound on where the film is (no restart); a touch on Home
   when no intro is on readies the player too. From then on, every intro on this open page starts WITH the song by itself (the soft
   3 s fade-in is in the file). Where a page may set the volume (not an iPhone) the song also rises over 2.2 s after a touch and fades
   out in 0.9 s on a skip; on an iPhone it comes in and stops at once. Where the phone allows sound at once (an installed app on
   Android, a computer) it plays with the song from the first frame.
   NOTHING IS WRITTEN ON IT: three quick taps skip it (each within 0.45 s, all within 1 s), with no message; Escape on a keyboard.

   WHEN IT PLAYS = ONCE PER APP OPEN (owner 12-27 ~00:35 ET: "if I go back, I don't want the intro to play. The intro should only play
   when for the first time I open the app ... After I click on something once, it shouldn't pop up again until I close the app and go
   back in"; before: again after 1+ s away, so a look at another app replayed it):
   - the page comes back on screen after 10+ min away (AWAY_MS, the same rule as fullscreen.js: that is a new open, every film may play
     once more), or the app went away in the film's first 3 s;
   - a page load that is an app start: no referrer / another site / an old start page that forwards here (jarvis/, the site root,
     hub/, atlas/), a start the other pages send here (sessionStorage 'ren.launch', set by fullscreen.js and olympus/a11y.js when they
     open Home for a fresh launch or after 10+ min away), or iOS reopening this page after it was put away on Home (localStorage
     'ren.forge.st' says it was hidden, not left, 1+ s ago);
   - NOT when he moves inside the app: every page notes the moment it is left (once.js, sessionStorage 'oly.move'), so a page that keeps
     its address to itself (no referrer) or an old folder (jarvis/, hub/) is no app open; and not on a back/forward or a reload.
   The phone keeps one saved copy of the film and the stand-in (Cache API 'le-film-v1', read as blob: URLs; the film is saved after a
   network play, also a skipped one, never while it plays; the worker leaves these files alone): the next open starts at once.
   Video refused (Low Power Mode): the film's last 5.6 s (the river, the landing and the summit) as an animated image; his first touch then starts the real film, with its
   sound, where the image is (a touch may start a video in Low Power Mode). Slow line and no saved copy: 6 s to start, else Home.
   THE NAME (12-27, owner: "make the intro better so it shows like Olympus's name"): from second 5.8 a storm of crystals builds OLYMPUS behind
   the summit, the sunrise lights it, the wind takes it by second 10.0 (scene code: research/design/intro-1227-name/).
   FILM -> PAGE (12-27): Home's top picture IS the film's last picture (number 611), same size, same place on every screen (home-a.css
   counts the same 'cover' the film uses), and the wind goes on blowing in its loop. The cover melts away over it, nothing jumps.
   NO LIGHT EDGES (owner 12-18 PM: "glitchy sometimes with white bars on the top or bottom"): while it plays the page behind is black, the
   cover reaches past the screen's edges, the light-mode strip under the clock stays off (theme.js) and the phone's bar colour is black;
   the film fills every phone (no letterbox). Never with Reduce Motion, inside a frame or under automation; ?intro=1 plays it now, ?intro=0 never, ?reel=0 = the opening film
   only. Hard stop 1.5 s after the pictures end (the song's tail 1 s after its end). Guard: tests/test_open_film.py. */
(function () {
  var d = document, H = d.documentElement, el = d.getElementById('forge'), q = location.search, W = window;
  if (!el) return;
  var WIDE = false; try { WIDE = !!(W.matchMedia && matchMedia('(min-aspect-ratio: 1/1)').matches); } catch (e) {}   /* the same line as the page's own css */
  var STD = WIDE ? 'assets/olympus-intro-wide.mp4?v=2' : 'assets/olympus-intro.mp4?v=9', TEN = WIDE ? 'assets/olympus-intro-wide-hevc.mp4?v=2' : 'assets/olympus-intro-hevc.mp4?v=2';
  var FILM = STD, ANIM = WIDE ? 'assets/olympus-cascade-anim-wide.webp?v=2' : 'assets/olympus-cascade-anim.webp?v=6', BOX = 'le-film-v1';
  var OLD = ['assets/olympus-cascade.mp4?v=1', 'assets/olympus-cascade.mp4?v=2', 'assets/olympus-cascade-anim.webp?v=1', 'assets/olympus-reel.mp4?v=1',
    'assets/olympus-reel.mp4?v=2', 'assets/olympus-intro.mp4?v=1', 'assets/olympus-intro.mp4?v=2', 'assets/olympus-intro.mp4?v=3', 'assets/olympus-intro.mp4?v=4',
    'assets/olympus-intro.mp4?v=5', 'assets/olympus-intro.mp4?v=6', 'assets/olympus-intro.mp4?v=7', 'assets/olympus-intro-hdr.mp4?v=1', 'assets/olympus-cascade-anim.webp?v=2',
    'assets/olympus-cascade-anim.webp?v=3', 'assets/olympus-cascade-anim.webp?v=4', 'assets/olympus-song.m4a?v=1', 'assets/olympus-intro.mp4?v=8', 'assets/olympus-intro-hevc.mp4?v=1',
    'assets/olympus-intro-wide.mp4?v=1', 'assets/olympus-intro-wide-hevc.mp4?v=1', 'assets/olympus-cascade-anim.webp?v=5', 'assets/olympus-cascade-anim-wide.webp?v=1'];   /* saved copies these files replaced */
  var FILM_END = 6.52, END_S = 10.1, SONG_S = 10.2, ANIM_S = 5.6, ANIM_AT = 4.6, FADE_IN = 2.2, FADE_OUT = 0.9, WAIT_MS = 6000, IMG_WAIT_MS = 6000, AWAY_MS = 10 * 60 * 1000, CUT_S = 3, MOVE_MS = 20000;
  var ST = 'ren.forge.st';
  var force = /[?&]intro=1(&|$)/.test(q), noReel = /[?&]reel=0(&|$)/.test(q);
  var IOS = false, VOL = false;
  try { IOS = /iPhone|iPad|iPod/.test(navigator.userAgent || '') || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1); } catch (e) {}
  try { var t1 = d.createElement('audio'); t1.volume = 0.5; VOL = Math.abs(t1.volume - 0.5) < 0.01; } catch (e) {}   /* an iPhone: volume always 1 */
  var v = el.querySelector('video'), img = el.querySelector('img'), done = true, tail = false, gen = 0, timers = [], urls = [], net = false;
  var clock = null, taps = [], refused = false, hiddenAt = 0, leaving = false, ramp = 0;
  var soundOK = !IOS;                /* may the next intro start with sound? (an iPhone: only after a touch on this page) */
  var heard = false;                 /* this player has made sound on this page (so it is ready: no need to ready it again) */
  try {
    if (/[?&]intro=0(&|$)/.test(q) || W.top !== W) return;
    if (W.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    if (navigator.webdriver && !force) return;
  } catch (e) { return; }
  if (!v) return;
  try {                              /* a browser that plays 10-bit HEVC: that copy (no steps in the dark sky); every other one, and any trouble: H.264 */
    if (v.canPlayType('video/mp4; codecs="hvc1.2.4.L' + (WIDE ? '153' : '150') + '.B0"')) FILM = TEN;
  } catch (e) {}
  function abs(u) { try { return new URL(u, location.href).href; } catch (e) { return u; } }
  function bars() { try { if (W.OlyTheme && W.OlyTheme.paint) W.OlyTheme.paint(); } catch (e) {} }   /* the phone's bar colour: black under the film, the page's after */
  function later(f, ms) { timers.push(setTimeout(f, ms)); }
  function stopTimers() { for (var i = 0; i < timers.length; i++) clearTimeout(timers[i]); timers = []; }
  function note(s) { try { localStorage.setItem(ST, JSON.stringify({ s: s, t: Date.now() })); } catch (e) {} }
  function now() { try { return clock ? clock() : null; } catch (e) { return null; } }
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
        for (var i = 0; i < OLD.length; i++) c['delete'](abs(OLD[i]));
        return c.match(abs(u)).then(function (r) { return r || c.add(abs(u)); });
      }).catch(function () {});
    } catch (e) {}
  }
  /* ---- his song = the film's own sound */
  function vol(to, ms, then) {       /* the volume to `to` in `ms` where a page may set it (an iPhone: nothing to do, `then` at once) */
    clearInterval(ramp); ramp = 0;
    if (!VOL || ms <= 0) { if (VOL) { try { v.volume = to; } catch (e) {} } if (then) then(); return; }
    var from = v.volume, t0 = Date.now();
    ramp = setInterval(function () {
      var k = Math.min(1, (Date.now() - t0) / ms);
      try { v.volume = from + (to - from) * k; } catch (e) {}
      if (k >= 1) { clearInterval(ramp); ramp = 0; if (then) then(); }
    }, 40);
  }
  function unlock(e) {               /* a touch, a click or a key anywhere: the phone now lets this player sound (only inside the touch's own handler) */
    if (e && e.isTrusted === false) return;
    if (!done) {                     /* an intro is on: his song comes in where the film is */
      soundOK = true;
      if (!v.getAttribute('src')) { try { v.load(); } catch (x) {} return; }   /* the image alone (the film failed): ready for next time */
      if (v.muted) {
        if (VOL) { try { v.volume = 0; } catch (x) {} }
        v.muted = false; heard = true;
        if (VOL) vol(1, FADE_IN * 1000);
      }
      if (refused && el.classList.contains('fb')) {      /* Low Power Mode: a touch may start the real film, where the image is */
        refused = false;
        try { var t0 = now() || 0; if (t0 > 0.3 && t0 < ANIM_S - 0.3) v.currentTime = ANIM_AT + t0;   /* the image shows the film from ANIM_AT on */ } catch (x) {}
      }
      if (v.paused) { try { var p = v.play(); if (p && p.catch) p.catch(function () {}); } catch (x) {} }
      return;
    }
    if (tail || heard) return;
    try { if (!v.getAttribute('src')) v.load(); } catch (x) {}   /* no intro now: ready the empty player, so the next intro starts with the song */
    soundOK = true;
  }
  function tap() {                   /* three quick taps = skip; nothing on screen says so */
    if (done) return;
    var n = Date.now();
    if (taps.length && n - taps[taps.length - 1] > 450) taps = [];
    taps = taps.filter(function (x) { return n - x < 1000; });
    taps.push(n);
    if (taps.length >= 3) { taps = []; end('skip'); }
  }
  /* ---- the film */
  function unload() {
    clearInterval(ramp); ramp = 0;
    v.onplaying = v.onended = v.onerror = v.ontimeupdate = null;
    try { v.pause(); v.removeAttribute('src'); v.load(); } catch (e) {}
    if (VOL) { try { v.volume = 1; } catch (e) {} }
  }
  function finish() {                /* all over: the player emptied, the film saved for next time, the cover gone */
    if (!done) return;
    tail = false; stopTimers();
    unload();
    if (net) { net = false; keep(FILM); }        /* played from the network (to the end, skipped or cut short): save one full copy now */
    if (img) { img.onload = img.onerror = null; img.removeAttribute('src'); }
    for (var i = 0; i < urls.length; i++) { try { URL.revokeObjectURL(urls[i]); } catch (e) {} }
    urls = []; el.hidden = true; el.classList.remove('out', 'fb'); el.style.pointerEvents = ''; el.setAttribute('aria-hidden', 'true'); H.classList.remove('forge-on');
    bars();
  }
  function end(how) {                /* 'end' = the pictures are over; 'skip' = three taps / Escape; 'cut' = the app went away; else a stall */
    if (done) return;
    var g = gen, at = v.currentTime || 0, loud = !v.muted && !v.paused && !!v.getAttribute('src') && !el.classList.contains('fb');
    done = true; refused = false; stopTimers(); clock = null; taps = [];
    el.classList.add('out'); el.setAttribute('aria-hidden', 'true'); H.classList.remove('forge-on');   /* Home shows (and scrolls) now */
    setTimeout(bars, 60); setTimeout(bars, 520);                   /* the page's own bar colour (again once its colours settle) */
    if (how === 'skip') el.style.pointerEvents = 'auto';  /* a 4th quick tap must not open a card under the fading cover */
    var fin = function () { if (g === gen) finish(); };
    if (loud && how === 'end' && !noReel && at >= END_S - 0.5) {   /* the pictures are over: the song plays on to its own fade-out (in the file) */
      tail = true; v.ontimeupdate = null; v.onended = fin;
      later(fin, (Math.max(0, SONG_S - at) + 1) * 1000);
    } else if (loud && VOL && how !== 'cut') {                     /* skipped: the song fades out where a page may set the volume */
      tail = true; v.ontimeupdate = v.onended = null;
      vol(0, FADE_OUT * 1000, fin);
    } else {
      try { v.pause(); } catch (e) {}                              /* cut short / an iPhone skip / no sound: silent now */
      later(fin, 460);                                             /* the cover fades out first */
    }
  }
  function fallback(why) {           /* the video will not play by itself here: the opening film as an animated image */
    if (done || el.classList.contains('fb')) return;
    stopTimers();
    if (why === 'refused') refused = true; else { unload(); net = false; }   /* refused: keep the film loaded, a touch can start it */
    if (!img) { end('error'); return; }
    el.classList.add('fb');
    var g = gen;
    later(function () { end('slow'); }, IMG_WAIT_MS);              /* the copy did not show in time: give Home back */
    kept(ANIM).then(function (x) {
      if (done || g !== gen) return;
      img.onload = function () {
        if (done || g !== gen || !el.classList.contains('fb')) return;
        stopTimers();
        var t0 = Date.now(); clock = function () { return (Date.now() - t0) / 1000; };
        later(function () { end('image'); }, ANIM_S * 1000);
        if (!x) keep(ANIM);
      };
      img.onerror = function () { if (g === gen && el.classList.contains('fb')) end('error'); };
      img.src = x || ANIM;
    });
  }
  function play() {
    if (!done) return;
    if (tail || !el.hidden) finish();  /* the last intro's song tail (or its cover) is still going: clear it first */
    gen++;
    var g = gen, started = false, srcs = [], n = 0, endAt = noReel ? FILM_END : END_S;
    done = false; stopTimers(); clock = null; taps = []; refused = false; net = false;
    el.classList.remove('out', 'fb'); el.style.pointerEvents = ''; el.hidden = false; el.setAttribute('aria-hidden', 'false'); H.classList.add('forge-on');
    bars();
    later(function () { if (!started && n <= 1 && !el.classList.contains('fb')) end('slow'); }, WAIT_MS);   /* slow line: Home now (the film is saved for next time) */
    function load(i) {               /* try srcs[i]; the saved copy first, then the network file (twice: a phone waking up can refuse once) */
      var k = ++n;
      function fail(e) {
        if (g !== gen || k !== n || started || done) return;
        if (e && e.name === 'NotAllowedError') {
          if (!v.muted) { soundOK = false; heard = false; v.muted = true; go(); return; }   /* no sound allowed yet: silent, a touch brings the song in */
          fallback('refused'); return;                                                      /* Low Power Mode: the image, a touch starts the film */
        }
        if (i + 1 < srcs.length) load(i + 1); else fallback('error');
      }
      function go() { try { var p = v.play(); if (p && p.catch) p.catch(fail); } catch (e) { fail(e); } }
      net = srcs[i] === FILM;
      v.onerror = function () { fail(null); };
      v.muted = !soundOK;
      if (VOL) { try { v.volume = 1; } catch (e) {} }
      v.src = srcs[i];
      if (i > 0) later(function () { if (k === n && !started && !el.classList.contains('fb')) end('slow'); }, WAIT_MS);
      if (!net) later(function () { if (k === n && !started && !done && !el.classList.contains('fb')) load(i + 1); }, 2500);   /* the saved copy did not start */
      go();
    }
    kept(FILM).then(function (x) {
      if (done || g !== gen) return;
      srcs = x ? [x, FILM, STD] : [FILM, STD];
      v.onplaying = function () {
        if (done || g !== gen) return;
        if (!v.muted) heard = true;
        if (started) return;
        started = true; stopTimers(); refused = false;
        el.classList.remove('fb');
        clock = function () { return v.currentTime || 0; };
        later(function () { end('end'); }, (endAt + 1.5 - (v.currentTime || 0)) * 1000);   /* hard stop if the picture stalls */
      };
      v.ontimeupdate = function () { if (!done && g === gen && v.currentTime >= endAt) end('end'); };
      v.onended = function () { end('end'); };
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
    var moved = 0; try { moved = +sessionStorage.getItem('oly.move') || 0; } catch (e) {}
    if (moved && Date.now() - moved < MOVE_MS) return false;            /* he left another page of this app just now, whatever its address says */
    if (s && s.s === 'hidden' && away >= AWAY_MS) return true;          /* iOS reopened this page after it was put away for long */
    if (nav === 'back_forward' || (nav === 'reload' && away < AWAY_MS)) return false;   /* back inside the app / a reload */
    var own = false;                 /* came from a page of this app (an old start page that only forwards a person here does not count) */
    try {
      var r = new URL(d.referrer || '');
      own = r.origin === location.origin && !/^\/(?:index\.html)?$/.test(r.pathname) && !/\/(?:jarvis|hub|atlas)\/(?:index\.html)?$/.test(r.pathname);
    } catch (e) { own = false; }
    return !own;                     /* no referrer / another site / an old start page = the app was just opened */
  }
  var evs = ['touchend', 'pointerup', 'click', 'keydown'];
  for (var i = 0; i < evs.length; i++) W.addEventListener(evs[i], unlock, { capture: true, passive: true });   /* anywhere on the page */
  if (W.PointerEvent) el.addEventListener('pointerup', tap); else el.addEventListener('click', tap);
  el.addEventListener('click', unlock);   /* an iPhone sends a tap's click only to an element that listens for it: the cover does */
  d.addEventListener('keydown', function (e) { if (!done && e.key === 'Escape') end('skip'); });
  var cut = false;                   /* the intro was cut short by the app going away */
  W.addEventListener('pagehide', function () { leaving = true; note('left'); if (!done) end('cut'); else if (tail) finish(); });
  W.addEventListener('pageshow', function (e) { if (e.persisted) { leaving = false; hiddenAt = 0; cut = false; note('shown'); } });   /* back from the page cache: moved inside the app */
  d.addEventListener('visibilitychange', function () {
    if (d.hidden) {
      if (!leaving) { hiddenAt = Date.now(); note('hidden'); }
      if (!done) { cut = (now() || 0) < CUT_S; end('cut'); } else if (tail) finish();   /* away: silent now */
      return;
    }
    if (leaving) return;
    var again = hiddenAt && Date.now() - hiddenAt >= AWAY_MS, back = cut || again;
    cut = false; hiddenAt = 0; note('shown');
    if (again && W.OlyOnce) W.OlyOnce.reset();   /* a new open: the dashboards' films may play once more too */
    if (back) play();                /* 10+ min away, or he never saw it (cut in its first seconds): again */
  });
  /* ---- the dashboards' films (owner 12-25; intros/film.html): once Home is quiet, the phone saves the five of them one by one, so a
     tapped tab starts its film at once. Once per new cut (raise the number here AND in intros/film.html V); a phone that refused video
     (Low Power Mode) saves the animated images as well. Not on a data saver. */
  var TABS = { trading: 1, data: 1, jarvis: 2, planner: 1, money: 1 }, warmed = false;
  function warm() {
    if (warmed || !W.caches || navigator.webdriver) return;
    if (!done || tail || !el.hidden || d.hidden) { setTimeout(warm, 4000); return; }   /* never while the film plays */
    warmed = true;
    try { if (navigator.connection && navigator.connection.saveData) return; } catch (e) {}
    var list = [], imgs = false;
    try { imgs = localStorage.getItem('oly.film.img') === '1'; } catch (e) {}
    for (var k in TABS) { list.push('assets/olympus-intro-tab-' + k + '.mp4?v=' + TABS[k]); if (imgs) list.push('assets/olympus-intro-tab-' + k + '.webp?v=' + TABS[k]); }
    caches.open(BOX).then(function (c) {
      return c.keys().then(function (ks) {      /* an older cut of a dashboard film: out */
        var want = list.map(abs);
        ks.forEach(function (r) { if (/olympus-intro-tab-/.test(r.url) && want.indexOf(r.url) < 0) c['delete'](r); });
      }).then(function () {
        return list.reduce(function (p, u) {
          return p.then(function () { return c.match(abs(u)); }).then(function (r) { return r || c.add(abs(u)); }).catch(function () {});
        }, Promise.resolve());
      });
    }).catch(function () {});
  }
  setTimeout(warm, 5000);
  var go1 = launch();
  if (go1 && W.OlyOnce) W.OlyOnce.reset();   /* a real app open (owner 12-22 "one time only"): every film and entrance may play once again */
  note('shown');
  if (go1) play();
})();
