// App-owned Core Audio client. EOF closes the microphone if Electron exits.
import AVFoundation
import AppKit
import CoreAudio
import AudioToolbox

// Core Audio UIDs are stable across launches. Device IDs are process-local.
struct Input: Encodable {
    let uid: String
    let name: String
    let id: AudioDeviceID
}

func inputs() -> [Input] {
    var address = AudioObjectPropertyAddress(mSelector: kAudioHardwarePropertyDevices,
        mScope: kAudioObjectPropertyScopeGlobal, mElement: kAudioObjectPropertyElementMain)
    let system = AudioObjectID(kAudioObjectSystemObject)
    var size: UInt32 = 0
    guard AudioObjectGetPropertyDataSize(system, &address, 0, nil, &size) == noErr else { return [] }
    var ids = [AudioDeviceID](repeating: 0, count: Int(size) / MemoryLayout<AudioDeviceID>.size)
    guard !ids.isEmpty, AudioObjectGetPropertyData(system, &address, 0, nil, &size, &ids) == noErr else { return [] }
    return ids.compactMap { id in
        var streams = AudioObjectPropertyAddress(mSelector: kAudioDevicePropertyStreams,
            mScope: kAudioDevicePropertyScopeInput, mElement: kAudioObjectPropertyElementMain)
        guard AudioObjectGetPropertyDataSize(id, &streams, 0, nil, &size) == noErr, size > 0 else { return nil }
        func read(_ selector: AudioObjectPropertySelector) -> String? {
            var property = AudioObjectPropertyAddress(mSelector: selector,
                mScope: kAudioObjectPropertyScopeGlobal, mElement: kAudioObjectPropertyElementMain)
            var value: Unmanaged<CFString>?
            var bytes = UInt32(MemoryLayout.size(ofValue: value))
            guard AudioObjectGetPropertyData(id, &property, 0, nil, &bytes, &value) == noErr else { return nil }
            return value?.takeRetainedValue() as String?
        }
        guard let name = read(kAudioObjectPropertyName), let uid = read(kAudioDevicePropertyDeviceUID) else { return nil }
        return Input(uid: uid, name: name, id: id)
    }
}

if CommandLine.arguments.dropFirst().first == "--inputs" {
    FileHandle.standardOutput.write(try JSONEncoder().encode(inputs()))
    exit(0)
}

func route(_ input: AVAudioInputNode, to uid: String) {
    guard var device = inputs().first(where: { $0.uid == uid })?.id,
          let unit = input.audioUnit else { exit(11) }
    var bytes = UInt32(MemoryLayout.size(ofValue: device))
    var actual = AudioDeviceID(0)
    guard AudioUnitSetProperty(unit, kAudioOutputUnitProperty_CurrentDevice,
                               kAudioUnitScope_Global, 1, &device, bytes) == noErr,
          AudioUnitGetProperty(unit, kAudioOutputUnitProperty_CurrentDevice,
                               kAudioUnitScope_Global, 1, &actual, &bytes) == noErr,
          actual == device else { exit(11) }
}

func emit(_ message: String) {
    FileHandle.standardOutput.write(Data((message + "\n").utf8))
}

let engine = AVAudioEngine()
let player = AVAudioPlayerNode()
let mono = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: 16000,
                         channels: 1, interleaved: false)!
let fixture = CommandLine.arguments.dropFirst().first
var playback = 0

// Use the same conversion and framing for the synthetic acceptance test.
final class Capture {
    let converter: AVAudioConverter
    var pending = Data()

    init(_ input: AVAudioFormat) {
        guard input.sampleRate > 0, input.channelCount > 0,
              let converter = AVAudioConverter(from: input, to: mono) else { exit(2) }
        self.converter = converter
    }

