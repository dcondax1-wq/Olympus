// Olympus Looks: five moving desktops for the Mac. No window of its own: a small peak in the menu bar.
//   (nothing)       runs in the menu bar         --bring       the pictures and the first film    --install   saves the old desktop, starts now and at every sign-in
//   --back          the old desktop, completely  --do <what>   tells the running one           --check     tests its own rules
import AppKit

setvbuf(stdout, nil, _IOLBF, 0)
let args = Array(CommandLine.arguments.dropFirst()), me = "gui/\(getuid())", lockPath = Files.home.appendingPathComponent("lock").path
if let b = ProcessInfo.processInfo.environment["OLY_LOOKS"], !b.isEmpty, args.first == "--bring" { prefs.set(b, forKey: "base") }

func lock() -> Int32 { try? FileManager.default.createDirectory(at: Files.home, withIntermediateDirectories: true); let f = open(lockPath, O_CREAT | O_RDWR | O_CLOEXEC, 0o600); return f >= 0 && flock(f, LOCK_EX | LOCK_NB) == 0 ? f : -1 }
func stopOther() {                                                       // ends the one that runs, and waits until it is gone
    Start.ctl(["bootout", "\(me)/\(appID)"]); if let p = (try? String(contentsOfFile: lockPath, encoding: .utf8)).flatMap({ Int32($0) }), p > 1, p != getpid() { let f = lock(); if f >= 0 { close(f) } else { kill(p, SIGTERM) } }
    for _ in 0..<40 { let f = lock(); if f >= 0 { close(f); return }; usleep(150_000) }
}

switch args.first {
case "--bring":
    Task { await Files.bring(one: true); let l = look(prefs.string(forKey: "look") ?? firstLook); print("   \(l.name): " + (Files.picture(l.id) == nil ? "did not arrive" : Files.film(l.id, Files.screens()[0]) == nil ? "the picture is here, the film comes later" : "ready")); exit(Files.picture(prefs.string(forKey: "look") ?? firstLook) == nil ? 1 : 0) }; dispatchMain()
case "--install":
    stopOther(); Sys.save(); Start.write(); var r: Int32 = 1; for _ in 0..<6 { r = Start.ctl(["bootstrap", me, Start.file.path]); if r == 0 { break }; sleep(1) }; exit(r)
case "--back":
    stopOther(); _ = NSApplication.shared; if Sys.saved().isEmpty { print("   nothing was saved here, so nothing to put back") }; Sys.back(); Sys.clean(); exit(0)
case "--do":
    DistributedNotificationCenter.default().postNotificationName(doName, object: args.dropFirst().first, userInfo: nil, deliverImmediately: true); RunLoop.main.run(until: Date() + 0.3); exit(0)
case "--check":
    let n = News(URL(fileURLWithPath: "/nowhere")), iso = ISO8601DateFormatter(); func at(_ s: String) -> Date { iso.date(from: s)! }; var bad = 0; func want(_ w: String, _ ok: Bool) { print(ok ? "   ok   \(w)" : "   WRONG \(w)"); if !ok { bad += 1 } }
    want("Saturday closed", !n.open(at("2027-01-02T18:00:00Z"))); want("Sunday 5:59 PM closed", !n.open(at("2027-01-03T22:59:00Z"))); want("Sunday 6 PM open", n.open(at("2027-01-03T23:00:00Z"))); want("Monday 5:30 PM break", !n.open(at("2027-01-04T22:30:00Z"))); want("Friday 5 PM closed", !n.open(at("2027-01-08T22:00:00Z")))
    want("holiday evening before is closed", !n.open(at("2027-03-25T23:00:00Z"))); let f = n.facts(at("2027-01-02T18:37:00Z")); want("1d 4h 23m, Sunday 6:00 PM ET", f.big == "1d 4h 23m" && f.foot == "Sunday 6:00 PM ET" && f.head == "NQ opens in"); want("summer time", n.facts(at("2026-07-06T20:30:00Z")).big == "30m")
    _ = n.read(Data(#"{"accounts":[{"key":"atlas","stage":"funded","balance":25429.18},{"key":"x","balance":1}]}"#.utf8), "board"); want("ATLAS 429.18", abs((n.profit ?? 0) - 429.18) < 0.01); want("broken answer is ignored", !n.read(Data("<html>".utf8), "next"))
    want("battery 19% stops, 19% on the charger runs, 20% runs", Power.tooLow(onBattery: true, part: 0.19) && !Power.tooLow(onBattery: false, part: 0.19) && !Power.tooLow(onBattery: true, part: 0.20))
    let s = CGRect(x: 0, y: 37, width: 1512, height: 860); want("a maximized window covers, two halves cover, a small one does not", Desk.covers([s], s) && Desk.covers([CGRect(x: 0, y: 37, width: 756, height: 860), CGRect(x: 756, y: 37, width: 756, height: 860)], s) && !Desk.covers([CGRect(x: 0, y: 37, width: 1300, height: 860)], s))
    let c = Canvas(points: CGSize(width: 1512, height: 982), px: 2); want("design size is scale 1", c.scale == 1 && abs(c.film().minX + 29.6) < 0.1); want("fonts are ours", ["Inter", "Michroma-Regular", "Rajdhani-Regular", "Rajdhani-Medium", "Rajdhani-SemiBold", "SpaceGrotesk"].allSatisfy { (CTFontCopyPostScriptName(font(Face(file: $0), 20)) as String).contains($0.prefix(5)) })
    want("a MacBook screen takes the sharp film, a normal screen the small one", Files.sizes(3024)[0] == 2880 && Files.sizes(2560)[0] == 2880 && Files.sizes(1920)[0] == 1920); want("Blackout goes on first", firstLook == "blackout" && look(firstLook).iconStyle == "TintedDark" && look(firstLook).accentNumber == 0)
    exit(bad == 0 ? 0 : 1)
default:
    let held = lock(); if held < 0 { exit(0) }; ftruncate(held, 0); _ = String(getpid()).withCString { write(held, $0, strlen($0)) }
    let app = NSApplication.shared, d = App(); app.delegate = d; app.setActivationPolicy(.accessory); withExtendedLifetime(d) { app.run() }
}
