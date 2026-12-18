# macOS Voice and Chat preview

## Run from a checkout

On Apple Silicon, install Xcode Command Line Tools and use Node 24, npm 11 and uv. From the repository root run

```sh
npm ci
npm run setup:mac
npm run build:mac
npm run chat:mac
```

Choose **Chat** in the sidebar. The optional local launcher uses MLX and
Qwen2.5-1.5B-Instruct at four bits. First use downloads the model (about
830 MiB) and MLX dependencies. Subsequent launches reuse the cache. No API
key is needed. The model is small and can make factual mistakes.

Leave the launcher running until you quit Marvi from the menu bar. The
launcher starts an MLX development server on loopback with browser origins
disabled. Its inference endpoint has no token and is intended only for a
trusted single-user Mac. The separate Gateway listener requires its own
launch token. Local Chat uses an isolated profile and SQLite history under
`~/Library/Application Support/Marvi-OS/LocalChat`. The model appears under
the existing llama.cpp provider because that adapter accepts local
OpenAI-compatible endpoints.

## First run and audio settings

Setup opens on first launch. Connect a provider or use the local launcher
above. **Use text chat** skips microphone setup. After you leave Setup,
Marvi opens Voice on the next launch. Press **⌘,** to revisit Setup.

- **Microphone access** reads macOS permission status. **Allow microphone**
  requests access. If denied, open **System Settings → Privacy & Security →
  Microphone**, enable Marvi and reopen it. For managed restrictions contact
  your administrator. **Recheck** refreshes diagnostics. Whisper runs locally
  and does not need Apple Speech Recognition access.
- **Microphone** selects the input for Chat dictation, tap-to-talk and
  foreground hands-free. Device names may only appear after granting access.
  **Test mic** samples the level for up to five seconds. The renderer computes
  the meter before audio encoding and sends no samples to the Gateway. Stop it early with **End test**.
- **Background input** selects the native helper's input independently.
  Stop listening before changing devices. If the selected route becomes
  unavailable, reconnect it or select **System default**. Marvi does not
  change other apps’ audio preferences.
- **Speaking voice** lists installed system voices. Use the play button to
  preview or stop. The choice also applies to Voice, background replies and
  Chat Read Aloud. It does not set the recognition language.

## Speak to Marvi

Open **Voice**, select **Start speaking** and allow microphone access. Select
**Finish and send** within 30 seconds. Marvi releases the microphone, transcribes
locally and sends the text to the active Chat model. The answer streams on
screen and macOS reads it aloud. Use **Discard** before sending, **Cancel
reply** during generation or **Stop speaking** during playback. A recording
that reaches the time limit is discarded. For an editable draft use the
microphone in Chat. Restore denied access in System Settings → Privacy &
Security → Microphone, then restart the app.

Setup runs `npm run voice:mac` to build whisper.cpp with embedded Metal kernels
and fetch the multilingual base model (about 141 MiB). Both ship in the ZIP.
Raw audio stays in memory on the Mac. Sent text and answers enter Chat history.
A cloud Chat provider receives the text.

## Hands-free conversations

After updating an older checkout, rerun `npm run setup:mac` to install the
Mac voice dependencies and build SpeexDSP. Open **Voice → Hands-free** and allow microphone access.
Use headphones while testing. Microphone capture and local recognition stay
on while the Voice page is visible, including during replies.

1. Say **Hey Marvi** and pause until the screen says **Listening for a
   question**, or include the question in the same breath.
2. Pause to send. WebRTC checks 20 ms frames. About 700 ms of detected
   silence ends a turn. Whisper then transcribes the buffered speech.
   A continuous 30-second turn ends the session without sending it.
3. Speak over a reply to interrupt generation or playback. Ask follow-ups
   without a wake phrase for 15 seconds after the reply. After that, the
   microphone remains on and the wake phrase is required again.
4. Say **Stop** or **Cancel** while awake to return to standby. Say **Stop
   listening** even in standby or choose **End hands-free** to release the
   microphone. Hiding the window or leaving Voice also cancels capture.

