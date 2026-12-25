// CONNECT MY PC (nq/pair.html, night-1225-chart-live): the phone keeps the PC's private address (ChartData.savePair, this phone only), then
// proves it by showing the price. The address comes from the PC's QR code (camera or photo), a pasted link or typing. An iPhone's installed app
// and Safari do not share storage: a code read by the Camera app opens Safari, so that path only offers the link to copy into the app.
(function () {
  'use strict';
  var C = window.ChartData, $ = function (id) { return document.getElementById(id); };
  var standalone = navigator.standalone === true || matchMedia('(display-mode: standalone)').matches || matchMedia('(display-mode: fullscreen)').matches || window.top !== window;
  var iphone = /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Mac/.test(navigator.platform) && navigator.maxTouchPoints > 1);
  var stream = null, timer = 0, feed = null, link = '';
  function say(t) { $('say').textContent = t || ''; }
  function step(id) { ['ask', 'cam', 'safari', 'swapbox', 'done'].forEach(function (k) { $(k).hidden = k !== id; }); $('main').setAttribute('data-step', id); if (id === 'done') $('price').after($('say')); else $('main').appendChild($('say')); if (id !== 'cam') camOff(); }
  function name(u) { return u.slice(8); }          // without the https part
  function take(text) {
    var u = C.parsePair(text), had = C.readPair();
    if (u && had && u !== had) { swap(had, u); return true; }       // another PC than the saved one: his tap decides, never the link
    u = C.savePair(text);
    if (!u) { say(C.parsePair(text) ? 'This phone could not save it. Is private browsing on?' : 'That is not your PC\'s code. Use the one LIVE_LINK shows on the PC.'); return false; }
    connected(); return true;
  }

  function swap(had, u) {
    step('swapbox'); say(''); $('title').textContent = 'Switch to another PC?'; $('lead').textContent = 'This link is for a different PC than the one this phone uses. If you did not make it yourself, keep yours.';
    $('had').textContent = name(had); $('new').textContent = name(u);
    $('keep').onclick = connected; $('swap').onclick = function () { C.savePair(u); connected(); }; $('keep').focus();
  }

  // the proof: the same feed the chart uses
  function connected() {
    step('done'); $('title').textContent = 'This phone knows your PC'; $('lead').textContent = 'You never have to do this again. If the PC is off, the chart shows the last session and says so.';
    say('Asking your PC...'); if (feed) feed.stop();
    feed = C.create({ files: { 'of_strip.json': null, 'replay/index.json': null } });
    var tell = function (s) {
      var l = feed.link(), live = s && s.src === 'link';
      $('price').textContent = live ? s.last.toLocaleString('en-US', { minimumFractionDigits: 2 }) : '';
      say(live ? s.words + '.' : l.state === 'connecting' ? 'Asking your PC...' : l.why);
    };
    feed.subscribe(tell); feed.start();
    clearInterval(timer); timer = setInterval(function () { tell(feed.state()); }, 1000);
  }

  // the camera
  function reader() { return window.jsQR ? Promise.resolve() : new Promise(function (ok, no) { var s = document.createElement('script'); s.src = 'vendor/jsqr.js?v=1.4.0'; s.onload = ok; s.onerror = no; document.head.appendChild(s); }); }
  function look(src, w, h) {
    var k = Math.min(1, 900 / Math.max(w, h)), c = look.c || (look.c = document.createElement('canvas')), x = c.getContext('2d', { willReadFrequently: true });
    c.width = Math.round(w * k); c.height = Math.round(h * k); x.drawImage(src, 0, 0, c.width, c.height);
    var r = window.jsQR(x.getImageData(0, 0, c.width, c.height).data, c.width, c.height, { inversionAttempts: 'dontInvert' });
    return r && r.data;
  }
  function camOff() { if (stream) stream.getTracks().forEach(function (t) { t.stop(); }); stream = null; $('video').srcObject = null; }
  function scan() {
    step('cam'); say('Point the phone at the code on the PC.');
    var ask = navigator.mediaDevices && navigator.mediaDevices.getUserMedia ? navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment', width: { ideal: 1280 } }, audio: false }) : Promise.reject(new Error('no camera'));
    Promise.all([ask, reader()]).then(function (r) {
      if ($('cam').hidden) { r[0].getTracks().forEach(function (t) { t.stop(); }); return; }
      var v = $('video'), said = ''; stream = r[0]; v.srcObject = stream;
      return v.play().then(function next() {
        if (!stream) return;
        var t = v.videoWidth ? look(v, v.videoWidth, v.videoHeight) : null;
        if (t && t !== said) { said = t; if (take(t)) return; }
        setTimeout(next, 150);
      });
    }).catch(function () { say('The camera did not open. Take a photo of the code, or go back and paste the link.'); });
  }
  $('photo').querySelector('input').addEventListener('change', function (e) {
    var f = e.target.files && e.target.files[0]; if (!f) return; var u = URL.createObjectURL(f), i = new Image();
    i.onload = function () { reader().then(function () { var t = look(i, i.naturalWidth, i.naturalHeight); URL.revokeObjectURL(u); if (t) take(t); else say('No code found in that photo. Fill the picture with it and try again.'); }).catch(function () { say('The code reader did not load. Paste the link instead.'); }); };
    i.src = u; e.target.value = '';
  });
  $('scan').addEventListener('click', scan);
  $('stop').addEventListener('click', function () { step('ask'); say(''); });
  $('paste').addEventListener('click', function () {
    (navigator.clipboard && navigator.clipboard.readText ? navigator.clipboard.readText() : Promise.reject()).then(take, function () { say('Hold your finger on the box, tap Paste, then Save.'); $('addr').focus(); });
  });
  $('typed').addEventListener('submit', function (e) { e.preventDefault(); take($('addr').value); });
  $('copy').addEventListener('click', function () { navigator.clipboard.writeText(link).then(function () { say('Copied. Now open the Olympus app.'); }, function () { say(link); }); });
  $('forget').addEventListener('click', function () { if (feed) feed.stop(); clearInterval(timer); C.clearPair(); location.reload(); });
  addEventListener('pagehide', camOff);

  // opened from the code itself: the address is behind the # and leaves the address bar at once
  if (/[#&]pc=/.test(location.hash)) {
    link = location.href; try { history.replaceState(null, '', location.pathname + location.search); } catch (e) { /* stays */ }
    if (iphone && !standalone && C.parsePair(link)) { step('safari'); return; }
    if (take(link)) return;
  }
  if (C.readPair()) connected(); else step('ask');
})();
