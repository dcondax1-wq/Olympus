// The moving desktop: one window per screen, just above the wallpaper and under the desktop icons, on all spaces, never takes a click.
import AppKit
import AVFoundation
import ImageIO
import IOKit.ps

/// One film, one decoder: screens that show the same file share it. It runs while at least one of them can be seen.
final class Reel {
    private static var all: [String: Reel] = [:]
    let key: String, file: String, player = AVQueuePlayer(), looper: AVPlayerLooper; private var users = Set<ObjectIdentifier>(), seen = Set<ObjectIdentifier>()
    private init(_ k: String, _ u: URL) {
        key = k; file = u.lastPathComponent; player.isMuted = true; player.preventsDisplaySleepDuringVideoPlayback = false; player.allowsExternalPlayback = false
        let i = AVPlayerItem(url: u); i.preferredForwardBufferDuration = 1; looper = AVPlayerLooper(player: player, templateItem: i)
    }
    static func take(_ u: URL, _ s: Scene) -> Reel {
        let a = try? FileManager.default.attributesOfItem(atPath: u.path), k = "\(u.path) \(a?[.systemFileNumber] ?? 0) \(a?[.modificationDate] ?? 0)", r = all[k] ?? Reel(k, u); all[k] = r; r.users.insert(ObjectIdentifier(s)); return r
    }
    func run(_ on: Bool, _ s: Scene) { if on { seen.insert(ObjectIdentifier(s)) } else { seen.remove(ObjectIdentifier(s)) }; if seen.isEmpty { player.pause() } else { player.play() } }
    func leave(_ s: Scene) { run(false, s); users.remove(ObjectIdentifier(s)); if users.isEmpty { looper.disableLooping(); player.removeAllItems(); Reel.all[key] = nil } }
    var broken: Bool { looper.status == .failed || player.status == .failed || player.currentItem?.status == .failed }
}

/// One look on one screen: film (or its picture), soft edge, clock, Summit's front peak, widget card.
final class Scene {
    let look: Look, root = CALayer(), still = CALayer(), film = AVPlayerLayer(), clock = CALayer(), card = CALayer(), front = CALayer()
    var reel: Reel?, ready: NSKeyValueObservation?, cv: Canvas, poster: CGImage?, lastClock = "", lastCard = ""; var player: AVQueuePlayer? { reel?.player }

    init(_ l: Look, _ cv: Canvas) {
        look = l; self.cv = cv; root.frame = CGRect(origin: .zero, size: cv.points); root.masksToBounds = true
        poster = Files.picture(l.id).flatMap { Scene.load($0, max(cv.points.width, cv.points.height) * cv.px) }
        for x in [still, film, front] { x.frame = root.bounds; x.contentsGravity = .resizeAspectFill }; film.videoGravity = .resizeAspectFill; film.opacity = 0; still.contents = poster; still.backgroundColor = rgb(6, 6, 8)
        let a = CAGradientLayer(), b = CAGradientLayer(), p = cv.points
        a.frame = CGRect(x: 0, y: 0, width: p.width * 0.22, height: p.height); a.colors = [rgb(0, 0, 0, 0.30), rgb(0, 0, 0, 0)]; a.startPoint = CGPoint(x: 0, y: 0.5); a.endPoint = CGPoint(x: 1, y: 0.5)
        b.frame = CGRect(x: 0, y: 0, width: p.width, height: p.height * 0.2); b.colors = [rgb(0, 0, 0, 0.34), rgb(0, 0, 0, 0)]; b.startPoint = CGPoint(x: 0.5, y: 0); b.endPoint = CGPoint(x: 0.5, y: 1)
        if l.id == "summit" { front.contents = Files.picture("peak").flatMap { Scene.load($0, max(p.width, p.height) * cv.px) } }
        for x in [still, film, a, b, clock, front, card] { x.contentsScale = cv.px; x.actions = ["contents": NSNull(), "bounds": NSNull(), "position": NSNull()]; root.addSublayer(x) }
    }
    static func load(_ u: URL, _ most: CGFloat) -> CGImage? {
        guard let s = CGImageSourceCreateWithURL(u as CFURL, nil) else { return nil }
        return CGImageSourceCreateThumbnailAtIndex(s, 0, [kCGImageSourceCreateThumbnailFromImageAlways: true, kCGImageSourceThumbnailMaxPixelSize: min(most, 2560), kCGImageSourceShouldCacheImmediately: true, kCGImageSourceCreateThumbnailWithTransform: true] as CFDictionary)
    }
    func play(_ on: Bool) {
        if on, reel == nil, let u = Files.film(look.id, max(cv.points.width, cv.points.height) * cv.px) {
            let r = Reel.take(u, self); reel = r; film.player = r.player
            ready = film.observe(\.isReadyForDisplay, options: [.initial, .new]) { [weak self] f, _ in guard f.isReadyForDisplay else { return }
                DispatchQueue.main.async { guard let s = self, s.reel != nil else { return }; s.film.opacity = 1; DispatchQueue.main.asyncAfter(deadline: .now() + 0.8) { if s.film.opacity == 1 { s.still.contents = nil } } } }
        }
        reel?.run(on, self)
    }
    func stop() { ready = nil; film.player = nil; reel?.leave(self); reel = nil; film.opacity = 0; still.contents = poster }
    var broken: Bool { reel?.broken == true }
    func words(_ show: Bool, _ now: Date, _ f: Facts) {
        clock.isHidden = !show; card.isHidden = !show; guard show else { return }
        let (t, d) = clockWords(now), c = t + d, k = "\(f) \(cv.left) \(cv.right) \(cv.bottom)"
        if c != lastClock, let (i, r) = drawClock(look, cv, t, d) { lastClock = c; clock.frame = r; clock.contents = i }
        if k != lastCard, let (i, r) = drawCard(look, cv, f, poster) { lastCard = k; card.frame = r; card.contents = i }
    }
}

