// Neural Streams geometry (dp-ingest 2026-12-14, docs/DATAPORT.md). PURE: no DOM, no clock, no randomness -> node-testable
// (tests/test_dp_ingest.py). Input = dp/data/streams.json (tools/dp/learn.py: measured per-source, per-stage counts).
// The picture: each authorized source is a bundle of hair-thin strands that sweeps from its label into one trunk and runs through
// the six stage gates (received -> validated -> classified -> indexed -> linked -> available). A bundle's width encodes the chosen
// measured unit (records / bytes / events) on a square-root scale; the strands that stop at a gate peel off below the trunk
// (validation errors, duplicates, held back). Positions are stable: the same data and width always give the same layout.

export const STAGE_IDS = ['received', 'validated', 'classified', 'indexed', 'linked', 'available'];
export const UNIT_KEYS = { records: 'n', bytes: 'b', events: 'ev' };

// the measured value of one source at one stage in one unit (null = not measured: shown as missing, never as 0)
export function value(src, unit, stage) {
  const k = UNIT_KEYS[unit] || 'n';
  const m = src && src[k];
  if (!m || m[stage] == null || Number.isNaN(Number(m[stage]))) return null;
  return Number(m[stage]);
}

export const STOP_WORD = { error: 'failed checks', dup: 'duplicates', held: 'held back', other: 'stopped' };

// why strands stop at a stage: 'error' (validation / classification), 'dup' (already indexed), 'held' (privacy), 'other'
export function dropKind(stage) {
  if (stage === 'validated' || stage === 'classified') return 'error';
  if (stage === 'indexed') return 'dup';
  if (stage === 'available') return 'held';
  return 'other';
}

function cubic(p0, p1, p2, p3, t) {
  const u = 1 - t;
  return [
    u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0],
    u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1],
  ];
}

// a horizontal-tangent S curve from a to b, sampled (without its first point)
function sweep(a, b, steps = 10, bend = 0.5) {
  const dx = (b[0] - a[0]) * bend;
  const c1 = [a[0] + dx, a[1]];
  const c2 = [b[0] - dx, b[1]];
  const out = [];
  for (let i = 1; i <= steps; i++) out.push(cubic(a, c1, c2, b, i / steps));
  return out;
}

// a peel-off: leaves the trunk horizontally and bends down to `b` (vertical arrival)
function peel(a, b, steps = 10) {
  const c1 = [a[0] + (b[0] - a[0]) * 0.75, a[1]];
  const c2 = [b[0], a[1] + (b[1] - a[1]) * 0.35];
  const out = [];
  for (let i = 1; i <= steps; i++) out.push(cubic(a, c1, c2, b, i / steps));
  return out;
}

/**
 * layout(doc, unit, W, opts) -> { W, H, top, rowH, labelW, x0, gates, rows, strands, k, max }
 *  gates[g]   = { id, label, x, total, yTop, yBot }            (total = the sum over sources, null when nothing was measured)
 *  rows[i]    = { id, name, y, v0 (the received value), n0 (strands) }
 *  strands[]  = { src: i, j, pts: [[x, y], ...], cut: index where it leaves the trunk (-1 = reaches 'available'),
 *                 stage: the gate it stops at (null = none), kind: dropKind, end: the gate index the strand last passes }
 */
