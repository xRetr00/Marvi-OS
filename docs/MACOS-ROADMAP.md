# Native macOS support

Updated 2026-12-18. [Setup and verification](phases/macos.md) · [UI contract](UI.md)

## Scope and shipping criteria

The current Apple Silicon preview uses Electron for the control center and
Island, a supervised Python Gateway and Mac-specific speech and inference
backends. The goal is a Mac app that installs, works offline, handles system
permissions, survives sleep and updates safely without a developer checkout.
Keep shared Chat and Gateway behavior. Use native frameworks behind the
existing capability bridge. Decide on SwiftUI replacements surface by surface
after testing accessibility, resource use and window behavior.

## What works today

| Area | Implemented | Remaining checks or limitations |
| --- | --- | --- |
| Shell | arm64 app, menu bar, Dock restore, window controls, Island below menu bar | Preview signing, appearance and accessibility qualification |
| Mac UI | First-run Setup, four Mac sections, keyboard shortcuts, original desktop Voice layout and capability status | Light appearance, localization, native menus and VoiceOver checks |
| Audio setup | Active permission monitoring, local five-second signal check, separate foreground and background input choices, installed voice preview | Validate live TCC prompts, device routing and removal on hardware |
| Gateway | Bundled Python, per-launch token, loopback, SQLite threads, process supervision | Crash recovery and upgrades on clean machines |
| Chat | Streaming text, provider selection, local MLX launcher | MLX and model are separate. Test cloud providers and Keychain migration |
| Voice | Tap-to-talk, Chat dictation, Metal Whisper, interruptible system speech, optional foreground hands-free | Synthetic input tested. Physical audio, echo and noise qualification remain open |
| Microphone | AudioWorklet, input label, stalled-track watchdog, one hands-free retry, SpeexDSP acoustic echo cancellation with reply reference | Default input signal verified. Five synthetic echo delays passed. Check quiet interruptions, physical echo, external routes and sustained live use |
| Background voice | Opt-in Swift helper, native menu start and stop, Island status and interruption, lock and sleep shutdown | Test live permissions, audio routes, echo, user switching, battery and Spaces on hardware |
| Release | Local ZIP build, signature check, isolated smoke profiles | No notarization, stable signing identity, installer or Mac updater |

## Remaining milestones, in order

1. **Audio reliability and privacy.** Investigate intermittent timeouts
   waiting for spoken replies in the foreground smoke test. Test built-in, USB and Bluetooth routes,
   denied and revoked permission, unplug, lock, wake and repeated sessions.
   Measure false wakes per hour, missed phrases, cutoff rate, interruption
   delay, memory and battery use with headphones and speakers. Compare a
   dedicated on-device wake detector with the current transcript check.
   Compare native Core Audio voice processing against the shipped
   AudioWorklet and SpeexDSP path on the same devices. Check pinned inputs and
   system-default recovery after route changes. Require a multi-hour
   live soak without self-triggered replies or leaked microphone access.
   Two hours of synthetic noise and simulated background sessions cover
   buffering and lifecycle checks. Physical echo and battery tests remain open.
2. **Native voice and Island qualification.** Compare the Swift helper with
   foreground capture on the same hardware. Verify real lock, sleep, fast
   user switching, route loss, permissions and microphone-indicator cleanup.
   Test Spaces, fullscreen, external displays and the notch. Stream recognition
   and playback and add recognition language controls. Keep background
   listening off by default.
3. **Mac UI qualification.** Complete standard menus and localized layouts.
   Test full keyboard navigation, VoiceOver, contrast and reduced motion.
   Add a light appearance and check both themes at minimum window size.
4. **Local inference and storage.** Add managed model downloads with hashes,
   progress, disk checks and removal. Supervise an authenticated local server,
   store secrets in Keychain and test offline start, failed launches, profile
   export, migration and restore. Benchmark memory pressure across M-series
   Macs before selecting model defaults.
5. **Platform integrations.** Add native notification and login-item controls.
   Port camera, screen capture, accessibility and automation behind separate
   permission gates. Verify redaction, confirmations, revocation and audit
   history before enabling actions. Qualify browser, accounts, memory,
   scheduled work, room devices, presence and optional desktop pet separately.
   Keep unavailable components disabled until each has a Mac acceptance test.
6. **Distribution.** Declare supported macOS versions and hardware. Add arm64
   CI, sign nested helpers with Developer ID and hardened runtime, notarize
   and staple the release. Verify Gatekeeper on a clean Mac. Implement signed
   updates and rollback, then test interrupted installation and migration
   from the previous release. Validate uninstall and optional data removal.

## Release evidence

For each milestone link the tested commit, OS, hardware, models, measurements,
UI changes, regression counts and remaining risks in the [phase log](phases/macos.md).
Run both manual and hands-free flows before release. Verify that ignored speech
creates no history and disabling listening releases the OS microphone indicator.
Intel support remains an open hardware decision. A green synthetic test alone
does not qualify acoustic performance or permission handling.
