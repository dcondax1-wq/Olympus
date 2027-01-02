// Everything outside the film: wallpaper, dark mode, accent color, Apple's icon style, the Dock. Every old value is saved ONCE, before the first change, and goes back exactly.
import AppKit
import ImageIO

enum Sys {
    static let before = Files.home.appendingPathComponent("before.plist"), walls = Files.home.appendingPathComponent("wall"), g = "-g", dock = "com.apple.dock"
    static let store = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/com.apple.wallpaper/Store/Index.plist")
    static let touched = [(g, "AppleInterfaceStyle"), (g, "AppleInterfaceStyleSwitchesAutomatically"), (g, "AppleAccentColor"), (g, "AppleHighlightColor"), (g, "AppleAquaColorVariant"),
                          (g, "AppleIconAppearanceTheme"), (g, "AppleIconAppearanceTintColor"), (g, "AppleIconAppearanceCustomTintColor"), (dock, "tilesize"), (dock, "largesize"), (dock, "magnification"), (dock, "show-recents")]
    static let major = ProcessInfo.processInfo.operatingSystemVersion.majorVersion
    /// changes when the rules or macOS change, so the look is put on again
    static func mark(_ l: Look) -> String { "\(l.id) 1 mac\(major)" }

    private static func app(_ d: String) -> CFString { d == g ? kCFPreferencesAnyApplication : d as CFString }
    static func get(_ d: String, _ k: String) -> Any? { CFPreferencesSynchronize(app(d), kCFPreferencesCurrentUser, kCFPreferencesAnyHost); return CFPreferencesCopyValue(k as CFString, app(d), kCFPreferencesCurrentUser, kCFPreferencesAnyHost) }
    static func put(_ d: String, _ k: String, _ v: Any?) { CFPreferencesSetValue(k as CFString, v.map { $0 as AnyObject }, app(d), kCFPreferencesCurrentUser, kCFPreferencesAnyHost) }
    static func flush() { for d in [g, dock] { CFPreferencesSynchronize(app(d), kCFPreferencesCurrentUser, kCFPreferencesAnyHost) } }

    /// how the desktop was: written once, never over an older copy
    static func save() {
        let fm = FileManager.default; guard !fm.fileExists(atPath: before.path) else { return }; try? fm.createDirectory(at: Files.home, withIntermediateDirectories: true)
        var p: [[String: Any]] = []; for (d, k) in touched { var e: [String: Any] = ["d": d, "k": k]; if let v = get(d, k) { e["v"] = v }; p.append(e) }
        var w: [String: String] = [:]; for s in NSScreen.screens { if let u = NSWorkspace.shared.desktopImageURL(for: s) { w["\(Desk.number(s))"] = u.path } }
        var all: [String: Any] = ["prefs": p, "walls": w, "icons": [String](), "mac": major]; if let d = try? Data(contentsOf: store) { all["store"] = d }
        try? PropertyListSerialization.data(fromPropertyList: all, format: .xml, options: 0).write(to: before, options: .atomic)
    }
    static func saved() -> [String: Any] { ((try? Data(contentsOf: before)).flatMap { try? PropertyListSerialization.propertyList(from: $0, options: [], format: nil) }) as? [String: Any] ?? [:] }

    // ------------------------------------------------ wallpaper: the look's picture, so menu bar, Mission Control and lock screen match and nothing looks broken without the film
    static func wallpaper(_ l: Look) {
        guard let u = Files.picture(l.id), let n = (try? FileManager.default.attributesOfItem(atPath: u.path))?[.size] as? Int else { return }
        let to = walls.appendingPathComponent("\(l.id)-\(n).jpg"); try? FileManager.default.createDirectory(at: walls, withIntermediateDirectories: true)
        if !FileManager.default.fileExists(atPath: to.path) { guard let i = Scene.load(u, 2560), let d = CGImageDestinationCreateWithURL(to as CFURL, "public.jpeg" as CFString, 1, nil) else { return }; CGImageDestinationAddImage(d, i, [kCGImageDestinationLossyCompressionQuality: 0.93] as CFDictionary); guard CGImageDestinationFinalize(d) else { return } }
        for s in NSScreen.screens where NSWorkspace.shared.desktopImageURL(for: s)?.path != to.path { try? NSWorkspace.shared.setDesktopImageURL(to, for: s, options: [.imageScaling: NSImageScaling.scaleProportionallyUpOrDown.rawValue, .allowClipping: true]) }
    }

