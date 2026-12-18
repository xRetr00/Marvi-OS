# Implementation Log

## 2026-12-18 — Restore desktop styling and improve Mac microphone recovery

- Restored the original sidebar, Voice grid, particle colors, background,
  calendar and activity view. Kept Mac setup, shortcuts and supported controls.
- Kept the level check local. Added active authorization monitoring, pinned
  input loss handling, renderer crash cleanup and helper exit diagnostics.
- Added a playback-only speech onset check after reproducing false activity
  from long delayed echoes. The [phase log](phases/macos.md) records the
  physical level check, accelerated standby tests and synthetic room results.
  See the [roadmap](MACOS-ROADMAP.md) for outstanding hardware tests.

## 2026-12-17 — Mac setup and Voice controls

- Added Mac navigation, first-run setup, permission diagnostics, a timed
  microphone check and system speech preview. Reworked Voice around the
  particle orb and translucent audio controls. Removed Windows-only sections
  from Mac navigation. Windows keeps the existing control center.
- Saved foreground and native input choices independently. Applied the system
  voice choice to generated replies, previews and Chat Read Aloud.
- [Verification](phases/macos.md) covers 637 desktop and 257 Gateway tests,
  UI smoke, local Chat, Swift background listening and the packaged launcher.
  Two synthetic hands-free timeouts preceded two passing reruns.
  [Remaining work](MACOS-ROADMAP.md) includes physical device qualification,
  accessibility, appearance and release signing.

## 2026-12-17 — Swift background voice, menu bar and Dynamic Island

- Added an opt-in native microphone and playback helper supervised by
  Electron. Added Background to Voice, start and stop controls to the
  menu, and status, interruption and microphone stop to the Island.
- [Mac verification](phases/macos.md) passed with 635 desktop tests,
  257 Gateway tests, hidden-window voice and foreground regression tests.
  Verified the extracted app, helper signature and launcher. Lint reported
  109 warnings and zero errors.
- The [roadmap](MACOS-ROADMAP.md) tracks physical microphone, live echo,
  permission, system lifecycle and multi-display checks still required.

## 2026-12-17 — Mac microphone recovery and acoustic echo cancellation

- Moved Mac capture to AudioWorklet, paired playback with microphone audio,
  added SpeexDSP filtering before WebRTC VAD and displayed the active input
  and echo status. Hands-free retries a lost track once in wake standby.
- [Verification](phases/macos.md) passed with 631 desktop and 257 focused
  Gateway tests, including a synthetic room and overlapping speech. The
  Electron run checked interruption, recovery, stop and navigation. The ZIP
  passed strict signature verification. Lint reported 110 warnings, no errors.
- [Open work](MACOS-ROADMAP.md) includes physical device and permission
  testing, real-room echo and battery measurements and a multi-hour soak.

## 2026-12-17 — Hands-free Mac conversations

- Added opt-in foreground listening, a local “Hey Marvi” check, WebRTC
  silence detection, interruption, follow-ups and spoken shutdown. Added
  the Voice controls, microphone notice and updated Overview input label.
- [Verification](phases/macos.md) passed with 631 desktop tests, 256 focused
  Gateway tests and the synthetic Electron interaction. Lint reported 110
  warnings and zero errors. Hardware audio acceptance remains open.
- Added the [native macOS roadmap](MACOS-ROADMAP.md) covering remaining
  audio, UI, platform and release milestones.

## 2026-12-17 — Apple Silicon Voice

- Added microphone input, Metal-accelerated local Whisper, Chat dictation
  and interruptible macOS speech. The voice screen shares Chat history.
- [Mac verification](phases/macos.md) passed with 627 desktop and 255 focused
  Gateway tests. The synthesized question reached MLX and the system voice.
  Send and discard released capture. Physical microphone validation is open.
- Verified the ZIP signature in a clean temporary directory, transcribed with
  its bundled Python and Whisper and launched the packaged Gateway. Synced
  folders can add Finder metadata that interferes with strict verification.
  Lint reported 110 formatting warnings and no errors.

## 2026-12-17 — Apple Silicon Gateway and Chat

- Added a private, supervised Python Gateway and a text-only profile for the
  existing chat service. Bundled Python with the app and added an opt-in MLX
  launcher using a separate local profile.
- The [Mac verification](phases/macos.md) passed with 627 desktop tests and
  253 Gateway tests. Verified a real streamed response through the Chat
  composer and checked transcript persistence. The packaged app started its
  own Gateway. Lint reported 107 existing formatting warnings and no errors.

## 2026-12-17 — macOS desktop preview

- Added the [offline Mac shell](phases/macos.md), menu bar and Application
  Support storage. Windows native resources stay in the Windows package.
- Restored optional Mac build binaries in the lockfile. Added a local archive
  build and a two-window smoke test. Made the pet fixture portable and aligned
  the icon test with the existing 47 entries.
- Verified 627 desktop tests, both type checks and the Electron smoke test on
  Apple Silicon. The extracted archive passed strict signature verification
  and launched two renderers. macOS emitted a sandbox extension warning for
  the temporary app path. Distribution signing and notarization remain open.

## 2026-09-24 — Provider fallback and prompt-budget hardening

- Prevented a local GGUF/safetensors filesystem path from being forwarded as a
  model ID when llama.cpp fails over to a cloud provider. The fallback now uses
  that provider's configured job model or its default, with a structured warning
  recording the substitution.
- Added a 28,000-character replay budget for old Chat history. Turns are
  discarded oldest-first as complete user/assistant units, while the current
  request and reply policy remain uncapped by Marvi. This addresses the logged
  16,838-token context overflow without changing the stable-prefix layout.
- Regression coverage passes for local-path fallback and whole-turn history
  trimming. Focused Gateway suite: 75 passed.

## 2026-09-23 — Stable chat prefix and bounded volatile context

- Split Chat prompt assembly into a stable identity/instruction system message
  and a bounded 12,000-character volatile context message. The latter carries
  date/time, the rolling summary, automatic memory recall, curiosity, plugin
  ambient state, self-awareness, and the skill catalogue.
- Replayed conversation history now sits immediately after the stable system
  message. The volatile context is inserted immediately before the active user
  message, preserving the stable prefix and history for provider KV-cache
  reuse. The stable system message is byte-identical across changing recall
  context, covered by Gateway regression tests.
- Verified the Gemma 4 QAT GGUF through llama.cpp `/props` and
  `/apply-template`: it supports system roles and tools and preserves the
  intended ordered turns. The active Qwen3 llama.cpp server then exposed the
  compatibility edge: its template rejects any system message after the first
  one. The marked user context is therefore intentional and keeps the same
  ordering without a model-name exception.
- Tokenized two rendered prompts with llama.cpp `/tokenize` using the same
  stable prefix, history, and current-turn shape while changing only volatile
  date/context. On the active Qwen3 server, longest common prefix improved from
  70/117 tokens (59.83%) with volatile content inside the initial system
  message to 121/144 tokens (84.03%) with the separated marked-context layout.
  This is a rendered-template LCP measurement, not a claim that llama-server's
  cache remained resident between unrelated runs.

## 2026-09-23 — Easy locale expansion

- Generalized interface locale registration, persistence validation, native
  language labels, and `Intl` number/date/currency/relative-time formatting.
- Added English, German, Spanish, French, Italian, Portuguese, Dutch, Polish,
  Turkish, Russian, Ukrainian, Hindi, Indonesian, Vietnamese, Swedish, Danish,
  Norwegian, Finnish, Czech, Greek, and Romanian to the interface picker.
- Arabic remains the only completed non-English catalogue; the new LTR locales
  intentionally fall back to English until their translation catalogues are
  reviewed. RTL/CJK languages remain outside this milestone.

## 2026-09-23 — Unbounded chat output and compact tool schemas

- Chat no longer passes the provider's voice/auxiliary output reserve; for
  OpenAI-compatible local providers, llama.cpp can stop at EOS or its own
  context limit instead of being cut off at 1024 tokens. Voice and auxiliary
  jobs keep their explicit budgets.
- Added Preferences → Model context → Deferred Marvi tools. It persists
  `MARVI_DEFER_TOOLS=lazy`, keeps every tool callable, and publishes a short
  description/open argument object for non-core tools to reduce prompt-prefix
  churn and improve llama.cpp KV-cache reuse. It is off by default.
- Today's logs showed 107 tool schemas and 15k–20k input tokens on chat turns;
  llama.cpp then evicted 0.4–0.75 GiB prompt-cache entries and reprocessed the
  prompt. The compact mode targets that request-shape pressure; cache eviction
  remains dependent on llama-server's configured cache size.

## 2026-09-23 — llama.cpp provider support

- Split llama.cpp from vLLM in the provider registry so labels, URLs, model
  environment variables, and connections describe the actual server.
- Added the documented `127.0.0.1:8080/v1` default, an editable local URL in
  Providers, router-aware model catalog fetching with OpenAI fallback, and
  llama.cpp native reasoning fields.
- Confirmed the upstream server contract against its current documentation:
  `/health`, `/v1/models`, router `/models`, native reasoning controls, and
  Hugging Face downloads. Marvi lists models but does not own GGUF downloads.

## 2026-09-23 — Independent interface direction

- Added a persisted Follow language/RTL/LTR preference beside interface
  language. Follow language preserves the shipped fully mirrored Arabic mode.
- Explicit LTR retains the left-to-right application shell while Arabic prose,
  Chat content, inputs, and isolated technical values keep correct BiDi behavior.
- Direction synchronizes between the control center and Dynamic Island without
  changing speech or memory settings.

## 2026-09-23 — Arabic RTL acceptance

- Replaced the remaining physical edge colors with logical edges and mirrored
  the active navigation accent in RTL.
- Added a reusable LTR isolate for paths, filenames, URLs, provider/model IDs,
  MCP IDs, and commit hashes embedded in Arabic UI. Code and raw diagnostics
  retain their original direction and content.
- Reviewed the control center, Preferences, Chat, and confirmation Island in
  built renderer captures under `docs/evidence/arabic-rtl-*.png`, fixing the
  English conditional copy those captures exposed.

## 2026-09-23 — Dynamic Arabic status and formats

- Localized provider failures, tool activity, room device diagnosis, runtime
  health, voice state, and known Gateway-written prose at the renderer boundary.
- Routed live counts, decimals, currencies, dates, clocks, durations, and
  relative times through the persisted interface locale. Unknown diagnostics
  retain their exact English fallback and technical payloads remain LTR.
- Speech behavior and the English memory storage pipeline remain unchanged.

## 2026-09-22 — Static Arabic renderer copy

- Extracted static JSX text, accessibility labels, placeholders, and page copy
  into a reactive renderer catalogue. The Arabic JSON catalogue covers the
  control center, settings, Chat, room, vision, memory inspection, workflows,
  browser controls, and Island copy. Technical names and identifiers stay
  unchanged. A source audit fails when a static extracted key lacks Arabic.
- Dynamic status and error strings, Gateway-authored prose, remaining formats,
  and visual RTL acceptance are the next milestones. No speech engine or
  Arabic memory index was added.
- Desktop typecheck and production renderer build passed; 609 desktop tests
  passed, including the catalogue audit; `git diff --check` passed.

## 2026-09-22 — Arabic interface groundwork

- Added a persisted English/Arabic interface preference, cross-window sync,
  document direction and language, Noto Sans Arabic, CSS logical spacing and
  borders, and Arabic number/date/relative-time helpers.
- Translated the navigation, settings rail, language control, and the primary
  Chat session/composer controls. English remains the fallback for untranslated
  interface text. Full catalogue extraction, Gateway-authored prose, and visual
  RTL review remain open, so B8 has not met its acceptance boundary.
- Speech and memory localization were removed from B8 scope at the owner's
  request. Memory extraction, distillation, and dreaming now instruct their
  models to write English facts from input in any language through the existing pipeline; the
  Arabic exchange boundary is covered by the Gateway remembering test.

## 2026-09-19 — The sandbox became a boundary, and Marvi takes meeting notes

- **B3 finished** (`lowbox.py`). The Job Object was never a security boundary
  and said so; now there is an AppContainer behind it, and the difference is
  that the kernel refuses the handle rather than a wrapper refusing the call.
  Measured on the owner's host: reading the home directory, reading a project
  file, writing outside the scratch directory and opening a socket through raw
  `ctypes` all fail, and pandas still runs. **It does not always engage** -- a
  Python installed for every user cannot be granted to the container -- and the
  result says `isolation: appcontainer` or `isolation: job` with the reason,
  because a sandbox that quietly stops being a boundary is worse than one that
  never claimed to be.
- **B5** (`audiocapture.py`, `meetings.py`). Both sides of a call: the
  microphone for the owner, WASAPI loopback for everyone else. Loopback is
  ctypes because the PortAudio that ships with `sounddevice` does not carry the
  flag, and the capture is proved by playing a 440 Hz tone and measuring 440.0
  Hz back rather than by trusting a mock.
- **Recorded live, transcribed afterwards**, against the plan's wording and for
  the plan's own acceptance: two recognisers running through a thirty-minute
  call is how "voice latency unaffected" stops being true. Windows of thirty
  seconds, silence skipped, both sides interleaved by timestamp -- so the
  speaker is *which stream it arrived on*, which is exact rather than inferred.
- **Marvi never starts a recording.** `due()` finds a calendar meeting worth
  offering; `start()` is the only thing that opens a microphone, and it refuses
  until the owner has read a notice about recording other people and accepted
  it once. An indicator sits in the status bar for the whole session and says
  whether each side is actually being heard, because recording with a muted
  microphone looks exactly like recording.
- **Two defects in the existing speech runtime, found by using it properly**:
  it dies on a 64 KiB chunk, and it dies on flush past about twelve seconds.
  Both were silently truncating Telegram voice notes and chat dictation.
  Worked around in the shared helper -- smaller chunks, and the last cumulative
  partial kept when flush dies -- and raised for a real fix.
- **B8 planned**: the product in another language, Arabic first because it
  breaks the most assumptions. The plan separates the three kinds of text Marvi
  has (model-facing stays English), and puts the right-to-left sweep *before*
  any translation, because translating into a layout that then has to be
  rebuilt is the expensive order.
- Desktop suite green; Gateway suite pending a concurrent refactor of
  `dictation.py` landing.

## 2026-09-18 — Three big items, the board, and the Workflows page

- **B4, workspace snapshots** (`treecheck.py`). `terminal_run` classifies its
  command first, and a destructive one gets a shadow-git snapshot of the whole
  workspace before it runs -- PowerShell verbs included, which is what the flat
  file checkpoints never covered. The store is a bare repository per root under
  the checkpoint directory; the user's `.git` gains nothing. `file_checkpoints`
  now lists file and tree snapshots together and `file_restore` takes either.
- **B3, the code sandbox** (`sandbox.py`). `code_run` puts a `python -I` in a
  Job Object capped at 512 MB and four processes, in a scratch directory that
  is deleted after, with `socket` removed from the child. Its output comes back
  as untrusted. **It is not a security boundary and says so**: a Job Object
  limits resources, not reach, and the AppContainer token that would make it a
  boundary is the unbuilt half of that item. Claiming otherwise in a tool
  description is how somebody runs something they should not have.
- **Phase 17, the jobs board** (`jobs.py`). Cards, attempts, comments and
  transitions as rows rather than a dictionary that dies with the process, so
  "Harvi is fixing the failing test" is still true after a restart -- and a card
  left running by a dead Gateway is corrected to failed with `restart`, said
  plainly rather than left spinning. `subagents.py` opens and closes a card for
  every job it runs, so nothing has to remember to file one.
- **B6, automations** (`automations.py`). "When X happens, do Y", matched with
  no model in the loop. Every action goes through the ordinary tool path, so a
  sensitive one still waits for the user -- an automation *asks for* a tool
  call, it never gets a private way to make one. Marvi can propose a rule; the
  proposal is written disabled whatever it says, because a model that can write
  its own standing instructions can quietly grant itself anything.
- **The Workflows page.** The rules and the board in one place, because the
  question people actually ask spans both: what is running, and why has nothing
  happened since Tuesday. The board holds `GET /jobs?after=` open rather than
  repainting on a timer, and the only colour on the page is on the two columns
  that want something from the person.
- **Slash commands in the composer**, on assistant-ui's trigger popover with a
  matcher of Marvi's own: the default one stops at the first space, which is
  right for `@file` and wrong for `/goal buy milk before six`. Three commands,
  and the bar for a fourth is that typing English cannot already do it --
  `/compress` folds what has scrolled out of the window (new endpoint),
  `/goal` puts the line on the board, `/new` starts a conversation.
- **B7 planned**: macOS and Linux builds, reversing the entry that was under
  Rejected. The plan says what actually blocks it -- five Rust hosts against
  `windows-sys`, WNF, Core Audio, Job Objects and an NSIS updater -- and starts
  with a capability table, because a port that fails at the moment of use is
  worse than one that greys the control out and says why.
- Gateway suite and the desktop web typecheck green; 31 new tests across
  `test_treecheck.py`, `test_sandbox.py`, `test_jobs.py`, `test_automations.py`,
  `commands.test.ts` and `workflows-page.test.tsx`.

## 2026-09-18 — Commerce and travel chat cards

