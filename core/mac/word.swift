// The small Mac app behind "listen for hey jarvis". Apple's own speech recognition, on this Mac only: requiresOnDeviceRecognition, and when the Mac cannot do that it says so and ends.
//   listen PORT KEY   sends Olympus on this same Mac (127.0.0.1) the words that came after "Hey JARVIS". What is said before that, or without it, is never sent and never stored.
// Its own app, apart from helper.swift, so that the clap listener and its permissions stay as they are. Built on the Mac by core/mac/ears.py (core/mac/word.py starts it).
// Messages to Olympus: length (4 bytes), kind (A the words after "Hey JARVIS", may be empty; E a word about a problem; Q turned off here), content.
import AppKit
import AVFoundation
import Speech

let args = CommandLine.arguments
signal(SIGPIPE, SIG_IGN)

final class Feed {                                        // the sound comes on its own thread, the request changes on the main one
    private let lock = NSLock()
    private var request: SFSpeechAudioBufferRecognitionRequest?
    func change(_ to: SFSpeechAudioBufferRecognitionRequest?) { lock.lock(); request?.endAudio(); request = to; lock.unlock() }
    func add(_ sound: AVAudioPCMBuffer) { lock.lock(); request?.append(sound); lock.unlock() }
}

final class Word: NSObject, NSApplicationDelegate {
    let line = socket(AF_INET, SOCK_STREAM, 0), out = DispatchQueue(label: "out"), feed = Feed()
    let reader = SFSpeechRecognizer(locale: Locale(identifier: "en-US"))
    var engine = AVAudioEngine(), item: NSStatusItem?, awake: NSObjectProtocol?, task: SFSpeechRecognitionTask?
    var turn = 0, began = Date(), tail: String?, wait: Timer?, renew: Timer?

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
    func sign(_ hot: Bool) {
        item?.button?.image = NSImage(systemSymbolName: hot ? "waveform.circle.fill" : "waveform", accessibilityDescription: "JARVIS listens for Hey JARVIS")
    }

    func applicationDidFinishLaunching(_ note: Notification) {
        var to = sockaddr_in()
        to.sin_family = sa_family_t(AF_INET); to.sin_port = (UInt16(args[2]) ?? 0).bigEndian; to.sin_addr.s_addr = inet_addr("127.0.0.1")
        let ok = withUnsafePointer(to: &to) { $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { connect(line, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) } }
        if ok != 0 { exit(1) }
        let end = line                                    // Olympus never writes here: this ends when Olympus lets go, and then this app goes too
        Thread.detachNewThread { var b: UInt8 = 0; while read(end, &b, 1) > 0 {}; exit(0) }
        send("K", args[3].data(using: .utf8)!)
        item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        sign(false); item?.button?.toolTip = "JARVIS listens for Hey JARVIS"
        let menu = NSMenu(), stop = NSMenuItem(title: "Stop listening for Hey JARVIS", action: #selector(off), keyEquivalent: "")
        stop.target = self; menu.addItem(stop); item?.menu = menu
        awake = ProcessInfo.processInfo.beginActivity(options: .userInitiatedAllowingIdleSystemSleep, reason: "listening for Hey JARVIS")
        AVCaptureDevice.requestAccess(for: .audio) { yes in
            if !yes { DispatchQueue.main.async { self.end("E", "permission") }; return }
            SFSpeechRecognizer.requestAuthorization { may in
                DispatchQueue.main.async {
                    guard may == .authorized else { return self.end("E", "speech") }
                    guard let r = self.reader, r.supportsOnDeviceRecognition else { return self.end("E", "ondevice") }
                    self.hear(); self.begin()
                    self.renew = Timer.scheduledTimer(withTimeInterval: 10, repeats: true) { _ in
                        if self.tail == nil, Date().timeIntervalSince(self.began) > 50 { self.begin() }          // a fresh page: what was heard so far is forgotten
                    }
                }
            }
        }
        _ = NotificationCenter.default.addObserver(forName: .AVAudioEngineConfigurationChange, object: nil, queue: .main) { _ in
            DispatchQueue.main.asyncAfter(deadline: .now() + 1) { self.hear() }          // another microphone (AirPods in or out): begin again
        }
    }

    func hear() {
        engine.inputNode.removeTap(onBus: 0); engine.stop(); engine = AVAudioEngine()
        let from = engine.inputNode.outputFormat(forBus: 0), feed = self.feed
        guard from.sampleRate > 0, from.channelCount > 0 else { return end("E", "microphone") }
        engine.inputNode.installTap(onBus: 0, bufferSize: 4096, format: from) { sound, _ in feed.add(sound) }
        do { try engine.start() } catch { end("E", "microphone") }
    }

    func begin() {
        turn += 1; let mine = turn
        wait?.invalidate(); wait = nil; tail = nil; began = Date(); sign(false); task?.cancel()
        let r = SFSpeechAudioBufferRecognitionRequest()
        r.requiresOnDeviceRecognition = true; r.shouldReportPartialResults = true
        r.contextualStrings = ["Hey JARVIS", "ATLAS", "Zlarior", "MNQ", "NQ", "Kalshi", "Olympus"]
        feed.change(r)
        task = reader?.recognitionTask(with: r) { result, error in
            let text = result?.bestTranscription.formattedString, over = error != nil || result?.isFinal == true
            DispatchQueue.main.async {
                guard mine == self.turn else { return }
                if let t = text { self.got(t) }
                guard over else { return }
                if self.tail != nil { self.give(); return }
                DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { if mine == self.turn { self.begin() } }
            }
        }
    }

    func got(_ text: String) {
        guard let at = text.range(of: "\\b(?:hey|hi|ok|okay),? (?:jarvis|jervis)\\b", options: [.regularExpression, .caseInsensitive]) else { return }
        let now = text[at.upperBound...].trimmingCharacters(in: CharacterSet(charactersIn: " ,.!?"))
        if tail == now { return }
        if tail == nil { sign(true) }
        tail = now; wait?.invalidate()
        wait = Timer.scheduledTimer(withTimeInterval: now.isEmpty ? 4 : 1.4, repeats: false) { _ in self.give() }          // he stopped talking
    }

    func give() {
        let words = tail ?? ""
        send("A", words.data(using: .utf8)!); begin()
    }
}

if args.count == 4, args[1] == "listen" {
    MainActor.assumeIsolated {
        let app = NSApplication.shared, me = Word()
        app.setActivationPolicy(.accessory); app.delegate = me
        withExtendedLifetime(me) { app.run() }
    }
} else {
    print("Olympus Ear is started by Olympus."); exit(2)
}
