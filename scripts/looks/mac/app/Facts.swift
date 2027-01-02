// What the widgets say. Same rules as the PC's desktop widgets: NQ hours, the next two items, ATLAS to its first payout. No number found = the row is not shown.
import Foundation
import ImageIO

let newYork = TimeZone(identifier: "America/New_York")!
private func part(_ f: String, _ zone: TimeZone = .current) -> DateFormatter { let d = DateFormatter(); d.locale = Locale(identifier: "en_US_POSIX"); d.timeZone = zone; d.dateFormat = f; return d }

final class News {
    var closed: Set<String> = ["2026-12-25", "2027-01-01", "2027-03-26", "2027-12-24"], next: [(end: Date, day: String, what: String)] = [], profit: Double?
    let keep: URL; var changed: () -> Void = {}
    init(_ folder: URL) { keep = folder; for k in ["next", "board"] { if let d = try? Data(contentsOf: folder.appendingPathComponent(k + ".json")) { _ = read(d, k) } } }

    func read(_ d: Data, _ k: String) -> Bool {
        guard let j = (try? JSONSerialization.jsonObject(with: d)) as? [String: Any] else { return false }
        if k == "next" {
            if let n = j["next"] as? [[String: Any]] { next = n.compactMap { e in guard let t = e["t"] as? String, let w = ISO8601DateFormatter().date(from: t), let a = e["d"] as? String, let x = e["x"] as? String else { return nil }; return (w, a, x) } }
            if let c = j["closed"] as? [String] { closed = Set(c) }
        } else { for a in j["accounts"] as? [[String: Any]] ?? [] where a["key"] as? String == "atlas" && a["stage"] as? String == "funded" { if let b = a["balance"] as? Double { profit = b > 10000 ? b - 25000 : b } } }
        return true
    }
    func ask() {                                                         // every 15 minutes, read only; the last good answer stays on disk
        for (k, p) in [("next", "scripts/desk/next.json")] + (showPay ? [("board", "tools/web_public/board/board.json")] : []) {
            var q = URLRequest(url: URL(string: wordsBase + p)!); q.cachePolicy = .reloadIgnoringLocalCacheData; q.timeoutInterval = 30
            URLSession.shared.dataTask(with: q) { d, r, _ in guard let d = d, (r as? HTTPURLResponse)?.statusCode == 200 else { return }
                DispatchQueue.main.async { if self.read(d, k) { try? d.write(to: self.keep.appendingPathComponent(k + ".json"), options: .atomic); self.changed() } } }.resume()
        }
    }
    // NQ: Sunday 6 PM to Friday 5 PM New York time, an hour off each day at 5 PM, and the closed days
    func open(_ t: Date) -> Bool {
        var c = Calendar(identifier: .gregorian); c.timeZone = newYork; let p = c.dateComponents([.weekday, .hour, .minute], from: t), m = p.hour! * 60 + p.minute!, d = p.weekday!
        if closed.contains(part("yyyy-MM-dd", newYork).string(from: m >= 1080 ? c.date(byAdding: .day, value: 1, to: t)! : t)) { return false }       // after 6 PM it is the next day's session
        if d == 7 { return false }; if d == 1 { return m >= 1080 }; if d == 6 { return m < 1020 }; return m < 1020 || m >= 1080
    }
    func facts(_ now: Date) -> Facts {
        let on = open(now), q = 900.0; var t = Date(timeIntervalSince1970: (floor(now.timeIntervalSince1970 / q) + 1) * q), n = 0; while n < 700 && open(t) == on { t += q; n += 1 }
        let m = Int((t.timeIntervalSince(now) / 60).rounded(.up)), d = m / 1440, h = m / 60 % 24, left = (d > 0 ? "\(d)d " : "") + (d > 0 || h > 0 ? "\(h)h " : "") + "\(m % 60)m"
        var f = Facts(ring: max(0.03, 1 - CGFloat(m) / (on ? 1380 : 2940)), head: on ? "NQ closes in" : "NQ opens in", big: left, foot: part("EEEE h:mm a", newYork).string(from: t) + " ET", pay: nil, next: next.filter { $0.end > now }.prefix(2).map { ($0.day, $0.what) })
        if showPay, let p = profit { let go = 1350 - p, n = NumberFormatter(); n.numberStyle = .decimal; n.maximumFractionDigits = 0; n.locale = Locale(identifier: "en_US")
            f.pay = (CGFloat(max(0, p) / 1350), go > 0 ? "$\(n.string(from: go as NSNumber)!) to go" : "Ready", go > 0 ? "It pays $250 at $1,350" : "Ask Claude for the next click") }
        return f
    }
}
func clockWords(_ t: Date) -> (String, String) { (part("h:mm").string(from: t), part("EEEE, MMMM d").string(from: t)) }

