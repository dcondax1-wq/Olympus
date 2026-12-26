/* The clause that turns into a sentence: the words that matter are already in the legal text ({..}); they are marked, the rest fades, and the same
 * words travel to their place in the plain sentence. Nothing is added: that is the point. */
(function () {
  'use strict';
  var T = [
    ['WHEREAS {you}, the undersigned Lessee, who {have} heretofore occupied the Premises, are hereby placed on notice that within {30 days} of service hereof, time being of the essence, Lessee is required {to} appear, plead or otherwise {answer}, failing which Lessor may, without further demand and at its sole election, seek any and all relief to which {this} instrument or the annexed {letter} entitles it.',
      'Your own deadline may be shorter. Some are five days. It is on the first page.', '30 days'],
    ['I give, devise and bequeath {everything}, being all the rest, residue and remainder of my estate, real, personal and mixed, of whatsoever kind and wheresoever situate, which {goes}, subject to the payment of my just debts, outright and free of trust {to} those persons who are {your children} then surviving, to be divided {in equal shares}, per capita and not per stirpes, share and share alike.',
      'One line, and still a decision: what if a child dies before you? We ask.', 'your children'],
    ['Notwithstanding anything herein to the contrary, {if you}, the Customer, elect to terminate or otherwise {cancel} this Agreement prior to the Commencement Date, {you} shall remain liable for, and {still} unconditionally {owe} to Provider as liquidated damages and not as a penalty, {the first month} of recurring charges, together with any sums then accrued.',
      'Whether that holds up depends on the contract and the state. Ask before you pay.', 'the first month']
  ];
  var $ = function (i) { return document.getElementById(i); }, doc = $('doc'), legal = $('legal'), say = $('say'), btn = $('flip'), i = 0, plain = false, timers = [], calm = window.site.calm;
  function later(f, t) { timers.push(setTimeout(f, t)); }
  function stop() { timers.forEach(clearTimeout); timers = []; }
  function fill() {
    legal.textContent = ''; say.textContent = ''; var n = 0, words = [];
    T[i][0].split(/(\{[^}]+\})/).forEach(function (p) {
      if (p[0] === '{') { var b = document.createElement('b'), w = p.slice(1, -1); b.textContent = w; b.style.setProperty('--d', (n * .09).toFixed(2) + 's'); legal.append(b);
        var s = document.createElement('i'); s.textContent = n ? w : w[0].toUpperCase() + w.slice(1); if (w === T[i][2]) s.className = 'k'; say.append(s); words.push(w); n++; }
      else if (p) { var e = document.createElement('span'); e.textContent = p; legal.append(e); }
    });
    say.lastChild.textContent += '.'; $('hint').textContent = plain ? T[i][1] : 'The words you need are already in there.';
  }
  function show(p) {
    stop(); plain = p; btn.setAttribute('aria-pressed', p); btn.textContent = p ? 'Show the legal version' : 'Say it plainly'; $('hint').textContent = p ? T[i][1] : 'The words you need are already in there.';
    legal.setAttribute('aria-hidden', p); say.setAttribute('aria-hidden', !p);
    if (!p) { doc.classList.remove('plain'); later(function () { doc.classList.remove('hot'); }, 350); return; }
    doc.classList.add('hot');
    later(function () {
      var A = [].map.call(legal.querySelectorAll('b'), function (b) { return b.getClientRects()[0]; }); doc.classList.add('plain');
      if (calm) return;
      [].forEach.call(say.children, function (e, k) {
        var a = A[k], z = e.getBoundingClientRect(), s = a.height / z.height;
        e.animate([{ transform: 'translate(' + (a.left - z.left) + 'px,' + (a.top - z.top) + 'px) scale(' + s + ')' }, { transform: 'none' }], { duration: 720, delay: k * 55, easing: 'cubic-bezier(.3,.9,.25,1)', fill: 'backwards' });
      });
    }, calm ? 0 : 950);
  }
  btn.addEventListener('click', function () { show(!plain); });
  [].forEach.call(document.querySelectorAll('.tabs button'), function (t, k, L) {
    t.addEventListener('click', function () { [].forEach.call(L, function (x) { x.setAttribute('aria-selected', x === t); x.tabIndex = x === t ? 0 : -1; }); i = k; stop(); doc.classList.remove('plain', 'hot'); plain = false; fill(); show(false); later(function () { show(true); }, 900); });
    t.tabIndex = k ? -1 : 0;
    t.addEventListener('keydown', function (e) { var d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0; if (d) { var n = L[(k + d + L.length) % L.length]; n.focus(); n.click(); } });
  });
  fill(); $('hint').textContent = 'The words you need are already in there.';
  var go = function () { new IntersectionObserver(function (e, o) { if (e[0].isIntersecting) { o.disconnect(); later(function () { show(true); }, 1500); } }, { threshold: .6 }).observe(doc); };
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(go); else go();
})();
