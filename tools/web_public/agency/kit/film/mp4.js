/* The smallest honest mp4 writer: one video track, constant frame rate, index first so it plays while it loads. Used by export.js with the phone's own
   encoder (WebCodecs), so a clip never leaves the phone and needs no upload. Tested against ffprobe (tests/test_w26_a-film.mjs). */
/* tells the player which colours the encoder really used, so a red caliper stays that red */
const PRI = { bt709: 1, bt470bg: 5, smpte170m: 6, bt2020: 9, smpte432: 12 }, TRC = { bt709: 1, smpte170m: 6, 'iec61966-2-1': 13 }, MTX = { rgb: 0, bt709: 1, bt470bg: 5, smpte170m: 6, 'bt2020-ncl': 9 };
const colr = c => c && PRI[c.primaries] && TRC[c.transfer] && c.matrix in MTX ? [box('colr', te.encode('nclx'), u16(PRI[c.primaries]), u16(TRC[c.transfer]), u16(MTX[c.matrix]), [c.fullRange ? 128 : 0])] : [];
const te = new TextEncoder();
const u32 = n => [n >>> 24, n >>> 16 & 255, n >>> 8 & 255, n & 255], u16 = n => [n >> 8 & 255, n & 255], z = n => new Array(n).fill(0);
function box(type, ...parts) { const ps = parts.map(p => p instanceof Uint8Array ? p : Uint8Array.from(p)); const len = 8 + ps.reduce((a, p) => a + p.length, 0), o = new Uint8Array(len); o.set(u32(len)); o.set(te.encode(type), 4); let i = 8; for (const p of ps) { o.set(p, i); i += p.length; } return o; }
const MX = [...u32(65536), ...z(12), ...u32(65536), ...z(12), ...u32(1073741824)];

/* samples: [{ data: Uint8Array, key: bool }] in show order; codec 'avc1...' with its avcC bytes, or 'vp09.PP.LL.DD' */
export function writeMp4({ width, height, fps, codec, description, color, samples }) {
  const n = samples.length, dur = Math.round(n / fps * 1000), total = samples.reduce((a, s) => a + s.data.length, 0);
  const vis = [...z(6), ...u16(1), ...z(16), ...u16(width), ...u16(height), ...u32(0x480000), ...u32(0x480000), ...z(4), ...u16(1), ...z(32), ...u16(24), 255, 255];
  let entry;
  if (codec.startsWith('avc1')) entry = box('avc1', vis, box('avcC', new Uint8Array(description)), ...colr(color));
  else { const [, p = '00', l = '40', d = '08'] = codec.split('.'); entry = box('vp09', vis, box('vpcC', [1, 0, 0, 0, +p, +l, (+d << 4) | (1 << 1), 1, 1, 1, 0, 0])); }
  const keys = samples.map((s, i) => s.key ? i + 1 : 0).filter(Boolean);
  const moov = off => box('moov', box('mvhd', z(12), u32(1000), u32(dur), u32(65536), [1, 0], z(10), MX, z(24), u32(2)),
    box('trak', box('tkhd', [0, 0, 0, 3], z(8), u32(1), z(4), u32(dur), z(16), MX, u32(width * 65536), u32(height * 65536)),
      box('mdia', box('mdhd', z(12), u32(fps * 1000), u32(n * 1000), [0x55, 0xc4, 0, 0]), box('hdlr', z(8), te.encode('vide'), z(12), te.encode('Film\0')),
        box('minf', box('vmhd', [0, 0, 0, 1], z(8)), box('dinf', box('dref', z(4), u32(1), box('url ', [0, 0, 0, 1]))),
          box('stbl', box('stsd', z(4), u32(1), entry), box('stts', z(4), u32(1), u32(n), u32(1000)), box('stss', z(4), u32(keys.length), keys.flatMap(u32)),
            box('stsc', z(4), u32(1), u32(1), u32(n), u32(1)), box('stsz', z(8), u32(n), samples.flatMap(s => u32(s.data.length))), box('stco', z(4), u32(1), u32(off)))))));
  const ftyp = box('ftyp', te.encode('isom'), u32(512), te.encode('isomiso2mp41')); const head = ftyp.length + moov(0).length + 8;
  const out = new Uint8Array(head + total); let i = 0; out.set(ftyp); i += ftyp.length; const m = moov(head); out.set(m, i); i += m.length; out.set(u32(total + 8), i); out.set(te.encode('mdat'), i + 4); i += 8;
  for (const s of samples) { out.set(s.data, i); i += s.data.length; } return out;
}