/// The films and pictures of the looks, kept in the app's own folder. Asks only for what is missing or newer.
enum Files {
    static let home = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/Olympus Looks"), folder = home.appendingPathComponent("files")
    static var base: String { ProcessInfo.processInfo.environment["OLY_LOOKS"] ?? UserDefaults.standard.string(forKey: "base") ?? filesBase }
    /// the film for a screen this many pixels wide: the sharp one for a MacBook screen, the normal one for the rest, and either one before none
    static func sizes(_ px: CGFloat) -> [Int] { px > 2200 ? [2880, 1920] : [1920, 2880] }
    static func film(_ l: String, _ px: CGFloat) -> URL? { sizes(px).map { folder.appendingPathComponent("\(l)-\($0).mp4") }.first { FileManager.default.fileExists(atPath: $0.path) } }
    /// how wide the screens of this Mac are, in pixels
    static func screens() -> [CGFloat] {
        var ids = [CGDirectDisplayID](repeating: 0, count: 16), n: UInt32 = 0; CGGetActiveDisplayList(16, &ids, &n)
        let w = ids.prefix(Int(n)).compactMap { CGDisplayCopyDisplayMode($0) }.map { CGFloat(max($0.pixelWidth, $0.pixelHeight)) }; return w.isEmpty ? [1920] : w
    }
    static var wanted: [Int] { Set(screens().map { sizes($0)[0] }).sorted(by: >) }
    static func picture(_ n: String) -> URL? { ["webp", "jpg", "png"].map { folder.appendingPathComponent(n + "." + $0) }.first { FileManager.default.fileExists(atPath: $0.path) } }
    static func good(_ u: URL, _ n: String) -> Bool {
        if n.hasSuffix(".mp4") { guard let h = try? FileHandle(forReadingFrom: u), let d = try? h.read(upToCount: 12) else { return false }; return d.count == 12 && d[4..<8] == Data("ftyp".utf8) }
        guard let s = CGImageSourceCreateWithURL(u as CFURL, nil), let p = CGImageSourceCopyPropertiesAtIndex(s, 0, nil) as? [CFString: Any] else { return false }; return (p[kCGImagePropertyPixelWidth] as? Int ?? 0) > 100
    }
    /// one file: true when something new arrived
    private static func get(_ n: String) async -> Bool? {
        let to = folder.appendingPathComponent(n), mark = folder.appendingPathComponent(n + ".tag"), fm = FileManager.default, b = base
        func take(_ tmp: URL) -> Bool { guard good(tmp, n) else { return false }; let new = folder.appendingPathComponent(n + ".new"); try? fm.removeItem(at: new); guard (try? fm.copyItem(at: tmp, to: new)) != nil else { return false }; return rename(new.path, to.path) == 0 }
        if !b.hasPrefix("http") {
            let u = URL(fileURLWithPath: b).appendingPathComponent(n); guard fm.fileExists(atPath: u.path) else { return nil }
            if fm.contentsEqual(atPath: u.path, andPath: to.path) { return false }; return take(u) ? true : nil
        }
        guard let u = URL(string: (b.hasSuffix("/") ? b : b + "/") + n) else { return nil }
        var q = URLRequest(url: u); q.cachePolicy = .reloadIgnoringLocalCacheData; q.timeoutInterval = 60
        if fm.fileExists(atPath: to.path), let t = try? String(contentsOf: mark, encoding: .utf8) { q.setValue(t, forHTTPHeaderField: "If-None-Match") }
        guard let (tmp, r) = try? await URLSession.shared.download(for: q), let h = r as? HTTPURLResponse else { return nil }; defer { try? fm.removeItem(at: tmp) }
        if h.statusCode == 304 { return false }; guard h.statusCode == 200, take(tmp) else { return nil }
        try? (h.value(forHTTPHeaderField: "ETag") ?? "").write(to: mark, atomically: true, encoding: .utf8); return true
    }
    /// all pictures, then the films (only the look that goes on first when `one`); tells about every new file as it arrives
    static func bring(one: Bool = false, _ got: @escaping (String) -> Void = { _ in }) async {
        try? FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true); let fm = FileManager.default
        let first = UserDefaults.standard.string(forKey: "look") ?? firstLook, all = looks.filter { $0.id == first } + looks.filter { $0.id != first }
        for l in all {
            for n in ["webp", "jpg"] { if let r = await get("\(l.id).\(n)") { if r { got("\(l.id).\(n)") }; break } }
            if l.id == "summit", await get("peak.webp") == true { got("peak.webp") }
        }
        for l in one ? Array(all.prefix(1)) : all { for w in wanted { for s in w == 2880 ? [2880, 1920] : [1920] {
            let n = "\(l.id)-\(s).mp4"; if let r = await get(n) { if r { got(n) }; break }; if fm.fileExists(atPath: folder.appendingPathComponent(n).path) { break }
        } } }
    }
}
