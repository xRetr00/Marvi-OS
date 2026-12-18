# Architecture

On macOS, Electron supervises a [Chat Gateway](phases/macos.md) as a direct
Python child. The child binds an OS-assigned loopback port and reports it on
stdout. Main attaches its per-launch token only to that origin, refusing
redirects. The private listener guards Chat, runtime, model and provider routes.
The same listener authenticates dictation and speech. The Mac worker buffers
16 kHz mono PCM in memory and passes WAV to whisper-cli on finish. The renderer
streams a normal Chat turn, then requests interruptible speech via /usr/bin/say.
Foreground Mac capture uses a 16 kHz AudioWorklet. For hands-free speech the main window
requests a rendered reply from the authenticated Mac-only /speech/render
route. The Gateway renders system speech to a temporary private WAV and
removes it after reading. The worklet routes only the reply to the speakers
and batches synchronized mic and reply samples every 80 ms. The Gateway
validates equal PCM lengths. An omitted reference denotes silence.

The Mac main process owns mac-audio.json in the profile state directory.
The main window requests diagnostics, microphone authorization and settings
changes through the preload bridge. Diagnostics read the macOS permission
state, installed say voices and native helper input list. They do not record.
An explicit foreground selection uses an exact Chromium device ID. Native
capture resolves the saved Core Audio UID at startup and checks the audio unit
route. A missing device requires reselection. Neither path writes the system
default. Main supplies the voice to both speech endpoints, and the Gateway
passes it to say as one argument. Empty selections follow system defaults.

Setup reserves the same exclusive microphone session as Voice but computes
RMS locally and returns before PCM encoding or IPC. Its timer starts when the
stream opens. Main checks macOS authorization every second during live capture
and stops both paths on denial or restriction. A stop invalidates outstanding
foreground session requests. A renderer crash discards the Gateway session.
Device changes trigger enumeration only for pinned foreground inputs in the
capture hook. Stale callbacks cannot reopen an ended session. The Swift helper
exits on engine reconfiguration and requires manual restart.

During foreground playback the detector requires at least one frame with
RMS at or above 128 PCM16 units (about −48 dBFS) in the last nine frames
before opening a turn. This rejects faint echo that WebRTC VAD continues
to label speech. The extra check applies only while the reference history
contains playback. It does not remove the pre-roll or gate an active turn.

An explicit hands_free flag starts SpeexDSP and WebRTC VAD in the Mac worker.
SpeexDSP processes 20 ms frames with a 320 ms filter tail. A normalized
correlation check suppresses strongly matching playback while the adaptive
filter converges. The worker applies this check with the preprocessor's
one-frame delay before passing audio to VAD. Only the synthesized reply is
used as a reference. Other apps' sound is outside this path.
The worker retains 300 ms of recent audio for speech onset, reports speech after
nine voiced frames and sends a local utterance event after silence.
The Voice view manages the opt-in session, checks the leading wake phrase,
keeps control commands local, cancels the previous Chat turn or system voice
on speech onset, and ignores stale replies by generation. Queued capture is
limited to ten seconds when recognition lags. Windows room behavior is unchanged.
Background mode runs a separate Swift AVAudioEngine helper supervised by
Electron main. The helper converts system input to mono PCM16 and writes
80 ms blocks over stdout. It plays rendered replies through AVAudioPlayerNode
on the same engine with Apple voice processing enabled for live capture.
Synthesized WAV data crosses stdin, never a shell argument. The helper reads
it through a private temporary file. EOF ends the helper. The main process
owns the local dictation session, shared wake rules, follow-up timer and
cancellable Chat and speech requests. Neither renderer owns background
capture. Only the visible control center and native menu can start it.
The Island receives phase changes and can interrupt or stop it.
A ten-second frame watchdog, bounded backlog, worker exit or lost Gateway
terminates the session. Permission and session responses arriving after
stop cannot restart it. There is no automatic rearm.

The mac_voice component reports readiness independently of the room worker.
The Mac profile skips Windows service discovery, agent tools, background
plugins and browser automation. The optional MLX launcher owns the model server.

Multi-step work runs in Gateway-owned sub-agents (ADR-028,
[Phase 16](phases/16-sub-agents.md)). `delegate` starts a background job and
answers at once; Harvi (code), Jarvi (desktop), Talos (browser) and a generic
worker are prompt files run by `subagents.py` over the same `ProviderClient`
and audited dispatch as Chat, with fresh context, a blocked tool set and a
summary-only report. A confirmation parks the job until any surface settles
its token. The voice worker no longer loads the multi-step computer and
browser tools; its delegated-work watcher pushes reports and approval requests
into the next turn. Jobs are in memory until [Phase 17](phases/17-kanban.md).