Wake detection checks the start of the local transcript, including the
spellings Marvie and Marvy. It requires a pause for recognition. Speech before
activation stays out of Chat. During a conversation, nearby voices can
interrupt or send text. The wake phrase does not authenticate the speaker.
Hands-free pairs the microphone with the actual synthesized reply and runs
acoustic echo cancellation before speech detection. It also ignores matching
transcript fragments. Other apps, loudspeakers, distortion or long Bluetooth
delays can still cause unwanted interruptions. The wake phrase and commands are
English. Transcription still waits for a pause.

## Native background listening

Run `npm run setup:mac` after upgrading to build the Swift helper with the
Xcode Command Line Tools. The ZIP already includes it. Connect a Chat model
first. Background starts off on every launch.

1. Choose **Voice → Background** or **Start Background Listening** from
   Marvi's menu bar. Allow microphone access. The menu bar shows **Mic on**
   and the Island shows **Say “Hey Marvi”** when ready.
2. Hide the control center or navigate to another page. Say **Hey Marvi**,
   wait for **Listening**, then ask a question. You can also combine the wake
   phrase and question. A missed phrase stays out of Chat. Try the two-step
   form if a short name goes unrecognized.
3. While Marvi answers, speak to interrupt or choose **Interrupt** on the
   Island or **Interrupt Reply** in the menu. A follow-up can start within
   15 seconds. Nearby speech can reach the selected Chat provider during
   this time. Audio stays local. Sent questions and answers enter Chat
   history. The Island shows status and controls without transcript text.
4. Choose **Mic off** on the Island, **Stop Microphone** in the menu bar,
   **Stop background listening** in Voice, or say **Stop listening**.
   Saying **Stop** alone while awake returns to wake standby with the mic on.

This is an app-owned Swift process. Marvi must stay running. Quit, lock,
sleep, switching users, a lost audio route or a failed service ends capture.
Restart explicitly after resuming. The service does not install a login item.
End background listening before using foreground dictation. Foreground
hands-free retains its separate stop-on-hide behavior.

The Swift helper uses AVAudioEngine voice processing and the background input.
The foreground AudioWorklet and SpeexDSP measurements below apply only to
foreground mode. Physical device qualification for the Swift path is open.
See the [native Mac roadmap](../MACOS-ROADMAP.md) for the remaining work.

## Permission and route recovery

During capture Marvi checks microphone authorization once per second.
Denial or restriction stops listening and returns to Setup if the app
remains running. Restore permission, then start again explicitly. If the
native helper reports a route change, choose the intended background input
and rearm it. A disconnected pinned foreground microphone goes through the
same bounded loss handler as an ended track.

## Foreground microphone reliability

The active input label appears in Voice. Hands-free shows **Echo cancellation
on** when capture is active. Marvi follows the selected input. If it ends or
stops providing frames for four seconds, Marvi discards that recording,
interrupts any reply and tries reopening the selected input once. System default
may switch microphones. A pinned input must still be available. After recovery, say **Hey Marvi** again. A second failure,
persistent mute (over three seconds), permission denial or leaving the
screen stops the session. Tap-to-talk and dictation stop on input failure
so two devices cannot be combined in a single message.

Mac capture uses AudioWorklet. Hands-free creates a private temporary file
for the synthesized reply, deleted after the Gateway reads it. Microphone
samples stay in memory. Chat Read Aloud and tap-to-talk retain direct
system speech playback. Speech rendering still completes before playback.

## Use your own provider

Run `npm run dev` after setup or extract the ZIP and open Marvi OS.app.
The bundled Python Gateway starts automatically. Use Providers to connect
a running local endpoint or configure an API provider, then pick a model
and open Chat. Requests to a cloud provider leave the device. This profile
uses `~/Library/Application Support/Marvi-OS` by default and respects
`MARVI_HOME`. Its settings and conversations are separate from the MLX demo.

## Build and verification

`npm run build:mac` type-checks both Electron targets and bundles a managed
Python interpreter and the Chat subset of the Gateway dependencies constrained
by uv.lock. The build stages outside the checkout so synced folders cannot
add Finder metadata during signing. It verifies the ad hoc signature and
creates `apps/desktop/dist/Marvi-OS-mac-arm64.zip` on Apple Silicon. MLX and
Qwen weights stay outside the archive. This preview has no hardened runtime,
Developer ID signature or notarization.