export function layout(doc, unit = 'records', W = 360, opts = {}) {
  const srcs = (doc && Array.isArray(doc.sources)) ? doc.sources : [];
  const stages = (doc && Array.isArray(doc.stages) && doc.stages.length) ? doc.stages.map((s) => s.id) : STAGE_IDS;
  const rowH = opts.rowH || 44;
  const top = opts.top || 12;
  const bottom = opts.bottom || 30;
  const labelW = Math.round(Math.min(opts.labelMax || 210, Math.max(opts.labelMin || 112, W * 0.33)));
  const x0 = labelW + 6;
  const right = W - (opts.padR || 14);
  const g0 = x0 + Math.max(64, (right - x0) * (opts.fan || 0.4));
  const step = stages.length > 1 ? (right - g0) / (stages.length - 1) : 0;
  const gx = stages.map((_, g) => Math.round((g0 + g * step) * 10) / 10);
  const H = top + srcs.length * rowH + bottom;
  const yc = top + (srcs.length * rowH) / 2;
  const hMax = Math.max(40, srcs.length * rowH * (opts.trunk || 0.42));
  const gap = opts.gap || 5;
  const sq = (v) => (v && v > 0 ? Math.sqrt(v) : 0);
  const v0 = srcs.map((s) => value(s, unit, stages[0]));
  const sum0 = v0.reduce((a, v) => a + sq(v), 0);
  const nonzero = v0.filter((v) => v && v > 0).length;
  const k = sum0 > 0 ? Math.max(0.0001, (hMax - gap * Math.max(0, nonzero - 1)) / sum0) : 0;
  const minW = 1.4;
  const wOf = (v) => (v && v > 0 ? Math.max(minW, k * Math.sqrt(v)) : 0);
  const per = opts.perStrand || 1.9;
  const maxN = opts.maxStrands || 36;
  const nOf = (w) => (w > 0 ? Math.max(1, Math.min(maxN, Math.round(w / per))) : 0);

  // widths + strand counts per source and gate (monotone: a strand never comes back)
  const W2 = srcs.map((s) => stages.map((st) => wOf(value(s, unit, st))));
  const N2 = W2.map((ws) => {
    const ns = [];
    ws.forEach((w, g) => ns.push(g === 0 ? nOf(w) : Math.min(ns[g - 1], nOf(w))));
    return ns;
  });
  // the trunk at each gate: sources stacked in order, centred on yc
  const slots = stages.map((_, g) => {
    let total = 0;
    let live = 0;
    srcs.forEach((_s, i) => { if (W2[i][g] > 0) { total += W2[i][g]; live++; } });
    total += gap * Math.max(0, live - 1);
    let y = yc - total / 2;
    const tops = srcs.map((_s, i) => {
      const t = y;
      if (W2[i][g] > 0) y += W2[i][g] + gap;
      return t;
    });
    return { tops, yTop: yc - total / 2, yBot: yc + total / 2 };
  });
  const gates = stages.map((id, g) => {
    const vals = srcs.map((s) => value(s, unit, id)).filter((v) => v != null);
    const st = (doc && doc.stages && doc.stages[g]) || {};
    let stopped = null;
    if (g > 0) {
      srcs.forEach((s) => {
        const a = value(s, unit, stages[g - 1]);
        const b = value(s, unit, id);
        if (a != null && b != null) stopped = (stopped || 0) + Math.max(0, a - b);
      });
    }
    return { id, label: st.label || id, x: gx[g], total: vals.length ? vals.reduce((a, v) => a + v, 0) : null,
      stopped, why: g > 0 ? STOP_WORD[dropKind(id)] : null, yTop: slots[g].yTop, yBot: slots[g].yBot };
  });
  const rows = srcs.map((s, i) => ({ id: s.id, name: s.name, y: top + i * rowH + rowH / 2, v0: v0[i], n0: N2[i][0] }));

  const strands = [];
  const dropRank = stages.map(() => 0);
  srcs.forEach((s, i) => {
    const n0 = N2[i][0];
    if (!n0) return;
    for (let j = 0; j < n0; j++) {
      const start = [x0, rows[i].y];          // every strand leaves its source node (a hub), then fans out into the trunk
      const bend = 0.42 + (((j * 37 + i * 11) % 13) / 13) * 0.22;   // fixed per strand: organic, never random
      const pts = [start];
      let prev = start;
      let cut = -1;
      let stage = null;
      let end = 0;
      for (let g = 0; g < stages.length; g++) {
        const n = N2[i][g];
        if (j < n) {
          const jit = ((((j * 53 + g * 17 + i * 29) % 19) / 19) - 0.5) * 0.7;   // fixed, uneven spacing: strands, not a pipe
          const y = slots[g].tops[i] + (j + 0.5 + (n > 2 ? jit : 0)) * (W2[i][g] / n);
          const p = [gx[g], y];
          pts.push(...sweep(prev, p, g === 0 ? 16 : 8, g === 0 ? bend : 0.5));
          prev = p;
          end = g;
        } else {
          // stops before gate g: peel below the trunk, short of the gate
          cut = pts.length - 1;
          stage = stages[g];
          const r = dropRank[g]++;
          const yEnd = Math.min(H - 70, slots[g].yBot + 22 + (r % 18) * 2.4 + Math.floor(r / 18) * 1.1);
          const xEnd = gx[g] - Math.min(10, step * 0.3) + (r % 5) * 0.8;
          pts.push(...peel(prev, [xEnd, yEnd], 9));
          break;
        }
      }
      strands.push({ src: i, j, pts, cut, stage, kind: stage ? dropKind(stage) : null, end });
    }
  });
  return { W, H, top, rowH, labelW, x0, gates, rows, strands, k, unit, max: hMax };
}