    // ------------------------------------------------ colors, icon style, Dock
    private static let sky = dlopen("/System/Library/PrivateFrameworks/SkyLight.framework/SkyLight", RTLD_NOW)
    private static func sls(_ n: String, _ on: Bool) { if let f = dlsym(sky, n) { unsafeBitCast(f, to: (@convention(c) (Bool) -> Void).self)(on) } }
    static func tell() {                                                 // running apps take the new colors at once
        for n in ["AppleInterfaceThemeChangedNotification", "AppleColorPreferencesChangedNotification", "AppleAquaColorVariantChanged"] { DistributedNotificationCenter.default().postNotificationName(.init(n), object: nil, userInfo: nil, deliverImmediately: true) }
    }
    /// Apple's icon style: written to the settings first, then told the way System Settings tells it, so the Dock changes at once, without a restart
    static func icons() -> Bool {
        let now = Selector(("fetchCurrentIconAppearanceConfiguration")), save = Selector(("save")); guard sky != nil, let k = NSClassFromString("SLSIconAppearanceConfiguration") as? NSObject.Type, k.responds(to: now), let c = k.perform(now)?.takeUnretainedValue() as? NSObject, c.responds(to: save) else { return false }
        _ = c.perform(save); return true
    }
    /// the Dock reads its size only when it starts: restart it, and make sure it really did
    static var note = ""
    static func freshDock() {
        let old = out("/usr/bin/pgrep", ["-x", "Dock"]), t0 = Date()
        for n in 1...3 { run("/usr/bin/killall", [n < 2 ? "-TERM" : "-KILL", "Dock"]); for _ in 0..<15 { let p = out("/usr/bin/pgrep", ["-x", "Dock"]); if !p.isEmpty, p != old { note += "Dock \(old) -> \(p), try \(n), \(String(format: "%.1f", Date().timeIntervalSince(t0))) s; "; return }; usleep(100_000) } }
        note += "Dock \(old) stayed; "
    }
    private static func same(_ a: Any?, _ b: Any?) -> Bool { a == nil || b == nil ? a == nil && b == nil : (a! as AnyObject).isEqual(b! as AnyObject) }
    /// writes settings and goes on only when they can be read back: macOS 26 takes them a moment later, and the Dock must not start with the old ones
    private static func write(_ want: [(String, String, Any?)]) {
        let t0 = Date(); for (d, k, v) in want { put(d, k, v) }; flush()
        for n in 1...60 { if want.allSatisfy({ same(get($0.0, $0.1), $0.2) }) { if n > 1 { note += String(format: "settings after %.2f s; ", Date().timeIntervalSince(t0)) }; return }; usleep(50_000); if n % 20 == 0 { for (d, k, v) in want { put(d, k, v) }; flush() } }
        note += "settings did not arrive; "
    }
    static func apply(_ l: Look) {
        let size: [(String, String, Any?)] = [(dock, "tilesize", 66), (dock, "largesize", 104), (dock, "magnification", true), (dock, "show-recents", false)]
        if major >= 26, size.contains(where: { !same(get($0.0, $0.1), $0.2) }) { write(size); freshDock(); Thread.sleep(forTimeInterval: 1) }      // the size first: while it paints new icons the Dock does not listen
        var want: [(String, String, Any?)] = [(g, "AppleAccentColor", l.accentNumber), (g, "AppleHighlightColor", l.highlight), (g, "AppleAquaColorVariant", 1)]
        if major >= 26 { want.append((g, "AppleIconAppearanceTheme", l.iconStyle)); want.append((g, "AppleIconAppearanceTintColor", l.iconTint.map { _ in "Other" })); want.append((g, "AppleIconAppearanceCustomTintColor", l.iconTint)) }
        if get(g, "AppleInterfaceStyle") as? String != "Dark" || get(g, "AppleInterfaceStyleSwitchesAutomatically") as? Bool == true { sls("SLSSetAppearanceThemeSwitchesAutomatically", false); sls("SLSSetAppearanceThemeLegacy", true); want.append((g, "AppleInterfaceStyle", "Dark")); want.append((g, "AppleInterfaceStyleSwitchesAutomatically", nil)) }
        if major < 26 { write(size + want); tell(); Logos.wear(l); freshDock(); return }
        let new = want.filter { !same(get($0.0, $0.1), $0.2) }; write(new); tell(); if !new.isEmpty, !icons() { freshDock() }
    }