    func feed(_ input: AVAudioPCMBuffer) {
        let capacity = AVAudioFrameCount(ceil(Double(input.frameLength) * 16000 / input.format.sampleRate)) + 256
        guard let buffer = AVAudioPCMBuffer(pcmFormat: mono, frameCapacity: capacity) else { exit(3) }
        var supplied = false
        var failure: NSError?
        let status = converter.convert(to: buffer, error: &failure) { _, state in
            if supplied {
                state.pointee = .noDataNow
                return nil
            }
            supplied = true
            state.pointee = .haveData
            return input
        }
        guard status != .error, let samples = buffer.int16ChannelData else { exit(4) }
        pending.append(Data(bytes: samples[0], count: Int(buffer.frameLength) * 2))
        while pending.count >= 2560 {
            emit("audio " + pending.prefix(2560).base64EncodedString())
            pending.removeFirst(2560)
        }
    }
}

func readFile(_ url: URL) throws -> AVAudioPCMBuffer {
    let file = try AVAudioFile(forReading: url)
    guard file.length > 0, file.length <= 16000 * 1800,
          let buffer = AVAudioPCMBuffer(pcmFormat: file.processingFormat,
                                         frameCapacity: AVAudioFrameCount(file.length)) else { exit(5) }
    try file.read(into: buffer)
    return buffer
}

func command(_ line: String) {
    playback += 1
    player.stop()
    if line == "stop" { return }
    guard let data = Data(base64Encoded: line) else { exit(6) }
    do {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString + ".wav")
        try data.write(to: url, options: [.withoutOverwriting])
        defer { try? FileManager.default.removeItem(at: url) }
        let buffer = try readFile(url)
        let turn = playback
        player.scheduleBuffer(buffer, completionCallbackType: .dataPlayedBack) { _ in
            DispatchQueue.main.async {
                if turn == playback { emit("done") }
            }
        }
        player.play()
    } catch { exit(7) }
}

do {
    umask(0o077)
    let activity = ProcessInfo.processInfo.beginActivity(
        options: [.userInitiatedAllowingIdleSystemSleep], reason: "Listening for Hey Marvi"
    )
    defer { ProcessInfo.processInfo.endActivity(activity) }
    if fixture == nil {
        guard AVCaptureDevice.authorizationStatus(for: .audio) == .authorized else { exit(8) }
        let input = engine.inputNode
        // Keep playback and capture in Apple's duplex voice-processing unit.
        try input.setVoiceProcessingEnabled(true)
        if let uid = ProcessInfo.processInfo.environment["MARVI_INPUT_UID"], !uid.isEmpty {
            route(input, to: uid)
        }
        let format = input.outputFormat(forBus: 0)
        let capture = Capture(format)
        input.installTap(onBus: 0, bufferSize: 1024, format: format) { buffer, _ in
            capture.feed(buffer)
        }
    }
    engine.attach(player)
    engine.connect(player, to: engine.mainMixerNode,
                   format: AVAudioFormat(standardFormatWithSampleRate: 16000, channels: 1))
    try engine.start()
    emit("ready")
    // Stop on route changes so the user can explicitly rearm the new input.
    NotificationCenter.default.addObserver(forName: .AVAudioEngineConfigurationChange,
                                           object: engine, queue: .main) { _ in exit(9) }
    NSWorkspace.shared.notificationCenter.addObserver(
        forName: NSWorkspace.sessionDidResignActiveNotification, object: nil, queue: .main
    ) { _ in exit(0) }
    if let path = fixture {
        let sample = try readFile(URL(fileURLWithPath: path))
        let capture = Capture(sample.format)
        var tick = 0
        Timer.scheduledTimer(withTimeInterval: 0.08, repeats: true) { _ in
            tick += 1
            if tick == 25 { capture.feed(sample) }
            else { emit("audio " + Data(count: 2560).base64EncodedString()) }
        }
    }
    DispatchQueue.global().async {
        while let line = readLine() { DispatchQueue.main.async { command(line) } }
        exit(0)
    }
    RunLoop.main.run()
} catch { exit(10) }
