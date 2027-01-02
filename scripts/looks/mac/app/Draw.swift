// Draws the clock and the widget card exactly as the style sheet does: same fonts, sizes, line boxes, glass and ring.
import AppKit
import CoreText

/// A screen measured in design units: the design is 1512 x 982 and is scaled to the real screen; things keep their distance to the edges.
struct Canvas {
    let points: CGSize, scale: CGFloat, px: CGFloat                       // real size, real points for one design unit, pixels for one point
    var left: CGFloat = 0, right: CGFloat = 0, bottom: CGFloat = 0        // room the Dock takes, in design units
    init(points: CGSize, px: CGFloat) { self.points = points; self.px = px; scale = min(points.width / 1512, points.height / 982) }
    var size: CGSize { CGSize(width: points.width / scale, height: points.height / scale) }
    /// where a 16:10 film lies when it fills the screen, in design units
    func film(_ aspect: CGFloat = 1.6) -> CGRect { let s = size, h = max(s.height, s.width / aspect); return CGRect(x: (s.width - h * aspect) / 2, y: (s.height - h) / 2, width: h * aspect, height: h) }
    /// design rectangle (from the top) -> layer rectangle (from the bottom), in real points
    func layer(_ r: CGRect) -> CGRect { CGRect(x: r.minX * scale, y: points.height - r.maxY * scale, width: r.width * scale, height: r.height * scale) }
}

private var fontCache: [String: CTFont] = [:]
func font(_ f: Face, _ size: CGFloat) -> CTFont {
    let k = "\(f.file) \(f.axes.sorted { $0.key < $1.key }) \(size)"; if let c = fontCache[k] { return c }
    var d = CTFontDescriptorCreateWithAttributes([kCTFontFamilyNameAttribute: "Helvetica Neue"] as CFDictionary)
    if let u = Bundle.main.url(forResource: f.file, withExtension: "ttf", subdirectory: "fonts"), let all = CTFontManagerCreateFontDescriptorsFromURL(u as CFURL) as? [CTFontDescriptor], let one = all.first { d = one }
    if !f.axes.isEmpty {
        let v = Dictionary(uniqueKeysWithValues: f.axes.map { (NSNumber(value: $0.key.utf8.reduce(UInt32(0)) { $0 << 8 | UInt32($1) }), NSNumber(value: $0.value)) })
        d = CTFontDescriptorCreateCopyWithAttributes(d, [kCTFontVariationAttribute: v, kCTFontOpticalSizeAttribute: "none"] as CFDictionary)
    }
    let r = CTFontCreateWithFontDescriptor(d, size, nil); fontCache[k] = r; return r
}