- Extended the existing Gateway-validated `present_widget` contract with six
  card kinds: receipt, cart, order status, booking, stays, and flight tracker.
  Each requires an evidence ID from a successful tool in the same turn. The
  Gateway checks every displayed fact against the tool result, attaches
  provenance, caps fields, and rejects unsupported status or amount claims.
  Chat renders the matched result and optional public source link. The actual
  action or lookup remains with the Gateway tool.
- Complete structured connected-account results create cards immediately.
  Browser and web results expose a same-turn evidence ID; the model can arrange
  a card from that result, and the Gateway checks every fact before display.

## 2026-09-18 — Chat failure and navigation polish

- Provider startup errors and stored error rows now render as a single compact
  failure card with a plain summary, expandable technical payload, and retry.
- Chat has a right-gutter map for long threads, with active/visible markers and
  click-to-turn navigation. The outside coder roster and job cards use the
  installed TheSVG Claude Code and Codex marks.
- Desktop web typecheck and 49 focused chat/agent tests passed. Visual and live
  provider validation remain to be run in the packaged app.

## 2026-09-18 — The medium tier finished, and a veto made opt-in

- **Hook refusal is a grant, not a claim.** Installing a plugin no longer hands
  it a veto over Marvi's tools: it watches until the user names it in
  `MARVI_HOOK_GUARDS`, and a block from an ungranted plugin is logged once --
  with the setting that would allow it -- and ignored. Same rule as
  `register_tool`, which has always been a request.
- **M3 (endpoint).** `POST /v1/chat/completions` and `GET /v1/models` behind
  `localauth`. Driven end to end with the real `openai` package over a socket,
  which is how the missing `prompts/api.md` was found: every call had been
  raising a 500 from inside the turn while unit tests passed, because they
  never got that far. The ACP-agent half stays a phase, and the backlog says
  why.
- **M5 (image generation), and the contract under it.** A tool can hand back
  `{"produced": {name, media_type, data}}` and the chat dispatcher -- which
  knows the thread, as a handler never does -- turns it into an attachment.
  `image_generate` is the first user; the owner-supplied `ImageGeneration`
  effect stands in at the image's size while it draws.
- **M6 (compression).** 12,000 characters per tool result, the rest readable
  through `tool_more`. Strings only, so shapes survive; drivers, confirmations
  and widget tools are never trimmed.
- **M10 (replayable runs).** One trace id per turn, every step journalled, and
  `POST /runs/{trace}/replay` which *answers* tools from the recording instead
  of calling them. A replay cannot act, and says so in its own result.
- **M11 (Focus Assist).** Read from undocumented WNF state, timidly: a definite
  profile counts, anything unclear changes nothing. Unconfirmed on this machine
  -- the state publishes zero bytes until Focus Assist is switched on once.

One regression found and fixed: wrapping the turn for hooks and compaction
(2026-09-16) changed `send_stream` to `**options`, and `/chat/stream` calls it
positionally -- so the chat window was broken while 2,029 tests passed. The
signature is spelled out again and a test asserts it matches `_send_stream`.


## 2026-09-16 — The medium backlog tier

Seven of the eleven items in `docs/backlog/medium.md`:

- **Compaction (M1).** The premise was wrong in a useful way: the window was
  never unbounded, so a long conversation did not overflow, it forgot its own
  beginning. `Chat.compact` now folds what scrolls out into a running summary
  that rides in front of the window; it runs after a turn, folds into itself,
  and never touches the stored messages.
- **Hooks that can refuse (M2).** `pre_tool_call` may block a call, a crashed
  guardrail counts as a refusal, and four more events -- `pre_turn`,
  `post_turn`, `on_memory_write`, `on_confirmation` -- reach plugins. A hook
  narrows only; it can never approve.
- **MCP writes with provenance (M4).** `memory_remember` over MCP, stored
  untrusted and sourced to the client's own name from the live session.
- **Privacy mode (M7).** One switch that refuses every networked tool by name,
  keeps Telegram disconnected, forces local memory, skips update checks and
  implies local-only models, with a PRIVATE indicator and a doctor line.
- **Chat search in the UI (M8).** The sidebar box now searches message text,
  backed by FTS5 over `messages` with a LIKE fallback and a one-time backfill.
- **Credential pools (M9).** `<PROVIDER>_API_KEY_2..9`; a spent key moves to the
  next before the provider is stood down.
- **Tool-output measurement (M6, first half).** Every call records the size of
  its result, so compression budgets can come from data rather than intuition.

Not done, each with its reason in the backlog: the ACP-agent half of M3, image
generation (M5, blocked on a tool-result-to-attachment contract), replayable
runs (M10) and Focus Assist (M11).

One bug worth recording: `test_privacy.py` leaked `MARVI_PRIVACY_MODE` into the
rest of the suite -- 48 failures, all of them a Marvi correctly refusing the
network. `set_privacy` writes the variable the same way YOLO does, so conftest
now pins it per test, as it already pinned YOLO for exactly this reason.


## 2026-09-16 — Global shortcuts, and the small backlog tier

- **Shortcuts.** The single summon accelerator became five actions -- talk,
  stop, Chat, show/hide, and the shortcuts window itself -- registered through
  one `apply()` in `apps/desktop/src/main/hotkeys.ts` and stored in
  `hotkeys.json`. `shared/hotkeys.ts` holds the rules both sides need: at least
  one modifier (a bare key registered globally is unrecoverable from inside
  Marvi), exactly one key, one canonical spelling so a clash is detectable.
  A keyboard key in the title bar (and Settings > Preferences) opens a window
  that lists every shortcut, records a new one on a key press, clears one, and
  restores the defaults; what Windows refuses is shown per row rather than
  becoming a key that silently does nothing. `MARVI_SUMMON_HOTKEY` still
  chooses the summon default; a binding saved in the window wins.
- **Evidence.** A probe app ran the real module under real Electron: all five
  registered with no problems, all five fired from real Windows key presses
  driven by `keybd_event`, an edit saved and read back (`Control+Alt+P`), and a
  bare key was refused. Clipboard round trip run against the real clipboard
  (read, write, unicode, envelope, and the owner's text restored). Volume read
  26, set 42, read back 42, restored.
- **Small tier.** Eight of the ten items in `docs/backlog/small.md` shipped:
  paste an image into Chat; `@file` / `@url` mentions resolved into ordinary
  attachments inside the untrusted envelope; clipboard images read through the
  vision role; exact volume through Core Audio over `ctypes`; shortcuts in
  Settings; file changes with Restore on the Activity page; a scheduled
  Obsidian export as a cron action; and Markdown export of a conversation.
- **Not done, with reasons in the backlog:** push-to-talk hold (Electron's
  `globalShortcut` has no key-up; needs a low-level keyboard hook) and reading
  Windows notifications (needs a WinRT projection *and* package identity).
  Now-playing titles need the same WinRT projection, so the volume half shipped
  alone.


## 2026-09-16 — Backlog recorded; ten quick wins shipped

- Recorded missing features except messaging channels, with a plan each, in
  [`docs/backlog/`](backlog/README.md) (big, medium, small).
- Shipped ten small items from it, each with tests: file checkpoints and
  `file_restore`; `clipboard_read`/`clipboard_write`; `media_control`; plugin
  `pre_tool_call`/`post_tool_call` hooks; `MARVI_LOCAL_ONLY`; holding proactive
  speech while Windows reports presenting or fullscreen; `chat_search` and
  `GET /chat/search`; `marvi mcp serve` (Cortex recall and chat search for other
  agents, read-only); `marvi memory export --obsidian`; the `Alt+Shift+M`
  summon hotkey.
- Evidence beyond tests: `marvi mcp serve` spoken to over real stdio, and
  `memory_recall` answered by the live Gateway; clipboard read and
  `SHQueryUserNotificationState` called on the dev host. Not exercised on the
  host: clipboard write (clipboard held non-text data), media key presses, the
  hotkey in a running build.

## 2026-09-12 — Complete signed-release version synchronization

- Replaced the release script's two-package special case with one deterministic
  synchronizer for product `package.json` and `package-lock.json` metadata,
  Gateway/Agent and optional-engine Python projects plus `uv.lock` files,
  native app Cargo manifests and locks, and the updater's Cargo and Tauri
  versions.
- Added scoped transformer tests that leave third-party packages untouched, a
  repository-wide check mode, and a release CI gate that rejects mixed-version
  tags.
- Made release fetch and push failures explicit and retryable; a failed push
  removes only the newly created local tag rather than leaving the release
  console wedged on its next run.

## 2026-09-12 — Voice says finished work without being asked

- Reported by the owner: sub-agents finished, but Marvi only mentioned it after
  the owner spoke. The logs confirmed it for voice-started jobs: `08e7c437`
  finished 14:13:42, was queued at 14:13:48 "for the next turn", and was said at
  14:13:56 only because the owner spoke; `5989218f` the same. `delegated.py`
  pushed reports into the *next* turn and never started one; its poll was 15 s.
- Fix: `delegated.speak_when_quiet` (one function, used by `entrypoint` and the
  eval) calls LiveKit's `session.generate_reply(instructions=report)` when a
  report lands and Marvi is idle -- agent listening, nothing queued, the owner
  not speaking and quiet for 1.5 s -- and retries when her own reply ends or
  shortly after. Otherwise the owner's next turn still carries it; once only.
  Poll 3 s. API checked against livekit-agents 1.7.0 source and
  docs.livekit.io (no LiveKit docs MCP on this host).
- Evidence: 4 new tests (callback on landing, idle speaks, never over anybody,
  event wiring through `on`/`off`); agent suite 361 passed. Real pipeline
  (`evals/voice_delegation.py` run 6, OpenRouter `inclusionai/ling-3.0-flash`,
  Cua 0.24.0): job finished 14:34:20.110, spoken unprompted 14:34:21.240 --
  "Notepad opened, its title was 'presence.log - Notepad', and I closed it."
- Still open: in 2 of the last 3 eval runs the voice model did not delegate at
  all and reached for `terminal_run`/`computer_control` instead (run 6 held a
  turn for 78 s doing so), despite the voice-prompt rule.

## 2026-09-11 — Chat hears back from its sub-agents

- Reported by the owner: in Chat, Jarvi's card turned FINISHED and Marvi never
  said anything -- a chat turn only ran when the owner sent one. Voice already
  had `delegated.py`.
- Gateway: `send_stream(resume_job=...)` turns a finished job into a report
  turn -- a background note (never shown as the owner's words, never
  remembered, once per job) and Marvi's streamed reply. `/chat/stream` accepts
  `resume_job`; `chat.job_status` is the sub-agent runner's status.
- Renderer: `useChat` watches the agents feed and starts the report turn for a
  job this thread delegated once it ends and nothing is running; background
  notes are hidden. Agent cards show reports as plain text instead of raw
  Markdown.
- Tests: 5 Gateway resume tests; 5 renderer tests; chat/telegram/app/sub-agent
  suites 172 passed; renderer 126 passed; typecheck. Real provider: given the
  Jarvi report from the owner's screenshot, Marvi replied unprompted with a
  one-sentence summary; history stored as user, assistant, note, assistant.

## 2026-09-11 — Outside coders over ACP (16D)

- `acp_coders.py`: Claude Code, Codex, OpenCode and Gemini CLI as sub-agent
  jobs over the Agent Client Protocol (`agent-client-protocol==0.12.1`;
  adapters `@agentclientprotocol/claude-agent-acp@0.76.0` and
  `@agentclientprotocol/codex-acp@1.11.0` via `npx`). Streamed transcript and
  plan, read-only mode for investigate, real cancel, and permission requests
  through the internal `coder_permission` confirmation (`ToolSpec.internal`
  hides it from every listing). `delegate_to_coder` routes here; `delegate.py`
  is the CLI fallback. Outside coders join the desktop roster when installed.
- Fixed: Windows command resolution picked npm's extensionless `npx` script
  (WinError 193); resolution now prefers `.exe`/`.cmd`/`.bat`.
- Tests: 14 ACP tests against the real SDK and a fake ACP agent subprocess.
  Real host: Codex fix job over ACP completed in 36.5 s, independent pytest
  `1 passed`; Claude Code reached a session and failed on the host's revoked
  OAuth login (`401`), now reported as needing to sign in again.

## 2026-09-11 — Sub-agent UI

- Gateway: per-job live transcript (bounded, no tool results) and todo list;
  `/agents` revision long-poll, `/agents/jobs/{id}`, `/agents/jobs/{id}/stop`,
  all local-token guarded.
- Desktop: status bar agents item with roster popover (descriptions on press,
  working now, recently, transcript and Stop); Chat `delegate` card outside the
  work log; Voice activity strip; owner-supplied seeded pixel avatars as the UI
  contract's one colour exception, animated only while working.
- Tests: 38 sub-agent Gateway tests, 16 new renderer tests, desktop suite and
  typecheck. Visually checked in a mocked-feed probe (since removed); not yet
  in the running shell.

## 2026-09-11 — Sub-agents: Harvi, Jarvi and Talos

- Added `marvi_gateway/subagents.py`: background sub-agent jobs over the
  with fresh context, blocked tools, a summary-only report, a final tool-free round,
  three-identical-failures breaker, 450 s stall, stop, steer, 3 jobs / one
  Jarvi / one Talos). Confirmation parks a job as `awaiting_approval`; the
  Island, Telegram and `delegate_approve` all settle it through the existing
  token path. An approved Harvi fix job runs its workspace edits and commands
  without asking again, like `codex --sandbox workspace-write`.
- Agents are prompt files: `prompts/harvi.md`, `jarvi.md`, `talos.md`,
  `worker.md` (`tools`, `names`, `model`, `max-rounds` frontmatter).
- New tools: `delegate`, `delegate_stop`, `delegate_steer`,
  `delegate_approve`; `delegated_status` now covers both sub-agents and
  outside coders. Coding tools: `glob`, `grep`, `process_output`, ranged
  `file_read`, background `terminal_run`; read-before-edit for Harvi.
- Voice no longer loads `computer_tools`, `computer_action`, `browser_action`,
  `browser_read_image` or `browser_save_download`; it keeps status, controls
  and `browser_open`, and delegates the rest. The delegated-work watcher pushes
  approval requests once per token. The Island names the actor
  (`Jarvi is using the computer`).
- Fixed on the way: a delegation that ran on a spoken approval was never
  followed, so an approved `delegate_to_coder` job's report never came back on
  its own. Voice now remembers which tool a token was for.
- Tests: 1,835 Gateway (full suite, including 29 sub-agent and 12 coding-tool
  tests); 350 agent; 508 desktop; typecheck. Real run on the Ryzen
  5 3600X / RTX 3060 host with OpenRouter `inclusionai/ling-3.0-flash` and Cua
  0.24.0: Harvi fixed a failing fixture test in 8.0 s (independent pytest:
  `1 passed`); Jarvi opened and closed Notepad in 44.3 s while `delegate`
  answered in 30.7 ms.
- Voice pipeline (`evals/voice_delegation.py`, production agent with text in
  place of the recogniser): Marvi delegated to Jarvi, answered "56" while Jarvi
  worked, and gave Jarvi's report unprompted on the next turn. Getting there
  took a voice-prompt rule (multi-step work goes to `delegate`;
  `computer_control` is only Stop/Private/Resume) after a warm run showed her
  reaching for `terminal_run` instead. Microphone/speaker audio is not yet in
  the loop.

## 2026-09-10 — Fix development wake launch target

- Pass the desktop app directory alongside the Electron executable to the
  native wake host; keep it as one argument before `--wake`. Packaged launches
  clear that override. Remove `ELECTRON_RUN_AS_NODE` from the launched app.
- Six native binary tests passed, including development paths with spaces and
  packaged launch arguments. No dependencies or upstream extractions added.
- Repaired this Windows host's active listener and login registration to use
  the installed package rather than the development checkout. Acoustic wake
  detection was not requalified by this launcher-only change.

## 2026-09-10 — Preserve dotted orb with four-coordinate motion

- Removed the uncommitted solid-knot prototype at the user's direction and
  restored the original 2,000-dot orb, floor, and phase color vocabulary.
- Added a smooth Cartesian fourth-coordinate deformation with bounded XW/YW
  rotation, perspective, inward folds, and voice-driven twisting. Removed the
  opaque core and kept rear particles faintly visible for layered depth.
- Acceptance: 22 orb tests and renderer typecheck passed. Actual VoiceOrb
  visually inspected in an isolated browser mount at 640×640; screenshot:
  `output/playwright/dotted-4d-sep10.png`. Live audio/hardware performance has
  not been requalified. No new dependency or copied upstream component.

## 2026-09-10 — native Marvi cursor

Configured the unchanged Cua 0.24.0 pointer/theme under a Gateway-owned `Marvi`
session. Targeted calls consistently carry that session, with 2.5-second idle
fade and reduced-motion auto. Stop/private and failed calls end the session;
timeouts retain worker-retirement cleanup. The native state-inspection quirk
that re-enables disabled cursors is avoided by ending rather than toggling the
session. Fourteen computer behavior tests pass, and the Windows fixture proves
the visible Marvi badge, session cleanup, resume, and timeout recovery. No
replacement Windows mouse or custom native renderer was added.

## 2026-09-09 — Island transparency, reveal, and Voice orb depth

- Scoped transparent document/body/root paint and normal color-scheme to the
  Island before mount; removed outer shadow while preserving themed inset edges.
- Replaced the near-static scale entrance with a measured 320ms line-to-capsule
  clipping reveal; reduced motion uses a short fade and native size stays stable.