Computer use now uses the unchanged Cua Driver 0.24.0 private-worker SDK.
Gateway owns its lazy connection, tool admission, Confirm/YOLO and audit under
Electron's supervised process tree. Browser and computer private input share
capture admission; Stop drains issued work. Structured native observations
remain untrusted data. The embedded browser retains Playwright. See
[Phase 15](phases/15-computer-use.md) for contracts and acceptance evidence.
Timed-out actions transfer capture exclusion to SDK worker retirement; only
acknowledged shutdown releases it. Failed retirement refuses further computer
actions/private acknowledgment until restart. A content-free revision counter
supports authenticated status long-polling through Electron's narrow bridge.
Gateway also owns the `Marvi` cursor session on session-bearing Cua calls;
session selection and cursor configuration are not delegated to the model.
The unchanged upstream overlay draws the pointer/badge and fades it when idle.
Stop/private input ends that session inside the existing handoff contract.

The primary browser host is an Electron main-owned WebContentsView. That host and its narrow
Gateway adapter are implemented under qualification; the native backend is
an explicit fallback under qualification. The two engines must not share a live
profile directory or silently exchange a running task.

Electron hosts sandboxed guest views and encrypted imported passwords. Gateway
connects through an authenticated loopback CDP adapter using Playwright's
upstream BrowserModel routing; the privileged app renderer is never a target.
The desktop requires this host and cannot silently fall back to a separate
window. Cookie JSON and Chrome password CSV import use explicit native file
selection for closed profiles. A user-selected saved-login fill first obtains
the Gateway private-input acknowledgment; credentials stay in Electron main
and the destination guest. Shutdown waits up to five seconds for storage flush.

The [browser architecture review](BROWSER-ARCHITECTURE-REVIEW.md) documents the
pre-change singleton headless page, dispatch/timeout paths and missing lifecycle
contracts. The [browser-only Phase 14 plan](phases/14-browser-computer-use.md)
now has a Playwright 1.62.0 persistent-context implementation under qualification.
Electron retains process-tree ownership; Gateway owns tasks, profile metadata,
action revisions, confirmation binding, privacy admission and observations.
Renderer and Island controls use authenticated, narrow IPC/HTTP calls. Native
Chromium stores profile contents; SQLite stores bounded task metadata. Commands
return receipts, and a fresh status/observation establishes completion. Stop
drains already-issued protocol commands before acknowledging quiescence.
Browser Use/Harness was reviewed first; its arbitrary-code execution surface was
not adopted. Computer-use architecture is reviewed only after browser delivery.

## Outcome

Marvi OS is a local Windows product composed of supervised processes. The user
sees one service—**Marvi Gateway**—while diagnostics preserve the names and
versions of the upstream components it manages.

## Process topology

```mermaid
flowchart TB
    UI["Electron renderers<br/>Island + control center"]
    Main["Electron main<br/>Windows authority"]
    Pet["Native pet host<br/>transparent presentation only"]
    Gateway["Marvi Gateway<br/>local supervisor and API"]
    LK["LiveKit server<br/>loopback RTC transport"]
    Agent["LiveKit Agent worker"]
    Voice["Native Windows<br/>streaming STT/TTS"]
    Sensors["Local wake, presence,<br/>gesture and vision"]
    LLM["OpenCode Go"]
    Tools["Tool + confirmation gateway"]
    Composio["Composio SDK"]
    Room["D:\\smart-room-plugin"]
    Memory["Memory service"]
    Deep["Sub-agents: Harvi, Jarvi, Talos, worker<br/>+ outside coders"]

    UI <--> Main
    Main -->|phase/count, gaze, hover, bounds| Pet
    Pet -->|voice/activity intent| Main
    Main <--> Gateway
    Gateway --> LK
    Gateway --> Agent
    Gateway --> Voice
    Gateway --> Sensors
    UI <--> LK
    Agent <--> Voice
    Agent <--> LLM
    Agent --> Tools
    Tools --> Composio
    Tools --> Room
    Tools --> Memory
    Tools --> Deep
    Deep -->|same audited dispatch| Tools
    Room -->|events and logs| Gateway
    Sensors -->|local activation/context| Gateway
```

