/* the page's only script: the form, and the bicycle parts. In a preview the form reports to the window around it; on a real host it posts to data-to. */
(function () {
  var f = document.querySelector('form[data-to]'), d = document;
  d.querySelectorAll('.menu a').forEach(function (a) { a.addEventListener('click', function () { d.querySelector('.menu').open = false; }); });
  d.querySelectorAll('[data-part]').forEach(function (b) {
    b.addEventListener('click', function () {
      d.querySelectorAll('[data-part]').forEach(function (q) { q.setAttribute('aria-pressed', q === b); });
      d.querySelectorAll('[data-p]').forEach(function (g) { g.classList.toggle('on', b.dataset.part === 'all' || g.dataset.p === b.dataset.part); });
      var s = d.getElementById('f-part'); if (s) s.value = b.querySelector('b').textContent;
    });
  });
  if (!f) return;
  var id = (self.crypto && crypto.randomUUID ? crypto.randomUUID() : 'f' + Date.now() + Math.random().toString(16).slice(2)), state = f.querySelector('.state'), button = f.querySelector('button.btn'), busy = false, timer;
  function err(n, text) { var i = f.elements[n]; if (!i) return; d.getElementById('e-' + n).textContent = text; if (text) i.setAttribute('aria-invalid', 'true'); else i.removeAttribute('aria-invalid'); }
  function check() {
    var bad = [], v = function (n) { return f.elements[n] ? f.elements[n].value.trim() : ''; };
    Array.prototype.forEach.call(f.elements, function (i) { if (!i.name) return; var t = i.required && !i.value.trim() ? 'Please fill this in.' : ''; err(i.name, t); if (t) bad.push(i); });
    if (v('email') && !/^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/.test(v('email'))) { err('email', 'This email address is not complete.'); bad.push(f.elements.email); }
    else if (!v('email') && v('phone').replace(/\D/g, '').length < 10) { err('email', 'Add an email address, or a phone number with area code.'); bad.push(f.elements.email); }
    if (bad.length) { bad.sort(function (a, b) { return a.compareDocumentPosition(b) & 4 ? -1 : 1; })[0].focus(); }
    return !bad.length;
  }
  function done(ok, text) {
    clearTimeout(timer); busy = false; button.disabled = false;
    if (!ok) { state.className = 'state bad'; state.textContent = text; return; }
    var box = d.createElement('div'), h = d.createElement('h3'), p = d.createElement('p'); box.className = 'thanks'; box.tabIndex = -1; h.textContent = 'Your request is in.'; p.textContent = text; box.append(h, p); f.replaceWith(box); box.focus();
  }
  f.addEventListener('submit', function (e) {
    e.preventDefault(); if (busy || !check()) return;
    var data = {}; new FormData(f).forEach(function (v, k) { data[k] = v; }); busy = true; button.disabled = true; state.className = 'state'; state.textContent = 'Sending';
    var to = f.dataset.to, answer = 'We will answer at ' + (data.email || data.phone) + '.' + (f.dataset.after ? ' ' + f.dataset.after : '');
    timer = setTimeout(function () { done(false, 'No answer yet. Your words are still here: press the button again, it will not arrive twice.'); }, 12000);
    if (to) fetch(to, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ form: id, fields: data }) }).then(function (r) { r.ok ? done(true, answer) : done(false, 'It did not go through. Please try again, or call us.'); }, function () { done(false, 'You seem to be offline. Your words are still here: try again in a moment.'); });
    else if (parent !== self) parent.postMessage({ edith: 'form', form: id, fields: data }, '*');
    else done(false, 'This form is not connected yet, so nothing was sent.');
  });
  addEventListener('message', function (e) { if (e.source === parent && e.data && e.data.edith === 'sent' && e.data.form === id) done(e.data.ok, e.data.ok ? 'We will answer at ' + (f.elements.email.value || f.elements.phone.value) + '.' + (f.dataset.after ? ' ' + f.dataset.after : '') + ' (Preview: it went to the test inbox' + (e.data.id ? ', number ' + e.data.id : '') + '.)' : e.data.say); });
})();