- Reused the existing Voice Canvas sphere with perspective projection, rear-face
  culling, directional lighting, and a shaded core. Added four geometry tests;
  reduced motion freezes deformation and hidden documents skip rendering.
- Acceptance: 43 focused tests, both TypeScript checks, targeted lint passed.
  Browser checks confirmed transparent canvas styles and intermediate/settled
  animation clipping. Voice component visually inspected at 600×600. Evidence:
  `output/playwright/announcer-alpha-sep9.png` and `voice-orb-3d-sep9.png`.
  Native Windows compositor and live-audio/hardware frame timing not verified.

## 2026-09-09 — computer recovery and activity continuation

Preserved the user's lazy tool loading and asking-card implementation. Closed
the timeout/privacy gap by retaining the capture lease until SDK shutdown
acknowledges the old worker, then creating fresh targets through a new worker.
Added the missing Island unknown-outcome state and revision-based status waiting
to catch short actions without continuous idle polling. Active computer controls
remain visible ahead of ordinary questions. Fixed native qualification to wait
for the launched fixture's window. Real worker timeout recovery, password-field
redaction, private/resume, and independent file verification passed. Current
counts and remaining live UI acceptance are recorded in Phase 15.

## 2026-09-09 — computer use and application control

- Recorded user acceptance of the browser phase and kept its Playwright backend.
- Integrated Cua Driver 0.24.0 private-worker SDK, pinned Windows installer
  artifacts, Setup capability, authenticated Gateway controls and Island UI.
- Added app discovery, launch, inspection, token-targeted input and window
  control with existing Confirm/YOLO, privacy barrier and redacted audit.
- Real Windows fixture passed launch, field entry, background click, verified
  file output, private capture rejection/resume and app close.
- 35 Gateway/setup/tool tests, four Island tests and 26 voice-bridge tests passed.
  Native timing and compatibility boundaries: [Phase 15](phases/15-computer-use.md).

## 2026-09-09 — embedded browser integration and explicit profile imports

- Fixed the host probe by patching Electron to 43.4.1 and disabling Windows
  native occlusion calculation. Real guest input and capture now pass.
- Added an authenticated, workspace-scoped host around Electron WebContentsView
  and Playwright's focused BrowserModel component. The real Python/Electron
  fixture passes actions, privacy handoff, download/export, and shutdown.
- Added explicit cookie JSON/password CSV imports, OS-encrypted password storage,
  origin-matched user-only filling after private-input acknowledgment, and a
  local Chrome cookie-export helper. Qualification is ongoing.
- Passed 438 desktop and 126 Gateway tests, desktop type checks and production
  Electron/Vite bundle build. Expanded real embedded qualification to thirty
  private/resume cycles, stale actions, exact tab routing, and manual navigation
  retaining pause. Fixed failed CDP connection cleanup and awaited profile
  flushing on quit. New tabs open blank without contacting an unsolicited site.
- Follow-up browser suite: 45 passed and one transient real-process startup
  HTTP 500; isolated rerun passed. This remains a qualification concern. Added
  explicit timeout-to-503 API behavior; all three new regressions passed
  (timeout response, failed embedded connection cleanup, blank new tab).
- Inspected the user's local logs: browser_open/browser_status at 2026-09-08
  08:28 lacked a recorded failure stage. No specific historical cause can be
  established from those lines. Added credential-free browser state/stage/error
  logging instead of treating the absence of errors as proof of success.

## 2026-09-08 — browser redirect qualification and embedded browser scope

- Recorded the embedded-browser requirement and main-owned WebContentsView
  delivery gates.
- Qualified authenticated pproxy 2.7.9 transport after rejecting proxy.py's
  Windows timeout behavior. DNS admission passes the validated numeric address
  to the upstream connector, covering redirect chains omitted by page routing.
- All 121 targeted Gateway/browser/workspace/screen tests passed in 99.45 seconds
  with the final proxy backend, including real Chromium and Gateway-process tests.
  Prior OBS authentication and public-download evidence preceded this backend;
  do not treat it as embedded-host acceptance.
- Added five passing proxy admission/authentication/shutdown checks and repeated
  the real public attachment successfully through the final backend.
- Added an actual Electron host probe. Guest isolation/storage/text insertion
  passed; native click/capture failed. Preserved the failing reproduction and
  recorded it as an open qualification issue rather than a completed feature.

## 2026-09-08 — visible browser implementation and qualification

- Added Gateway-owned persistent Chromium workspaces, profile and tab identity,
  asynchronous receipts, private-input admission/drain/resume, controlled files,
  authenticated desktop/voice calls, and Browser/idle-Island controls.
- Kept Playwright 1.62.0 unchanged after isolated Harness source qualification.
- Verified 115 targeted Gateway tests, 42 agent bridge tests, 433 desktop tests,
  and desktop type checks. See Phase 14 for the exact evidence and remaining gates.
- User completed the headed OBS private-login test. Same-session resume worked;
  OBS required login after closing/reopening. Public attachment download/export
  passed after correcting the navigation-aborted/download event ordering race.
- Phase 14 remains under qualification; no hardware soak, complete secret-channel
  guarantee, or production readiness is claimed. Computer use remains deferred.

## 2026-09-07 — browser architecture review and replacement delivery plan

- Completed a fresh static review before planning: browser/session lifecycle,
  Gateway dispatch, timeouts, setup, model observations, audit, and desktop seams.
- Replaced the earlier combined plan with six browser-only milestones centered
  on a visible workspace, saved profiles, private login, takeover and resume.
- Evaluated Browser Use/Harness documentation and source; recorded isolated-environment requirements and unproven execution,
  observation and cancellation boundaries. No driver installed or selected as
  production-ready.
- Deferred computer-use planning until browser delivery; cua-driver and other
  maintained alternatives will be reviewed then, without preselecting Windows-MCP.
- Updated architecture, UI, decision, upstream, plan/index and README references.
  Validation: document-link/status checks and git diff --check. Runtime/hardware
  tests were not run for this documentation-only milestone.

## 2026-09-07 — browser and computer-use planning review

- Reviewed current Chromium tools, MCP bridge, confirmation dispatch, screen
  reading, and file/terminal/process capabilities against maintained web sources.
- Added planned Phase 14 with browser session/takeover and Windows desktop
  milestones, upstream candidates, ownership, and real-boundary acceptance gates.
- Flagged initial-URL-only browser checking and fixed confirmation flags as
  discrepancies to reconcile before implementation. Added a correction to ADR-017.
- Updated README, plan, architecture, UI, phase index, and upstream candidate
  records. Documentation only; no runtime or hardware acceptance claim.

## 2026-09-07 — Restore line-only idle

- Restored the empty idle indicator to a still `34×2` themed line in a
  transparent `76×8` seed, with no capsule background, border, or shadow.
- Idle host placement returns to the work-area edge; active and retained
  announcements keep the floating capsule, hover behavior, and 10-pixel gap.
- Added regression assertions for seed measurement/placement and line markup.
- Acceptance: all 25 focused Island tests passed; `git diff --check` passed.
  Native compositor appearance has not been reverified in this environment.

This is the chronological record of work that has actually happened. Planned
work belongs in `docs/phases/`; architectural decisions belong in
`docs/DECISIONS.md`.

## 2026-09-07 — Floating Dynamic Island refinement

- Replaced the top-attached notch with a fully rounded, theme-synchronized
  capsule after reviewing Apple's current Dynamic Island interaction guidance.
  Idle is still and compact (`88×28`); active states keep an orb and short
  status (`104×32`). Native placement preserves a 10-pixel work-area gap on
  every display and expanded state. No camera hardware is simulated.
- Removed the seed-line pulse and vertical drop motion. Detail disclosure uses
  a centered scale/fade, with reduced-motion support and no per-frame native
  window resizing. Confirmation retains readable rounded-panel geometry.
- Kept the proactive Announcer channel, exact spoken copy, theme accent,
  post-playback hold, and hover recall; added no sensitive-content classifier.
- Acceptance: 25 focused component/placement tests and both desktop TypeScript
  checks passed. Browser inspection confirmed the compact surface is `104×32`,
  fully rounded with a complete border. Native Windows visual acceptance is
  pending: the local Electron runtime is unavailable. Renderer screenshots
  cannot prove native transparency or the physical work-area gap.
- Final desktop suite: 430 passed, one ownership-process timeout; its isolated
  rerun passed all eight tests. Changed-component lint and `git diff --check`
  passed. Changes remain uncommitted pending native visual acceptance.

## 2026-09-07 — Terminal update handoff

- Added `marvi update`, with a read-only `--check` form and an explicit `--yes`
  confirmation bypass, using the update channel already selected in Marvi.
- Routed terminal applies through the packaged Electron executable and its
  single-instance boundary. An open desktop now shuts down services cleanly;
  a closed desktop hands off before starting services. Both paths reuse the
  existing Tauri bootstrap, progress UI, rollback, result marker, and relaunch.
- Added Gateway CLI and Electron launch-intent coverage for availability,
  already-current, check-only, and apply handoffs.

## 2026-09-07 — Windowless wake host and semantic tray state

- Built the native wake host as a Windows GUI-subsystem executable in every
  profile, so direct Windows login startup cannot create or retain a console
  window. The release PE header reports subsystem 2, and the redirected
  `--autostart status` command still exits successfully with its expected
  output.
- Replaced the wake host's yellow ring with a purpose-rasterized letter M:
  Marvi blue while listening, green for six seconds after a valid “Marvi”
  detection, and red while the listener is stopped or reporting an error.
  Matching tooltips keep every state understandable without color.
- Clear transient detector errors after the next successful inference instead
  of leaving the tray red over a recovered listener. Added native regression
  coverage for every icon color, removal of the old yellow, tooltip text, and
  error-over-detection state precedence.

## 2026-09-06 — Wake-word crash recovery and update handoff

- Replaced the native listener's permanent three-failure cutoff with indefinite
  exponential retry capped at 30 seconds, while preserving a user-controlled
  `MARVI_WAKE_AUTO_RESTART` off switch in Settings.
- Made the main Wake Word switch stop the process already holding the
  microphone, not only remove its next-login registry entry. Explicit starts
  clear the consumed stop marker and restart the listener immediately.
- Corrected the login-started listener's hands-free launch fallback to climb
  out of `resources/wake-host` and target the packaged `Marvi-OS.exe`; it had
  resolved inside `resources` using the obsolete `Marvi.exe` name.
- Reconciled enabled wake-word registration when the desktop launches, so the
  updater can stop the old packaged binary, replace it, and relaunch the new
  listener automatically without overriding a user-disabled listener.
- Added an Electron-main heartbeat watchdog for a whole wake-host process
  crash. It checks the listener every ten seconds, relaunches only a registered
  stale listener, and obeys the same persisted auto-restart switch.
- Strengthened the bootstrap smoke gate to require the packaged wake-host
  executable and `marvi.onnx`, with native backoff/stop, Gateway contract, and
  updater packaging regression coverage.

## 2026-09-05 — Updater dependency cache

- Stopped unchanged updates from deleting and reinstalling the same 846 npm
  packages. The bootstrap now reuses `node_modules` only after a prior
  successful `npm ci` and an exact match on dependency inputs plus the active
  Node and npm versions.
- Kept strict recovery behavior: missing, corrupt, stale, failed, or
  interrupted installs cannot produce a trusted marker, and a cached build
  failure automatically retries once after a clean `npm ci`.
- Added cache invalidation and failure regression tests and made the installer
  UI report reuse as an explicit dependency stage instead of log-derived
  progress.

## 2026-09-04 — Windows release-gate reliability

- Preserved the ownership-before-child assertion while giving its synchronous
  Windows filesystem test a 15-second budget. The signed `v0.7.1` workflow
  showed that parallel release-runner load can exhaust Vitest's global
  five-second default before this assertion finishes.
- Made the Gateway recogniser-contract test read the Agent's static engine IDs
  without importing its LiveKit-dependent runtime. The initial signed `v0.7.5`
  gate exposed that cross-service dependency leak after all desktop checks
  passed.

## 2026-09-03 — Voice-page STT selection repair

- Replaced the Voice activity rig's static STT label with the same
  Gateway-backed recogniser picker used by Speech recognition settings, with a
  shared renderer store so Kyutai and other selections cannot disagree between
  the two surfaces.
- Restarted the Agent worker after STT or TTS settings are saved and extended
  its startup handoff to include the selected recogniser and chunk size. The
  worker now loads the persisted `MARVI_STT_ENGINE` instead of silently
  returning to Parakeet after a settings change.
- Added Gateway/Agent boundary tests, picker synchronization and rollback
  tests, worker-restart classification tests, and a Voice-page layout
  regression check.

## 2026-09-01 — WhisperLiveKit large-v3-turbo follow-up

- Pinned WhisperLiveKit 0.2.26 at
  `b781ce9334c8085131b2b7a146a61d4e22ba5af1`, the OpenAI
  large-v3-turbo decoder checksum, and the exact CTranslate2 turbo encoder
  snapshot in an isolated native-Windows CUDA environment.
- Added an evaluation-only driver for WLK's real AlignAtt SimulStreaming
  processor with 100 ms audio updates; no offline or final-only Whisper result
  was substituted for committed streaming tokens.
- Ran the unchanged 54-clip EdAcc accented-English slice. The result was 36.80%
  WER, 2.747 RTF, 2.530 s median first stable partial, 288 ms median EOS
  finalization, 2,462 MB peak process RAM, and 1,865 MB incremental VRAM.
- Rejected the candidate because it lost the accuracy lead, was slower than
  realtime, and missed the first-partial gate. No shipping adapter, Setup
  option, or default change was made.

## 2026-09-01 — Accented-English streaming STT bakeoff

- Built a deterministic 54-clip, nine-background EdAcc test slice with pinned
  source revision, stable selection, per-audio checksums, and 16 kHz PCM
  conversion, plus a shared WER/latency/resource scorer with unit tests.
- Exercised Qwen3-ASR causal on CUDA, Qwen3-ASR's community Rust rolling server
  on its available native CPU build, Nemotron 3.5 Streaming and Parakeet
  Realtime EOU through the official `parakeet.cpp` Windows CUDA release. The
  official Qwen vLLM path was marked ineligible instead of replaced with WSL
  because vLLM does not support Windows natively.
- Qwen Rust led accented accuracy at 20.23% WER but was slower than realtime;
  Nemotron was the best GPU compromise at 30.06% WER and 0.099 RTF, but still
  took 1.065 seconds to its first useful partial. No engine passed Marvi's
  complete gate, so no default changed.
- Recorded per-accent results, runtime and model pins, exact output hashes,
  native hardware limits, and the current Parakeet TDT baseline exception in
  `docs/evals/stt-candidates-2026-09-01.md`.

## 2026-08-31 — Quiet updater processes and Nightly channel

- Routed every production updater subprocess through the Windows hidden-window
  boundary, including Git status, toolchain version/path probes, and NVIDIA GPU
  detection, so updates no longer flash command-prompt or PowerShell windows.
- Renamed the opt-in application channel from `dev` to `nightly` across the
  bootstrap protocol and desktop UI. Existing stored `dev` preferences and old
  command lines migrate to the canonical Nightly channel instead of resetting.
- Added an interactive/CLI signed release console that validates a requested
  version and delegates all mutation, signing, verification, and pushing to the
  repository release script.
- Made the signed release script PowerShell 7-safe: Cargo's normal stderr
  progress no longer aborts the run, and package version bumps preserve JSON
  formatting and command strings instead of rewriting the complete files.

## 2026-08-28 — Bootstrap release self-refresh repair

- Decoupled the installed bootstrap's release asset from the application
  channel. Nightly application updates continue to follow `origin/main`, while
  the updater and native release assets resolve the newest `v*` release instead
  of attempting the invalid `releases/download/origin/main/...` URL.
- Moved bootstrap refresh onto the already-current path as well as the normal
  application-update path, so a stale installed updater can recover even when
  the checkout itself has no commits to apply.
- Added an end-to-end regression proving an up-to-date nightly checkout resolves
  `v0.6.0` for updater assets and never treats `origin/main` as a release.

## 2026-08-28 — Desktop update center and version status

- Replaced the status bar's passive version dot with an authoritative label
  that exposes checking, available change count, active handoff, and handoff
  failure without opening another surface.
- Added a keyboard-accessible update dialog from the status bar and aligned the
  About page to the same state, grouped commit notes, channel controls, native
  handoff confirmation, last result, and recovery copy.
- Kept failed native handoffs visible and retryable while successful handoffs
  continue through the bootstrap and close the desktop intentionally.
- Restricted external design provenance to `docs/UPSTREAM.md`; product code,
  comments, tests, and general documentation now use Marvi-owned terminology.
- Verified 264 desktop tests, both TypeScript targets, a production renderer
  build, 92 focused Gateway tests, and browser screenshots of the status-bar
  dialog and About update section.

## 2026-08-16 — repository foundation

- Created the independent `D:\Marvi-OS` Git repository as `marvi-os`.
- Added the product, architecture, UI, upstream, environment, and voice-model
  evaluation contracts.
- Adopted an Electron Vite React/TypeScript desktop scaffold instead of writing
  Electron process plumbing from scratch.
- Added the first main control-center shell, sidebar, persistent status bar,
  About placeholder, tray lifetime, and always-on Island surface.