/// A see-through picture whose coordinates are design units from the top left.
final class Pen {
    let c: CGContext, area: CGRect, k: CGFloat
    init?(_ area: CGRect, pixelsPerUnit k: CGFloat) {
        self.area = area; self.k = k
        guard let c = CGContext(data: nil, width: Int((area.width * k).rounded(.up)), height: Int((area.height * k).rounded(.up)), bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpace(name: CGColorSpace.sRGB)!,
                                bitmapInfo: CGImageAlphaInfo.premultipliedFirst.rawValue | CGBitmapInfo.byteOrder32Little.rawValue) else { return nil }
        self.c = c; c.translateBy(x: 0, y: CGFloat(c.height)); c.scaleBy(x: k, y: -k); c.translateBy(x: -area.minX, y: -area.minY); c.setShouldSmoothFonts(false); c.interpolationQuality = .high
    }
    func line(_ s: String, _ w: Words) -> CTLine {
        CTLineCreateWithAttributedString(NSAttributedString(string: s, attributes: [.init(kCTFontAttributeName as String): font(w.face, w.size), .init(kCTKernAttributeName as String): w.track, .init(kCTForegroundColorAttributeName as String): w.color]))
    }
    static func box(_ w: Words) -> (up: CGFloat, height: CGFloat) {       // how far the base line is under the top of the line box, and the box's height
        let f = font(w.face, w.size), a = CTFontGetAscent(f).rounded(), d = CTFontGetDescent(f).rounded(), h = w.line ?? a + d + CTFontGetLeading(f); return ((h - a - d) / 2 + a, h)
    }
    func width(_ s: String, _ w: Words) -> CGFloat { CGFloat(CTLineGetTypographicBounds(line(s, w), nil, nil, nil)) }
    func put(_ s: String, _ w: Words, x: CGFloat, base: CGFloat, room: CGFloat = .infinity) {
        var w2 = w; while width(s, w2) > room && w2.size > 11 { w2 = Words(face: w.face, size: w2.size - 0.5, track: w.track, color: w.color, line: w.line, glow: w.glow) }
        c.saveGState(); c.textMatrix = CGAffineTransform(scaleX: 1, y: -1); if let g = w.glow { c.setShadow(offset: .zero, blur: g.1 * k, color: g.0) }
        c.textPosition = CGPoint(x: x, y: base); let l = line(s, w2); CTLineDraw(width(s, w2) > room ? (CTLineCreateTruncatedLine(l, Double(room), .end, line("…", w2)) ?? l) : l, c); c.restoreGState()
    }
    func picture(_ i: CGImage, _ r: CGRect) { c.saveGState(); c.translateBy(x: r.minX, y: r.maxY); c.scaleBy(x: 1, y: -1); c.draw(i, in: CGRect(origin: .zero, size: r.size)); c.restoreGState() }
    func fade(_ a: CGColor, _ b: CGColor, _ r: CGRect, degrees: CGFloat) {       // linear-gradient(<degrees>, a, b) of a style sheet
        let t = degrees * .pi / 180, d = CGVector(dx: sin(t), dy: -cos(t)), l = (abs(r.width * d.dx) + abs(r.height * d.dy)) / 2, g = CGGradient(colorsSpace: CGColorSpace(name: CGColorSpace.sRGB)!, colors: [a, b] as CFArray, locations: [0, 1])!
        c.drawLinearGradient(g, start: CGPoint(x: r.midX - d.dx * l, y: r.midY - d.dy * l), end: CGPoint(x: r.midX + d.dx * l, y: r.midY + d.dy * l), options: [.drawsBeforeStartLocation, .drawsAfterEndLocation])
    }
    var image: CGImage? { c.makeImage() }
}

/// The poster as it lies behind the card, blurred like frosted glass (26 units), once per look: nothing to blur while the film runs.
func frosted(_ poster: CGImage, _ cv: Canvas, _ r: CGRect) -> CGImage? {
    let q: CGFloat = 0.25, pad: CGFloat = 84, a = r.insetBy(dx: -pad, dy: -pad); guard let p = Pen(a, pixelsPerUnit: q) else { return nil }
    p.picture(poster, cv.film(CGFloat(poster.width) / CGFloat(poster.height))); shade(p, cv)
    let w = p.c.width, h = p.c.height, n = p.c.bytesPerRow; guard let raw = p.c.data?.assumingMemoryBound(to: UInt8.self) else { return nil }
    let s = 26 * q, m = Int(s * 3), g = (-m...m).map { exp(-Float($0 * $0) / Float(2 * s * s)) }, sum = g.reduce(0, +); var t = [Float](repeating: 0, count: w * h * 3), o = t
    for y in 0..<h { for x in 0..<w { for c in 0..<3 { var v: Float = 0; for i in -m...m { v += g[i + m] * Float(raw[y * n + min(max(x + i, 0), w - 1) * 4 + c]) }; t[(y * w + x) * 3 + c] = v / sum } } }
    for y in 0..<h { for x in 0..<w { for c in 0..<3 { var v: Float = 0; for i in -m...m { v += g[i + m] * t[(min(max(y + i, 0), h - 1) * w + x) * 3 + c] }; o[(y * w + x) * 3 + c] = v / sum } } }
    for y in 0..<h { for x in 0..<w { for c in 0..<3 { raw[y * n + x * 4 + c] = UInt8(min(max(o[(y * w + x) * 3 + c], 0), 255)) }; raw[y * n + x * 4 + 3] = 255 } }
    return p.image
}
/// The soft dark edge on the left and at the bottom that lies over every film.
func shade(_ p: Pen, _ cv: Canvas) {
    let s = cv.size; p.c.saveGState(); p.c.clip(to: CGRect(x: 0, y: 0, width: s.width * 0.22, height: s.height)); p.fade(rgb(0, 0, 0, 0.30), rgb(0, 0, 0, 0), CGRect(x: 0, y: 0, width: s.width * 0.22, height: s.height), degrees: 90); p.c.restoreGState()
    p.c.saveGState(); let b = CGRect(x: 0, y: s.height * 0.8, width: s.width, height: s.height * 0.2); p.c.clip(to: b); p.fade(rgb(0, 0, 0, 0.34), rgb(0, 0, 0, 0), b, degrees: 0); p.c.restoreGState()
}