## Why LiveKit is local but not embedded in the renderer

LiveKit Server supports local Windows development. Marvi Gateway will supervise
the pinned LiveKit server binary, bind it to loopback, generate per-installation
credentials, and expose health through one local facade. Electron and the agent
join local rooms through official SDKs.

The server is a sidecar, not a library linked into renderer code. This preserves
process isolation, reliable restart, upstream updates, and clear diagnostics.
There is no Cloud mode in the initial product.

## Marvi Gateway responsibilities

Marvi Gateway is the only backend address known to the renderer. It owns:

- readiness and health aggregation;
- durable chat threads, message ancestry/branches, ordered content parts,
  attachment lifecycle, validated generative-widget data, authoritative context
  facts, and per-thread provider/model selection;
- bounded dictation sessions that adapt renderer PCM to an Agent-owned
  Parakeet worker without moving inference into React;
- LiveKit token issuance for local rooms;
- supervised start/stop/restart of pinned sidecars;
- trusted plugin update checks and sidecar restarts after an update;
- session identity and reconnect state;
- confirmation tokens and YOLO mode state;
- structured tool and audit events;
- durable user cron jobs, isolated run history, and their provider/model/tool policy;
- Smart Room event subscription;
- connector connection status;
- memory access;
- update/status information.

### Marvi Cortex: memory, mind, and subconscious cycle

Marvi Cortex is the product name for Marvi's existing Gateway-owned cognition
boundary, not another agent process. `ARC` remains only as a compatibility name
in existing route paths, durable graph identifiers, and historical records. It
has three stages:

1. **Observe** — trusted and untrusted events enter the durable journal with
   provenance; memories remain episodic or semantic in the local SQLite store.
2. **Reflect** — the policy-bounded mind selects the least intrusive useful
   surface and the scheduled reflection pass promotes stable repetition.
3. **Commit** — decisions, memories, relationships, and audit evidence are
   written by the Gateway. Tool side effects still pass through confirmation
   or the visible YOLO mode.

The initiative scheduler is Marvi Cortex's subconscious loop: bounded ingest, mind,
reflection, and consolidation jobs. An idle tick is a no-op, failures remain
visible, and no cognition runs in React. The control center reads a projection
from `/arc/memory/graph`; it never receives a SQLite handle or mutation
authority. Tree mode groups memories by provenance, while Connections mode
shows explicit entity relationships.

The Cortex vocabulary names responsibilities, not extra processes or permission
boundaries:

| Cortex region | Responsibility | Current authority/status |
| --- | --- | --- |
| **Thalamus** | Sensory and event routing | Gateway journal, ingest, connector triggers, and Smart Room event boundary |
| **Hippocampus** | Episodic memory formation | Gateway memory runtime and selected durable memory provider |
| **Amygdala** | Salience, urgency, and emotional weight | **Future work; not implemented or used for decisions today** |
| **Executive Cortex** | Planning, inhibition, and decisions | Gateway mind and ordered proactivity policy |
| **Basal Ganglia** | Action and tool selection | Audited Gateway tool registry and Confirm/YOLO execution boundary |
| **Broca** | Response formulation and speech planning | Conversation/voice response pipeline; realtime playout remains LiveKit-owned |
| **Wernicke** | Language understanding | STT transcript and model-input preparation; inference remains engine/provider-owned |
| **RAS** | Wakefulness, attention, and readiness | Local wake word, presence facts, and session-readiness state |
| **Hypothalamus** | Internal state, budgets, cooldowns, and drives | Gateway initiative policy and usage/budget state |
| **Cerebellum** | Execution smoothing, timing, and routines | Gateway scheduling plus LiveKit-owned turn/interruption timing |
| **Marvi's DMN** | Marvi identity and user identity | `SOUL.md`, `USER.md`, and the shared identity composer |
| **Marvi World** | Room, activity, accounts, and conversation state | Gateway-owned bounded world/context projection |

These names may appear in UI explanations and diagnostics, but ownership stays
with the architecture authorities above. In particular, Cortex does not move
media inference, RTC lifecycle, room drivers, or tool policy into React.