- Added a minimal Python Marvi Gateway health facade and LiveKit worker
  configuration scaffold.
- Added initial behavior tests and verified typecheck, tests, lint, build, and
  dependency audit.
- Recorded as Git commit `24ca7af` (`feat: bootstrap Marvi OS foundation`).

## 2026-08-16 — Marvi design alignment and native Island correction

- Reviewed `the predecessor assistant\apps\desktop\AGENTS.md`, `DESIGN.md`, theme tokens,
  font declarations, the voice-Island renderer, and its Electron overlay.
- Identified the first Marvi OS Island defect: a fixed `356×78`, draggable,
  focusable host containing a fixed 340 px pill. The oversized native surface
  made the overlay read as a conventional window.
- Replaced the fixed host contract with validated, content-sized native bounds.
  The renderer reports actual pill dimensions; Electron adds only a 12 px
  transparent shadow inset, recenters the host, and clamps all values.
- Made the passive Island non-focusable, non-movable, click-through,
  taskbar-free, frameless, shadowless at the OS level, and fully transparent.
- Removed the draggable full-window button and native tooltip behavior.
- Synchronized preview state from the control center to the actual Island via a
  narrow preload bridge.
- Adopted Marvi's Collapse brand face and bundled JetBrains Mono faces, and
  aligned the shell with the flat, token-driven monochrome design contract.
- Added unit coverage for Island size validation and positioning.
- Verified the running native windows as `1180×760` for the control center and
  `174×54` for the ready Island. A desktop capture confirmed that pixels behind
  the utility surface remain visible outside the pill.

Validation evidence and the resulting commit are recorded in
[`phases/02-desktop-island.md`](phases/02-desktop-island.md).

## 2026-08-16 — Phase 2 recessed seed and icon milestone

- Matched old Marvi's passive Island behavior: a transparent `76×8` seed at the
  top edge, rendering only a breathing 34 px line until activity begins.
- Replaced runtime downsampling of the 1254 px source with deterministic
  renderer, runtime, tray, package PNG, and multi-resolution Windows ICO assets.
- Added the canonical icon to the sidebar and a real About surface with build
  and component information.
- Added README-maintenance and milestone-commit rules to `AGENTS.md`.

## 2026-08-16 — Phase 2 authoritative Island and settings

- Replaced preview-only Island IPC with a validated, Gateway-authoritative
  runtime snapshot shared by the control center and independent Island renderer.
- Added action, notification, confirmation, error, device-state, and persistent
  YOLO presentations without turning the overlay into a visible window.
- Bound approval and denial to the exact Gateway confirmation token and enabled
  pointer/focus only while that actionable prompt exists.
- Added real Gateway/component status, Confirm/YOLO settings, and display plus
  left/center/right Island placement controls.
- Added malformed-boundary, state, confirmation, YOLO, placement, and Gateway
  policy tests. Typecheck, 14 desktop tests, 6 Python tests, lint, and production
  build passed.
- Visually checked Overview and Settings at the target renderer geometry. The
  only browser-console entry was a harmless dev-only missing favicon; Electron
  uses its native window icon.
- Measured one development Electron instance (main window plus Island) at
  536.3 MB aggregate working set and 1.562 CPU-seconds over 5 seconds. This is a
  debug/Vite upper-bound, not a release performance claim. NVIDIA's process
  query showed the shared Electron GPU process but no dedicated CUDA allocation.
- Native close verification left the Electron root and one Island renderer
  alive, removed the control-center renderer, and produced no polling errors.
  Runtime broadcasts now guard destroyed windows; tray Open recreates a window
  if Windows destroys it and ordinary title-bar Close hides it.
- Documented event-driven agency and upstream selection: LiveKit foreground,
  Letta mind bakeoff, APScheduler initiative, and Composio/MCP actions. Deferred
  LangGraph and Temporal until a measured workflow needs them.

## 2026-08-16 — Phase 3 native voice implementation and bakeoff

- Reviewed the supplied ContextAgent, Galaxy, ProAgent, ProAgentBench,
  ProactiveAgent, Letta, and spoken-interruption sources and routed them to the
  later Mind/Cortex phases instead of coupling them to realtime audio.
- Selected and checksum-pinned Nemotron 3.5 ASR Streaming 0.6B plus VibeVoice
  Realtime 0.5B after native Windows trials; installed 25 official TTS presets.
- Built a thin Rust `parakeet-rs` CUDA sidecar, true LiveKit streaming STT
  adapter, incremental VibeVoice TTS adapter, local wake gate, Silero VAD,
  `TurnDetector v1-mini`, and current `TurnHandlingOptions` interruption policy.
- Added local room token issuance, Electron microphone publication with WebRTC
  AEC/noise suppression, remote audio playout, LiveKit state-driven Island
  updates, hidden development process startup, and startup retry behavior.
- Verified model hashes, CUDA load, local LiveKit transport, worker dispatch,
  and an actual synthesized-audio → Nemotron loopback. The tuned run measured
  0.735 s first TTS audio, 0.994 TTS RTF, 0.567 STT RTF, and 4.245 GiB combined
  post-run GPU use. Physical speaker double-talk and the 60-minute soak remain
  the acceptance gate, so Phase 3 is deliberately not marked complete.

## 2026-08-16 — Phase 4 tool router, confirmation tokens, and Smart Room

- Added a narrow structured tool router to Marvi Gateway. Tools declare exact
  argument names and types; unknown tools, missing/extra arguments, and wrong
  types are refused before a handler runs.
- Replaced the placeholder confirmation with exact-argument tokens: single-use,
  120-second TTL, bound to a canonical fingerprint of the issued arguments. A
  mutated approval burns the token rather than executing a different action.
  The Island now echoes back the arguments it displayed, so what the user saw is
  what executes.
- Added an append-only JSONL audit covering the full lifecycle including
  `argument_mismatch` and `expired`. YOLO executions are audited identically to
  confirmed ones.
- Connected the smart-room sidecar as a client of its existing authenticated
  loopback JSON-RPC. Device authority, credentials, and automations stay in the
  sidecar. Reads fall back to its on-disk snapshot while it is unreachable, and
  the auth token is re-read per call so a sidecar restart needs no Gateway
  restart.
- Registered five voice tools on the `AgentSession`, including spoken approval
  and denial that resolve the same Gateway token as the Island. Verified against
  livekit-agents 1.6.10 that `RunContext` and the token stay out of the
  LLM-visible schema.
- Corrected the light tool after a live failure: the sidecar's `set_light`
  accepts `color_temp`, not `scene` — `scene` is a label it derives.
- Wired the Room and Activity pages to live sidecar state and the real audit
  timeline.
- Verified against a live room runtime through a real `uvicorn` process: an
  approved token physically dimmed the bulb 100% → 30%, mutation returned 409,
  replay and forged tokens returned 404, and an unreachable sidecar degraded to
  stale reads without disturbing the Gateway or assistant phase. Evidence is in
  [`phases/04-tools-room.md`](phases/04-tools-room.md).
- 24 Gateway tests, 9 voice-tool tests against the real Gateway app, 16 desktop
  tests, ruff, ESLint, and typecheck all pass.

## 2026-08-16 — Phase 4 room events and Island micro-events

- Added room event history by tailing the sidecar's JSONL log; it exposes no
  events RPC. Only the tail is read, so cost does not grow with the log.
- Filtered the log against an explicit notable-event allowlist after measuring
  the real distribution: 446 of a 500-event sample were ambient
  `vision_identity_state`. Allowlisting means an unrecognised new type is missed
  rather than repeated at the user every second, which is the right failure for
  an always-on surface. Dropped `vision_gesture` after live output showed it
  bursting three times in fifteen seconds while carrying no useful text.
- Rebuilt event lines from the payload after finding the sidecar's `summary` is
  only a type label — `mode_changed` reports "mode changed" without the mode.
- Gave background events a dedicated `room_event` channel on the assistant state
  instead of reusing `phase`, so they cannot overwrite a live voice turn or a
  pending confirmation. The Island renders one only while idle, without
  controls, politely announced, expiring after 25 seconds.
- Made the first observation after startup establish a baseline only, after live
  output showed a fresh Gateway surfacing an event from hours earlier.
- Verified against the real event log through a `uvicorn` process: 147 ambient
  events suppressed, lines rendered as `Light on at 100% 6500K (manual)` and
  `Unverified entry: stale_owntracks`, `phase` and `caption` untouched while
  the event rode its own channel, and no stale flash on a fresh start.
- Phase 4 marked complete: 53 Python tests, 22 desktop tests, ruff, ESLint,
  typecheck, and the production build all pass.

## 2026-08-16 — Phase 5 world context, trust boundary, and memory

- Built the untrusted external content boundary first, because both halves of
  Phase 5 depend on it. Content is delivered inside an envelope whose delimiter
  is a per-envelope random nonce, so it cannot close the envelope and continue
  in instruction position. Injection-pattern detection reports to the audit and
  never sanitises; content is always preserved verbatim (ADR-015).
- Added external-write idempotency. Tools declare `external=True`; the router
  checks the key _before_ asking for confirmation, so a duplicate never becomes
  a second decision about something already done. A failed write stays
  retryable, and YOLO removes the prompt but not the deduplication.
- Integrated the official Composio SDK behind a thin adapter, verifying the call
  surface against the installed 0.19.0 package and a live account rather than
  from memory. Reads are enveloped; writes are sensitive, external, confirmed,
  and deduplicated. Dead connections are refused before any network call.
- Ran the memory bakeoff and rejected both frameworks for now (ADR-014): mem0
  hard-depends on `openai`, `qdrant-client`, and `posthog` telemetry, and Letta
  carries 69 core dependencies plus `sentry-sdk` while being a server that
  duplicates Marvi Gateway. Shipped local SQLite + FTS5 instead — measured at
  12.94 ms median search over 10,000 entries, 1.90 MiB, 1.15 ms reopen, zero
  VRAM and zero new dependencies.
- Connected memory to the trust boundary: an untrusted-origin memory is stored
  with `trusted = 0` and re-enveloped on recall, so an injection cannot launder
  itself into instruction position by taking a detour through storage. Proved
  end to end with an attack carrying a literal `[END EXTERNAL DATA]`.
- Added Accounts and Memory control-center pages, an `accounts` runtime
  component, `recall`/`remember` voice tools, and the standing prompt rule that
  `[EXTERNAL DATA ...]` content is reported and never obeyed.
- Live evidence against the real account: 9 connections collapsed to 7 toolkits
  (4 connected, 3 stale), enveloped Gmail and Calendar reads through a real
  `uvicorn` process, and `slack`/`reddit` refused before any network call.
- 111 Python tests, 22 desktop tests, ruff, ESLint, typecheck, and the
  production build all pass. Phase 5 stays in progress: no real outbound write
  has been sent, and account event ingestion is not built.

## 2026-08-16 — Desktop shell UI/UX: frameless chrome and the predecessor assistant-adapted surfaces

- Removed the native Windows title bar (`frame:false`, `titleBarStyle:'hidden'`)
  and added a renderer-painted 40 px title bar: brand mark, current page,
  minimize/maximize/close controls, drag region, double-click maximize, and
  close-to-tray behavior. Window verbs are IPC with sender validation in main.
- Adapted from the the predecessor assistant desktop shell (MIT, provenance in
  docs/UPSTREAM.md): glyph spinner (unicode-animations), decode-text CONNECTING
  overlay, boot-failure recovery overlay with diagnostics + retry, web haptics
  provider (web-haptics, AudioContext warm-up kept), shell context menu
  (radix-ui), translucency lever (0–100 → setOpacity, floor 0.3), and the
  Electric Gaze animated ASCII backdrop vendored locally (412 KB mp4 + poster).
- Status bar gained a live 8-cell voice-level meter; Settings gained an
  APPEARANCE section (translucency, backdrop mode, backdrop opacity).
- `npm run typecheck`: passed. `npm test`: 6 files / 29 tests passed, covering
  title bar controls, connecting overlay, boot failure diagnostics, glyph
  spinner fallback, decode prefix, and backdrop/translucency clamps.
- `npm run build`: passed; renderer bundle 1.89 MB (radix context menu +
  unicode-animations included), backdrop assets emitted locally.
- Headless Chromium evidence (mocked bridge) under ignored `output/evidence/`:
  frameless Overview with Electric Gaze visible through translucent panels,
  Settings appearance controls, About, and the CONNECTING boot overlay.
- Work isolated in `git worktree` branch `feat/desktop-shell-ui` off
  `origin/main`; the primary checkout with concurrent work was untouched.

## 2026-08-16 — Phase 5 completion, memory depth, and the tool set

- Closed the outbound gate with one real email through the full router path.
  Gmail returned id `1a008f2f91cc7f2f`; the duplicate was deduplicated. The
  requested `noreplay.coregram@gmail.com` sender is not a connected account and
  has no verified send-as alias, so the single authorised identity was used and
  the deviation recorded rather than worked around.
- Built account event ingestion: bounded polling, normalisation, deduplication
  by provider id, untrusted storage, and untrusted graph edges for senders. A
  provider outage is a no-op and one dead provider does not stop the others.
  Live: 20 items ingested, second poll skipped all 20, 18 entities built.
- Deepened memory to the shape the product actually needs — knowledge graph
  with cascading deletes, recall-based reinforcement, idempotent reflection
  that promotes repeated episodes to facts, and a consolidation pass that drops
  only stale, never-recalled episodes. 31 memory tests.
- Corrected ADR-014 with ADR-014a. The original evaluated Letta as a
  self-hosted memory server; the supported integration is
  `openai.LLM.with_letta`, which makes Letta the _LLM_ and owner of memory
  blocks and sleep-time agents. The dependency argument does not apply to the
  cloud path, but routing conversation to `api.letta.com` still conflicts with
  local-first and displaces OpenCode Go, and no `LETTA_API_KEY` is configured.
  Letta stays a candidate for the mind, not the store.
- Added the tool set behind one policy (ADR-016): web search/fetch/extract with
  env-selected Brave or SearXNG, file/terminal/process tools gated on an
  allowlisted `MARVI_WORKSPACE_ROOT`, and MCP servers connected by the Gateway
  rather than attached to the Agent so they inherit confirmation and audit.
- Added an SSRF guard that resolves a host before deciding: loopback, private,
  link-local, and non-http schemes are refused. Verified live that it blocks
  the room sidecar on 127.0.0.1:17842 and the cloud metadata address.
- MCP JSON Schemas are mapped onto the router's exact-argument validation, so a
  third-party tool cannot smuggle an undeclared argument, and an MCP tool is
  sensitive unless it declares a read-only hint.
- 183 Python tests and 22 desktop tests pass; ruff, ESLint, typecheck, and the
  production build are clean. Live surface: 24 tools, 10 of them sensitive.

## 2026-08-16 — Build script and tag-driven release workflow

- `scripts/build-desktop.ps1`: local Windows build with the CI gates
  (typecheck, tests), electron-vite build, and electron-builder NSIS installer;
  verified end-to-end on the RTX 3060 host (96.5 MB setup exe in
  `apps/desktop/dist/`). Never publishes.
- `scripts/release.ps1`: cuts releases from a clean main — bumps `VERSION`
  (single source) plus both package.json mirrors, commits, tags `v<semver>`,
  pushes; the tag triggers the Release workflow.
- `.github/workflows/release.yml`: on `v*` tag push, guards tag/VERSION
  agreement, runs gates, builds the Windows installer with `--publish never`,
  and publishes a GitHub Release with the installer and channel yml;
  `workflow_dispatch` is a dry run (artifacts only).
- Moved the desktop app's runtime packages to devDependencies: the renderer,
  main, and preload are fully bundled by electron-vite, so no runtime
  node_modules are needed, and electron-builder's node-modules walker (which
  OOM'd following the npm-workspace symlink cycle) now packs nothing.

## 2026-08-16 — Browser tools and automation

- Added a Playwright-backed browser session behind the Gateway policy
  (ADR-017). Reading, link listing, and going back are ungated; clicking,
  typing, and submitting are sensitive and confirmed. Downloads and dialogs are
  cancelled rather than confirmed, and the session is off until `MARVI_BROWSER`
  enables it.
- Reused the Chromium already cached at `%LOCALAPPDATA%\ms-playwright` rather
  than pulling a browser download, and chose Playwright over an anti-detect
  stack because evading bot detection is not a default behaviour this product
  should acquire.
- Extracted the background loop thread into `marvi_gateway.background` so the
  MCP bridge and the browser share one pattern: the tool registry stays
  synchronous while async clients live on a loop that outlives a request.
- Page content is enveloped like any other external source. A browser page is
  the sharpest injection surface in the product because the agent reads
  attacker-authored text and holds the controls on the same surface, so the
  text is contained and the controls are gated.
- Live: real Chromium opened `example.com` enveloped with exactly one end
  marker; a DuckDuckGo search executed only after approval and returned pages
  mentioning the query; a 320 KB screenshot landed in the workspace root; and
  `browser_open` on `127.0.0.1:17842` was refused by the SSRF guard.
- 196 Python tests and 37 desktop tests pass; ruff, ESLint, typecheck, and the
  production build are clean. Live surface: 32 tools, 12 sensitive.

## 2026-08-16 — Phase 6 REAL-AGENCY mind and the Letta decision

