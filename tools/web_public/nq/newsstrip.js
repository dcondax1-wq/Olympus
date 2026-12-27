/* NEWS TODAY strip on the NQ home (h5-newscal 2026-12-02): reads ./econ_calendar.json (tools/econ_calendar.py, refreshed daily).
   GET only; text set with textContent only. Times are ET; "done" once the release time has passed. Nothing here trades. */
(function () {
  "use strict";
  var NAMES = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; }
  function etNow() {
    var p = new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false })
      .formatToParts(new Date()).reduce(function (a, x) { a[x.type] = x.value; return a; }, {});
    return { day: p.year + "-" + p.month + "-" + p.day, hm: (p.hour === "24" ? "00" : p.hour) + ":" + p.minute };
  }
  function dayName(iso) { var d = new Date(iso + "T12:00:00Z"); return NAMES[d.getUTCDay()] + " " + iso.slice(5).replace("-", "/"); }
  function row(e, now, withDay) {
    var li = el("li", (e.impact === "high" ? "hi" : "") + (now && e.date === now.day && e.time && e.time <= now.hm ? " done" : ""));
    li.appendChild(el("span", "nws-t", (withDay ? dayName(e.date) + " " : "") + (e.time || "all day")));
    li.appendChild(el("span", "nws-e", e.title || "?"));
    li.appendChild(el("span", "nws-i", e.impact === "high" ? "HIGH" : "medium"));
    return li;
  }
  function draw(box, d, now) {
    box.textContent = "";
    var head = el("div", "nws-h"); head.appendChild(el("h2", null, "News today")); head.appendChild(el("span", "nws-d", dayName(now.day) + " · ET"));
    box.appendChild(head);
    var ev = Array.isArray(d && d.events) ? d.events.filter(function (e) { return e && typeof e.date === "string"; }) : [];
    var today = ev.filter(function (e) { return e.date === now.day; });
    if (today.length) {
      var ul = el("ul"); today.forEach(function (e) { ul.appendChild(row(e, now, false)); }); box.appendChild(ul);
    } else {
      box.appendChild(el("p", "nws-empty", "No US market news on the calendar today."));
    }
    var next = ev.filter(function (e) { return e.impact === "high" && (e.date > now.day || (e.date === now.day && e.time > now.hm)); })[0];
    if (next) box.appendChild(el("p", "nws-next", "Next big one: " + dayName(next.date) + " " + (next.time || "") + " ET " + String(next.title || "").replace(/^FOMC\b/, "Fed")));
    var later = ev.filter(function (e) { return e.date > now.day; });
    if (later.length) {
      var det = el("details"); det.appendChild(el("summary", null, "Next 2 weeks (" + later.length + ")"));
      var wl = el("ul", "nws-wk"); later.forEach(function (e) { wl.appendChild(row(e, null, true)); }); det.appendChild(wl); box.appendChild(det);
    }
    box.appendChild(el("p", "nws-src", "Calendar built " + (d && d.built ? String(d.built).replace(/^(\d{4}-\d\d-\d\d).*$/, function (_, x) { return new Date(x + "T12:00:00Z").toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", timeZone: "UTC" }).replace(",", ""); }) : "?") + " from the Fed, BLS, Census and DOL schedules."));
  }
  function start() {
    var box = document.getElementById("newsStrip");
    if (!box || typeof fetch !== "function") return;
    fetch("./econ_calendar.json?t=" + Math.floor(Date.now() / 600000), { method: "GET", cache: "no-cache" })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d) { box.hidden = true; return; }
        draw(box, d, etNow()); box.hidden = false;
      })
      .catch(function () { box.hidden = true; });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