Every LLM-assisted Marvi Cortex operation is an auxiliary job. Mind deliberation and
presence judgement use the `mind` role; scheduled and manual reflection use the
`memory` role. A role pinned in Models → Auxiliary selects that provider/model;
Auto uses the active provider's `default_aux_model`. Deterministic memory
search, ingest, graph projection, and consolidation do not call an LLM.
Mind deliberation and memory reflection share a Gateway cognition harness that
prepends SOUL.md, USER.md, local date/time, and the task brief. It offers only a
fixed read-only subset of the existing registry (`memory_recall`, graph
neighbours, web search/extract, workspace list/read, and Mind diagnostics).
Skills, commands, writes, account actions, dynamic external tools, and
confirmation bypasses are absent; the loop is capped at three model rounds.
Provider calls and Cortex jobs record route, model, timing, usage, outcome, and
stable event/call identifiers in the rotating subsystem logs without recording
prompts, completions, memory bodies, or external account payloads.

Gmail, Google Calendar, Slack, Notion, GitHub, and Google Drive are native
memory providers. The bounded ingest tick runs each active connection with its
own durable cursor, content fingerprint set, last success/error, and item
counts. New or changed items are written to durable memory as untrusted external
content and enter the journal for the subconscious policy loop. Realtime
Composio triggers take the same route, can prompt an immediate provider sync,
and never become instructions. `memory_recall` is the
canonical read-only Gateway tool: typed Chat receives it from the same registry
that publishes `/tools`, and the LiveKit voice worker's spoken `recall` adapter
invokes that published tool route.
`memory_search` remains a compatibility alias. This native tool is preferred to
adding an in-process MCP server; external MCP clients can still reach Gateway
tools through the existing bridge boundary.

Durable conversational memory is selected behind the Gateway-owned
`MemoryProvider` protocol. Exactly one of `local`, `mem0`, or `honcho` owns
observe and recall at a time. Local search keeps its embedding implementation
below the adapter; external providers receive text and own extraction,
embedding, and consolidation. Honcho receives user and assistant messages as
separate peer-attributed messages and recall uses session context (summary,
representation, and peer card). Mem0 receives the same two-role message list
and is pinned to 1.0.11 because current 2.x extraction is ADD-only. The local
Cortex reflection/dreamer jobs become no-ops while an external provider is active,
so there is no shadow store or merged answer.

It does not implement RTC, STT, TTS, home automation, OAuth providers, or model
inference itself.

### User cron jobs

User-created cron jobs are separate from Marvi Cortex's fixed internal ticks. Their durable
SQLite records belong to Marvi Gateway; APScheduler is only the replaceable
clock rebuilt from those records. Jobs accept one-shot durations/timestamps,
recurring intervals, and five-field cron expressions. A fixed action job can
write a reminder or invoke an existing Cortex operation. An agent job runs a
self-contained prompt through ProviderClient with optional per-job provider,
model, reasoning effort, and an exact ToolRegistry allowlist. It has no Chat
transcript and no private action path.

Every attempt is recorded before execution and finished with route, model,
tokens, tools, bounded output, error, and delivery outcome. Scheduled tool
calls use the same audit and Confirm/YOLO boundary as Chat and Voice; a tool
that needs live confirmation fails the unattended run visibly instead of
bypassing policy. Creation and other standing-instruction mutations are
sensitive model tools themselves.

