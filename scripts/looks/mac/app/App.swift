// The program in the menu bar: keeps the desks, the clock, the film and the switcher going.
import AppKit

let prefs = UserDefaults.standard
let doName = Notification.Name(appID + ".do")

final class App: NSObject, NSApplicationDelegate, NSMenuDelegate {
    var item: NSStatusItem!, desks: [Desk] = [], news = News(Files.home), locked = false, asleep = false, minute: Timer?, beat: Timer?, settle: DispatchWorkItem?, repaired = Date.distantPast, fetching = false, sizes: [Int] = [], paused: [CGDirectDisplayID: Bool] = [:]
    var now: Look { look(prefs.string(forKey: "look") ?? firstLook) }

    func applicationDidFinishLaunching(_ n: Notification) {
        prefs.register(defaults: ["widgets": true, "moving": true]); try? FileManager.default.createDirectory(at: Files.folder, withIntermediateDirectories: true)
        item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength); item.button?.image = App.peak(); item.button?.toolTip = appName; item.button?.setAccessibilityLabel(appName); item.autosaveName = "looks"
        let m = NSMenu(); m.delegate = self; m.autoenablesItems = false; item.menu = m
        screens(); news.changed = { [weak self] in self?.words() }
        let w = NSWorkspace.shared.notificationCenter, d = DistributedNotificationCenter.default(), c = NotificationCenter.default, main = OperationQueue.main
        w.addObserver(forName: NSWorkspace.screensDidSleepNotification, object: nil, queue: main) { _ in self.asleep = true; self.pulse() }
        for n in [NSWorkspace.screensDidWakeNotification, NSWorkspace.didWakeNotification, NSWorkspace.sessionDidBecomeActiveNotification] { w.addObserver(forName: n, object: nil, queue: main) { _ in self.asleep = false; self.words(); self.news.ask(); self.pulse() } }
        w.addObserver(forName: NSWorkspace.sessionDidResignActiveNotification, object: nil, queue: main) { _ in self.asleep = true; self.pulse() }
        for n in [NSWorkspace.activeSpaceDidChangeNotification, NSWorkspace.didActivateApplicationNotification, NSWorkspace.didHideApplicationNotification] { w.addObserver(forName: n, object: nil, queue: main) { _ in DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) { self.pulse() } } }
        d.addObserver(forName: .init("com.apple.screenIsLocked"), object: nil, queue: main) { _ in self.locked = true; self.pulse() }
        d.addObserver(forName: .init("com.apple.screenIsUnlocked"), object: nil, queue: main) { _ in self.locked = false; self.words(); self.pulse() }
        d.addObserver(self, selector: #selector(told(_:)), name: doName, object: nil, suspensionBehavior: .deliverImmediately)
        c.addObserver(forName: NSApplication.didChangeScreenParametersNotification, object: nil, queue: main) { _ in self.settle?.cancel(); let k = DispatchWorkItem { self.screens() }; self.settle = k; DispatchQueue.main.asyncAfter(deadline: .now() + 0.6, execute: k) }
        for n in [Notification.Name.NSSystemClockDidChange, .NSSystemTimeZoneDidChange] { c.addObserver(forName: n, object: nil, queue: main) { _ in self.words() } }
        c.addObserver(forName: .NSProcessInfoPowerStateDidChange, object: nil, queue: main) { _ in self.pulse() }
        let b = Timer(timeInterval: 3, repeats: true) { _ in self.pulse() }; b.tolerance = 1; RunLoop.main.add(b, forMode: .common); beat = b
        let a = Timer(timeInterval: 900, repeats: true) { _ in self.news.ask() }; a.tolerance = 60; RunLoop.main.add(a, forMode: .common); news.ask()
        Sys.save(); if prefs.string(forKey: "applied") != Sys.mark(now) { wear(now) }
        bring(); let f = Timer(timeInterval: 43200, repeats: true) { _ in self.bring() }; f.tolerance = 3600; RunLoop.main.add(f, forMode: .common)
    }
    func bring() {                                                       // films that are missing or newer, quietly
        guard !fetching else { return }; fetching = true; sizes = Files.wanted
        Task {
            await Files.bring { n in DispatchQueue.main.async { let l = self.now
                if n.hasPrefix(l.id + "-") || n.hasPrefix(l.id + ".") || (l.id == "summit" && n == "peak.webp") { self.desks.forEach { $0.show(l, fresh: true) }; self.words(); self.paused = [:]; self.pulse(); if !n.hasSuffix(".mp4") { Sys.wallpaper(l) } } } }
            await MainActor.run { self.fetching = false; if looks.contains(where: { Files.film($0.id, 1920) == nil }) { DispatchQueue.main.asyncAfter(deadline: .now() + 1800) { self.bring() } } }      // no internet, or a film is not there yet: again in half an hour
        }
    }
    func screens() {                                                     // a second screen, another size, the Dock moved
        let all = NSScreen.screens; desks.removeAll { d in if all.contains(where: { Desk.number($0) == d.id }) { return false }; d.close(); return true }
        for s in all { if let d = desks.first(where: { $0.id == Desk.number(s) }) { d.move(s) } else { desks.append(Desk(s)) } }
        desks.forEach { $0.show(now) }; words(); pulse(); rest(); if prefs.string(forKey: "applied") != nil { Sys.wallpaper(now) }; if !sizes.isEmpty, sizes != Files.wanted { bring() }
    }
    func words() {
        let t = Date(), f = news.facts(t), on = prefs.bool(forKey: "widgets"); desks.forEach { $0.scene?.words(on, t, f) }
        minute?.invalidate(); let m = Timer(fire: Date(timeIntervalSince1970: (floor(t.timeIntervalSince1970 / 60) + 1) * 60 + 0.05), interval: 0, repeats: false) { _ in self.words() }; m.tolerance = 0.3; RunLoop.main.add(m, forMode: .common); minute = m
    }
    func pulse() {                                                       // may the film run, on each screen?
        let may = prefs.bool(forKey: "moving") && !locked && !asleep && !Power.low, boxes = may ? Desk.windows() : []
        for d in desks { let go = may && !d.hidden(boxes); if paused[d.id] != !go { paused[d.id] = !go; d.scene?.play(go) } else if go, d.scene?.player == nil { d.scene?.play(true) } else if go, d.scene?.player?.rate == 0 { d.scene?.play(true) }
        }
        if desks.contains(where: { $0.scene?.broken == true }), Date().timeIntervalSince(repaired) > 30 { repaired = Date(); paused = [:]; desks.forEach { $0.scene?.stop() } }       // it starts again on the next beat
    }
    func rest() { DispatchQueue.main.asyncAfter(deadline: .now() + 2.5) { malloc_zone_pressure_relief(nil, 0) } }      // after a change: what is no longer needed goes back to the Mac
    func wear(_ l: Look) {
        let t0 = Date(); prefs.set(l.id, forKey: "look"); desks.forEach { $0.show(l) }; words(); paused = [:]; pulse()
        Sys.wallpaper(l); DispatchQueue.global(qos: .userInitiated).async { Sys.apply(l); DispatchQueue.main.async { prefs.set(Sys.mark(l), forKey: "applied"); NSLog("looks: %@ in %.2f s", l.id, Date().timeIntervalSince(t0)) } }; rest()
    }

    // ------------------------------------------------ the menu
    static func peak() -> NSImage {                                      // a small peak, drawn for the menu bar
        let i = NSImage(size: NSSize(width: 18, height: 18), flipped: false) { _ in
            let p = NSBezierPath(); p.move(to: NSPoint(x: 1, y: 3)); p.line(to: NSPoint(x: 7.6, y: 15)); p.line(to: NSPoint(x: 10.6, y: 9.6)); p.line(to: NSPoint(x: 12, y: 12)); p.line(to: NSPoint(x: 17, y: 3)); p.close(); p.lineJoinStyle = .round; NSColor.black.setFill(); p.fill()
            NSGraphicsContext.current?.compositingOperation = .clear; let s = NSBezierPath(); s.move(to: NSPoint(x: 4.6, y: 9.2)); s.line(to: NSPoint(x: 6.6, y: 7.6)); s.line(to: NSPoint(x: 8, y: 9.2)); s.line(to: NSPoint(x: 10.4, y: 7.9)); s.lineWidth = 1.3; s.lineJoinStyle = .round; s.stroke(); return true }
        i.isTemplate = true; return i
    }
    static func thumb(_ l: Look) -> NSImage? {
        guard let u = Files.picture(l.id), let c = Scene.load(u, 240) else { return nil }; let s = NSSize(width: 88, height: 55)
        return NSImage(size: s, flipped: false) { r in let p = NSBezierPath(roundedRect: r.insetBy(dx: 0.5, dy: 0.5), xRadius: 7, yRadius: 7); p.addClip(); NSGraphicsContext.current?.imageInterpolation = .high; NSGraphicsContext.current?.cgContext.draw(c, in: r); NSColor.white.withAlphaComponent(0.22).setStroke(); p.lineWidth = 1; p.stroke(); return true }
    }
    func menuNeedsUpdate(_ m: NSMenu) {
        m.removeAllItems(); let n = now
        for l in looks {
            let i = NSMenuItem(title: l.name, action: #selector(pick(_:)), keyEquivalent: ""); i.target = self; i.representedObject = l.id; i.state = l.id == n.id ? .on : .off; i.image = App.thumb(l)
            let t = NSMutableAttributedString(string: l.name + "\n", attributes: [.font: NSFont.systemFont(ofSize: 14, weight: .semibold)]); t.append(NSAttributedString(string: l.say, attributes: [.font: NSFont.systemFont(ofSize: 11), .foregroundColor: NSColor.secondaryLabelColor])); t.append(NSAttributedString(string: "\n ", attributes: [.font: NSFont.systemFont(ofSize: 9)])); i.attributedTitle = t; m.addItem(i)
        }
        m.addItem(.separator())
        func add(_ t: String, _ s: Selector, _ on: Bool? = nil) { let i = NSMenuItem(title: t, action: s, keyEquivalent: ""); i.target = self; if let o = on { i.state = o ? .on : .off }; m.addItem(i) }
        add("Clock and widgets", #selector(flipWidgets), prefs.bool(forKey: "widgets")); add("Moving", #selector(flipMoving), prefs.bool(forKey: "moving")); add("Start at sign-in", #selector(flipStart), Start.on)
        m.addItem(.separator()); add("Put my old desktop back", #selector(back)); add("Quit", #selector(quit))
    }
    @objc func pick(_ i: NSMenuItem) { if let s = i.representedObject as? String { wear(look(s)) } }
    @objc func flipWidgets() { prefs.set(!prefs.bool(forKey: "widgets"), forKey: "widgets"); words() }
    @objc func flipMoving() { prefs.set(!prefs.bool(forKey: "moving"), forKey: "moving"); pulse() }
    @objc func flipStart() { Start.on ? Start.remove() : Start.write() }
    @objc func quit() { exit(0) }                                        // a clean end: it is not started again until the next sign-in
    @objc func back() { desks.forEach { $0.close() }; desks = []; Sys.back(); Sys.clean(); exit(0) }
    @objc func told(_ n: Notification) {                                 // "Olympus Looks" --do look:summit (used by the tests and by go.sh)
        let p = (n.object as? String ?? "").split(separator: ":", maxSplits: 1).map(String.init); guard let w = p.first else { return }
        switch w {
        case "look": if p.count == 2, looks.contains(where: { $0.id == p[1] }) { wear(look(p[1])) }
        case "widgets": flipWidgets()
        case "moving": flipMoving()
        case "back": back()
        case "menu": let t = Timer(timeInterval: 7, repeats: false) { _ in self.item.menu?.cancelTracking() }; RunLoop.main.add(t, forMode: .common); item.button?.performClick(nil)
        case "state": let s = desks.map { d in "screen \(Int(d.screen.frame.width))x\(Int(d.screen.frame.height)) look \(d.scene?.look.id ?? "-") film \(d.scene?.reel.map { $0.file + ($0.player.rate > 0 ? " runs" : " paused") } ?? "none") at \(String(format: "%.1f", d.scene?.player?.currentTime().seconds ?? 0)) shown \(d.scene?.film.opacity == 1)" }.joined(separator: "\n") + "\n" + Sys.note; try? s.write(to: Files.home.appendingPathComponent("state.txt"), atomically: true, encoding: .utf8)
        default: break
        }
    }
}

/// Starts at sign-in and again after a crash, never after Quit.
enum Start {
    static let file = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/LaunchAgents/\(appID).plist")
    static var on: Bool { FileManager.default.fileExists(atPath: file.path) }
    static func write() {
        let d: [String: Any] = ["Label": appID, "ProgramArguments": [Bundle.main.executablePath!], "RunAtLoad": true, "KeepAlive": ["SuccessfulExit": false], "ThrottleInterval": 10, "ProcessType": "Interactive", "AbandonProcessGroup": true, "LimitLoadToSessionType": "Aqua", "AssociatedBundleIdentifiers": [appID]]
        try? FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true); try? PropertyListSerialization.data(fromPropertyList: d, format: .xml, options: 0).write(to: file, options: .atomic)
    }
    static func remove() { try? FileManager.default.removeItem(at: file) }
    @discardableResult static func ctl(_ a: [String]) -> Int32 { run("/bin/launchctl", a) }
}
func out(_ p: String, _ a: [String]) -> String { let t = Process(), q = Pipe(); t.executableURL = URL(fileURLWithPath: p); t.arguments = a; t.standardOutput = q; t.standardError = FileHandle.nullDevice; do { try t.run() } catch { return "" }; let d = q.fileHandleForReading.readDataToEndOfFile(); t.waitUntilExit(); return String(decoding: d, as: UTF8.self).trimmingCharacters(in: .whitespacesAndNewlines) }
@discardableResult func run(_ p: String, _ a: [String]) -> Int32 { let t = Process(); t.executableURL = URL(fileURLWithPath: p); t.arguments = a; t.standardOutput = FileHandle.nullDevice; t.standardError = FileHandle.nullDevice; do { try t.run() } catch { return -1 }; t.waitUntilExit(); return t.terminationStatus }