/// The clock: picture and where it lies (real points, from the bottom left).
func drawClock(_ l: Look, _ cv: Canvas, _ time: String, _ day: String) -> (CGImage, CGRect)? {
    guard let m = Pen(CGRect(x: 0, y: 0, width: 1, height: 1), pixelsPerUnit: 1) else { return nil }
    let w1 = m.width(time, l.time), w2 = m.width(day, l.day), above = l.dayGap < 0, w = above ? w1 : max(w1, w2), b1 = Pen.box(l.time), b2 = Pen.box(l.day); var f: CGFloat = 1, x: CGFloat = 0, y = l.top; let s = cv.size
    switch l.across {
    case .left(let d): x = d + cv.left
    case .right(let d): x = s.width - d - cv.right - w
    case .middle: x = (s.width - w) / 2
    case .film(let u): let r = cv.film(); f = r.height / 982; x = r.minX + u * r.width - w * f / 2; y = r.minY + l.top * f       // as big as the mountain is, wherever the screen cuts the film
    }
    let all = CGRect(x: min(0, (w - w2) / 2), y: above ? l.dayGap : 0, width: max(w, w2), height: above ? b1.height - l.dayGap : b1.height + l.dayGap + b2.height).insetBy(dx: -(l.time.glow.map { $0.1 * 1.6 } ?? 20), dy: -(l.time.glow.map { $0.1 * 1.6 } ?? 20))
    guard let p = Pen(all, pixelsPerUnit: cv.scale * cv.px * f) else { return nil }
    let mid: Bool; switch l.across { case .middle, .film: mid = true; default: mid = false }
    p.put(time, l.time, x: mid ? (w - w1) / 2 : 0, base: b1.up); p.put(day, l.day, x: mid ? (w - w2) / 2 : 0, base: (above ? l.dayGap : b1.height + l.dayGap) + b2.up)
    guard let i = p.image else { return nil }; return (i, cv.layer(CGRect(x: x + all.minX * f, y: y + all.minY * f, width: all.width * f, height: all.height * f)))
}

/// What the card says.
struct Facts { var ring: CGFloat, head: String, big: String, foot: String; var pay: (ring: CGFloat, big: String, foot: String)?; var next: [(String, String)] }