    /// the old desktop, completely
    static func back() {
        let s = saved(); guard let p = s["prefs"] as? [[String: Any]] else { return }
        for a in s["icons"] as? [String] ?? [] { NSWorkspace.shared.setIcon(nil, forFile: a, options: []) }
        let was = p.compactMap { e -> (String, String, Any?)? in guard let d = e["d"] as? String, let k = e["k"] as? String else { return nil }; return (d, k, e["v"]) }
        func old(_ k: String) -> Any? { was.first { $0.0 == g && $0.1 == k }?.2 }
        write(was.filter { $0.0 == dock }); if major >= 26 { freshDock(); Thread.sleep(forTimeInterval: 1) }
        let auto = old("AppleInterfaceStyleSwitchesAutomatically") as? Bool == true; sls("SLSSetAppearanceThemeLegacy", old("AppleInterfaceStyle") as? String == "Dark"); if auto { sls("SLSSetAppearanceThemeSwitchesAutomatically", true) }
        write(was); tell(); if major < 26 || !icons() { freshDock() } else { write(was); tell() }; if ProcessInfo.processInfo.environment["OLY_SUM"] != nil { print("   " + note) }
        if let d = s["store"] as? Data { try? d.write(to: store, options: .atomic); run("/usr/bin/killall", ["-9", "WallpaperAgent"]); Thread.sleep(forTimeInterval: 1.5) }
        for c in NSScreen.screens { if let w = (s["walls"] as? [String: String])?["\(Desk.number(c))"], NSWorkspace.shared.desktopImageURL(for: c)?.path != w, FileManager.default.fileExists(atPath: w) { try? NSWorkspace.shared.setDesktopImageURL(URL(fileURLWithPath: w), for: c, options: [:]) } }
    }
    /// this program and its own files, nothing else
    static func clean() {
        let fm = FileManager.default, lib = fm.homeDirectoryForCurrentUser.appendingPathComponent("Library"), app = fm.homeDirectoryForCurrentUser.appendingPathComponent("Applications/\(appName).app")
        Start.remove(); UserDefaults.standard.removePersistentDomain(forName: appID); UserDefaults.standard.synchronize()
        for u in [Files.home, lib.appendingPathComponent("Preferences/\(appID).plist"), lib.appendingPathComponent("Caches/\(appID)"), lib.appendingPathComponent("HTTPStorages/\(appID)"), app] { try? fm.removeItem(at: u) }
        let t = Process(); t.executableURL = URL(fileURLWithPath: "/bin/sh"); t.arguments = ["-c", "sleep 3; rm -f \"$1\"; sleep 12; rm -f \"$1\"", "looks", lib.appendingPathComponent("Preferences/\(appID).plist").path]; try? t.run()      // macOS writes this one again, empty, when the program ends
    }
}

/// macOS 15 and older has no icon style: then the apps the owner can change get our own logos, and every other app its own icon redrawn in the look. Apple's own apps keep theirs.
enum Logos {
    static let known = ["Google Chrome": "chrome", "Claude": "claude", "ChatGPT": "chatgpt", "Spotify": "spotify", "Obsidian": "obsidian", "TradingView": "tradingview", "Discord": "discord", "Notion": "notion", "zoom.us": "zoom", "WhatsApp": "whatsapp", "Olympus": "olympus", "JARVIS": "jarvis"]
    static let order = "finder launcher safari chrome claude chatgpt messages mail facetime calendar notes reminders music spotify photosmac appstore settings obsidian tradingview discord notion zoom jarvis olympus files bin macterm phone tv podcasts maps gmail youtube whatsapp".split(separator: " ").map(String.init)
    static let colors: [String: ((CGColor, CGColor), (CGFloat, CGFloat, CGFloat), (CGFloat, CGFloat, CGFloat))] = [          // tile top and bottom, dark and light color of the redrawn icon
        "blackout": ((rgb(44, 44, 48), rgb(13, 13, 15)), (27, 27, 30), (244, 244, 248)), "horizon": ((rgb(39, 29, 60), rgb(13, 9, 21)), (42, 16, 96), (243, 233, 255)),
        "reactor": ((rgb(24, 35, 53), rgb(8, 12, 20)), (6, 34, 94), (221, 241, 255)), "summit": ((rgb(150, 180, 225, 0.45), rgb(70, 100, 150, 0.45)), (60, 92, 140), (255, 255, 255)), "neon": ((rgb(41, 41, 46), rgb(12, 12, 14)), (0, 0, 0), (255, 255, 255))]