- `MARVI_TEST_MAC_UI=1 npm run test:mac` checks first launch, permission
  status, remembered selections, speech rendering, navigation and Voice at
  920 × 620. On an authorized Mac it exercises the meter with fake Chromium
  audio. Set MARVI_SCREENSHOTS to an existing absolute directory to capture
  the four pages and the smaller Voice window.
- `npm run test:mac` checks the compiled windows, private Gateway, thread
  creation and hide/restore using an isolated profile.
- `npm run chat:mac -- --smoke` also enters a question in the Chat composer,
  checks the streamed answer against stored history and verifies it appears
  on the page. Quit other preview instances first.
- `MARVI_TEST_BACKGROUND=1 npm run chat:mac -- --smoke` passes a generated
  speech file to the native helper, closes the control center, checks the
  model response and Island, exercises native menu callbacks and simulates
  lock, sleep and user-switch notifications. This test plays a brief reply.
  Only an unpackaged test launch selects a file as the helper input.
- `MARVI_TEST_VOICE=1 npm run chat:mac -- --smoke` injects a synthesized
  question into the microphone path, checks the Paris answer, plays it aloud
  and checks track release on send and discard. It then checks ignored
  background speech, separate and combined wake phrases, automatic turns,
  interruption, timeout, spoken shutdown and the End hands-free button.
  It injects an 80 ms delayed copy of the actual reply at 40% amplitude,
  ends an input track without an event and checks recovery and navigation.
  Occlusion throttling is disabled only in the synthetic voice test window.
  For a hardware check, grant
  access, repeat the question aloud and verify the microphone indicator goes
  away on finish and discard.
- `npm test` runs desktop regression tests. From services/gateway, run
  `PYTHONPATH=src .venv/bin/python -m pytest tests/test_mac_desktop.py`
  to check authentication, route restrictions and persistence across restarts.

On macOS 27.2.1 arm64 with Electron 43.4.1 and Python 3.12.16, 627 desktop
and 253 focused Gateway tests passed. The real MLX model answered the capital
of France question with Paris. The extracted archive passed strict signature
verification and started its own Python child and two renderers.

Voice verification on Apple M4 (base d4c303a5, 2026-12-17) passed with 255
focused Gateway tests. The Electron test used synthesized input. Physical
microphone routing and the permission dialog still need a manual check.
A warm whisper-cli run on the 1.81 s English question used Metal, took
0.58 s wall time and peaked at 342,261,760 bytes resident memory. First
initialization can take several seconds.

## Hands-free verification

On 2026-12-17, Apple M4, macOS 27.2.1, base eacc19e1, Electron 43.4.1,
WebRTC VAD 2.0.14, multilingual Whisper Base via whisper.cpp 1.8.3 and
MLX Qwen2.5-1.5B-Instruct-4bit, 631 desktop and 256 focused Gateway tests
passed. A warm local VAD and Whisper pass over a prerecorded 1.81 s question
plus silence took 0.62 s wall time with 344,276,992 bytes maximum resident
size reported by /usr/bin/time. This excludes live capture and Chat.

The Electron smoke ignored a pre-wake question, recognized separate and
combined wake phrases, recorded two question/answer pairs before timeout,
and released the track on spoken and button shutdown. The UI left playback
406 ms after scheduling synthetic input, including a 100 ms fixture delay.
This measures the UI transition, not acoustic cutoff. An initial longer test
timed out. Varying frame alignment exposed “Marvin” substitutions. Giving
Whisper the name as context produced “Hey Marvi” at all five retested
alignments. The final smoke passed. At 1180 × 760 the Voice screen showed
the listening status, orb, transcript, mic notice and end button together.
The extracted ZIP passed strict signature verification in a clean directory
and its bundled VAD and recognizer transcribed the question. Real room echo,
wake accuracy, microphone permissions and extended use remain unverified.

## Echo and recovery verification

