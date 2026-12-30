// The small Mac app behind "listen for two claps" and "look at my screen". macOS gives the microphone and the screen to an app with a name, not to a script.
//   listen PORT KEY   sends the microphone, 16 kHz mono, to Olympus on this same Mac (127.0.0.1). Nothing is stored. A clap sign in the menu bar shows it.
//   shot FILE         one picture of the main screen, with the normal camera sound
// Built on the Mac by core/mac/ears.py with Apple's own swiftc. Messages to Olympus: length (4 bytes), kind (A sound, E a word about a problem, Q turned off here), content.
import AppKit
import AVFoundation

let args = CommandLine.arguments
signal(SIGPIPE, SIG_IGN)

final class Once { var given = false }

final class Listener: NSObject, NSApplicationDelegate {
    let line = socket(AF_INET, SOCK_STREAM, 0), out = DispatchQueue(label: "out")
    var engine = AVAudioEngine(), item: NSStatusItem?, awake: NSObjectProtocol?

    func send(_ kind: String, _ body: Data) {
        let data = withUnsafeBytes(of: UInt32(body.count + 1).littleEndian) { Data($0) } + kind.data(using: .utf8)! + body
        out.async {
            var at = 0
            while at < data.count {
                let n = data.withUnsafeBytes { write(self.line, $0.baseAddress! + at, data.count - at) }
                if n <= 0 { exit(0) }                     // Olympus is gone: stop hearing at once
                at += n
            }
        }
    }
    func end(_ kind: String, _ why: String) { send(kind, why.data(using: .utf8)!); out.async { exit(0) } }
    @objc func off() { end("Q", "") }

    func applicationDidFinishLaunching(_ note: Notification) {
        var to = sockaddr_in()
        to.sin_family = sa_family_t(AF_INET); to.sin_port = (UInt16(args[2]) ?? 0).bigEndian; to.sin_addr.s_addr = inet_addr("127.0.0.1")
        let ok = withUnsafePointer(to: &to) { $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { connect(line, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) } }
        if ok != 0 { exit(1) }
        let end = line                                    // Olympus never writes here, so this ends only when Olympus lets go: then this app goes too, even while macOS still asks about the microphone
        Thread.detachNewThread { var b: UInt8 = 0; while read(end, &b, 1) > 0 {}; exit(0) }
        send("K", args[3].data(using: .utf8)!)
        item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        item?.button?.title = "👏"; item?.button?.toolTip = "Olympus listens for two claps"
        let menu = NSMenu(), stop = NSMenuItem(title: "Stop listening for claps", action: #selector(off), keyEquivalent: "")
        stop.target = self; menu.addItem(stop); item?.menu = menu
        awake = ProcessInfo.processInfo.beginActivity(options: .userInitiatedAllowingIdleSystemSleep, reason: "listening for two claps")
        AVCaptureDevice.requestAccess(for: .audio) { yes in DispatchQueue.main.async { yes ? self.hear() : self.end("E", "permission") } }
        _ = NotificationCenter.default.addObserver(forName: .AVAudioEngineConfigurationChange, object: nil, queue: .main) { _ in
            DispatchQueue.main.asyncAfter(deadline: .now() + 1) { self.hear() }          // another microphone (AirPods in or out): begin again
        }
    }

    func hear() {
        engine.inputNode.removeTap(onBus: 0); engine.stop(); engine = AVAudioEngine()
        let from = engine.inputNode.outputFormat(forBus: 0)
        guard from.sampleRate > 0, from.channelCount > 0,
              let to = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: 16000, channels: 1, interleaved: true),
              let change = AVAudioConverter(from: from, to: to) else { return end("E", "microphone") }
        engine.inputNode.installTap(onBus: 0, bufferSize: 4800, format: from) { sound, _ in
            guard let made = AVAudioPCMBuffer(pcmFormat: to, frameCapacity: AVAudioFrameCount(Double(sound.frameLength) * 16000 / from.sampleRate) + 64) else { return }
            let once = Once()
            change.convert(to: made, error: nil) { _, state in
                if once.given { state.pointee = .noDataNow; return nil }
                once.given = true; state.pointee = .haveData; return sound
            }
            if made.frameLength > 0, let x = made.int16ChannelData { self.send("A", Data(bytes: x[0], count: Int(made.frameLength) * 2)) }
        }
        do { try engine.start() } catch { end("E", "microphone") }
    }
}

if args.count == 3, args[1] == "shot" {
    if !CGPreflightScreenCaptureAccess() {
        CGRequestScreenCaptureAccess()
        try? "permission".write(toFile: args[2] + ".why", atomically: true, encoding: .utf8)
        sleep(1); exit(3)
    }
    let p = Process()
    p.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture"); p.arguments = ["-m", "-t", "jpg", args[2]]
    do { try p.run(); p.waitUntilExit() } catch { exit(4) }
    exit(p.terminationStatus)
} else if args.count == 4, args[1] == "listen" {
    MainActor.assumeIsolated {
        let app = NSApplication.shared, me = Listener()
        app.setActivationPolicy(.accessory); app.delegate = me
        withExtendedLifetime(me) { app.run() }
    }
} else {
    print("Olympus Helper is started by Olympus."); exit(2)
}
