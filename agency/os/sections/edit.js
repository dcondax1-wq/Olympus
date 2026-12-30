/* only in the studio: words can be typed over, a section can be asked why it says what it says */
(function () {
  document.querySelectorAll('[data-e]').forEach(function (n) {
    var was = n.textContent; n.contentEditable = 'plaintext-only'; n.spellcheck = true; if (n.tagName === 'A' || n.tagName === 'BUTTON') n.addEventListener('click', function (e) { e.preventDefault(); });
    n.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); n.blur(); } if (e.key === 'Escape') { n.textContent = was; n.blur(); } });
    n.addEventListener('blur', function () { var v = n.textContent.replace(/\s+/g, ' ').trim(); if (!v) { n.textContent = was; return; } if (v !== was.trim()) { was = v; parent.postMessage({ edith: 'edit', path: n.dataset.e, value: v }, '*'); } });
  });
  document.querySelectorAll('[data-why]').forEach(function (b) { b.addEventListener('click', function () { parent.postMessage({ edith: 'why', section: b.dataset.why }, '*'); }); });
})();