2026-12-17, base d111d568, Apple M4, macOS 27.2.1, Python 3.12.16,
SpeexDSP 1.2.1, NumPy 2.5.2 and Metal Whisper Base. The extracted ZIP
passed strict signature verification. The bundled Python and shared library
reproduced the following controlled results.

- `test_mac_echo_and_interruption` adds three delayed copies of synthesized
  speech at 80, 101.25 and 140 ms with gains 0.40, 0.11 and 0.05 plus
  seeded noise. The measured **36.7 dB** reduction compares input and
  processed energy in this echo-only fixture, including frame suppression.
  No speech event fired. With a second question starting at 500 ms and
  playback ending at 900 ms, VAD fired in the frame starting at 760 ms and
  Whisper returned “What is the capital of France?”
- A separate accelerated run reused one worker for 60 repetitions with varying
  noise seeds. Across 345.6 seconds of audio, zero voice events fired. The
  95th percentile was 1.05 ms per 80 ms batch, with a process peak of
  56,066,048 bytes. This measures local filtering and VAD, excluding IPC,
  live input, transcription and generation.

- The final Electron run injected an 80 ms reflection of two real rendered
  replies. The UI left playback 507 ms after scheduling the interruption
  (includes 100 ms fixture delay). The input recovered after a simulated
  track loss, returned to wake standby and released on navigation. The
  packaged launcher started the local Gateway. A spoken stop during rendering
  can log “Speech rendering stopped” in Electron while the UI cancels normally.
  Earlier runs lost capture while testing foreground behavior. The synthetic
  test now disables occlusion throttling in its window. Production retains
  stop-on-hide behavior, which needs a separate real desktop check.

**Remaining hardware checks.** Run with built-in speakers at several volumes,
USB and Bluetooth microphones, headphones and overlapping voices. Change the
default input, unplug it mid-turn and verify the new device label, fresh wake
requirement and microphone indicator. Test revoked access, hardware mute,
lock, sleep and wake. Measure missed interruptions, false wakes, battery use
and memory over multiple hours before qualifying background listening.

## Background voice verification

2026-12-17, base c56e66fd, Apple M4, macOS 27.2.1, Swift 6.4.2,
Electron 43.4.1, Python 3.12.16, Whisper Base and local four-bit Qwen.

- 635 desktop and 257 focused Gateway tests passed. Coverage includes
  permission refusal, cancelled startup, stale sessions, stalled audio,
  wake gating, interruption and follow-up expiry.
- The Electron test started Background, hid the main window, recognized
  “Hey Marvi, tell me the capital of France”, received a Paris reply and
  completed native playback. The Island stopped capture. Native menu
  callbacks restarted and stopped it. Simulated lock, suspend and user switch
  stopped the service and their inverse events left it off. Foreground
  tap-to-talk and hands-free regression tests also passed.
- Inspected the 1180 × 760 Voice panel and speaking Island. The Island
  showed the microphone icon, Speaking, Interrupt and Mic off without
  transcript text. The control center explained the hidden-window behavior.
- The ZIP and bundled arm64 helper passed strict code signature checks.
  An extracted helper and Python fixture run took 7.82 seconds and reported
  343,162,880 bytes peak resident size via /usr/bin/time. This includes
  fixture generation, initial silence, transcription and a short spoken
  reply. The helper exited on stdin closure. The packaged launcher started.
- Synthetic file input bypasses the physical microphone and Apple's live
  voice-processing mode. One test phrasing lost its wake prefix and was
  correctly ignored. Live wake accuracy, real permission dialogs, speaker
  echo, system power transitions, route changes, Spaces and long-running
  resource use remain open.

### Mac setup and Voice UI verification

2026-12-17, base dcee5fa8, Apple M4, macOS 27.3, Electron 43.4.1,
Swift 6.4.2, Python 3.12.16 and local MLX Qwen2.5-1.5B-Instruct 4-bit.

- 637 desktop tests and 257 targeted Gateway tests passed. Type checks and
  the arm64 build passed. Lint had 109 formatting warnings and no errors.