- Built the event-driven mind described in `REAL-AGENCY.md`: a durable journal
  with fingerprint deduplication, the five proactivity conditions as ordered
  named rules, a surface ladder from silent to propose, and a mind turn that
  records trigger, rule, surface, provider, latency, and cost for every
  decision — including the decisions to stay quiet.
- Made restraint the default. An unknown event kind can never exceed Activity,
  untrusted content can never reach `propose`, quiet hours and absence downgrade
  speech, a live conversation is never talked over, and an exhausted daily
  budget produces silence rather than an exception.
- The LLM deliberation seam may only make a decision quieter. A model does not
  get to argue with the policy ceiling, and its cost counts against the same
  budget.
- Added APScheduler 3.11.3 with four guarded ticks. Pausing stops decisions but
  not observation, so resuming shows what was missed instead of a silent gap.
- Replaced the deprecated FastAPI `on_event` hooks with a lifespan handler so
  the schedule starts and stops with the Gateway and never orphans a scheduler.
- Evaluated Letta against the mind gates and rejected it (ADR-018). The
  measurements: its Docker path is explicitly no longer maintained, the
  self-hosted server wants Postgres with pgvector, `with_letta` cannot carry
  OpenCode Go because the model is configured inside the Letta agent, and
  sleep-time agents put the background budget outside Marvi's control. The
  deeper finding is a role mismatch — `with_letta` replaces the foreground LLM,
  while the mind is a background decider, so Letta was never an alternative to
  this layer.
- 229 Python tests and 37 desktop tests pass; ruff, ESLint, typecheck, and the
  production build are clean.

## 2026-08-16 — Proactive speech, live deliberation, and a phase split

- Split vision out of Phase 6 into a new Phase 8 so the proactive mind could be
  finished without waiting on camera work. Phase 6 is cognition only and is now
  complete.
- Gave `speak` a voice. Proactive announcements use kyutai PocketTTS on the CPU
  rather than the Phase 3 streaming stack, because a one-shot sentence has no
  first-token race and nothing to barge into (ADR-019). Measured 1.5 s to load
  and 0.811 RTF at 24 kHz on a single torch thread.
- Published announcements into the LiveKit room instead of the sound card. The
  microphone is always live for the wake word, so audio played outside the room
  would be transcribed as if the user had said it; inside the room the client's
  WebRTC AEC handles it. This is where Phase 6 reconnects to Phase 3.
- Attached OpenCode Go to the deliberation seam through the same
  OpenAI-compatible boundary the voice agent uses. Verified live: an alarm event
  produced "The bedroom alarm is going off." in 4.1 s, and that sentence is what
  gets spoken. A slower run exceeded the 20 s budget and fell back to the
  deterministic verdict, which is the designed degradation.
- Fixed a real bug the tests caught: the mind was speaking `verdict.detail`,
  which is diagnostic text about the rule ("ceiling speak"), not a sentence.
  Speech text and rule diagnostics are now separate, and only deliberation can
  phrase what is actually said.
- Speech failure degrades to the Island rather than losing the decision.
- Dropped the durable Marvi Agent job bridge from Phase 7 (ADR-020). Phase 7 is
  now the Windows update handoff and the first release.
- 247 Python tests and 37 desktop tests pass; ruff, ESLint, typecheck, and the
  production build are clean.

## 2026-08-16 — Phase 7 Windows update handoff

- Adapted the tested predecessor update handoff for Marvi OS. The script lives in the
  checkout so each update refreshes the updater itself, and the
  `cmd start /min powershell` wrapper is preserved because a bare detached
  PowerShell dies before `-File` is read.
- Made the safety ordering explicit: record the rollback commit before touching
  anything, fail closed if the app never exits, refuse a dirty tree rather than
  discard the user's edits, always write a result, always try to relaunch.
- Verified every path against a throwaway remote: up to date, dirty tree, a real
  update that moved HEAD and rebuilt, a failing build that rolled back to the
  working commit, and a live app that aborted the handoff without touching the
  checkout.
- Caught a real defect only live testing would find: Windows PowerShell 5.1
  writes a BOM with `-Encoding utf8`, and `JSON.parse` rejects it. Every update
  result would have been unreadable, so the user would have seen nothing at all
  after updating. Fixed on both sides with a regression test.
- Added an Updates page showing version, channel, self-update capability, and
  the last result, consumed once rather than re-announced on every launch.
- 247 Python tests and 48 desktop tests pass.
- Built the Windows installer end to end: 96.5 MB setup executable, and the
  unpacked build launched with six processes responding at 542.6 MB aggregate
  working set and exited leaving no strays. Cutting the tagged release is left
  to the user, since publishing is their decision.

## 2026-08-16 — Phase 8 vision and the branding cleanup

- Reviewed the room sidecar's vision pipeline for design and then built a
  different one. It is motion-gated so an empty room costs almost nothing,
  CPU-only so it never competes with the voice stack for VRAM, and
  owner-relative so a bad angle on the owner cannot manufacture a stranger.
- Visitor sightings queue with a cropped face and a timestamp and surface on the
  away → home edge, through the Phase 6 mind, where a visitor report is one of
  the few event kinds allowed to be spoken. Telling someone about a stranger
  while they are out is information they cannot act on.
- A lingering stranger is folded into one queue entry by comparing against
  queued embeddings, and approving a face enrols it so the same person is
  recognised rather than re-queued.
- Caught live: loading buffalo_l inside the capture loop consumed the whole
  observation window, so the first `observe` returned a single frame. The model
  is warmed before the clock starts. Verified afterwards at 4 frames captured,
  1 analysed, 3 skipped by the gate.
- Removed predecessor branding across 27 files. Generated dependency lockfiles
  retain upstream package identifiers, while the independent room sidecar now
  receives its Marvi-owned data path through `MARVI_PLUGIN_DATA`.
- 272 Python tests and 48 desktop tests pass.

## 2026-08-16 — Phase 8 completion and the sleep rule

- Ran the camera live in an empty room, twice: 6 frames each, 1 analysed, 5
  skipped, 83% gated, no faces and no thumbnails written. An empty room costs
  almost nothing, which was the point of the motion gate.
- Added the sleep rule (ADR-023). While the room is asleep the only permitted
  action is switching a light off; everything else is refused. It is enforced at
  the room boundary so it binds every caller, and it outranks YOLO — YOLO is a
  statement about prompting, not about consent while unconscious. Verified live
  against the real room in `focus` mode and simulated in `sleep`.
- The guard reads live state first and falls back to the last snapshot when the
  sidecar is unreachable, because a stale "awake" reading is the one error that
  would let Marvi act during sleep.
- Admitted the sidecar's gestures, but only when they carry a command. A bare
  gesture fires in bursts and means nothing; a gesture bound to a command is a
  deliberate instruction. Marvi consumes the sidecar's inference rather than
  running a second pipeline.
- Added a structural privacy test: the vision module must contain no HTTP
  client, socket, or upload path, so a future edit that sends a frame somewhere
  fails a test rather than passing review.
- Phase 8 marked complete. Two items are deliberately open and neither is
  effort-bound: recognition thresholds need the owner's own face to validate,
  and activity-inside-applications is a privacy decision and a subsystem of its
  own rather than a gap in this one.
- 290 Python tests and 48 desktop tests pass.

## 2026-08-16 — Fixed the connecting hang, added activity context and a VLM seam

- Found why the app hung on the connecting page, and it was not packaging:
  `current_status()` hardcoded `state="starting"`, while the overlay waited for
  `ready` or `error`. It could never arrive, so the shell hung in dev and in
  packaged builds alike. Overall state is now computed — `ready` when the
  Gateway is up, `degraded` when an optional subsystem is erroring.
- Fixed two more failures in the same path. The overlay now clears on anything
  other than `starting`/`offline`, instead of demanding a bare `ready` that any
  degraded subsystem would prevent. And a Gateway that never arrives surfaces as
  a boot failure after 30s rather than animating forever.
- Packaged builds never started the Gateway at all: the launcher was guarded on
  `is.dev`. It now locates the checkout by walking up for `services/gateway`
  rather than assuming a fixed depth, and reports a clear error when there is no
  checkout instead of leaving the shell connecting.
- Verified end to end on the packaged build: 7 app processes, 9 Gateway
  children, `/health` answering in about a second, overall state `degraded`,
  14 tools registered, LiveKit up.
- Added ActivityWatch as world context — window, browser tab, and idle. It sees
  the window, not the work, and does not pretend otherwise. Window and tab
  titles are enveloped as external content, because a web page chooses its own
  title and can therefore write whatever it likes into that field.
- Added a scene-description seam for a vision-language model. It is
  unconfigured, because OpenCode Go exposes 26 models and none accept image
  content — `mimo-v2-omni`, `qwen3.7-max`, `glm-5.3` and `gpt-5.6-luna` were all
  tried and all rejected an `image_url` part. It speaks the OpenAI-compatible
  vision shape and waits for a provider rather than faking the capability.
- Rewrote `updater.ts` after a scripted edit doubled its newlines and left a
  literal BOM inside a regex; the BOM check now compares a code point so the
  source carries no invisible character.
- 296 Python tests and 48 desktop tests pass.

## 2026-08-17 — Tauri bootstrap installer + updater

- Replaced the PowerShell update handoff with a small Tauri binary
  (`apps/updater`, `marvi-bootstrap.exe`): a thin GUI shell over a headless
  Rust core (`marvi-bootstrap-core`). It is both installer (clone + build +
  atomic swap) and updater (in-place with rollback), and copies itself to
  `%LOCALAPPDATA%\Marvi OS\bin` on install.
- Added the channel model: `release` (default, opt-out) follows the latest
  signed `v*` tag and never fast-forwards a branch; `nightly` (opt-in)
  fast-forwards `origin/main`. Channels persist in the state dir and are
  toggled from the Updates panel.
- Fixed every defect found in review: read-only `check` mode (target + behind
  count, no quit), liveness-aware in-progress marker (dead/stale markers are
  cleared instead of wedging the UI), build-output snapshot/restore so a failed
  build cannot leave a half-written app, release-tag integrity verification
  (invalid signature refuses, unsigned warns + pins the tag commit), a
  concurrency guard, unified repo-root discovery, and one state-dir source of
  truth shared with `updater.ts`.