    static func wear(_ l: Look) {
        let fm = FileManager.default; var s = Sys.saved(), ours = Set(s["icons"] as? [String] ?? []), worn = 0, no = 0, locked = 0; guard !s.isEmpty else { return }
        for f in [URL(fileURLWithPath: "/Applications"), fm.homeDirectoryForCurrentUser.appendingPathComponent("Applications")] {
            for a in (try? fm.contentsOfDirectory(at: f, includingPropertiesForKeys: nil)) ?? [] where a.pathExtension == "app" {
                guard fm.isWritableFile(atPath: a.path) else { locked += 1; continue }
                let n = a.deletingPathExtension().lastPathComponent, b = Bundle(url: a), i = b?.bundleIdentifier ?? ""; if i.isEmpty || i.hasPrefix("com.apple.") || i == appID || n.lowercased().contains("ninja") { continue }
                if !ours.contains(a.path) && fm.fileExists(atPath: a.appendingPathComponent("Icon\r").path) { continue }       // the owner gave it his own icon: that stays
                guard let p = known[n].flatMap({ sheet(l, $0) }) ?? own(a, b).flatMap({ redraw($0, l) }) else { continue }
                if NSWorkspace.shared.setIcon(NSImage(cgImage: p, size: NSSize(width: 512, height: 512)), forFile: a.path, options: []) { ours.insert(a.path); worn += 1; LSRegisterURL(a as CFURL, true); NSWorkspace.shared.noteFileSystemChanged(a.path) } else { no += 1 }
            }
        }
        Sys.note += "logos: \(worn) on, \(no) refused by the Mac, \(locked) belong to the system; "; s["icons"] = ours.sorted(); try? PropertyListSerialization.data(fromPropertyList: s, format: .xml, options: 0).write(to: Sys.before, options: .atomic)
    }
    static func sheet(_ l: Look, _ k: String) -> CGImage? {
        guard let n = order.firstIndex(of: k), let u = Bundle.main.url(forResource: "mac-" + l.id, withExtension: "webp", subdirectory: "logos"), let s = CGImageSourceCreateWithURL(u as CFURL, nil), let i = CGImageSourceCreateImageAtIndex(s, 0, nil) else { return nil }
        let c = i.width / 7; return i.cropping(to: CGRect(x: n % 7 * c, y: n / 7 * c, width: c, height: c))
    }
    static func own(_ a: URL, _ b: Bundle?) -> CGImage? {
        var r = CGRect(x: 0, y: 0, width: 512, height: 512); if var n = b?.infoDictionary?["CFBundleIconFile"] as? String { if !n.hasSuffix(".icns") { n += ".icns" }; if let i = NSImage(contentsOf: a.appendingPathComponent("Contents/Resources/" + n)) { return i.cgImage(forProposedRect: &r, context: nil, hints: nil) } }
        return NSWorkspace.shared.icon(forFile: a.path).cgImage(forProposedRect: &r, context: nil, hints: nil)
    }
    static func redraw(_ i: CGImage, _ l: Look) -> CGImage? {             // its own icon in the look's two colors, on the look's tile
        guard let c = colors[l.id], let p = Pen(CGRect(x: 0, y: 0, width: 512, height: 512), pixelsPerUnit: 1), let q = Pen(CGRect(x: 0, y: 0, width: 300, height: 300), pixelsPerUnit: 1) else { return nil }
        q.picture(i, CGRect(x: 0, y: 0, width: 300, height: 300))
        if l.id != "neon", let d = q.c.data?.assumingMemoryBound(to: UInt8.self) {
            let n = q.c.bytesPerRow; var all: [CGFloat] = []; func light(_ o: Int) -> CGFloat { let a = CGFloat(d[o + 3]); return a < 8 ? 0 : (0.114 * CGFloat(d[o]) + 0.587 * CGFloat(d[o + 1]) + 0.299 * CGFloat(d[o + 2])) / a }
            for y in stride(from: 0, to: 300, by: 3) { for x in stride(from: 0, to: 300, by: 3) where d[y * n + x * 4 + 3] > 150 { all.append(light(y * n + x * 4)) } }; all.sort(); guard all.count > 50 else { return nil }; let lo = all[all.count / 50], hi = max(all[all.count * 49 / 50], lo + 0.05)
            for y in 0..<300 { for x in 0..<300 { let o = y * n + x * 4, a = CGFloat(d[o + 3]) / 255; if a == 0 { continue }; let v = min(max((light(o) - lo) / (hi - lo), 0), 1); for (k, t) in [(0, (c.1.2, c.2.2)), (1, (c.1.1, c.2.1)), (2, (c.1.0, c.2.0))] { d[o + k] = UInt8(min(255, (t.0 + (t.1 - t.0) * v) * a)) } } }
        }
        let t = CGRect(x: 26, y: 26, width: 460, height: 460), s = CGPath(roundedRect: t, cornerWidth: 104, cornerHeight: 104, transform: nil); p.c.saveGState(); p.c.addPath(s); p.c.clip(); p.fade(c.0.0, c.0.1, t, degrees: 180); p.c.restoreGState()
        p.c.saveGState(); p.c.addPath(s); p.c.clip(); p.c.addPath(s); p.c.setStrokeColor(white(0.22)); p.c.setLineWidth(6); p.c.strokePath(); p.c.restoreGState(); guard let m = q.image else { return nil }
        p.c.saveGState(); p.c.addPath(CGPath(roundedRect: CGRect(x: 118, y: 118, width: 276, height: 276), cornerWidth: 62, cornerHeight: 62, transform: nil)); p.c.clip(); p.picture(m, CGRect(x: 106, y: 106, width: 300, height: 300)); p.c.restoreGState(); return p.image
    }
}