final class Desk {
    let id: CGDirectDisplayID, win: NSWindow, host = NSView(); private(set) var scene: Scene?, screen: NSScreen
    static func number(_ s: NSScreen) -> CGDirectDisplayID { (s.deviceDescription[NSDeviceDescriptionKey("NSScreenNumber")] as? NSNumber)?.uint32Value ?? 0 }
    init(_ s: NSScreen) {
        screen = s; id = Desk.number(s); win = NSWindow(contentRect: s.frame, styleMask: .borderless, backing: .buffered, defer: false)
        win.level = NSWindow.Level(rawValue: Int(CGWindowLevelForKey(.desktopWindow)) + 1); win.collectionBehavior = [.canJoinAllSpaces, .stationary, .ignoresCycle, .fullScreenNone]
        win.ignoresMouseEvents = true; win.hasShadow = false; win.isReleasedWhenClosed = false; win.animationBehavior = .none; win.canHide = false; win.backgroundColor = .black; win.title = appName
        host.layer = CALayer(); host.wantsLayer = true; win.contentView = host; win.setFrame(s.frame, display: true); win.orderFront(nil)
    }
    func canvas(_ s: NSScreen) -> Canvas { var c = Canvas(points: s.frame.size, px: s.backingScaleFactor); let v = s.visibleFrame, f = s.frame; c.left = (v.minX - f.minX) / c.scale; c.right = (f.maxX - v.maxX) / c.scale; c.bottom = (v.minY - f.minY) / c.scale; return c }
    func show(_ l: Look, fresh: Bool = false) {
        let cv = canvas(screen); if !fresh, let s = scene, s.look.id == l.id, s.cv.points == cv.points, s.cv.px == cv.px { s.cv = cv; return }
        let old = scene, new = Scene(l, cv); scene = new; host.layer?.addSublayer(new.root)
        if let o = old { let a = CABasicAnimation(keyPath: "opacity"); a.fromValue = 0; a.toValue = 1; a.duration = 0.6; new.root.add(a, forKey: "in"); DispatchQueue.main.asyncAfter(deadline: .now() + 0.7) { o.stop(); o.root.removeFromSuperlayer() } }
    }
    func move(_ s: NSScreen) { screen = s; if win.frame != s.frame { win.setFrame(s.frame, display: true) } }
    func close() { scene?.stop(); scene = nil; win.orderOut(nil); win.close() }
    /// true when other windows hide the whole space between menu bar and Dock (a full-screen or maximized window)
    func hidden(_ boxes: [CGRect]) -> Bool {
        if !win.occlusionState.contains(.visible) { return true }
        let top = NSScreen.screens.first?.frame.maxY ?? 0, v = screen.visibleFrame; return Desk.covers(boxes, CGRect(x: v.minX, y: top - v.maxY, width: v.width, height: v.height))
    }
    static func covers(_ boxes: [CGRect], _ r: CGRect) -> Bool {
        var free = 0; for i in 0..<24 { for j in 0..<16 { let p = CGPoint(x: r.minX + (CGFloat(i) + 0.5) / 24 * r.width, y: r.minY + (CGFloat(j) + 0.5) / 16 * r.height); if !boxes.contains(where: { $0.contains(p) }) { free += 1 } } }; return free <= 11       // 97 in 100
    }
    static func windows() -> [CGRect] {                                  // sizes only, no names and no contents: needs no permission
        (CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID) as? [[String: Any]] ?? []).compactMap { w in
            guard (w[kCGWindowLayer as String] as? Int ?? 1) == 0, (w[kCGWindowAlpha as String] as? Double ?? 0) > 0.9, let b = w[kCGWindowBounds as String] else { return nil }; return CGRect(dictionaryRepresentation: b as! CFDictionary) }
    }
}

enum Power {
    static func tooLow(onBattery: Bool, part: Double) -> Bool { onBattery && part < 0.20 }
    static var low: Bool {
        if ProcessInfo.processInfo.isLowPowerModeEnabled || ProcessInfo.processInfo.thermalState.rawValue >= ProcessInfo.ThermalState.serious.rawValue { return true }
        guard let i = IOPSCopyPowerSourcesInfo()?.takeRetainedValue(), let l = IOPSCopyPowerSourcesList(i)?.takeRetainedValue() as? [CFTypeRef] else { return false }
        for s in l { if let d = IOPSGetPowerSourceDescription(i, s)?.takeUnretainedValue() as? [String: Any], let n = d[kIOPSCurrentCapacityKey] as? Double, let m = d[kIOPSMaxCapacityKey] as? Double, m > 0, tooLow(onBattery: d[kIOPSPowerSourceStateKey] as? String == kIOPSBatteryPowerValue, part: n / m) { return true } }
        return false
    }
}