- The binary is named `marvi-bootstrap` rather than `marvi-updater` so Windows
  installer detection never auto-elevates it (a real problem surfaced when the
  crate's test harness, named `marvi_updater_core`, hit UAC error 740).
- Core logic is unit- and integration-tested against real `git` remotes with a
  fake build runner: up-to-date, fast-forward, rollback-on-failed-build,
  dirty-tree skip, latest-tag checkout, and install staging/refusal. The
  `check` mode was smoke-tested end-to-end through the compiled binary.
- `release.yml` now builds and publishes `marvi-bootstrap.exe` as a release
  asset; `scripts/build-updater.ps1` builds it locally.

## 2026-08-17 — orb + Dynamic Island, end to end

- Vendored the thinking-orbs geometry engine (MIT) into
  `renderer/src/orb/engine` and rewrote the component layer: the island orb
  maps Marvi's nine assistant phases to the nine dotted states and colors each
  per phase (blue voice, green action, amber alert, red error), and the Voice
  page gets a dense orange→red→pink→magenta particle sphere on a ground grid.
- Wired the live microphone level through LiveKit's `createAudioAnalyser` so
  the orbs breathe with real energy rather than a clock (a new `setVoiceLevel`
  store action streams `calculateVolume()` every 100ms).
- Removed the fake static wave bars and the in-window island preview; the
  Dynamic Island is now the live orb + copy in the always-on surface only.
- `docs/UPSTREAM.md` records the vendored engine and its one local change
  (dropped an unused `rMin` param).

## 2026-08-17 — The first real install, and what it exposed

v0.1.3 was the first release installed from the bootstrap on a machine that was
not the development machine. It produced thirteen reported problems, and
confirming them turned up five more. The pattern in almost all of them is the
same: a code path that only runs on a machine unlike this one, so nobody had
ever run it.

**`uv` and Node were never installed.** Both were found on `PATH` and skipped —
a deliberate choice that turned out to be wrong, because the `PATH` a
developer's terminal has is not the one a GUI-launched Electron inherits.
Marvi now installs its own copies regardless, and says out loud that it is
doing so when a copy already exists.

Making that change is what revealed the reason nobody had noticed: **the `uv`
install command had been broken since it was written.** It ran a PowerShell
one-liner through `cmd /d /s /c`, and Rust's argument escaping targets the C
runtime parser rather than `cmd`'s. The quoting arrived mangled and the command
failed in about a second — on a code path that never executed on any machine
that already had `uv`. PowerShell is now invoked directly, and
`crates/core/tests/toolchain_live.rs` performs a real download, because that is
the only kind of test that would have caught it.

**The installer stopped at "it builds".** A built checkout is not an
installation: there was no LiveKit server, no `marvi` command, and no shortcut.
`handoff.rs` now runs four steps after the build, on install _and_ on update
(an existing installation predates all of it, and updating is how those
machines get it): record the GPU answer, `marvi setup --essential`, write a
`marvi` shim and prepend it to `PATH`, create shortcuts. Each is best-effort
and reports what it did.

**Archive components.** The LiveKit catalog entry had no files, so it installed
nothing and said "nothing to download". `binary` now marks a component whose
payload arrives as an archive: downloaded, hash-verified, unpacked, archive
deleted, presence of the named file being what "installed" means. LiveKit
1.13.5 and the `buffalo_l` face model both use it — the latter previously left
InsightFace to fetch 290 MB silently on the first frame it ever processed.

**The installer said nothing while working.** `npm ci` and `uv sync` ran with
their output discarded, so the window showed one word for fifteen minutes and
then either finished or said `npm exited with 1`. Output is streamed line by
line into a log pane and the last 25 lines are carried into the error. The
window is also resizable, minimisable, has a title bar, and is no longer always
on top.

**Two log directories.** `apps/desktop/src/main/config.ts` still had
`'Marvi OS'` with a space while everything else had been moved to `Marvi-OS`,
so a running Marvi split its own logs across two folders and neither had the
whole story. There is one `stateDir()` now, and everything derives from it.

**The voice stack could not start.** The agent exited immediately on every
launch with `ValueError: ws_url is required, or set LIVEKIT_URL` — the shell
knew the URL and never passed it to the children. All three now receive one
`childEnv`.

**LiveKit was signing with the published `devkey` / `secret` pair.** The JWT
library warned about the six-byte HMAC key on every start, and that key guards
a room carrying the user's microphone and camera. A random 32-byte pair is
generated per installation and shared with the server (`--keys`), the Gateway
and the agent; a stored secret below 32 bytes is replaced rather than carried
forward.

**Things that claimed to be fine and were not.** A local provider reported
`CONNECTED` whenever it had a default URL, so a stopped Ollama looked healthy —
the endpoint is now probed and a dead one names itself. Five of nine components
reported "nothing to verify" because the check had never been written for
Python environments or commands. An unreachable optional room sidecar logged an
`ERROR` on every poll, burying the failures that meant something;
`Policy.optional` drops those to `INFO` without making them silent.

**The test suite was writing to the user's real installation.** Every test that
built the app or configured logging wrote into `%LOCALAPPDATA%\Marvi-OS\logs`;
one autouse fixture pinning `MARVI_HOME` covers all of them and every path
added later. Separately, the updater's refresh tests were downloading ~100 MB
of toolchain per run (82s to 2s once gated) and — once the handoff existed —
would have started editing the real `PATH` and Desktop.

**The bootstrap had no version.** It ships as its own binary and is the thing
that performs updates, so a user can be holding an older one than the release
they installed. It was pinned at `0.1.0` with no way to say so; it now carries
the product version, answers `--version` without a window, and CI refuses a tag
where the two disagree.

## 2026-08-17 — The UI was confidently wrong

Reported as "no scrollbars, the colors are broken, the texts are idiotic". All
of it was true, and almost all of it was one failure mode wearing several
costumes: **the app displaying something it had no basis for.**

**A third of every page was unreachable.** `.sidebar` and `.content` are grid
items, and a grid item defaults to `min-height: auto` — "never smaller than my
content". So a page taller than the window pushed both past the shell,
`body { overflow: hidden }` clipped the excess, and there was no scroll
container anywhere to reach it. Measured on a 720px window: 882px of content,
with the status bar sitting entirely below the fold. `min-height: 0` plus one
`.page-scroll` region fixes all seventeen pages, and the sidebar's seventeen
destinations now scroll too.

Scrollbars are styled and always visible. An overlay scrollbar that appears
only mid-gesture is indistinguishable from no scrollbar, and that is precisely
how a clipped page reads as a broken one.

**The "maze" was a fixed-width string.** `+------------------------------+`
appeared fifteen times as a literal thirty-two characters, so on any wider
panel it floated mid-page as a stray box — and two of them either side of a
section that happened to be empty (Setup, while the catalog loads) looked
exactly like what was reported. `AsciiRule` keeps real corner characters and
clips a long dash run to its container, which in a monospace face is an honest
character rule at any width. That is what the ASCII look was after.

**Text below the contrast floor.** `--ui-text-tertiary` was 2.31:1 against the
background — under the 3:1 minimum for even large text — and it was the colour
of the buttons. `--ui-text-secondary` was 4.44:1, just under 4.5, and it
carries almost every label in the app. Now 4.85 and 7.73. Sixteen labels were
9px with 0.16em tracking, which is a decorative size doing a legibility job.

**"MIC ON / CAM ON" with the Gateway offline.** `AssistantState.microphone`
and `.camera` were declared with defaults of `True` and **nothing ever assigned
them** — not in the Gateway, not in the desktop. So the status bar, the Island,
and Settings ("CAMERA: ALWAYS ON") all reported both devices live, permanently.
This is the one indicator a person checks to find out whether they are being
listened to, which makes it the worst possible place for a comfortable
assumption. The fields are deleted. `deviceState()` derives from the component
that owns the device and answers `unknown` when the Gateway cannot be reached.

**"VOICE READY" with the Gateway offline**, for two independent reasons. The
`voice` component was hardcoded to `starting` with the detail "native streaming
worker available" — forever, whatever was true — which is what made `VOICE
STARTING` in the status bar mean nothing; it now reports whether a session
could actually happen and names what is missing. And `OFFLINE_RUNTIME` reused
the _ready_ assistant state, so an unreachable Marvi said "Say Marvi".

**A 2.5 GB download that said only "WORKING".** No progress was plumbed at all:
the install endpoint blocks for the whole download and returned only when done.
The installer's `progress` callback now writes to a readout the `/setup` page
reports, and the panel polls it during an install. Components that were merely
not downloaded yet were also painted in the _error_ colour, which made a fresh
install look like a broken one.

`shell-layout.test.ts` locks the layout chain and the device honesty, since both
failures were invisible to every test that existed.

## 2026-08-17 — block-element loading and meter

- Added `AccordionLoader` (`components/ui/accordion-loader.tsx`): the █ ▓ ▒
  blocks slide over a ░ track with staggered timing, adapted from a
  user-provided shadcn-style example onto Marvi's plain CSS. It replaces the
  `GlyphSpinner` on the boot `ConnectingOverlay`.
- Reworked the status-bar `VoiceLevelMeter` onto the same block-element shade
  ramp (░ → ▒ → ▓ → █) so a meter reads as one continuous density instead of
  eight on/off cells.
- `accordion-loader.test.ts` covers the glyphs, track, and length override.

## 2026-08-21 — readable shell, update access, and session telemetry

- Replaced the overly decorative application typography with explicit roles:
  Collapse remains the MARVI wordmark while JetBrains Mono carries every
  heading, paragraph, control, and data value at readable sizes and spacing.
- Rebuilt the sidebar around a small custom abstract SVG icon language, clearer
  brand block, active rail, and useful collapsed state. No icon dependency or
  runtime asset was added.
- Kept the status-bar visual treatment and made its version label actionable.
  The popover shows build metadata, channel, updater state, and the guarded
  update handoff. About now owns the same full controls; the redundant Updates
  destination and upstream marketing copy were removed.
- Adapted the user-provided `MessageTiming` pattern to the renderer's existing
  plain-CSS system. Provider, Chat, and Voice share session tokens, turns, last
  latency, and elapsed time. Token counts use Gateway provider-total deltas;
  they are not estimated from message text.
- Added component/store coverage for streaming timing presentation, provider
  baselines, combined chat/voice turns, voice phase deduplication, and duration
  formatting.

## 2026-08-21 — approved card hierarchy and desktop haptics

- Applied the approved four-module Overview layout: Current State, Voice Path,
  Service Health, and Context. Status text now lives in labeled cards, badges,
  or bounded value cells rather than floating across the page.
- Kept Voice and Chat purpose-built. Every other page now starts with one
  compact icon/label lead card and follows with simple bordered values, lists,
  or controls instead of copying Overview's dashboard density everywhere.
- Replaced the sidebar's literal `[<]` / `[>]` control with a directional rail
  glyph. Chromium View Transitions animate the sidebar/content snapshots with
  compositor transforms; reduced-motion users skip the transition.
- Fixed silent Windows feedback. `web-haptics` was initialized with `debug:
false`, leaving Electron on a mobile-only Vibration API path. Its documented
  desktop audio-transducer path is now enabled, and rejected audio triggers are
  contained so device loss cannot interrupt a UI action.

## 2026-08-21 — shell-control and secondary-module polish

- Restored the canonical Marvi mark in the collapsed sidebar; a stale late CSS
  override had hidden the image while leaving its brand cell empty.
- Added one Radix-backed tooltip surface for ambiguous shell actions. Title-bar
  controls, the sidebar rail control, and navigation now expose the same help
  treatment to pointer and keyboard users while retaining accessible names.
- Replaced platform text glyphs in the frameless title bar and settings close
  action with a consistent purpose-built SVG family and complete hover, focus,
  active, close-danger, and reduced-motion states.
- Strengthened non-Voice/non-Chat pages with corner-marked lead modules,
  bounded active sections, indexed rows, and restrained interaction feedback.
  Overview remains the only dense dashboard; Voice and Chat remain unchanged.

## 2026-08-23 — durable usage source of truth

- Added a Gateway-owned, atomic JSON usage ledger with per-provider totals and
  UTC daily buckets. It stores counters only and survives process restarts.
- Connected direct LiveKit voice usage as deltas from the cumulative session
  event, preventing both missed voice turns and duplicate counts. Chat and
  background work record on their existing common provider-client path.
- Added the dedicated Usage settings page and removed duplicate totals from
  Providers. The page distinguishes installation-local tokens from optional
  provider-account spend/balance scopes and never displays missing data as zero.
- Implemented official collectors for OpenRouter, DeepSeek, DeepInfra, and
  optional OpenAI/Anthropic admin credentials. Unsupported account scopes are
  labelled plainly; no dashboard is scraped.
- Adapted the supplied contribution grid into a 365-day UTC usage map and the
  supplied loading reference into a deterministic Processing Card. The
  unrelated game mode, external brand, random progress, and extra dependency
  were deliberately not carried over.

## 2026-08-23 — state-driven Chat composer beam

- Adopted the maintained `border-beam` 1.3.0 React package unchanged and
  recorded its MIT provenance in the upstream ledger.
- Wrapped the existing Gateway-connected Chat composer in the monochrome line
  preset. The effect activates only for focus, entered text, or streaming; it
  does not invent work or replace operational status.
- Preserved the existing send, stop, Enter/Shift+Enter, session model, and
  reasoning-effort behavior while adding compact state labels and matching
  abstract send/stop icons.
- Verified the production build and keyboard-send path in Chromium at
  1440×900 with no browser console errors.

## 2026-08-23 — Assistant UI-inspired Chat surface

- Audited the local Assistant UI checkout at commit
  `105af3eaea2093df271d9c44642e1c04d5f5cf7c` and adapted its frontend
  composition without importing its competing thread runtime or Tailwind kit.
- Rebuilt Chat around a bounded thread viewport, sticky action composer,
  right-aligned user turns, unboxed assistant replies, hover/focus copy actions,
  transcript export, local starter prompts, and pinned scroll restoration.
- Retained Marvi's existing streaming, cancellation, confirmation, session
  telemetry, provider/model override, reasoning, and tool-result behavior.
- Documented the separate backend plan for real threads, branches,
  attachments, typed content parts, follow-up suggestions, and shared-STT
  dictation. No backend code changed in this milestone.
- Visually verified populated and empty states at 1440×900 and the shipping
  1180×760 window size, including the model picker and scroll-to-latest control.

## 2026-08-23 — authoritative rich Chat contract

- Replaced the single-transcript assumption with Gateway-owned SQLite threads,
  message ancestry, preserved edit/regenerate branches, and per-thread
  provider/model/effort selection exposed through narrow Electron IPC.
- Added ordered typed message parts and local attachment lifecycle. Images are
  capability-checked and translated for OpenAI Chat, OpenAI Responses, and
  Anthropic; supported documents are extracted locally through MarkItDown and
  wrapped as untrusted external content.
- Adapted chat microphone PCM to the Agent-owned Parakeet TDT ONNX recognizer
  through bounded Gateway sessions. The renderer still performs no inference
  and microphone audio is not persisted.
- Replaced the handwritten Markdown subset with the maintained React Markdown
  pipeline for GFM and math, then added structured code/table/source styling,
  attachment previews, thread controls, context detail, and clearer actions.
- Added local read aloud for settled assistant prose through a bounded LiveKit
  RPC. It reuses Marvi's configured Kokoro TTS and normal playout/interruption,
  omits code, URLs, reasoning, tools, and source bodies, and cancels on thread
  change without duplicating the reply in Voice history.
- Explicitly dropped dynamic follow-up suggestions from both backend and UI.
- After merging the Parakeet STT milestone, passed 797 Gateway tests, 106 Agent
  tests, 193 desktop tests, desktop typecheck, and the production build.
- Visually checked the empty, expanded-context, and thread-drawer states at
  1180×760 in Chromium; evidence is under `output/playwright/`.

## 2026-08-23 — updater directory-handle fix and terminal-state UI

- Prevented the Windows update handoff from inheriting a working directory
  inside `apps/desktop/dist`; the bootstrap also moves to the state directory
  before Tauri starts, protecting updates launched by older desktop builds.
- Reworked the bootstrap terminal states around the Marvi monochrome contract:
  clearer hierarchy, non-duplicative recovery guidance, selectable logs, and a
  full-size keyboard-accessible Close updater action on unsuccessful outcomes.
- Successful installs and updates now close automatically after a brief
  completion state. Failed, skipped, and aborted outcomes remain open until the
  user dismisses them.

## 2026-08-28 — stage-authoritative updater UI and desktop changelog

- Split bootstrap events into authoritative metadata/stages and raw log lines;
  npm, uv, git, and process output can no longer replace the current stage or
  move the progress bar. A renderer-ready handshake prevents startup metadata
  loss and removes the empty channel outline.
- Adapted the pinned upstream installer interaction model into Marvi's static
  Tauri shell: real stage-count progress, flat stage states, optional split-pane
  live output, bounded/selectable warning and error lines, and automatic detail
  disclosure on failure. The implementation retains Marvi's monochrome tokens
  and contains no upstream branding or component code.
- Added quiet startup/focus/30-minute desktop checks. Update results now include
  a bounded git changelog with SHA, subject, author, and timestamp; the version
  popover and About surface show current/target commits, integrity, check time,
  grouped changes, honest missing-notes copy, and the existing guarded handoff.
- Visual QA exercised the browser-only safe preview at the shipping 720×520
  bootstrap viewport in collapsed and live-output split states.

## 2026-08-23 — Smart Room becomes the sole vision owner

- Reviewed the real sidecar-to-desktop route before changing presentation. The
  production path remains Smart Room state/events/RPC → `RoomSidecar` → Gateway
  runtime/tools/journal → existing Electron IPC → Room page and Dynamic Island.
  No plugin UI or renderer-to-plugin transport was introduced.
- Moved camera capture, owner/visitor identity, gesture/posture analysis, model
  downloads, visitor retention, and vision health into the independent Smart
  Room repository. Only bounded facts and structured events cross the plugin
  boundary; raw frames and embeddings do not.
- Removed Gateway's `VisionService`, face library, cloud frame-description path,
  vision models/components, storage paths, dependencies, and homecoming face
  scheduler. Visitor reporting now has one owner in the sidecar.
- Added read-only and identity-mutating plugin contracts separately so Marvi can
  permit observations while keeping enrollment/approval behind its normal
  confirmation or YOLO policy.
- Extended the existing Room page with camera, people/owner, activity/posture,
  gesture, and pending-visitor facts. Vision and device status are derived from
  Gateway health, while notable room events continue to feed the compact Island.
- Verified the Smart Room fixture suite, focused Gateway contracts, full desktop
  typechecking, and all Electron renderer/main tests. Native camera calibration
  and soak remain a hardware acceptance step.

## 2026-08-23 — reliable Chat controls and generative widgets

- Added a Gateway-validated, persisted widget vocabulary and deterministic web
  evidence mapping, adapting Assistant UI's generative-tool pattern without a
  second runtime or executable model-authored components.
- Replaced draft-character context guesses with provider-reported input/cache
  usage and catalog context-window facts; unknown data remains visibly unknown.
- Repaired native clipboard copy, regeneration through intervening tool rows,
  duplicate optimistic working output, common model math delimiters, attachment
  upload errors, and Parakeet cumulative transcript assembly for dictation.
- Removed provider/zero-token footer noise and rendered source, metric,
  comparison, table, timeline, weather, gallery, document, and status data in a
  single Marvi instrument-panel family.
- Passed 801 Gateway, 107 Agent, and 198 desktop tests plus desktop typecheck,
  lint on changed sources, and the production build. Playwright inspection at
  1180×760 caught and fixed the composer beam clipping the context popover;
  final evidence is `output/playwright/chat-widgets-context.png`.

## 2026-08-23 — Assistant UI card rebuild

- Replaced the rejected full-width instrument-panel presentation with the card
  anatomy in the pinned local Assistant UI source: compact rounded paper
  surfaces, soft inner fields, bounded widths, and progressive disclosure.
- Rebuilt sources as a collapsed evidence pill and card grid; gave metrics,
  comparisons, tables, timelines, specs, status, and galleries their own
  content-specific layouts without repeated widget-type banners.
- Reworked the transcript rhythm, user surface, and composer around Assistant
  UI's narrow thread and rounded input proportions while retaining every Marvi
  control and Gateway contract.
- Removed the superseded animated border dependency and its runtime treatment.
- Passed 803 Gateway, 107 Agent, and 199 desktop tests plus desktop typecheck
  and the production build; visually checked the thread, source disclosure,
  and context card at the shipping 1180×760 viewport.

## 2026-08-23 — conversation-first Chat workspace

- Adapted the conversation-first sidebar anatomy from the pinned upstream desktop
  at `61977bb4d6b97ab2aece57d2405fa2f0b19e3ae0` while retaining Marvi's existing
  Gateway thread actions and renderer state.
- Replaced the global control-center sidebar only while Chat is active with a
  searchable recent-thread index, new-chat action, row actions, export, and an
  explicit return to the control center.
- Removed the redundant Chat content header and tightened the transcript to
  640px with smaller messages, cards, controls, and composer proportions.
- Verified search filtering and the control-center return in Chromium at the
  shipping 1180×760 viewport; visual evidence is
  `output/playwright/chat-workspace.png`.
- Preserved the authoritative Chat session timing strip in a compact sidebar
  footer and passed the complete desktop suite, typecheck, and production build.

## 2026-08-23 — compact Chat turns

- Replaced the remaining oversized labeled message blocks with the actual
  upstream conversation anatomy: a compact human prompt surface followed by
  unboxed assistant prose and a quiet hover/focus action rail.
- Removed visible per-message `YOU` / `MARVI` headers while retaining accessible
  sender labels, then moved timestamps beside the message actions.
- Tightened the transcript and composer to a shared 560px register, 11px
  conversation type, 22px message actions, and 24px composer controls.
- Verified the production renderer at 1180×760; visual evidence is
  `output/playwright/chat-compact-thread.png`.

## 2026-08-23 — direct Chat and shell surfaces

- Removed the remaining Marvi-specific card skin from assistant output. Metrics
  and comparisons now use small flat divided fields; tool calls use transparent
  faded disclosure rows; evidence is a `Sources · count` disclosure with compact
  source rows instead of the `Web evidence` treatment.
- Adopted the upstream shell dimensions and ownership: a 34px hidden titlebar with
  Electron-native Windows controls and a 20px two-sided status bar.
- Preserved Marvi's Gateway data, tool results, source URLs, session state,
  settings action, health actions, and update popover behind the copied UI.
- Verified the result and expanded source interaction in Chromium at 1180×760;
  visual evidence is `output/playwright/chat-exact-surfaces.png`.

## 2026-08-23 — window-wide shell chrome

- Moved the status bar out of individual page content and into a dedicated
  bottom shell track, so one 20 px footer spans beneath both the active sidebar
  and the current page on control-center and Chat routes.
- Replaced compressed status strings and custom shell glyphs with the pinned
  upstream treatment: Lucide icons, readable label/detail pairs, 24 px titlebar
  actions, 13.9 px title glyphs, and restrained 120 ms color transitions.
- Kept Marvi's earlier blue eight-cell live voice-level meter as the explicit
  product-specific exception and retained every existing health/settings/update
  action behind the new presentation.

## 2026-08-23 — measured desktop pet prototype

- Added the supplied Marvi character as a packaged local v2 atlas and a
  separate click-through Electron surface; no Codex user-data dependency or
  runtime image generation was introduced.
- Mapped Gateway-authoritative assistant phases to authored animation rows and
  reduced main-process cursor coordinates to a transient 16-way gaze index.
- Added persisted visible/display/side/scale preferences. Hiding the pet
  destroys its BrowserWindow so disabled mode carries no pet-renderer cost.
- Added unit coverage, a native screenshot harness, and a repeatable packaged
  off/on measurement harness. On the named Windows host the pet added one
  renderer and 70.08 MiB average private memory; the native-resolution Canvas
  repeat showed no measurable CPU delta over 12 seconds.
- Left Phase 12 in progress pending the explicit keep/optimize/draft decision.

## 2026-08-23 — native desktop pet helper spike

- Replaced the experimental third Electron pet surface with a focused
  Rust/Win32 helper supervised by Electron main. The helper receives only phase,
  gaze, bounds, and exit commands over stdin and cannot access Gateway, tools,
  media, or durable state.
- Preserved the owned 8×11 atlas and exact animation/gaze mappings, added Windows
  reduced-motion handling, and changed the fresh-install default to a Codex-like
  50% (`96×104`) footprint with 40/50/70/100% choices.
- Added build/package integration, native timing tests, protocol/path tests,
  packaged visual capture, all-descendant resource measurement, and a crash
  isolation test that proved Marvi survives and restarts a terminated helper.
- The packaged helper measured 23.50 MiB working set, 15.64 MiB private memory,
  and 0.00% of one core over the 12-second sample. It adds one native process and
  zero Chromium renderers, reducing direct private cost 77.7% from the original
  70.08 MiB renderer result.
- Kept Phase 12 experimental pending a full voice-stack soak, DPI/display
  checks, and the product owner's keep/draft decision.

## 2026-08-23 — native pet status and hover controls

- Added a scaled transparent control strip beneath the unchanged pet atlas.
  The helper draws an authoritative gray/blue/green/red status line and reveals
  compact Voice and current-operation buttons only while hovered.
- Kept the native window non-focusable and click-through outside the exact two
  button circles. The helper emits bounded intents; Electron main owns showing
  the control center and routes Voice to Voice and Tasks to the existing
  Activity audit without inventing a new task subsystem.
- Added protocol validation, count/routing/geometry/hit-test coverage, packaged
  idle/hover visual capture, a native-click-to-Electron-window acceptance test,
  full desktop and Rust checks, and another forced helper restart test.
- The interactive helper measured 23.62 MiB working set, 16.44 MiB private,
  0.00% of one core, one native process, and zero extra Chromium renderers over
  the 12-second packaged sample. Phase 12 remains experimental pending the
  original soak/DPI gate and the product owner's keep/draft decision.

## 2026-08-23 — unified control-center surfaces

- Replaced the remaining loose terminal modules and decorative card stacks on
  every non-Voice/non-Chat page with one shared compact page, section, divided
  row, status pill, action, and empty-state component set.
- Rebuilt Settings as an inset responsive dialog with a persistent 208 px rail,
  sentence-case navigation, compact controls, and the same 880 px content
  register used by the control center. The title bar now owns sidebar collapse,
  while the canonical app mark remains visible in the 52 px compact rail.
- Preserved the existing Voice and Chat interaction layouts and all Gateway,
  provider, usage, schedule, plugin, skill, memory, room, and update contracts;
  the milestone is presentation-only.
- Visually checked Overview, Providers, Preferences, Usage, and the narrow
  settings layout at 1180×760 and 760×700. Desktop typecheck, error-only lint,
  production renderer build, `git diff --check`, and all 218 desktop tests pass.

## 2026-08-24 — Dynamic Island terminal-state recovery

- Removed the reconciliation fallback that restored the previous confirmation
  whenever the Gateway authoritatively returned `null`; approve, deny, expiry,
  and mode changes now remove the exact prompt that settled.
- Made runtime polling expire untouched 120-second confirmations and collapse
  approved, denied, expired, or YOLO-transition notices after three seconds.
- Enabling YOLO invalidates pending Confirm-mode tokens without executing them,
  then settles into a compact persistent YOLO marker instead of an expanded
  ready pill.
- A failed approval request now changes the Island immediately to a
  non-interactive Gateway-unavailable state. Approval buttons lock while a
  request is in flight, preventing duplicate decisions.
- Added focused Gateway and desktop regressions for every terminal path,
  authoritative-null reconciliation, confirmation priority, offline cleanup,
  and pending-button behavior.

## 2026-08-25 — restore full idle YOLO presentation

- Kept the confirmation recovery and token invalidation behavior unchanged,
  but removed the compact idle-only YOLO marker. Idle YOLO now uses the normal
  full Island presentation with its persistent warning, ready copy, orb, and
  sensor indicators.

## 2026-08-25 — keep global status out of the Island

- Corrected the idle contract from the full YOLO presentation above: ready now
  always recesses to the line-only seed, including while YOLO is enabled.
- Removed YOLO, microphone, and camera labels from every Island state. Global
  mode and sensor health remain persistently available in the control-center
  status surfaces without keeping the always-on overlay expanded.

## 2026-08-24 — ARC memory graph

- Cloned `tinyhumansai/openhuman` separately on `D:` and pinned the inspected
  reference at `0b8b02cbd1b0a5ed5c1b893341383c036ebd4435`. Because it is
  GPL-3.0 and Marvi OS is MIT, no OpenHuman source, assets, Rust runtime, or
  package dependency was copied into Marvi.
- Named Marvi's existing Gateway-owned memory, mind, and scheduled initiative
  cycle ARC: observe → reflect → commit. The change preserves provenance,
  untrusted-content envelopes, confirmation/YOLO, audit, and the rule that no
  cognition runs in React.
- Added a read-only `/arc/memory/graph` projection with provenance-tree and
  explicit-connection modes, carried through validated Electron IPC and the
  narrow preload bridge.
- Independently implemented the reference graph's interaction contract in the
  Marvi visual system: counts, legend, mode switch, reset, pan, zoom, draggable
  nodes, hover inspector, and local empty state.
- Replaced the first static radial SVG approximation with the actual
  Obsidian-class rendering architecture: PixiJS 8.19.0 WebGL plus d3-force
  3.0.0. The pinned MIT Advanced Graph View repository supplied the pan/zoom,
  force-reheat, GPU-scene, and reduced-motion design reference; Marvi owns the
  small React adapter and Gateway projection.
- Verified the account-to-cognition path and closed its tool naming gap:
  bounded Composio Gmail/Calendar ingest writes untrusted durable memory and
  subconscious journal events, typed Chat performs bounded automatic recall,
  and both Chat and LiveKit Voice can invoke canonical `memory_recall` through
  the Gateway tool router. `memory_search` remains compatible.
- Visually checked the production Electron renderer at 1180×760 with live
  Gateway data. The CSP initially rejected Pixi's generated uniform functions;
  the official `pixi.js/unsafe-eval` adapter fixed that by using static
  polyfills without weakening Marvi's CSP. Verified node/link paint, crisp
  labels, hover inspection, force-linked drag response, and reset view. All 231
  desktop tests, all 886 Gateway tests, the 6 voice catalogue/recall tests,
  typecheck, Ruff, and `git diff --check` pass.

## 2026-08-24 — Built-in accounts and ARC world context

- Replaced the status-only Accounts projection and three fixed Composio actions
  with a built-in hosted-OAuth lifecycle: project-key validation, toolkit
  catalog, connect/reconnect, enable/disable, revoke, and audited control-center
  actions. Electron opens only allowlisted HTTPS Composio Connect URLs.
- Added a stable account-tool discovery/execution broker over official live raw
  schemas. Per-toolkit read/write/admin ceilings filter discovery and are
  rechecked at execution; dynamic writes/admin inherit exact-argument
  confirmation, idempotency, and audit. Chat and Voice preserve the broker's
  nested JSON argument schema.
- Added a native memory-provider registry for Gmail, Google Calendar, Slack,
  Notion, GitHub, and Google Drive. Each connection owns its cursor, content
  fingerprints, attempt/success/error timestamps, and counts; one provider
  failure cannot stop the others.
- Added local realtime Composio trigger subscription and optional signed-webhook
  parsing. Trigger payloads are identity-checked, deduplicated, stored and
  journaled as untrusted external data, and can prompt an immediate bounded
  provider sync.
- Rebuilt Accounts as a compact control-center surface for lifecycle, authority,
  memory auto-fetch, manual sync, and trigger/sync health. No provider OAuth
  credential crosses the renderer or enters Marvi storage.
- Verified 896 Gateway tests, 125 LiveKit agent tests, 233 desktop tests,
  desktop typecheck/production build, Gateway and agent Ruff, and ESLint with
  zero errors (the repository's existing Windows line-ending warnings remain).
  `git diff --check` also passes. Playwright visual checks at 1180×760 and 760×700
  covered active/reconnect rows, capability controls, native-provider catalog,
  and first-run project-key setup; the narrow pass exposed and removed a
  duplicate Connect action for an account already waiting to reconnect.

## 2026-08-24 — ARC auxiliary routing and diagnostics

- Routed mind deliberation, presence judgement, and both scheduled/manual
  LLM-assisted reflection through `job="aux"` and their `mind` or `memory`
  Models → Auxiliary roles. Auto now has acceptance coverage proving it uses
  the selected provider's `default_aux_model`; explicit role pins use the
  fallback client's `preferred` contract without passing `provider` twice.
- Preserved deterministic reflection when the auxiliary model is absent,
  malformed, or unavailable instead of letting an empty model result suppress
  stable-memory promotion.
- Added content-free structured diagnostics across model calls and fallbacks,
  deliberation, mind policy decisions, initiative jobs, memory operations,
  account polling, and realtime triggers. Records include correlation IDs,
  routes, models, timing, usage, counts, and outcomes while excluding prompts,
  completions, memories, and account payloads.
- Verified all 901 Gateway tests, Gateway Ruff, and `git diff --check`.

## 2026-08-25 — standalone announcer and ARC cognition harness

- Added PocketTTS as an explicit Setup capability. Setup prepares the locked
  package's revision-pinned model and Alba voice in Marvi's removable model
  cache and records a versioned readiness marker.
- Replaced proactive and Chat Read Aloud LiveKit RPCs with one cancellable
  PocketTTS → sounddevice/PortAudio service. Trusted Room welcomes use the same
  path; active Voice suppresses initiative, and a crash-safe marker prevents
  the wake listener from scoring Marvi's own playback.
- Replaced the Unix-only `os.kill(pid, 0)` marker-owner probe after proving
  that Python maps it to `TerminateProcess` on Windows. The wake daemon now
  uses a read-only process handle, so suppressing self-wake cannot kill Gateway.
- Added a shared Mind/Memory cognition harness with identity, local time,
  Auxiliary model routing, a three-round cap, and a declaration-checked
  read-only memory/web/workspace allowlist. Skills and acting tools are absent.
- Verified 921 Gateway tests, 126 LiveKit Agent tests, 237 desktop tests, both
  desktop TypeScript targets, Gateway/Agent Ruff, lockfile consistency, and
  `git diff --check`. A real isolated Setup run loaded PocketTTS/Alba in
  10.2 seconds; direct default-device playback returned `played=true` for
  1.84 seconds of generated PCM.

## 2026-08-25 — Settings organisation

- Re-aligned the Settings overlay with an internal NeuRetro desktop pattern: the
  close action now floats above the content, the 208 px rail is one flat list
  separated by whitespace, and narrow layouts retain Marvi's two-column strip.
- Rebuilt the loose Preferences and speech controls as consistent
  label/description/action rows. Selectors, segmented actions, switches, and
  ranges now share one right-hand column and stack through a content-container
  query rather than colliding with their explanatory copy.
- Preserved every Marvi setting, IPC call, confirmation mode, and local runtime
  authority boundary; this change is presentation-only.
- Verified 238 desktop tests, both desktop TypeScript targets, ESLint with zero
  errors (existing Windows line-ending warnings remain), and `git diff --check`.
  Playwright visual checks at 1180×760, 760×700, and 600×700 covered aligned
  desktop rows, content-responsive control stacking, and the two-column compact
  settings rail.

## 2026-08-25 — purpose-built Settings destinations

- Replaced the combined speech settings bucket with an expandable Voice family
  containing three explicit pages: Speech recognition (STT), Wake word, and
  Voice synthesis (TTS). Each page now follows the Models page hierarchy with a
  concise lead, icon-led section, and aligned setting rows.
- Added Appearance as its own destination and moved the window, backdrop,
  Dynamic Island, and desktop-companion controls out of Preferences. Preferences
  now contains only runtime, action approval, and device health.
- Preserved the existing stores, Gateway calls, Electron bridge calls, and Voice
  page shortcut; this milestone changes navigation and presentation ownership,
  not service ownership.
- Verified all 240 desktop tests, both desktop TypeScript targets, the production
  Electron/Vite build, ESLint with zero errors (the repository's existing
  Windows line-ending warnings remain), and `git diff --check`. Playwright
  covered STT, TTS, Appearance, the full settings rail, and responsive row
  stacking at 1180×760 and 600×700 with no browser warnings or errors.

## 2026-08-25 — that desktop-aligned Vision and Room surfaces

- Rebuilt Room around the pinned that desktop Smart Room hierarchy: authoritative
  runtime header, side-by-side live state and quick controls, device/presence
  health, then recent events. Existing commands still cross the audited Gateway
  tool boundary and use the same local-action policy as voice requests.
- Replaced Vision's two-row placeholder with a purpose-built local-perception
  surface. It now owns derived camera state, face enrollment/review, and
  vision-specific observations while explicitly keeping raw frames and camera
  inference inside the Smart Room sidecar.
- Added content-container breakpoints for both workspaces so their operational
  modules stack cleanly without hiding controls or collapsing the live stage.
- Verified 239 desktop tests, both desktop TypeScript targets, targeted ESLint,
  and `git diff --check`. Playwright checks at 1180×760 and 760×700 covered
  both views, their stacked content layout, and a clean browser console.

## 2026-08-25 — complete that desktop Smart Room controls and preview flow

- Replaced Room's preset-only quick controls with that desktop's complete light
  editor: authoritative power state, on/off, continuous brightness, white
  temperature, custom RGB/presets, and the eight real sidecar modes.
- Added RGB to Marvi's validated and audited room tool adapter. Invalid channel
  arrays are rejected before reaching the sidecar.
- Added that desktop's preview-led Vision flow through a narrow Gateway/Electron
  bridge. The sidecar captures and compresses one bounded frame; the renderer
  polls it only while Vision is mounted and remains presentation-only.
- Rebuilt owner enrollment, known identities, and pending sightings as a
  responsive visual workspace with full face crops and explicit accept/reject
  actions.
- Modernized the shared button treatment and Settings workspace with tactile
  state, clearer hover/focus feedback, and restrained depth while preserving
  Marvi's monochrome industrial contract.
- Verified all 924 Gateway tests and 240 desktop tests, the production desktop
  build, both TypeScript targets, targeted ESLint, Ruff, and `git diff --check`.
  Playwright checks covered Room and Vision at 1180×760 and 760×700,
  preview and face-review fixture states, the Settings overlay, offline control
  lockout, and a clean unmodified browser console.

## 2026-08-26 — Gateway cron jobs

- Replaced the reminder-only schedule seam with a reusable cron
  contract adapted to Marvi Gateway ownership: one-shot, interval, and cron
  schedules; durable executions; repeat limits; per-job provider/model/effort;
  exact tool allowlists; and bounded retained output.
- Added an isolated agent runner over the existing ProviderClient and audited
  ToolRegistry dispatch. Scheduled tools retain Confirm/YOLO behavior and have
  no private execution path.
- Added a conditionally sensitive `cronjob` management tool while retaining the
  original reminder aliases, expanded REST contracts, and moved run-now work
  off the Gateway event loop.
- Added the transport-neutral delivery adapter boundary. Only local retention
  is currently advertised, leaving messaging integration explicit rather than
  hardcoding platforms into the scheduler.
- Expanded the desktop Schedules surface with agent task, model, reasoning,
  tool, delivery, route, and output controls while preserving the control-center
  visual contract.
- Recorded the exact upstream commit, MIT provenance, modification boundary, and
  update method in `docs/UPSTREAM.md`.
- Verified all 934 Gateway tests, all 252 desktop tests, Gateway Ruff, desktop
  ESLint with zero errors (existing line-ending warnings remain), both desktop
  TypeScript targets, the production Electron/Vite build, and `git diff --check`.

## 2026-08-28 — selectable durable-memory providers

- Added the Gateway-owned `MemoryProvider` protocol and a live one-at-a-time
  runtime over Local, Mem0, and Honcho. Existing Chat, Voice, Gateway tools,
  account ingest, and the Memory page keep their stable boundary.
- Added official SDK adapters for managed/self-hosted Honcho 2.4.0 and Mem0,
  including pinned in-process Mem0 1.0.11 and the documented self-hosted
  unversioned REST surface with `X-API-Key` authentication.
- Preserved Honcho peer attribution by sending user and assistant as separate
  messages. Recall uses current session context, including summary,
  representation, and peer card; conclusion IDs remain deletable strings.
- Pinned Mem0 OSS to the last four-operation release because official 2.x docs
  and open regressions confirm that current extraction is deliberately
  ADD-only. Added a version/prompt correction gate so an accidental upgrade
  fails tests. Managed Mem0 remains selectable but is explicitly identified as
  server-side ADD-only; an old client cannot change that platform behavior.
- Added write-only provider credentials and provider/user/workspace selection
  to Settings → Memory. Local embedding controls remain provider-local and are
  hidden when an external provider owns retrieval.
- Provider outages return empty recall/list projections instead of delaying or
  failing a foreground answer. Local ARC dreaming/consolidation does not run
  behind an external provider, preventing a shadow second store.
- Provider recall is enclosed in Marvi's nonce-delimited untrusted-data
  boundary before it enters a prompt.
- Verified all 1,185 Gateway tests and 257 desktop tests, Gateway Ruff, desktop
  ESLint with zero errors (existing line-ending warnings remain), both desktop
  TypeScript targets, the production Electron/Vite build, and `git diff --check`.

## 2026-08-29 — unified application and service identity

- Extended the existing per-icon `@thesvg/react` integration from the complete
  connector catalog to model-provider and usage identities. Generic shell and
  action icons remain the required abstract/Lucide language because TheSVG is
  a brand-mark SDK, not a general interface icon set.
- Rebuilt the icon generator around one square-padded, alpha-rounded canonical
  master. Desktop and bootstrap ICO files now contain individually rendered
  16, 24, 32, 48, 64, 128, and 256 px frames; the tray has its own tighter 16,
  20, 24, and 32 px set; renderer branding uses a dedicated 256 px PNG.
- Made generated package/taskbar assets use a consistent 90% safe area, kept
  the tray at 96% occupancy, and added restrained small-frame sharpening so the
  portrait details survive Windows notification-area and shortcut rendering.
- Bootstrap assets now share the same transparent rounded corners as Marvi OS,
  and updater-created shortcuts explicitly select the packaged executable's
  first icon resource.
- Verified 304 desktop tests (including 38 focused icon/identity checks), both
  desktop TypeScript targets, the production Electron/Vite build, all 73
  updater-core tests, desktop ESLint with zero errors (existing CRLF warnings
  remain), visual inspection of the 512 px package, 256 px bootstrap/renderer,
  and enlarged 32 px tray outputs, and `git diff --check`.

## 2026-08-29 — replace handwritten abstract icons

- Replaced all 43 handwritten `AbstractIcon` drawings with semantic mappings to
  the already-pinned Lucide React SDK. Sidebar, settings, window, Chat, timing,
  attachment, connector-dialog, and processing controls now render maintained
  SDK components with one consistent 1.6 px non-scaling stroke.
- Kept TheSVG for external brand identities only. Its GCP and vendor collections
  are product marks rather than a complete interface-glyph system, so using
  them for actions such as close, archive, microphone, or restore would be
  misleading and visually inconsistent.
- Preserved the stable Marvi icon names at call sites through a thin adapter,
  making Lucide upgrades and semantic review auditable in one mapping.
- Verified all 306 desktop tests, both desktop TypeScript targets, focused
  ESLint with zero errors, the production Electron/Vite build, and
  `git diff --check`.

## 2026-08-31 — per-model reasoning effort and durable provider disconnect

- Replaced the provider-wide three-level reasoning list with one per-model
  capability resolver shared by Models, Chat, Voice, and auxiliary routing.
  OpenRouter, Anthropic, and LM Studio metadata is authoritative; a packaged,
  source-linked family table covers APIs such as OpenAI's that omit capability
  data, and unknown support remains hidden.
- Added the complete supported vocabulary where documented, including Off,
  `minimal`, `xhigh`, and `max`, while omitting Off for mandatory-reasoning
  models. The desktop labels provider `none`/`off` values as Off.
- Mapped selections into provider-native request bodies: OpenAI Chat and
  Responses, OpenRouter's nested reasoning object, Anthropic adaptive thinking
  and `output_config.effort`, DeepSeek's toggle/effort pair, and local
  compatibility fields. Unsupported values are omitted; deprecated Anthropic
  token-budget thinking is gone.
- Made provider disconnect durable. A blank setting is retained as a tombstone
  so an inherited `OPENAI_API_KEY` cannot silently reconnect OpenAI the next
  time the Gateway starts.
- Fixed effort selection feedback in the shared picker. Models updates its
  selected effort optimistically and reconciles it with the Gateway response;
  the compact trigger keeps the chosen effort visible after the menu closes.
  Voice deliberately hides the effort control because voice requests force
  reasoning off and must not mutate the conversation effort setting.
- Verified all 1,313 Gateway tests, targeted Gateway Ruff, the shared desktop
  model-picker tests, all 348 desktop tests, both desktop TypeScript targets,
  and `git diff --check`.

## 2026-09-01 — selectable isolated local TTS engines

- Kept Kokoro 82M as the default and added CuteTTS Distill, VoXtream2, and
  CTC-TTS-F to one shared engine/voice catalog used by Gateway, Agent, and UI.
- Added engine selection above the per-engine voice picker. The Gateway persists
  `MARVI_TTS_ENGINE` and `MARVI_TTS_VOICE`, rejects cross-engine stale voices,
  and the next LiveKit voice session loads the selected pair.
- Isolated each optional upstream in its own locked `uv` project. A persistent
  newline/PCM sidecar lets the LiveKit TTS adapter retain streaming playout and
  cancellation without mixing mutually incompatible Torch stacks into the
  Agent process.
- Added pinned Setup components for each runtime/model. VoXtream includes its
  twelve upstream reference clips; Cute and single-speaker CTC expose their
  fixed released voices.
- Recorded source/model pins, license terms, modification boundaries, update
  paths, and the distinction between selectable experimental options and a
  hardware-accepted default.
- Installed all three isolated stacks on the target RTX 3060 and exercised the
  real sidecar protocol. Every engine loaded, reported 24 kHz, emitted multiple
  PCM chunks, and completed an utterance. CTC-TTS-F used 8,055 MiB total GPU
  memory with the normal desktop services still running, leaving 4,233 MiB;
  acoustic acceptance, interruption hardware evidence, and soak remain open.

## 2026-09-01 — TTS repair and Kyutai STT follow-up

- Removed CTC-TTS-F from the shared catalog, Setup components, isolated service,
  tests, and current product documentation after the owner's listening trial.
  Historical measurements remain explicitly marked as rejected evidence.
- Corrected CuteTTS's voice contract. The catalog now exposes the upstream
  package's real bundled `default_reference.wav` as `Cute Reference`, and the
  sidecar uses explicit `voice_clone` mode for warmup and synthesis instead of
  advertising a fabricated default voice and calling reference-free TTS mode.
- Normalized voice IDs before indexing the persistent sidecar cache so a stale
  `cute-default` setting cannot launch a second CUDA copy beside
  `cute-reference`. Optional launches also stop inheriting the Agent's
  `VIRTUAL_ENV`, removing uv's wrong-environment warning and ambiguity.
- Exercised the corrected Cute path on the RTX 3060: 62.68 s cold load, 392 ms
  first PCM, 3.63 s wall time for 4.16 s of audio (0.873 RTF), and 26 chunks.
- Added an evaluation-only Kyutai runner based on the official Moshi 0.2.13
  incremental loop and pinned `stt-1b-en_fr` weights. The native CUDA run over
  the unchanged 54-clip EdAcc slice measured 46.63% WER, 0.663 RTF, 1.434 s
  median first useful partial, 665 ms median EOS finalization, 3,058 MB
  incremental VRAM, and five empty hypotheses. It lost the bakeoff and was not
  integrated.
- Verified 13 Agent voice-model tests, 45 Gateway voice/Setup tests, three Cute
  host tests, catalog JSON parsing, targeted Ruff, model artifact hashes, the
  complete hardware corpus, shared scoring, and `git diff --check`.

## 2026-09-02 — native Dynamic Island fit, motion, and theme synchronization

- Reduced the transparent native host inset from 12 px to 2 px so screen
  capture and always-on-top composition no longer expose an oversized invisible
  stage around the visible Island.
- Kept native bounds changes discrete while adding one compositor-only
  fade/settle transition for meaningful presentation changes. Measurement now
  reads layout dimensions, so transforms cannot drive per-frame host resizing.
- Replaced the Island's hard-coded black surface and phase colors with the
  selected appearance tokens, and synchronized appearance/font storage changes
  across the independent main and Island renderer processes.
- Reframed persistent Gateway loss as a quiet, still-visible `OFFLINE` state,
  retained authoritative detail, and added reduced-motion behavior for both
  state transitions and the passive seed.

## 2026-09-02 — top-attached orb notch interaction

- Replaced the detached active-state pill with a screen-edge notch: a flat top
  joins the selected work area and the rounded body grows downward.
- Orb-driven Gateway states now collapse to a `38×30` live-orb surface. A new
  state discloses its concise copy for 1.8 seconds, then the copy can be revealed
  again by hovering the orb.
- Split the native pointer policy into click-through, hover capture, and fully
  interactive modes. Hover capture leaves the Electron window non-focusable so
  the Island cannot steal focus from a game or another desktop application.
- Kept confirmation content fully expanded and focusable, retained the passive
  ready seed, and preserved compositor-only/reduced-motion transitions.
- Verified all 378 desktop tests, the production Electron build, TypeScript,
  ESLint with errors-only output, native-boundary tests, and rendered collapsed
  plus expanded notch states with no browser-console errors.

## 2026-09-04 — repair face identity and remove camera preview transport

- Removed the unimplemented `vision_preview` route and its Gateway, Electron,
  preload, renderer, and type contracts. Vision now renders structured camera
  facts only; raw frames never cross the Smart Room boundary.
- Preserved owner status when adding samples, repaired the configured owner on
  sidecar startup, exposed an explicit owner action, and made plugin-declared
  failures become Gateway failures instead of false `executed` results.
- Added configurable queue limits, low-quality face rejection, nearest-known
  identity metadata, working bulk rejection, and bounded thumbnail cleanup.
- Replaced the forty-card image wall with a six-at-a-time review list, local
  decision controls, clear readiness state, pagination, and visible owner repair.

## 2026-09-04 — full-size face review preview

- Made every available face-review crop keyboard-focusable and selectable.
- Added a native modal preview that preserves the full crop with `contain`
  sizing and supports Escape, close-button, and backdrop dismissal.
- Kept review pagination and draft identity choices intact while inspecting a
  crop.

## 2026-09-04 — vision model health and room device recovery

- Published the active InsightFace model, execution provider, and real loaded
  state from the Smart Room vision worker into Marvi's structured Vision UI.
- Added an audited, non-confirmed `room_refresh` adapter that asks the sidecar
  to rebuild device connections and immediately poll current hardware state.
- Made Tuya reconnect with a fresh device object after circuit-breaker backoff,
  while the Room page re-reads state every four seconds and exposes a manual
  Refresh action with last-successful-read feedback.

## 2026-09-04 — preserve face-review image geometry

- Replaced crop-to-fill card rendering and forced full-viewport image dimensions
  with intrinsic-aspect sizing in both face-review surfaces.
- Added the stored image's natural pixel dimensions to the expanded preview so
  operators can distinguish source resolution from display scaling.
- Changed Smart Room's new review artifacts from tight face thumbnails to
  bounded, native-resolution 4:3 context crops while keeping full raw camera
  frames inside the sidecar.

## 2026-09-07 — two-stage Announcer Island

- Moved proactive announcements onto a retained Gateway channel with stable
  identity, exact copy, source, timestamp, on-air state, and bounded expiry.
  Playback still uses the distinct `announcing` phase; completion returns the
  assistant to `ready` without discarding the readable notice.
- Reworked the Island into a `352×64–92` on-air/readable notch followed by a
  ten-second disclosure and `38×30` hover-recall orb for the rest of the
  Gateway's 35-second retention. Live voice and confirmations take priority.
- Made the exact spoken sentence primary, added a compact source/`NOW` label,
  replaced the clipped outer halo with an internal on-air signal, and derived
  both signal and weaving orb from the selected theme accent.
- Added Gateway identity/source/lifecycle coverage and desktop normalization,
  precedence, markup, collapsed-accessibility, and timing coverage. Visual QA
  confirmed `352×64`, top-edge geometry, theme-derived accent, reduced-motion
  suppression, ten-second collapse, hover recall, and zero browser errors.

## 2026-09-10 — Telegram channel

- Added `marvi_gateway/telegram.py` on python-telegram-bot 22.8: long polling
  inside the Gateway loop, one owner linked by a ten-minute one-time code and a
  `t.me` deep link, fixed refusals plus an untrusted `telegram:stranger` event
  for everyone else, and group chats ignored.
- Each Telegram chat is a Chat thread; each message runs `Chat.send_stream` with
  `surface="telegram"` (new `prompts/telegram.md`, no widgets). Replies stream
  through `sendMessageDraft` and settle as Telegram HTML with a plain fallback.
  Confirmations become Approve/Deny buttons over the Gateway token path,
  `clarify` becomes buttons, and `ask_secret` is sent back to the desktop.
- Forwards, contact cards, venues and forwarded voice notes are enveloped as
  untrusted. The owner's voice notes are decoded with PyAV and transcribed by
  the local dictation worker; photos and documents become Chat attachments.
- Added `telegram_send`, `telegram_status` and `telegram_recent` tools, a
  `telegram` cron delivery target (offered for reminders too), a bot-profile
  sync (name, descriptions, commands, app-icon avatar), and Mind forwarding:
  speech downgraded only by `nobody-present` is texted instead of held.
- Added guarded `/telegram` routes, Electron IPC, and Capabilities › Channels.
- Evidence: `tests/test_telegram.py` drives the real SDK against a loopback fake
  Bot API through link, a streamed Chat turn and an Approve tap; full gateway
  suite 1788 passed; desktop typecheck, lint and vitest passed. A real bot on a
  phone is the remaining manual check.

## 2026-09-11 — Telegram file sending

- Cause, from the audit log: `telegram_send` was given the Smart Room visitor
  folder and refused it as "not a file"; the tool took exactly one file.
- `telegram_send` now takes `file` or `files` (up to 10). A folder sends its
  newest photos (or newest files). Photos go as an inline album, other files
  as documents; the text is the caption, or its own message past 1000 chars.
- `logs.get_logger` now always registers `marvi.<subsystem>`; `marvi.mind` and
  `marvi.telegram` had been falling through to gateway.log.
- Evidence: fake-Bot-API test sends an album, a photo and a document through
  the model-facing tool; full gateway suite 1879 passed.

## 2026-09-12 — Telegram presence, tool steps, formatting, voice replies

- Visible work: "typing…" starts when a message lands (it began only after
  download/transcription), renews every 4s, switches to upload_photo /
  upload_document / record_voice, and the message carries 👀 until answered.
- Tool steps: the live draft shows the last few steps in plain verbs (the
  desktop's tool-verbs rule, ported), repeats folded; the answer ends with one
  collapsed `<blockquote expandable>` of steps (and the YOLO note). No message
  per tool. The Telegram brief tells the model not to narrate them.
- Formatting: quotes (collapsed past 4 lines), aligned table columns, task
  lists, nested bullets, rules, spoilers, code-language labels; link previews
  off when a reply has more than one link.
- Albums arrive as one turn (they were split, and the second photo was told to
  wait); videos, video notes and GIFs send their preview frame (they were
  dropped silently); a reply includes the replied-to text, enveloped.
- Voice replies: a voice note is answered with a voice note in Marvi's local
  voice (Announcer.synthesize → OGG/Opus via PyAV) after the text; switch on
  Channels. Evidence: 34 Telegram tests over the real SDK and a fake Bot API;
  gateway suite 1896 passed.

## 2026-09-12 — Release version synchronization

- `scripts/sync-version.mjs` now synchronizes `VERSION`, npm manifests and
  lockfiles, Python service manifests and local `uv.lock` package entries,
  native app Cargo manifests and lockfiles, and the bootstrap Tauri metadata.
- `scripts/release.ps1` tests and checks that full version surface before it
  creates a signed release tag; CI independently enforces the same agreement.
- Resource accounting now declares its direct `psutil` dependency, fixing
  clean Gateway installs and the signed-release test environment.
- Browser status polling now allows a bounded ten-second startup window, so a
  cold Chromium context cannot intermittently fail a status request on slower
  Windows machines.
- Logging tests now wait on an ordered log-record barrier instead of the
  queue's racy `empty()` snapshot, which could report drained before the
  listener finished writing an uncaught thread exception.
- Version checks preserve the checked-out `VERSION` line ending, preventing a
  correct Windows CRLF checkout from being rejected as different from LF.
- The real PocketTTS synthesis smoke test still validates generated PCM when
  its model is available, but now honors its documented skip behavior when
  the model host rejects or rate-limits the download.
- The Windows ownership test that queries the real boot time now uses the same
  explicit 15-second allowance as its neighboring ownership test, avoiding
  the default five-second timeout on slower CI hosts.
- Evidence: synchronizer unit/integration tests, version consistency check,
  desktop lint/typecheck/tests, and focused Gateway accounting/policy tests.
# 2026-09-23 — Low-resource mode disables voice completely

- Promoted low-resource state into the authoritative Gateway runtime contract.
- Added a hard Gateway gate for LiveKit session credentials, read-aloud, and
  chat dictation; active dictation is cancelled and the warm announcer model is
  released on entry.
- Electron now stops and restores the local LiveKit server and Agent worker,
  suspends the native wake listener without changing its registration, and
  disconnects an active renderer room through `Room.disconnect()`.
- Voice renders one unavailable state and Chat's microphone control is disabled
  with `Voice not working in low-resource mode`.
- Added Gateway, supervisor, runtime-normalization, composer, and voice-status
  regression coverage.

# 2026-09-23 — Fully low-resource mode stops Smart Room and Vision

- Added an explicit, default-off option to manual low-resource activation;
  automatic game detection cannot select it.
- Carried the selection through preload and Electron IPC into the authoritative
  Gateway resource state. Room and Vision now report that they are closed while
  the full tier is active, and the title-bar card says the same directly.
- Routed shutdown through the Smart Room plugin's lifecycle owner. The plugin
  stops its crash monitor, requests authenticated graceful shutdown, escalates
  to a Windows process-tree kill after the deadline, and preserves failure
  evidence if the PID remains alive.
- Added a Gateway postcondition and rollback: a surviving runtime produces 503
  instead of a false closed state. Disabling the tier invokes the plugin start
  hook and restores its saved configuration.
- Added focus-policy, Gateway lifecycle/failure, desktop contract, and plugin
  process-termination coverage.