// cumulative arc lengths of a polyline (for particles that travel along a strand)
export function arc(pts) {
  const L = [0];
  for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  return L;
}

// the point at fraction f (0..1) of the polyline's length up to index `upto` (inclusive)
export function along(pts, L, f, upto = pts.length - 1) {
  const total = L[upto];
  const d = Math.max(0, Math.min(1, f)) * total;
  let i = 1;
  while (i <= upto && L[i] < d) i++;
  if (i > upto) return pts[upto].slice();
  const t = (d - L[i - 1]) / ((L[i] - L[i - 1]) || 1);
  return [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * t, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * t];
}

// which gate an event reaches: a new connection is made at 'linked'; everything else ends 'available'
export function eventStage(ev) {
  return ev && ev.k === 'link' ? 'linked' : 'available';
}

// the replay plan: the newest real events (oldest of them first), each on a strand of its own source; never invented
export function replayPlan(doc, lay, n = 12) {
  const ids = (doc.sources || []).map((s) => s.id);
  const evs = (doc.recent || []).slice(0, n).slice().reverse();
  const plan = [];
  evs.forEach((ev, q) => {
    const i = ids.indexOf(ev.s);
    if (i < 0) return;
    const gi = STAGE_IDS.indexOf(eventStage(ev));
    const cands = lay.strands.filter((st) => st.src === i && st.cut === -1 && st.end >= gi);
    if (!cands.length) return;
    const st = cands[(q * 7) % cands.length];
    // the index of the first point at the target gate
    const gx = lay.gates[gi].x;
    let upto = st.pts.length - 1;
    for (let p = 0; p < st.pts.length; p++) { if (st.pts[p][0] >= gx - 0.01) { upto = p; break; } }
    plan.push({ ev, strand: st, upto, q });
  });
  return plan;
}

// time label for an event: date-only values stay dates (no timezone shift); timestamps show the phone's local time
export function timeLabel(t, locale = 'en-US', tz) {
  if (!t) return 'date unknown';
  const s = String(t);
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s);
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  if (m) return `${MON[Number(m[2]) - 1]} ${Number(m[3])}, ${m[1]}`;
  const d = new Date(s);
  if (Number.isNaN(d.getTime())) return s;
  const o = { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' };
  if (tz) o.timeZone = tz;
  return d.toLocaleString(locale, o);
}

// freshness on this device: newest item vs the source's own threshold (hours). Never "running": only how old the data is.
export function freshness(src, nowMs) {
  if (!src) return { state: 'unknown', ageH: null };
  if (src.phone_only) return { state: 'phone-only', ageH: null };
  if (!src.observed_at) return { state: (src.n && src.n.received > 0) ? 'no valid data' : 'no data', ageH: null };
  const s = String(src.observed_at);
  const ms = Date.parse(/^\d{4}-\d{2}-\d{2}$/.test(s) ? `${s}T12:00:00Z` : s);
  if (!Number.isFinite(ms)) return { state: 'unknown', ageH: null };
  const ageH = Math.max(0, (nowMs - ms) / 3600000);
  const th = src.threshold_h;
  return { state: th == null ? 'current' : (ageH <= th ? 'current' : 'stale'), ageH, th };
}
