/* DATA HEALTH page (h5-datahealth 2026-12-02): draws data_health.json. GET only; textContent only (never HTML strings). */
(function () {
  "use strict";
  var GLYPH = { green: "✓", amber: "!", red: "×", grey: "?" };
  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = String(text);
    return e;
  }
  function lvl(s) { return s === "red" || s === "amber" || s === "green" ? s : "grey"; }
  function kv(box, k, v) {
    var s = el("span", null, k + " ");
    s.appendChild(el("b", null, v));
    box.appendChild(s);
  }
  function card(x, i) {
    var li = el("li", "ck " + lvl(x.status));
    li.style.setProperty("--i", String(i));
    li.appendChild(el("span", "dot"));
    li.appendChild(el("div", "tt", x.file || x.what || "?"));
    li.appendChild(el("div", "sy", x.say || ""));
    var box = el("div", "kv");
    if (x.file) {
      if (x.last) kv(box, "Last bar", x.last);
      if (x.behind != null) kv(box, "Behind", x.behind === 0 ? "current" : x.behind + (x.behind === 1 ? " session" : " sessions"));
      if (x.rows != null) kv(box, "Rows", Number(x.rows).toLocaleString("en-US"));
      if (x.dups != null) kv(box, "Duplicates", String(x.dups));
    } else if (x.n) {
      kv(box, "Common bars", Number(x.n).toLocaleString("en-US"));
      if (x.off != null) kv(box, "Off > 1 tick", String(x.off));
    }
    if (box.childNodes.length) li.appendChild(box);
    var gl = [];
    (x.missing_sessions || []).slice(0, 6).forEach(function (d) { gl.push(d + " no bars"); });
    (x.worst || []).forEach(function (w) { gl.push(w[0] + " " + w[1] + " of " + w[2] + " missing"); });
    if (gl.length) {
      var g = el("div", "gl");
      gl.forEach(function (t) { g.appendChild(el("span", null, t)); });
      li.appendChild(g);
    }
    return li;
  }
  function draw(d) {
    var s = lvl(d.status);
    $("hero").setAttribute("data-s", s);
    $("orb").textContent = GLYPH[s];
    $("say").textContent = d.say || "";
    $("meta").textContent = "Checked " + (d.built || "?") + " · sessions " + (d.from || "?") + " to " + (d.to || "?");
    var all = (d.files || []).concat(d.cross || []);
    var n = { red: 0, amber: 0, green: 0, grey: 0 };
    all.forEach(function (x) { n[lvl(x.status)] += 1; });
    var chips = $("chips");
    chips.textContent = "";
    ["red", "amber", "green", "grey"].forEach(function (k) {
      if (n[k]) chips.appendChild(el("span", "chip " + k, n[k] + " " + k));
    });
    var age = d.built_t ? (Date.now() / 1000 - d.built_t) / 3600 : 0;
    if (age > 36) {
      $("old").hidden = false;
      $("old").textContent = "This check is " + Math.round(age / 24) + " day(s) old: the nightly pull rebuilds it.";
    }
    var cl = $("cross"); cl.textContent = "";
    (d.cross || []).forEach(function (x, i) { cl.appendChild(card(x, i)); });
    var fl = $("files"); fl.textContent = "";
    (d.files || []).forEach(function (x, i) { fl.appendChild(card(x, i)); });
  }
  function fail() {
    $("hero").setAttribute("data-s", "grey");
    $("say").textContent = "The data check could not be loaded. Try again in a minute.";
  }
  fetch("data_health.json?t=" + Math.floor(Date.now() / 60000), { method: "GET", cache: "no-store" })
    .then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
    .then(draw)
    .catch(fail);
})();
