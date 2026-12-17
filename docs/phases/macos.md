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
Mac VAD dependency. Open **Voice → Hands-free** and allow microphone access.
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
Noise suppression and a matching playback text check can reduce echo, but
loudspeakers may still interrupt replies. The wake phrase and commands are
English. This preview has no background listening or streaming transcription.
See the [native Mac roadmap](../MACOS-ROADMAP.md) for the remaining work.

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

- `npm run test:mac` checks the compiled windows, private Gateway, thread
  creation and hide/restore using an isolated profile.
- `npm run chat:mac -- --smoke` also enters a question in the Chat composer,
  checks the streamed answer against stored history and verifies it appears
  on the page. Quit other preview instances first.
- `MARVI_TEST_VOICE=1 npm run chat:mac -- --smoke` injects a synthesized
  question into the microphone path, checks the Paris answer, plays it aloud
  and checks track release on send and discard. It then checks ignored
  background speech, separate and combined wake phrases, automatic turns,
  interruption, timeout, spoken shutdown and the End hands-free button.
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

The runtime reports degraded because Windows live voice, vision, room and accounts
are offline. Browser automation, agent tools, desktop pet, background wake and the
Windows updater remain unavailable. Some shared screens still show Windows
controls. Intel, Windows and cloud provider calls were not tested in this pass.