- Fresh-profile setup matched the reported microphone authorization. The
  helper found three inputs. The system listed 184 voice entries. Selection
  and reset passed. The five-second test detected Chromium synthetic audio
  without adding a message. Selected Samantha speech rendered as WAV.
- Reviewed Voice, Setup, Chat and Providers at 1180 × 760 and Voice at
  920 × 620. The local composer streamed a Paris answer. The native fixture
  passed hidden-window Chat, menu bar, Island and simulated shutdown events.
- The extracted app and helper passed strict signature checks. The bundled
  helper listed inputs and bundled Python synthesized speech. The packaged
  local launcher reached Gateway startup. Signing is ad hoc.
- Two foreground synthetic runs timed out waiting for a spoken reply.
  Two subsequent runs passed the full sequence with two simulated echoes,
  four conversation messages, track recovery and release. Interruption took
  514 ms with event tracing and 410 ms without it, measured from scheduling
  synthetic speech to leaving playback. The timeout cause remains unresolved.
- Physical capture, pinned native voice-processing routes, actual TCC
  permission prompts, speaker leakage and hardware unplug remain unverified.

The runtime reports degraded because Windows live voice, vision, room and accounts
are offline. Browser automation, agent tools, desktop pet and the
Windows updater remain unavailable. Mac navigation omits these controls. Intel, Windows and cloud provider calls were not tested in this pass.

### Restored desktop UI and audio reliability — 2026-12-18

Apple M4, macOS 27.3, Electron 43.4.1, Python 3.12.16 and local MLX
Qwen2.5-1.5B-Instruct 4-bit, based on [3d00d9a6](https://github.com/xRetr00/Marvi-OS/commit/3d00d9a6).
Voice uses the desktop layout with Mac audio controls. Checked the shared
sidebar, grid, original orb and calendar at 1180 × 760. At 920 × 620 the
calendar collapses to leave the activity panel and controls visible.

- One authorized five-second default microphone level check on this Mac
  reached 0.105 on the normalized UI meter. One track opened and ended.
  No audio was saved or sent for recognition. Chat remained empty. The
  external cutoff triggered a stopped-track warning. The app now starts
  the timer when capture opens and treats the meter deadline as completion.
  Subsequent checks used synthetic devices only.
- Two hours of simulated standby delivered 90,000 packets of 80 ms Gaussian
  noise (seed 234, standard deviation 9 PCM16 units) through SpeexDSP and
  WebRTC VAD. No speech events occurred. Buffered pre-roll stayed at or below
  300 ms. A separate fake-clock test simulates twelve ten-minute native
  sessions and checks timer cleanup and absence of Chat requests.
- A synthetic three-path room produced false speech starts at 220 and 250 ms.
  With the new onset check, direct delays of 20, 80, 160, 220 and 250 ms
  produced zero starts and measured 36.4, 36.7, 34.3, 33.6 and 24.3 dB
  attenuation respectively. Reflections followed the direct path by 340
  and 960 samples. Reproduce with the room generator in
  `test_mac_echo_and_interruption`. The threshold may miss very quiet
  interruptions. Check speech levels across real rooms before release.
- A simulated authorization change stopped capture and refreshed Setup.
  No macOS privacy settings were changed. Testing actual permission
  revocation, USB and Bluetooth unplug, loudspeaker echo, battery use and
  continuous real-time operation still requires physical qualification.
- 641 desktop and 258 targeted Gateway tests passed. The extended echo test
  also passed separately with the attenuation assertion at every delay. Type
  checks passed. Lint reported 109 existing warnings and no errors.
- Electron UI smoke simulated loss of the selected microphone while the
  track was still live. It verified cancellation, permission recovery and
  empty Chat history. The local composer, hidden background fixture, menu,
  Island and simulated session transitions passed. Two foreground runs
  passed with 506 ms and 510 ms to interrupt respectively, measured from
  scheduling the synthetic interruption. The second included the playback
  onset check. The previous timeouts did not recur. Their cause remains open.
- Built the arm64 ZIP. Verified the extracted app and helper signatures,
  enumerated three native inputs and rendered a WAV with bundled Python.
  An isolated packaged MLX launch reached Gateway startup. The preview is
  ad-hoc signed and has no notarization.