func drawCard(_ l: Look, _ cv: Canvas, _ f: Facts, _ poster: CGImage?) -> (CGImage, CGRect)? {
    let g = l.glass, W: CGFloat = 330, side: CGFloat = 22, top: CGFloat = 20, gap: CGFloat = 16, ring: CGFloat = 58, strut = Words(face: g.small, size: g.strut, line: g.strut * 1.3)
    let grey = white(0.72), small = Words(face: g.small, size: 14, color: grey, line: 18.2), bold = Words(face: g.bold, size: 14, line: 18.2), big = Words(face: g.big, size: g.bigSize, track: -0.02 * g.bigSize, line: g.bigSize * 1.15)
    let rowH = max(ring, strut.line! * 2 + big.line!), rows = f.pay == nil ? 1 : 2, nextH = f.next.isEmpty ? 0 : CGFloat(f.next.count) * 18.2 + CGFloat(f.next.count - 1) * 6 + gap, H = top * 2 + CGFloat(rows) * rowH + CGFloat(rows - 1) * gap + nextH, s = cv.size
    let card = CGRect(x: s.width - g.right - cv.right - W, y: g.fromTop ?? s.height - max(112, cv.bottom + 24) - H, width: W, height: H), pad: CGFloat = g.cut > 0 ? 2 : 92
    guard let p = Pen(card.insetBy(dx: -pad, dy: -pad), pixelsPerUnit: cv.scale * cv.px) else { return nil }; let c = p.c, shape = CGMutablePath()
    if g.cut > 0 { shape.addLines(between: [CGPoint(x: card.minX + g.cut, y: card.minY), CGPoint(x: card.maxX, y: card.minY), CGPoint(x: card.maxX, y: card.maxY - g.cut), CGPoint(x: card.maxX - g.cut, y: card.maxY), CGPoint(x: card.minX, y: card.maxY), CGPoint(x: card.minX, y: card.minY + g.cut)]); shape.closeSubpath() }
    else { shape.addPath(CGPath(roundedRect: card, cornerWidth: g.radius, cornerHeight: g.radius, transform: nil)) }
    if g.shade.alpha > 0 { c.saveGState(); c.addRect(p.area); c.addPath(shape); c.clip(using: .evenOdd); c.setShadow(offset: CGSize(width: 0, height: -24 * p.k), blur: 60 * p.k, color: g.shade); c.addPath(shape); c.setFillColor(rgb(0, 0, 0)); c.fillPath(); c.restoreGState() }
    c.saveGState(); c.addPath(shape); c.clip()
    if let b = poster.flatMap({ frosted($0, cv, card) }) { p.picture(b, card.insetBy(dx: -84, dy: -84)) }
    p.fade(g.from, g.to, card, degrees: 160)
    if let t = g.top { c.addRect(p.area); c.addPath(shape.copy(using: [CGAffineTransform(translationX: 0, y: 1)])!); c.setFillColor(t); c.fillPath(using: .evenOdd) }
    c.addPath(g.cut > 0 ? CGPath(roundedRect: card, cornerWidth: 4, cornerHeight: 4, transform: nil) : shape); c.setStrokeColor(g.edge); c.setLineWidth(2); c.strokePath(); c.restoreGState()
    var y = card.minY + top; let x = card.minX + side
    func row(_ part: CGFloat, _ a: String, _ b: String, _ d: String) {
        let o = CGPoint(x: x + ring / 2, y: y + rowH / 2), r = 35 * ring / 80; c.setLineWidth(7 * ring / 80); c.setStrokeColor(white(0.14)); c.addArc(center: o, radius: r, startAngle: 0, endAngle: .pi * 2, clockwise: false); c.strokePath()
        c.saveGState(); c.setLineCap(.round); c.setStrokeColor(l.accent); c.setShadow(offset: .zero, blur: 2 * 5 * ring / 80 * p.k, color: l.accent); c.addArc(center: o, radius: r, startAngle: -.pi / 2, endAngle: -.pi / 2 + .pi * 2 * min(max(part, 0.001), 0.9999), clockwise: false); c.strokePath(); c.restoreGState()
        let tx = x + ring + 18, room = card.maxX - side - tx, up = Pen.box(strut).up; var t = y + (rowH - strut.line! * 2 - big.line!) / 2
        p.put(a, small, x: tx, base: (t + up - 0.2).rounded(), room: room); t += strut.line!; p.put(b, big, x: tx, base: (t + Pen.box(big).up - 0.2).rounded(), room: room); t += big.line!; p.put(d, small, x: tx, base: (t + up - 0.2).rounded(), room: room); y += rowH + gap
    }
    row(f.ring, f.head, f.big, f.foot); if let q = f.pay { row(q.ring, "ATLAS first payout", q.big, q.foot) }
    let col = f.next.map { p.width($0.0, small) }.max() ?? 0
    for (d, t) in f.next { let b = (y + Pen.box(small).up - 0.2).rounded(); p.put(d, small, x: x, base: b); p.put(t, bold, x: x + col + 14, base: b, room: card.maxX - side - x - col - 14); y += 24.2 }
    guard let i = p.image else { return nil }; return (i, cv.layer(card.insetBy(dx: -pad, dy: -pad)))
}
