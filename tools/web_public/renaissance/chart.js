/* Tiny SVG charts for the Renaissance preview: candles + sparkline. No libraries. */
(function () {
  var NS = "http://www.w3.org/2000/svg";
  function el(tag, attrs, parent) {
    var n = document.createElementNS(NS, tag);
    for (var k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  }
  function fmt(v) { return v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); }

  // bars: [[t, o, h, l, c], ...]
  function candles(svg, bars, o) {
    o = o || {};
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var W = svg.clientWidth || 340, H = svg.clientHeight || 220;
    var padR = 58, padT = 12, padB = 22;
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    var hi = -Infinity, lo = Infinity;
    bars.forEach(function (b) { if (b[2] > hi) hi = b[2]; if (b[3] < lo) lo = b[3]; });
    var span = hi - lo || 1; hi += span * 0.04; lo -= span * 0.04; span = hi - lo;
    var plotW = W - padR, plotH = H - padT - padB;
    var y = function (v) { return padT + (hi - v) / span * plotH; };
    // grid + labels
    for (var g = 0; g <= 3; g++) {
      var gv = lo + span * g / 3, gy = y(gv);
      el("line", { x1: 0, x2: plotW, y1: gy, y2: gy, stroke: o.grid || "rgba(255,255,255,.06)", "stroke-width": 1 }, svg);
      var t = el("text", { x: W - 4, y: gy + 4, "text-anchor": "end", fill: o.text || "#8f88a6", "font-size": 10.5, "font-family": "Inter, system-ui", "font-variant-numeric": "tabular-nums" }, svg);
      t.textContent = Math.round(gv).toLocaleString("en-US");
    }
    var step = plotW / bars.length, bw = Math.max(2, Math.min(9, step * 0.62));
    bars.forEach(function (b, i) {
      var x = i * step + step / 2, up = b[4] >= b[1], c = up ? (o.up || "#4FC38A") : (o.down || "#E5675F");
      el("line", { x1: x, x2: x, y1: y(b[2]), y2: y(b[3]), stroke: c, "stroke-width": 1, "stroke-linecap": "round" }, svg);
      var top = y(Math.max(b[1], b[4])), h = Math.max(1.2, Math.abs(y(b[1]) - y(b[4])));
      el("rect", { x: x - bw / 2, y: top, width: bw, height: h, rx: 1.2, fill: c }, svg);
    });
    // last price line + tag
    var last = bars[bars.length - 1][4], ly = y(last);
    el("line", { x1: 0, x2: plotW, y1: ly, y2: ly, stroke: o.accent || "#9575EA", "stroke-width": 1, "stroke-dasharray": "3 4", opacity: 0.9 }, svg);
    el("rect", { x: plotW + 2, y: ly - 10, width: padR - 4, height: 20, rx: 6, fill: o.accent || "#9575EA" }, svg);
    var lt = el("text", { x: plotW + padR / 2, y: ly + 4, "text-anchor": "middle", fill: o.accentInk || "#0B0916", "font-size": 10.5, "font-weight": 600, "font-family": "Inter, system-ui" }, svg);
    lt.textContent = Math.round(last).toLocaleString("en-US");
    // date labels
    var first = new Date(bars[0][0] * 1000), lastD = new Date(bars[bars.length - 1][0] * 1000);
    var opt = o.intraday ? { hour: "numeric", minute: "2-digit", timeZone: "America/New_York" } : { month: "short", day: "numeric", timeZone: "UTC" };
    [[4, first, "start"], [plotW - 4, lastD, "end"]].forEach(function (d) {
      var tx = el("text", { x: d[0], y: H - 6, "text-anchor": d[2], fill: o.text || "#8f88a6", "font-size": 10.5, "font-family": "Inter, system-ui" }, svg);
      tx.textContent = d[1].toLocaleString("en-US", opt);
    });
    return { last: last, prev: bars.length > 1 ? bars[bars.length - 2][4] : last };
  }

  function spark(svg, values, o) {
    o = o || {};
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var W = svg.clientWidth || 120, H = svg.clientHeight || 36;
    svg.setAttribute("viewBox", "0 0 " + W + " " + H);
    var hi = Math.max.apply(null, values), lo = Math.min.apply(null, values), span = hi - lo || 1;
    var pts = values.map(function (v, i) { return [i / (values.length - 1) * W, 3 + (hi - v) / span * (H - 6)]; });
    var d = pts.map(function (p, i) { return (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1); }).join(" ");
    if (o.fill) {
      var id = "sg" + Math.random().toString(36).slice(2, 7);
      var defs = el("defs", {}, svg), lg = el("linearGradient", { id: id, x1: 0, x2: 0, y1: 0, y2: 1 }, defs);
      el("stop", { offset: "0", "stop-color": o.fill, "stop-opacity": 0.28 }, lg);
      el("stop", { offset: "1", "stop-color": o.fill, "stop-opacity": 0 }, lg);
      el("path", { d: d + " L" + W + " " + H + " L0 " + H + " Z", fill: "url(#" + id + ")" }, svg);
    }
    el("path", { d: d, fill: "none", stroke: o.stroke || "currentColor", "stroke-width": o.width || 1.6, "stroke-linejoin": "round", "stroke-linecap": "round" }, svg);
    var lp = pts[pts.length - 1];
    el("circle", { cx: lp[0] - 1.5, cy: lp[1], r: 2.6, fill: o.stroke || "currentColor" }, svg);
  }
  window.RenChart = { candles: candles, spark: spark, fmt: fmt };
})();