Delivery is a Gateway protocol boundary rather than platform logic in the
scheduler. The installed adapter exposes `local` (save output) and, once a
Telegram account is linked, `telegram` (send to the owner's chat). Cron
records, execution and the desktop contract did not change to add it.

### Messaging channels: Telegram

Telegram is a third typed surface beside Chat and Voice, owned by the Gateway
(`telegram.py`, python-telegram-bot). The bot long-polls from this machine, so
no port is opened and no public URL or tunnel exists. It answers exactly one
account, linked with a ten-minute one-time code shown on Capabilities ›
Channels and returned through a `t.me` deep link; every other sender gets a
fixed refusal and an untrusted `telegram:stranger` journal event. Group chats
are ignored. Every Telegram route is behind the local token.

Each Telegram chat is a Chat thread, and each message is a `Chat.send_stream`
turn with `surface="telegram"`: the same SOUL/USER identity, memory recall and
after-turn observation, tool registry and Confirm/YOLO path. The surface only
swaps the brief (`prompts/telegram.md`) and withholds React widgets. Replies
stream as Bot API drafts and settle as formatted messages. A confirmation
becomes Approve/Deny buttons whose tap consumes the Gateway token exactly as
`POST /confirmations` does; `clarify` becomes buttons, and `ask_secret` is
refused in Telegram and sent to the desktop. Forwarded text, contact cards,
venue labels and forwarded voice notes are enveloped as untrusted; the owner's
own voice notes are decoded with PyAV and transcribed by the local dictation
worker. The model gets `telegram_send`, `telegram_status` and `telegram_recent`.

The Mind gains one hook: when policy downgrades speech only because nobody is
in the room (`nobody-present`) and "Text me when I'm away" is on, the sentence
is texted instead of held. Quiet hours, a live conversation and the budget
still mean silence; a failed text falls back to the waiting room.

## Always-on lifecycle

Electron main starts Marvi Gateway at login. Gateway starts the minimum idle
set: local LiveKit transport, wake word, room subscription, presence/gesture
pipeline, and health monitoring. STT/TTS residency follows the result of the
voice benchmark: resident if the combined budget is safe, otherwise an explicit
warm/sleep profile with measured wake latency.

Closing the main window leaves the tray, Dynamic Island, optional desktop pet,
Gateway, wake word, and the Gateway-owned Smart Room sidecar alive. Electron
main owns pet-helper supervision, placement, persistence, and cursor
quantization. The focused native helper owns only its transparent layered
window, atlas decode, authored frame timer, status/control drawing, and bounded
alpha-aware pointer hit-testing. Visible sprite pixels behave as a native drag
surface while transparent gaps remain click-through. It receives assistant
phase/count, direction index, hover, and bounds over stdin, and emits only
voice/activity button intents plus a final drag position over stdout. Electron
main validates and persists that position and interprets button intents by
navigating existing views. The helper cannot reach Gateway, focus itself, or
execute tools. The Smart Room
sidecar owns camera presence, gestures, and room events. Exiting from the tray
stops them in dependency order.

## Media privacy boundary

Microphone capture stays local for wake word and the LiveKit voice session.
Smart Room is the sole always-on camera owner for presence and gestures. Raw
frames remain inside the sidecar and are never published to Gateway or the
loopback LiveKit room. OpenCode Go receives bounded text facts, not raw audio or
video, unless a future explicit feature changes this contract.

## Full-duplex media contract

Marvi OS never switches the microphone off merely because the assistant is
speaking. Electron's LiveKit/Chromium capture enables WebRTC acoustic echo
cancellation and noise suppression, and the STT adapter continues consuming
frames during playback. Local VAD can therefore detect a barge-in immediately.

The agent pins LiveKit's audio `TurnDetector` to `v1-mini`, which runs locally
on CPU; it must not auto-select LiveKit Inference. VAD handles speech-start and
interruption timing, while the audio turn detector decides whether a pause is a
completed thought. An interruption cancels the TTS producer and clears already
queued playout together. The foreground voice loop must not wait for a long tool
call before yielding.

## Agent structure

The foreground conversational agent has a minimal instruction set and a small
tool router. Account domains, room work, memory retrieval, and Marvi delegation
are scoped tasks/toolsets rather than a single permanent schema. The agent uses
structured LiveKit tools and workflows; generated marker strings are forbidden
for routing.

## Smart Room boundary

`D:\smart-room-plugin` remains independently runnable and authoritative for the
bulb, mmWave sensor, presence fusion, automations, state, and room history.
Marvi OS consumes:

- a health endpoint;
- structured action calls;
- an ordered event stream with reconnect cursor;
- structured logs suitable for the Activity view.

The existing bridge/event bus is audited before any new protocol is introduced.
Room failures must degrade the room panel without disabling voice.

Manual low-resource activation has an explicit full tier. Gateway calls the
Smart Room plugin lifecycle owner; the plugin stops its supervisor first, asks
the authenticated runtime to shut down, then force-terminates the owned Windows
process tree after a bounded wait. Gateway verifies the runtime is no longer
alive before publishing the full tier. Disabling it raises the start hook and
restores Smart Room from its saved configuration. Automatic fullscreen/game
detection never selects this tier, because room automations are user-visible
behavior, not an incidental performance optimization.

## Capabilities: connectors and world context

Skills, Connectors, MCP and third-party plugins are one sidebar section.
Settings keeps Marvi's own plugins — Smart Room and what follows it — because
what Marvi *can reach* and what Marvi *is* are different questions.

Composio supplies hosted OAuth connections and actions, and Marvi talks to it
directly with the user's own project key. There is no Marvi-hosted broker and
no plan for one: Marvi is a single-user desktop product, so the questions a
broker exists to answer — multi-tenancy, billing, credential custody for
someone else — do not arise. See ADR-027.

Electron asks Gateway for a Connect Link and opens only an HTTPS
`*.composio.dev` URL in the system browser. Gateway owns reconnect,
enable/disable, revoke, sync, and audit; Marvi stores connection identifiers
and local policy/sync projections, never provider tokens. Each installation
addresses Composio under its own generated entity id rather than the literal
`"default"`, which would make two installations share one identity. The
project key is entered on Capabilities › Connectors, validated before being
written to the existing local provider-settings store, never returned to the
renderer, and activates the broker and trigger listener without a Gateway
restart.

Disconnecting retracts what the connection put into memory. Ingest and
triggers write external content into the memory graph continuously, so a
revoked connection whose emails stayed recallable would leave Marvi asserting
things she can no longer check; the ingest ledger keys on
`(toolkit, connection_id, provider_id)` and the count is shown before the
disconnect, not after.

A connected service surfaces in three places, not four: as an agent tool, as a
memory source on the ingest schedule, and as a trigger source. There is no
personalization surface for it to feed — `USER.md` is user-authored and
`note_about_user` is model-invoked — so `/connectors` reports that place as
absent rather than implying one exists.

The stable `account_tool_search` and `account_tool_execute` broker tools expose
the live Composio catalog without loading hundreds of schemas into every LLM
turn. Search returns only tools permitted by the toolkit's user-selected
read/write/admin ceiling. Execution re-resolves the schema and scope. Reads are
wrapped as untrusted; write/admin calls dynamically inherit confirmation,
external-write idempotency, and audit. Typed Chat and LiveKit Voice receive the
same nested JSON schema from `/tools` and call the same Gateway route.

World context has three layers:

1. A tiny live summary for immediate conversational awareness.
2. Retrieval tools for current detail.
3. A normalized event/memory store for durable history.

Typed Chat also performs bounded automatic recall from the current user turn;
voice recalls on demand through its spoken tool so the realtime prompt remains
small. Both paths preserve the untrusted envelope stored by the memory service.

## Confirmation protocol

In Confirm mode, the model proposes an action and may mark it as requiring
confirmation. Gateway creates a short-lived token bound to the exact tool,
arguments, account, and session. Spoken or Island approval resolves that token.
Changed arguments require a new token.

In YOLO mode, Gateway executes without creating confirmation tokens. It still
validates schemas/authentication and writes the same append-only audit event.

## Version and update architecture

Product versions come from `VERSION`; the signed-release script mirrors that
value into npm manifests and workspace lock metadata, Python service manifests
and uv locks, native app Cargo manifests and locks, and both Cargo and Tauri
metadata for the bootstrap. CI rejects a tag when any mirror disagrees. Builds
embed the Git commit and build time. There are two update channels, both
surfaced in Updates and About:

- `release` (default, opt-out): update to the latest signed `v*` tag. Never
  fast-forwards a moving branch; integrity rests on HTTPS plus (when signing is
  configured) `git verify-tag`, otherwise on pinning the exact tag commit.
- `nightly` (opt-in): fast-forward `origin/main` and run whatever is there.

The updater is the small Tauri binary `marvi-bootstrap.exe` (`apps/updater`).
It is both installer and updater, and lives in `%LOCALAPPDATA%\Marvi OS\bin`;
the standalone installer copies itself there on a fresh install. The flow:

1. The renderer's Updates panel and `marvi update --check` use the bootstrap
   `check` mode to report the target commit and how far behind the install is
   without quitting. `marvi update` sends a private launch intent through
   Electron's single-instance boundary, so an open or closed desktop reaches
   the same graceful handoff rather than a second update implementation.
2. The user applies; Electron quits and hands off to the bootstrap with the
   install root, channel, its own pid, and the relaunch target.
3. The bootstrap waits for the app to exit (fails closed), verifies the
   checkout is clean, records the pre-update commit, then fetches the target
   (`origin/main` for nightly, the latest tag for release).
4. It snapshots the built runtime and applies the target. Dependencies are
   reused only when a successful-install marker matches the lockfile, package
   manifests, Node version, and npm version; otherwise it runs strict `npm ci`.
   It then runs `npm run build:unpack` and smoke-tests the produced runtime. A
   cached build failure invalidates the marker and retries once after `npm ci`.
5. On success it writes a result marker and relaunches. On any failure it
   restores the previous commit and built runtime, then relaunches — a failed
   update always leaves the last working installation.

The implementation was extracted from the predecessor assistant' handoff
contract rather than independently recreated (see `docs/UPSTREAM.md`).
