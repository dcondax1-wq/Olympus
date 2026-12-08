/* One place for the names the owner is still choosing. Change here, every screen follows. */
window.OLYMPUS_NAMES = { bot: "Zlarior", agency: "Demetri Digital" };
(function () {
  var n = window.OLYMPUS_NAMES;
  try { var sb = localStorage.getItem("olympus.bot"); if (sb) n.bot = sb; var sa = localStorage.getItem("olympus.agency"); if (sa) n.agency = sa; } catch (e) {}
  try {
    var q = new URLSearchParams(location.search);
    if (q.get("bot")) n.bot = q.get("bot").slice(0, 24);
    if (q.get("agency")) n.agency = q.get("agency").slice(0, 32);
  } catch (e) {}
  function apply() {
    document.querySelectorAll("[data-bot-name]").forEach(function (e) { e.textContent = n.bot; });
    document.querySelectorAll("[data-agency-name]").forEach(function (e) { e.textContent = n.agency; });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", apply); else apply();
})();
/* Rename sheet (no browser prompt, works inside sandboxed previews too). */
window.OLYMPUS_NAMES.edit = function (prop) {
  var n = window.OLYMPUS_NAMES, label = prop === "bot" ? "Name your NQ bot" : "Name your agency";
  var wrap = document.createElement("div");
  wrap.setAttribute("role", "dialog"); wrap.setAttribute("aria-modal", "true"); wrap.setAttribute("aria-label", label);
  wrap.style.cssText = "position:fixed;inset:0;z-index:100;background:rgba(0,0,0,.45);display:flex;align-items:flex-end;justify-content:center";
  var box = document.createElement("form");
  box.style.cssText = "width:min(560px,100%);background:var(--s1,#14161A);color:var(--text,#F4F5F7);border-radius:22px 22px 0 0;padding:20px 20px calc(env(safe-area-inset-bottom,0px) + 20px);display:flex;flex-direction:column;gap:12px;border:1px solid var(--line2,rgba(255,255,255,.14))";
  var h = document.createElement("label"); h.textContent = label; h.htmlFor = "rn-in"; h.style.cssText = "font-weight:600;font-size:17px";
  var inp = document.createElement("input"); inp.id = "rn-in"; inp.maxLength = 32; inp.value = n[prop];
  inp.style.cssText = "height:48px;border-radius:12px;border:1px solid var(--line2,rgba(255,255,255,.2));background:var(--bg,#090A0C);color:inherit;font:inherit;font-size:16px;padding:0 14px";
  var row = document.createElement("div"); row.style.cssText = "display:flex;gap:10px";
  var cancel = document.createElement("button"); cancel.type = "button"; cancel.textContent = "Cancel";
  var save = document.createElement("button"); save.type = "submit"; save.textContent = "Save";
  [cancel, save].forEach(function (b, i) { b.style.cssText = "flex:1;height:48px;border-radius:12px;font-weight:600;font-size:15px;border:1px solid var(--line2,rgba(255,255,255,.2));" + (i ? "background:var(--accent,#C7CDD6);color:var(--accent-ink,#0B0C0E);border-color:transparent" : "background:transparent;color:inherit"); });
  row.append(cancel, save); box.append(h, inp, row); wrap.append(box); document.body.append(wrap); inp.focus(); inp.select();
  function close() { wrap.remove(); }
  cancel.addEventListener("click", close);
  wrap.addEventListener("click", function (e) { if (e.target === wrap) close(); });
  box.addEventListener("submit", function (e) {
    e.preventDefault(); var v = inp.value.trim(); if (!v) return close();
    n[prop] = v.slice(0, 32); try { localStorage.setItem("olympus." + prop, n[prop]); } catch (er) {}
    document.querySelectorAll(prop === "bot" ? "[data-bot-name]" : "[data-agency-name]").forEach(function (el) { el.textContent = n[prop]; });
    close();
  });
};

/* Page links: some viewers swallow taps on links between pages, so move there ourselves. */
window.addEventListener("click", function (e) {
  var a = e.target.closest && e.target.closest("a[href]");
  if (!a || a.target || e.metaKey || e.ctrlKey || e.shiftKey) return;
  var h = a.getAttribute("href");
  if (!/^[\w.-]+\.html(#.*)?$/.test(h)) return;
  e.preventDefault(); e.stopPropagation();
  location.href = h;
}, true);
