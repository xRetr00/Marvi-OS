# UI Contract

## macOS desktop preview

The control center uses standard macOS window controls above the renderer.
Closing hides the window. Dock activation and Open Marvi OS in the menu bar
restore it. The menu omits the Windows pet command. The Island uses the display
work area below the menu bar. Chat uses the existing composer and thread list.
The Mac navigation contains Voice (⌘1), Chat (⌘2), Providers (⌘3) and
Setup (⌘,). First launch opens Setup. Moving to another section dismisses
onboarding. Setup offers text-only use, provider configuration, system
microphone access, local recognition status, audio selectors and a level test.
The status bar reports Gateway availability independently of Windows services.

Mac uses the original Marvi shell, grouped navigation, typography, Chat
workspace and Voice field. Share the grid, particle orb, phase colors, gaze
background, calendar and activity views with the desktop. Keep the original
card material and respect Reduce Transparency. Hide the calendar on narrow
windows. The calendar shows dates only. The context display uses the active
Chat snapshot. Keep microphone and speech selectors in the activity panel.
Disable selection during turns. The lower bar carries the live phase, meter,
time remaining and explicit start and stop actions.
Start speaking requests microphone permission. Finish and send or Discard
releases capture. Generation and playback have separate stop controls.
Voice shows the device label during manual capture and “Echo cancellation on”
during hands-free capture. Permission loss stops capture and opens Setup. A lost
input returns the user to wake standby after one successful reopen. Persistent
mute or repeated failure stops capture and shows a recovery message.
The lower bar shows wake standby, speech input,
thinking or speaking, with a talk-to-interrupt hint. Transcript and reply
stay visible between turns. The microphone hint and End hands-free button
remain visible while armed. Closing or leaving Voice ends foreground capture.

**Background** is a separate, explicit action. The Voice panel shows when
background capture is active and offers a stop control. The
menu bar shows Mic on, current state, Interrupt Reply during generation or
playback, and Stop Microphone. The foreground microphone also has a menu
stop action. The Dynamic Island replaces the idle line with a microphone
indicator, phase, Mic off and a contextual Interrupt button. Only status
crosses to the Island. Confirmation cards retain priority. The line returns
when background listening stops. See the [Mac roadmap](MACOS-ROADMAP.md)
for the remaining Island, appearance and accessibility checks.

The Gateway reports ready while unsupported components remain offline.
Overall status is degraded until the other components are available.

The control center offers independent language and layout-direction settings in
Preferences. Arabic is the first completed non-English catalogue; the supported
LTR locale set is exposed through the same picker and falls back safely to
English where a translation is not yet present. Direction defaults to Follow
language, so Arabic keeps the fully
mirrored RTL interface and English stays LTR. Explicit RTL or LTR overrides the
shell direction without changing the language. In Arabic with an LTR shell,
prose blocks keep RTL paragraph direction and Chat inputs use automatic text
direction; code and URL inputs remain left to right. Paths, URLs, filenames, provider names, model
identifiers, commit hashes, and other technical runs use isolated LTR spans so
they cannot reorder surrounding Arabic prose. Speech language remains a separate
setting. Both interface preferences persist and synchronize between windows.

Chat's validated widget vocabulary includes receipt, cart, order status,
booking, stay, and flight tracker cards. These six kinds require an evidence ID
from a successful tool call in the same turn. The Gateway compares each displayed
fact with that result, caps fields, drops unknown fields and private URLs, and
persists structured data plus tool provenance for replay. The card identifies
the source tool and links to a public source when present. Rendering a card
does not itself perform a purchase, reservation, or live lookup.
Complete structured account results create a card as the tool returns. For
unstructured browser or web results, the agent may compose a card using that
result's evidence ID; the Gateway refuses unsupported facts and duplicate cards.

Chat failures occupy one compact danger-tinted card in the failed turn, with a
plain-language summary, expandable technical detail, and a retry action. Raw
provider payloads are not repeated as answer text. Long conversations show a
right-gutter conversation map with one keyboard-accessible tick per user turn;
the active and visible turns are distinguished and selecting a tick scrolls to
that turn. Claude Code and Codex use their local TheSVG brand marks in both the
roster and job cards; Marvi's internal agents keep their pixel avatars.

Sub-agents: the status bar carries an agents item (count while any work) whose
popover lists Harvi, Jarvi, Talos and the worker — pressing one shows what it
is for — then who is working now and who finished recently. A job opens to its
live transcript (its words, each step with ok/failed, its list, its ending; no
raw tool output) with Stop. Chat draws a `delegate` call as the same job card
outside the folded work log; the Voice activity card shows the working and
just-finished jobs. States come only from the Gateway feed: Working, Needs
your approval, Finished, Finished at step limit, Failed, Stalled, Stopped, and
Lost when a restarted Gateway no longer knows the job.

**The one colour exception:** agent avatars (`components/agents/agent-avatar.tsx`)
are seeded full-colour pixel faces, chosen by the owner. Colour stays inside the
avatar's circle; chips, cards and panels remain monochrome with the blue accent
for working and the danger tone for failure. Avatars animate only while their
agent is working, and never under reduced motion.

Computer use: Dynamic Island reads `Marvi is using the computer` during active
operations — `Jarvi is using the computer` when the Jarvi sub-agent is driving
(the Gateway's `actor` field) — and exposes Stop/Private input. Stop shows stopping until issued
work drains; private input waits for capture/model delivery to finish before
acknowledgment. Paused/private states expose Resume. Connection loss shows
unavailable controls rather than claiming ongoing use. Confirmations retain
priority. Activity status excludes text, screenshots, window titles and paths.
Setup TUI installs the Computer use component and enables the capability.
Computer status waits for revision changes instead of repeatedly polling while
idle. Unknown completion is displayed explicitly; worker retirement shows
stopping until acknowledged. Active computer controls precede ordinary asking
cards. A failed retirement requires restart and cannot acknowledge private input.
Computer actions use Cua's native agent pointer with the public session badge
`Marvi`, the built-in `cua.default` theme and automatic reduced-motion handling.
The pointer fades after 2.5 seconds idle; the badge follows Cua's own fade/hover
behavior. Stop/private input ends the cursor session; the next admitted action
revives it. Window-mode overlay movement does not move the user's OS pointer.
Foreground/desktop input can still use the OS pointer. Process-only operations
without a cursor target continue to identify activity through the Island.

2026-09-08 scope correction: the primary Browser experience must embed the
agent-controlled guest inside the desktop app using an Electron main-owned
WebContentsView. The implemented separate Chromium window and control page
as fallback groundwork. The embedded guest is
implemented and under qualification; the historical native-window contract below
describes the explicit fallback. The Browser page now places the real guest and
keeps it alive when the control surface is hidden.

Profile import accepts explicit cookie JSON and Chrome password CSV exports.
The optional local Chrome cookie-export helper is installed by the user in Chrome.
Imports report counts and skipped cookies, never credential values. Passwords
are encrypted with Electron safeStorage and are filled only from a native user
menu on the matching origin after Gateway acknowledges Private input. The user
submits the website form and resumes automation explicitly. Source exports are
not deleted automatically. This is not a full Chrome-directory migration:
extensions, browser settings, device-bound sessions and partitioned cookies are
not imported.

Browser workspace controls are specified in
[Phase 14](phases/14-browser-computer-use.md): a native visible browser, saved
profile selection, Browser control view, and Pause/Take over/Private input/
Resume/Stop. Credentials are entered directly in the website after an acknowledged
private-input barrier. No new transcript is introduced. Browser and idle-Island
controls are implemented and undergoing qualification. Existing voice/confirmation
presentation takes priority over the browser handoff. Private entry controls
never ask for a credential in a Marvi input field. Saved profiles preserve site
data, but a website may still require a new login after reopening.
The phase explicitly extends the current confirmation-only Island interaction
rule to bounded browser handoff controls; passive background focus rules remain.

## Visual identity

Marvi OS uses a modern monochrome ASCII system inspired by the repository and
icon artwork without displaying the repository banner in the application.

Palette:

| Token      |     Value | Use                                    |
| ---------- | --------: | -------------------------------------- |
| `void`     | `#050505` | primary background                     |
| `obsidian` | `#0A0A0B` | raised surfaces                        |
| `graphite` | `#17181A` | borders and separators                 |
| `ash`      | `#72767D` | secondary labels                       |
| `bone`     | `#E7E7E3` | primary text/glyphs                    |
| `white`    | `#FAFAF8` | active highlights                      |
| `signal`   | `#147EC1` | restrained status accent from the icon |
| `danger`   | `#D85B5B` | destructive/error only                 |

Blue is a status signal, not a general decorative gradient. Avoid colorful
cards. Use monospaced typography, ASCII separators, compact uppercase labels,
thin abstract line icons, and crisp one-pixel geometry. Collapse is reserved
for the product wordmark; headings, prose, controls, and data use JetBrains
Mono with readable size, weight, line height, and tracking. Do not add
scanlines, blur, chromatic aberration, or noise that reduces legibility.

## Application icon and repository artwork

- `assets/app-icon-source.png` is the source for every desktop and bootstrap
  ICO/PNG output. The generator square-pads without distortion, preserves a
  transparent rounded silhouette, and emits purpose-sized low-resolution
  frames instead of asking Windows to shrink the large source at runtime.
- `assets/marvi-os-banner.png` is README/repository artwork only.
- Never show or package the repository banner in the main window, About, splash,
  onboarding, tray, Dynamic Island, installer, or notifications.
- The app icon appears in the Windows executable/taskbar, shortcuts, tray,
  bootstrapper, sidebar brand, and About view. Package/taskbar assets use a
  consistent safe area, the tray uses a tighter 16–32 px treatment, and the
  renderer uses its own 256 px PNG.
- The separate always-on wake host uses a purpose-rasterized letter M in its
  notification-area icon: status blue (`#147EC1`) while listening, success
  green (`#4DAA72`) for six seconds after the correct wake word is detected,
  and danger red (`#D85B5B`) when its listener is stopped or reports an error.
  Its tooltip names the same state and error detail; color is never the only
  signal. Windows login startup is fully windowless and must not flash or retain
  a console window.
- External services use local inline marks from `@thesvg/react` wherever a
  service identity is shown. TheSVG is a brand library, so every generic
  navigation, status, window, and action glyph comes from the pinned Lucide SDK
  through Marvi's semantic `AbstractIcon` adapter; no handwritten SVG paths
  remain in that icon set.

## Bootstrap window

The installer/updater uses the same monochrome tokens, compact uppercase labels,
monospaced data, crisp borders, and restrained status color as the desktop. Its
progress surface is driven by a fixed manifest of real operational stages. Raw
git, npm, uv, and process output travels on a separate log event and can never
replace the current stage or advance the progress bar. The stage list is the
default view; selectable live output is disclosed on demand in a split pane and
opens automatically on failure. Terminal failures show recovery guidance and a
clear keyboard-accessible Close updater action; they never disappear on a timer.
Only a verified successful result closes the window automatically after a brief
completion state. The channel badge renders only after authoritative metadata
arrives; an empty outlined placeholder is not a valid state.

## Window model

Marvi OS has four surfaces:

1. **Dynamic Island** — always-on-top primary interaction.
2. **Desktop pet** — optional companion presentation with two bounded controls.
3. **Main control center** — settings, state, integrations, and audit.
4. **Tray menu** — open, mute/pause sensors, YOLO state, restart Gateway, exit.

Closing the control center hides it. It does not terminate the Island or local
services.

## Desktop pet

The pet is an experimental presentation of the same Gateway-authoritative
assistant state used by the Island. It is not a second agent, cannot execute
tools, never reads the Codex user-data directory, and has no independent
conversation state.

- Electron main owns native-helper lifecycle, monitor/cursor access, validated
  placement persistence, and the tray visibility command.
- The native helper owns only a transparent, frameless, non-focusable,
  always-on-top layered window. It crops the packaged 8×11 WebP
  atlas and selects animation rows from the phase received over stdin.
- Ready, listening, and speaking may use one of 16 quantized cursor-gaze frames.
  Cursor coordinates never cross into Gateway or durable storage.
- Wake waves; thinking runs; speaking reviews; actions run; notifications jump;
  confirmations wait; errors use the failed loop; passive states idle.
- Reduced-motion preference freezes the representative first frame.
- Preferences expose visible/hidden, display, left/right corner, and
  40%/50%/70%/100% size. Fresh installs default to the Codex-like 50% size.
  The tray also exposes Show/Hide Desktop Pet, so a hidden pet can be restored
  without opening Settings. Hidden terminates the helper, so disabled means no
  pet process.
- A short line below the sprite communicates authoritative state: gray when
  idle, blue while working, green for completion, and red on error. Completion
  is a two-second presentation transition after active work returns to ready;
  it does not create a second runtime phase.
- Hovering the pet or its reserved transparent control strip reveals two
  compact outlined buttons with a balanced waveform and a crisp task count/list
  glyph. Voice opens the existing Voice view; Tasks opens the
  existing Activity audit because Marvi has no separate task subsystem yet.
  The count is `1` only while the single authoritative operation is thinking,
  acting, or awaiting confirmation, and `0` is shown as a compact chevron.
- The helper remains non-focusable. Visible pet and status pixels capture the
  pointer and form a native drag surface; transparent pixels outside the
  rendered silhouette and controls remain click-through. Electron validates,
  clamps, and persists the final drag position. Button actions travel to
  Electron main, which alone may reveal and navigate the control center.
  Confirmation remains on the Dynamic Island; the pet never becomes a
  confirmation or tool-execution authority surface.
- The source artwork is repository-owned input and the generated atlas is
  packaged locally. No runtime image generation or remote fetch occurs.

The resource cost is intentionally a product gate, not an unmeasured promise.
Current native measurements and the keep/draft decision are tracked in
`docs/phases/12-pet-companion.md`.

## Hidden title bar and native window controls

The control center uses Electron's hidden-titlebar overlay. The renderer paints
the 34 px drag surface and page title; Windows paints minimize, maximize, and
close at the right edge. Renderer actions use 24 px hit targets and 13.9 px
Lucide glyphs, matching the pinned upstream shell. Interactive children opt out
of the drag region. Close still hides to tray per the always-on contract; quit
stays on the tray menu.

Four compact product controls sit immediately before Settings: keyboard
shortcuts, haptics, restart, and shutdown. Haptics mute persists on the machine and suppresses all
feedback patterns. Restart and shutdown arm on the first press and require a
second press within three seconds, preventing a stray click from ending an
active session. Both cross the narrow preload bridge into Electron main.
The bridge acknowledges each accepted request before Electron destroys the
renderer. Restart then schedules an Electron relaunch and enters the normal quit
path; shutdown enters that quit path directly. The existing synchronous teardown
stops the Gateway and every supervised child-process tree before either action
completes.

## Keyboard shortcuts window

The keyboard key in the title bar (and Settings > Preferences > Keyboard
shortcuts) opens one modal listing every global shortcut: what it does, the
combination as `kbd` chips, a record button and a clear button, with Restore
defaults in the footer. Recording is modal to the keyboard -- the combination
being recorded is captured before the page can act on it -- and Escape cancels
the recording before it cancels the window.

Electron main stays authoritative. The window shows the bindings main reports
and the reason any one of them is inactive ("Another app is using this
combination", "Another Marvi shortcut already uses this"), so a shortcut that
does nothing always says why. A combination with no modifier, or with two keys,
is refused with the reason rather than stored. Bindings live in
`%LOCALAPPDATA%\Marvi OS\hotkeys.json`; the defaults are Alt+Shift+M, S, C, W
and K.

The shell adds the the predecessor assistant-derived chrome pieces, adapted to the Marvi OS
contract: a glyph spinner (`unicode-animations`), a decode-text CONNECTING
overlay for initial boot, a boot-failure recovery overlay with diagnostics and
retry, web haptics on taps/selections/confirmations, a surface-aware shell
context menu, a translucency lever (0–100 → native window opacity,
floor 0.3), and the Electric Gaze animated ASCII backdrop. The backdrop is a
vendored local asset (`apps/desktop/src/renderer/src/assets/background/`),
never fetched at runtime. Backdrop opacity and translucency are persisted
per-machine. Reduced-motion users get static text and no exit choreography.
Right-click menus are owned by the surface under the pointer: navigation offers
navigation actions, the status bar offers health and mode actions, Settings
offers Settings actions, the title bar offers shell preferences, and each page
offers verbs relevant to that page family. A global generic menu is not reused
across unrelated surfaces.

The shell uses compact desktop chrome: a 34 px hidden titlebar lets Electron
paint native Windows controls into the right edge. A single 24 px status bar
occupies the bottom shell track across the full window, including beneath the
active sidebar, and splits icon-led actions into left and right groups. Service
health is one separated icon cluster; each icon carries a small state dot and a
full text tooltip. The voice meter is a keyboard-focusable neutral instrument;
camera and microphone controls do not belong in this strip. The voice and
context meters use neutral monochrome cells so the blue accent remains reserved
for selected and active state. The version action opens build/update details
without navigating away from the current task.

The sidebar footer contains four compact maintenance actions: system check,
setup, model listing, and diagnostics. Each has an icon and command-specific
tooltip. Activating one opens a visible PowerShell window with the fixed command
already running; commands are selected from a main-process allowlist and are
never assembled from renderer input. Electron resolves the managed `uv`
executable and Gateway project directly, waits for Windows to acknowledge the
new terminal process, and reports launch failures in the sidebar. The former
Maintenance settings page and
static local/ready label are not part of the shell.

## Marvi Cortex memory graph

The Memory page is Marvi Cortex's inspection surface. Its graph keeps the interaction
model of the pinned OpenHuman reference: node/link counts, an inline legend,
tree/connection modes, reset-view control, pan, cursor-anchored zoom, draggable
nodes that pull their linked neighbours, and a hover inspector. The production
renderer uses PixiJS WebGL with d3-force physics, following the pinned MIT
Advanced Graph View architecture rather than the earlier static radial SVG.
OpenHuman remains a reference only because it is GPL-3.0 and Marvi OS is MIT.

The graph remains inside the control-center shell and uses Marvi's monochrome
tokens with blue only for the Cortex root/status signal and red only for untrusted
provenance. It never imports the reference's colorful palette, rounded app
chrome, or renderer-side data ownership. Tree mode groups entries below their
source; Connections mode renders only Gateway-authoritative entity relations.
An empty graph explains how it will fill instead of showing a dead canvas.
Reduced-motion mode settles the simulation immediately instead of leaving the
graph in continuous motion.

Settings → Memory places the durable provider picker above the local embedding
controls. It offers Local, Mem0, and Honcho, states that only one store is
active, and reveals endpoint/key/user fields only for an external provider.
Honcho also exposes its workspace scope. Keys are write-only. Local embedding
controls disappear when an external provider owns retrieval; provider-owned
embeddings are never presented as a Marvi embedding setting.

## Low-resource voice boundary

Low-resource mode is a hard voice-off state, not a slower voice profile. While
it is active, Electron stops the local LiveKit server, the LiveKit Agent worker,
and the native wake listener; the Gateway cancels dictation, unloads one-shot
speech, and refuses new LiveKit, read-aloud, and dictation requests. An active
room disconnects through the LiveKit client lifecycle.

The Voice page renders no orb, activity cards, model pickers, microphone list,
calendar card, meter, Join, Mute, or wake control. It shows one bounded message:
`Voice not working in low-resource mode`, with the instruction to turn the mode
off. The Voice header uses the same wording. Chat stays available, but its
composer microphone is disabled and exposes that wording as its accessible
name and tooltip. Wake joins and programmatic joins are refused at both the
renderer and Gateway boundaries. Turning low-resource mode off restores the
supervised voice services and restores the wake listener only when it was
registered before the mode began.

The Gateway and text Chat remain running. By default, Smart Room is only asked
to enter its separate low-power mode; its external process remains owned by
Smart Room.

The title-bar card also offers an unchecked **Fully low-resource** option for a
manual activation. It is never selected by automatic game detection. When
selected, Gateway invokes Smart Room's owner lifecycle, stops its crash
supervisor, and terminates the owned runtime process tree. That releases the
camera and every vision model rather than only disconnecting the Gateway RPC
client. Room automations and Vision are unavailable until the manual mode is
turned off. The card explicitly says they are closed, and the Room and Vision
status tiles both report `closed by full low-resource mode`. If process death
cannot be verified, activation fails and the UI must not claim they are closed.

## Dynamic Island

The active Island is a detached, fully rounded capsule, never a screen-edge notch.
Its native host sits 10 logical pixels below the selected display's work area
while content is present. Orb-driven states retain a concise status beside the
orb and disclose detail on hover. Empty idle retreats to a small top-edge line
with no capsule background, border, or shadow.
This follows Apple's compact-to-expanded hierarchy, adapted to desktop hover:
https://developer.apple.com/documentation/ActivityKit/displaying-live-data-with-live-activities

Target sizes at 100% scaling:

| State                  |           Size | Content                                                   |
| ---------------------- | -------------: | --------------------------------------------------------- |
| sleep                  |         `76×8` | transparent seed with a still `34×2` themed top-edge line |
| collapsed orb state    |       `104×32` | authoritative live orb and concise status                 |
| listening expanded     |       `210×38` | `LISTEN`, live waveform and concise state copy             |
| thinking expanded      |       `230×40` | `THINK`, low-cost ASCII pulse and concise state copy       |
| speaking expanded      |       `250×42` | `SPEAK`, output waveform and interrupt hint                |
| announcement on-air    |   up to `352×92` | exact sentence, source/time label, active internal signal |
| announcement retained  |       `104×32` | themed weaving orb and source; hover recalls the sentence |
| action expanded        |       `280×46` | tool orb, short verb, progress                             |
| notification expanded  | up to `320×64` | one concise world/room event                               |
| error expanded         |       `280×46` | quiet offline/error state and recovery detail              |
| confirmation           | up to `360×92` | exact action summary, approve/deny; never hover-collapsed   |

Rules:

- Return to compact state automatically after terminal events.
- Approval, denial, expiry, and mode-change results remain visible for three
  seconds, then return to the passive state. A Gateway outage removes stale
  confirmation controls immediately and shows the non-interactive error state.
- In passive sleep, hide the capsule body and retain only the small themed line
  at the work-area edge. No ready label, waveform, or continuous animation.
- Never show a full transcript.
- Never animate merely to hide latency.
- Coalesce audio-level rendering to a bounded frame rate.
- Spoken approval and pointer approval resolve the same Gateway token.
- YOLO mode never changes Island presentation. Its persistent warning remains
  in the control-center status bar and tray; enabling it burns any
  already-issued Confirm-mode tokens without executing their actions.
- Camera, microphone, and global mode indicators do not appear in the Island.
  Their authoritative state remains available in the control center.
- Background events may animate the Island but may not focus the main window.
- A newly entered ordinary orb state discloses its copy for 1.8 seconds, then
  collapses to the `104×32` orb capsule. Hovering that capsule expands the same state
  again; leaving returns it to the orb. Hover capture never makes the window
  focusable and never activates the current application.
- Proactive speech rides an announcement channel beside the live voice phase.
  It expands to at most `352×92` while audio is on air. When playback ends, the
  assistant returns to `ready`; the exact sentence remains expanded for 10
  seconds, then becomes a `104×32` orb capsule that can be recalled on hover
  until the Gateway's 35-second retention expires. A live call or confirmation
  always outranks the retained announcement.
- Announcement copy uses the exact spoken sentence as its primary line and a
  compact source/`NOW` label as context. Its active signal animates inside the
  native bounds and derives from the selected theme accent. Reduced-motion mode
  keeps the signal still.
- The native host follows measured content plus a two-pixel transparent edge
  inset. It never reserves a larger invisible stage. Resize only at
  content/state boundaries; never animate native window bounds per frame.
- State reveals use a 320ms silhouette clip from the `34×2` line to the rounded
  capsule, without scaling text. Exits use 130ms; reduced-motion users get a
  short opacity swap. Native bounds never resize per animation frame.
- The Island document explicitly opts out of dark color-scheme canvas paint.
  Document, body, and root backgrounds stay transparent; capsule shading is
  inset-only so no outer halo exposes the transparent native window rectangle.
- The Island reads the selected appearance and font live from the shared
  renderer preferences. Its surface, type, borders, orb, and status accents use
  theme tokens rather than hard-coded phase palettes.
- Sleep is click-through. Orb states capture pointer hover while remaining
  non-focusable. Only confirmations become focusable and interactive. Every
  state remains non-movable, frameless, and free of a native host background.

Typography reuses the current Marvi desktop faces: Collapse for the product
wordmark and JetBrains Mono for ASCII construction, labels, status, and data.

## Main control center

The Voice-page orb retains its original dotted spherical lattice and phase
colors. A smooth fourth-coordinate field, bounded XW/YW rotations, perspective,
and a latitude-dependent twist fold the particle membrane inward as voice
energy rises. Faint rear dots reveal layered depth; there is no solid core or
replacement knot. Reduced motion freezes rotation and audio deformation;
hidden documents skip drawing. This remains the existing Canvas renderer,
not a second voice or media runtime.

The main window uses a fixed shell:

```text
┌ MARVI OS ────────────────────────────────────────────────────────────────┐
│ SIDEBAR        │ CURRENT VIEW                                           │
│                │                                                        │
│ ◇ Overview     │                                                        │
│ ◉ Voice        │                                                        │
│ ⌁ Chat         │                                                        │
│ ⬡ Vision       │                                                        │
│ ⌂ Room         │                                                        │
│ ≋ Activity     │                                                        │
│ ...            │                                                        │
├────────────────┴────────────────────────────────────────────────────────┤
│ ● GATEWAY  ● VOICE  ● VISION  ● ROOM   MODEL   MODE   v0.1.0          │
└─────────────────────────────────────────────────────────────────────────┘
```

The sidebar is navigation, not a second dashboard. Every destination uses a
semantically selected Lucide line icon, a plain label, and a short code. The expanded
rail includes a compact brand descriptor; the collapsed rail keeps the icons
and active indicator legible, and keeps the canonical Marvi mark in its brand
cell so the compact rail never becomes anonymous. Collapse uses a narrow panel
glyph rail control, not bracket text. Chromium View Transitions move the sidebar and content as
compositor snapshots; reduced-motion users get an immediate state change. The
bottom status bar is always present and shows compact authoritative health.
Gateway, realtime transport, voice, and wake-word labels use one adjacent dot:
green is ready/online, amber is starting or degraded, red is offline or failed,
and gray is unknown. Full state text stays in the accessible label and tooltip
instead of widening the bar:

- Marvi Gateway
- LiveKit transport
- STT/TTS readiness
- Smart Room connection/presence
- OpenCode Go model
- icon-only confirmation mode: green check for Confirm, red crossed shield for YOLO
- version/update indicator

Health items open the relevant view. The version item is the sole exception:
its label itself reports `checking`, `(+N)`, `update`, or a failed handoff. It
opens a focused update dialog with running/target builds, channel, grouped
change notes, and check/update actions. Full channel and last-result controls
live in About; there is no separate Updates settings destination.

Update checks run quietly at renderer startup, every thirty minutes, and after
focus returns when the last check is at least five minutes old. They never open
a window or steal focus. An available update shows its current and target SHAs,
integrity state, exact commit count, and a bounded grouped changelog retaining
short SHA provenance. When commit details cannot be resolved, the UI says so
explicitly instead of inventing release notes. Starting an update changes the
status-bar and dialog state before the desktop exits. A failed handoff leaves
both surfaces open with a retry path;
only a successful native handoff closes the desktop.

Chat and Voice show the same session timing strip. Usage is the sole source of
truth for durable provider and session counters; Providers only configures
connections. The displayed session token count is the delta from the first
Gateway usage snapshot after this renderer session starts, so
it accumulates across chat and voice turns without inventing token estimates.
Chat latency measures request-to-reply time; voice latency measures the active
listen/wake-to-speaking transition. Turn and duration counters continue while
the renderer session remains open.

The Chat composer keeps its native Marvi controls and Gateway-backed turn
behavior inside a rounded Assistant UI-style paper surface. Focus and streaming
state use a restrained static blue edge; the input does not run a decorative
border animation.

The rest of Chat adapts Assistant UI's thread composition without adopting a
second runtime. Entering Chat replaces the control-center navigation with a
dedicated conversation sidebar adapted from the pinned upstream desktop.
That sidebar owns new-chat, search, recent threads, row actions, export, and a
clear return to the control center. Chat has no secondary page header. A bounded
720px reading column owns message flow; each turn follows a compact
human/assistant pair: one slim sticky full-width prompt surface followed by
unboxed Marvi prose. Sender labels remain available to assistive technology
instead of repeating as visible headers, while timestamps and actions appear on
hover or keyboard focus. The transcript keeps its bounded reading register, while
the composer is a near-full-width dock with a one-rem pane gutter. Its default
state is one inline row: add control, elastic input, compact model/voice
controls, and one neutral circular send/stop action. Narrow layouts stack the
input above the same complete control row instead of hiding functionality.
Durable threads and branches back the sidebar, edit, and regenerate actions.
GitHub-flavored Markdown, math, tables, code blocks, source rows, image/file
parts, read aloud, local-native dictation, model selection, and context details
use distinct bounded modules instead of one undifferentiated text column.
Models, Chat, and Voice use the same compact model-catalog picker. Its trigger
shows the selected model and provider; the open panel searches model names,
provider names, slugs, and model identifiers while preserving Gateway order.
Results remain grouped by provider, show context and input/output price facts
when reported, and keep the active row visibly checked. Reasoning-capable rows
show their current effort and expose the provider-supported effort levels in a
side options menu; choosing a level commits the model and effort together. This
effort control appears in Models and Chat only. Voice always forces reasoning
off, so its picker selects only the explicit provider/model and never writes a
conversation effort setting. Chat adds a first-row default choice. Every model
row carries a compact offline brand mark
resolved from the model owner's identifier rather than the outer catalog group,
with a two-letter fallback for owners absent from the pinned brand SDK. The Chat
trigger and default row always name the configured model and provider instead of
hiding them behind a generic default label.
The effort menu is model-specific: it uses live capability metadata from the
provider when published and the Gateway's documented model-family table only
when that provider's list omits capabilities. It preserves extended levels such
as `minimal`, `xhigh`, and `max`. A supported `none` or `off` choice is labelled
**Off**; mandatory-reasoning models do not show it. Unknown support hides the
menu rather than presenting the old universal low/medium/high guess.
Pending attachments use compact thumbnail/file tiles with name, type, size,
and an explicit remove action. Sent images open into a bounded preview that
closes by button, backdrop, or Escape. Context occupancy lives in the persistent
status bar rather than the composer: its compact token label and twelve-cell monochrome gauge
open a detailed breakdown of prompt, cached input, reply reserve, and available capacity. The
cells are sampled from those same four token segments, so the compact meter and expanded totals
cannot disagree. It
shows a real zero-percent meter as soon as a fresh chat has a known provider
window, and never turns message or file counts into invented token estimates. Drafting
remains available while a response streams, while the primary action becomes
Stop until the active turn settles.
Tool activity groups consecutive calls behind one compact disclosure with
deduplicated tilted category icons. Expanding it reveals a connected execution
rail; each call then exposes its persisted input and untrusted output independently.
Sources use transparent faded disclosure rows at rest, a
small `Sources · count` label, and compact flat result rows only after
expansion. Pre-token waiting, live reasoning, streamed tools, and partial answer
text each expose one timed activity signal using the shared Marvi glyph spinner.
Live reasoning opens in a compact, height-bounded scroller while tokens arrive,
and completed reasoning collapses as Thought; tool activity has its own smaller,
separated row, and neither state is rendered
as answer prose. Structured results use thin dividers instead of nested paper
cards, with progressive disclosure and no model-authored UI code. Context
percentage is shown only when both provider input usage and a catalog context
window are known.
Message actions appear on hover or keyboard focus, reasoning and tool evidence
stay collapsed, the composer remains docked, and leaving the latest scroll
position reveals a return-to-latest control. Dynamic follow-up suggestions are
not part of the product. See `docs/CHAT.md` for the authority and safety
boundaries.

Overview begins with one authoritative runtime brief containing assistant
state, system readiness, model route, and approval mode. The live voice path
follows as a status-dotted rail; a two-column systems/context workspace then
explains the state without repeating it as decorative cards. It collapses to a
single column at its own content boundary. Every secondary control-center page
shares the same compact desktop grammar: a quiet page heading, small icon-led
section headings, flat divided rows, restrained status pills, and 28 px actions. Configuration pages may use
pickers or editors inside those sections, but never loose status prose, noisy
ASCII framing, or a grid of decorative cards. Content is capped at 880 px so
labels and values remain easy to scan. Narrow windows stack row actions below
their labels. Voice and Chat retain their purpose-built interaction layouts.

The Voice activity rig exposes the Gateway's authoritative speech-input
selection as a picker, beside the existing speech-output picker. It shares one
recogniser store with Settings → Voice → Speech recognition, so selecting
Kyutai or another installed STT updates both surfaces immediately. Saving an
STT or TTS setting restarts the Agent worker; the restarted worker asks the
Gateway for the selected engine, device, chunk, and lookahead before loading
its models.

The 212 px navigation rail begins with a bounded brand block and uses a thin
vertical spine to connect each purpose group. Rows keep a compact 31 px rhythm,
icons interrupt the spine, quiet two-letter orientation codes sit at the far
edge, and the selected row receives one restrained blue signal with a crisp
inset surface. Navigation scrolls independently when window height is limited;
the four terminal tools remain fixed at the bottom. The 52 px collapsed rail
removes group furniture and codes while preserving the icon, selected signal,
tooltips, and app mark.

Settings opens as one inset dialog with a 208 px navigation
rail and the same content grammar. The flat rail uses sentence-case 28 px rows,
separates related destinations with whitespace instead of printed group labels,
and leaves the compact close button floating at the dialog's top-right. Each
setting is a container-responsive label/description/action row; controls align
in one right column and stack below their copy only when the content pane is
narrow. The rail becomes a two-column strip before stacking above content on
small windows. The general navigation rail is 212 px expanded and 52 px
collapsed; the app logo stays visible in the collapsed rail and the title bar
owns the collapse action.

Settings destinations follow the Models page's one-purpose page structure:
one quiet page heading, one or more icon-led sections, then flat setting rows.
Voice expands to three purpose-built child pages: **Speech recognition** (STT),
**Wake word**, and **Voice synthesis** (TTS), so opening a destination answers
one question without crowding the top-level rail. Voice synthesis presents the
local engine first and only that engine's voices second; changing engines also
selects its valid default voice, so a stale cross-engine speaker can never be
saved invisibly. Appearance follows the same
expandable pattern with five child pages: **Themes**, **Fonts**, **Window**,
**Dynamic Island**, and **Desktop companion**. Marvi remains the default theme;
Anthropic Dark, Claude Code Dark, Midnight, Forest, and Graphite provide
additional dark treatments. Marvi Mono, Anthropic Sans, Anthropic Serif,
Instrument Sans, Newsreader, and Geist Mono are selectable independently so
changing a palette never silently changes the user's type preference. Runtime,
approval mode, and device health remain under **Preferences**.

Cron jobs is the control surface for Gateway-owned automated jobs. Its compact form
switches between fixed reminder/Cortex actions and agent tasks. Agent tasks expose
the self-contained brief, provider, model, reasoning effort, exact tool
allowlist, and delivery destination; empty inference fields mean Auto and an
empty tool selection means the current full catalogue. Rows show the schedule,
execution mode, route, tools, delivery, latest bounded output/error, and
run/pause/remove actions. Messaging platforms appear only when a delivery
adapter reports them available; the default is visibly `Local (save only)`.

Async page work uses the shared Processing Card. It shows a real percentage
only when the underlying operation reports one; otherwise the scan and moving
bar are explicitly indeterminate. The visual is adapted from the supplied
reference into Marvi's monochrome/blue vocabulary, contains no external brand,
and never advances a fake random counter. Usage adapts the supplied calendar
concept into a local UTC activity matrix with labeled Year, Month, Week, Day,
and rolling 24-hour views. Year and Month use durable daily buckets; the finer
views use durable hourly buckets. Density follows the visible non-zero
distribution, and every cell exposes its exact timestamp and token total.
Below the matrix, the visible range's billable total is compared with a rotating
scale of familiar books using clearly approximate token counts and a short local
quip. The comparison is deterministic, offline, and changes with the selected range.

Icon-only and ambiguous shell controls use the shared accessible tooltip
surface. Tooltips appear on hover and keyboard focus after a short delay, use
the same one-pixel geometry as the shell, and never replace an accessible name.
The title bar, compact navigation rail, and settings close control use one
matching abstract SVG language; platform-symbol text glyphs are not used.

Desktop haptics use `web-haptics` with its documented debug audio-transducer
path enabled. Electron on Windows does not expose the mobile Vibration API, so
disabling that path makes otherwise valid triggers silent. Haptic failures are
non-blocking and never interrupt the action that requested feedback. The title
bar mute control disables this path without disabling the actions themselves.

## Island micro-events

Background room events ride a channel of their own on the assistant state, not
the voice `phase`. A room event therefore cannot overwrite a live voice turn or
a pending confirmation — a live phase and a confirmation both outrank it.

A micro-event expands the seed into a two-column pill for a few seconds and
collapses on its own. It carries no controls, never becomes interactive, and is
announced politely rather than assertively, so it cannot pull focus. The
event label describes only the event; global mode and sensor status stay out of
the Island.

Only meaningful transitions qualify. Ambient sensor churn and bursty detections
are filtered out at the Gateway, and event text is rebuilt from the event
payload so a line always names what actually changed. A backlog that already
existed when Marvi started is never surfaced as a micro-event.

## Vision, Room, and Activity views

Vision and Room follow the smart room information order while
remaining separate Marvi control-center destinations. Both start with a compact
authoritative runtime header and one bounded live workspace before falling back
to flat divided operational sections. Their workspaces use container queries to
stack at the content boundary rather than a fixed window breakpoint.

Room shows mode, light, presence, and phone location beside the existing
Gateway-backed light, brightness, and mode controls. Controls invoke the same
audited tools and local-action policy as voice requests; device authority and
credentials remain in the sidecar. Device and MQTT health follow the live
workspace, then recent notable room events appear newest first. When the sidecar
is unreachable, the view preserves its last known state and labels it stale.
The runtime header shows the four-second auto-refresh cadence and last successful
read. Its Refresh action forces the sidecar to rebuild device connections and
poll immediately, so a power-cycled light can recover without restarting Marvi.

Vision owns presentation of camera state, identity review, and vision-specific
history. The Smart Room sidecar remains the sole camera and inference owner.
The renderer receives structured presence, identity, sleep, activity, gesture,
and freshness facts only; there is no camera-preview RPC or Electron transport.
Face identity names the active InsightFace model and execution provider and
distinguishes loaded from unavailable model state.
Owner enrollment is enabled only while one quality-gated face is available.
Pending face crops remain sidecar-owned review artifacts and appear in a compact
paginated queue with the nearest known identity, an explicit owner choice, and
working single or bulk rejection. Every mutation still travels through the
normal Gateway confirmation and audit boundary.
Review cards preserve the stored crop's native aspect ratio instead of filling
and clipping their preview column. Selecting a review crop opens a window-sized
inspection view whose image keeps its intrinsic dimensions and scales down only
when necessary; the footer reports the source pixel dimensions. Escape, the
close control, and clicking the backdrop dismiss it without losing the current
review page or form state.

Room's light editor follows that desktop's complete control flow: current power and
brightness, on/off, a continuous brightness range, white temperature, custom
RGB and preset swatches, then all eight room modes. RGB is functional device
color rather than a decorative UI palette. Controls stay disabled until the
Gateway has a live confirmed room state, and sliders apply on release.

Activity is the append-only local tool audit, newest first. Each row shows the
tool, the lifecycle event, the time, the active mode, and the exact arguments.
YOLO executions appear identically to confirmed ones — the mode is a column, not
a reason to hide a record. Nothing on this view is sent anywhere.

Cronjobs presents the next scheduled job first and distinguishes active, paused,
and failed jobs. Existing jobs can be reopened in the same editor used to create
them, including schedule, action/brief, model, tools, delivery, and quiet-hours
behavior. Run now is an explicit one-off execution and therefore still runs a
paused job without resuming its timer. The page includes a compact set of local,
editable templates for common reminders, briefings, reviews, and reflection;
choosing a template never creates a job until the user reviews and saves it.

## Capabilities views

The sidebar's fourth group, Capabilities, holds the things Marvi can be
extended to do: Skills, Connectors, MCP, and Plugins. It replaces the old
Accounts settings tab — Skills moved here from Settings, and the connection
lifecycle that used to live at Settings > Accounts is now Capabilities >
Connectors under a new name and a new Gateway contract (`/connectors`, not
`/accounts`).

Connectors renders as a catalog grid, not a list. Card metadata — name,
category, description — ships with the renderer so the grid paints on first
frame; a card's live status (connected, expired, preview, or not connected)
only ever arrives afterward as an overlay from `GET /connectors`, and a
Gateway that has not configured the connector service yet degrades to every
card reading "Not connected" rather than a blocked spinner. Status is carried
by the card's border and tint — connected reuses the app's blue accent, expired
reads in the danger red, preview in amber — with the status word underneath as
the non-color fallback. A badge in the card's corner appears only above one
active connection per service. Clicking a card opens the connect modal, which
opens the provider's hosted authorization page in the system browser and then
polls for the result — connectors have no deep-link callback into the desktop
app — starting at 1.5s and backing off toward a 4s cap over a 5-minute window,
with an immediate re-poll on window focus (the user returning from the browser
is the clearest signal the handoff finished). Marvi never renders the provider
login or receives its credential. A connected card exposes the same
read/write/admin capability ceiling the old Accounts page did, plus disconnect.

Skills and MCP use the same capability-library grammar. A compact four-cell
summary gives the page's scale and health first; search and filters come next;
installed capabilities and discoverable catalog entries remain visibly
separate. The cards are dense operational surfaces rather than promotional
tiles: identity and source at the top, state in text and color, a short purpose,
small metadata tags, and actions in a fixed footer. The grid uses two columns
at control-center widths and one column below 820 px.

Skills presents Installed and every configured source as separate store tabs.
Installed cards expose applicability, usage, source, pinned state, and local
archive controls. Each source tab has its own store masthead, scoped search,
numbered catalog cards, publisher/path metadata, and a review-before-install
action. Archived skills are a compact recoverable shelf, not a second catalog.
Source tabs progressively reveal twelve more matching skills at a time from the
complete Gateway result rather than imposing a fixed store ceiling.

MCP separates the live server fleet and public registry into Installed and
Registry store tabs. Installed cards expose connection state and tool count;
the Registry tab uses a dedicated store masthead and numbered cards exposing
the qualified server name, publisher, and description, then opens the
environment-variable review dialog before installation. This
matches the protocol distinction between a running server and registry
metadata rather than presenting them as equivalent rows. MCP > Registry loads
the public catalog one server page at a time and exposes an
explicit Load more action until the registry reports its final page. Appended
pages are de-duplicated by qualified server name. Capabilities >
Plugins is for third-party/extension plugins and is presently an empty shell —
Settings > Plugins remains the page for Marvi's own bundled services (Smart
Room and others).

## Meetings view and the recording indicator

Context > Meetings is where a meeting is recorded and read back. One control on
the page opens a microphone, and the first time anybody presses it a dialog
shows the recording notice, which has to be accepted once. Marvi can offer to
take notes on a calendar meeting with a video link; the offer carries the same
control and never starts anything itself.

**The indicator is a contract.** While a meeting is being recorded, a red dot
and a running clock sit in the status bar on every page, not only on Meetings.
It is the only red element in the shell and the only animated one, and it is
absent -- not grey, not a placeholder -- whenever nothing is being recorded, so
its presence is the signal. It also reports whether each side is actually being
heard, because recording with a muted microphone looks exactly like recording
until the transcript comes back with one voice in it. Under reduced motion it
stops pulsing and stays red.

A meeting still being transcribed says so rather than showing an empty summary,
which would read as a meeting where nothing was said. A finished one shows the
summary, what was decided, what is owed -- each of which is already a card on
the jobs board -- and the transcript as timed turns, marked You or Them by which
stream carried them. Forgetting a meeting deletes its recordings with it and
says so; there is no bin.

## Workflows view

Capabilities > Workflows is one page for the two halves of "Marvi did something
without me sitting there": the rules that set work off, and the board of what
that work became. They are on one page because the question people arrive with
spans both -- what is running, and why has nothing happened since Tuesday.

**Rules.** One row per automation, with a switch, a plain-English sentence of
what it does ("when a local program calls a URL · if kind is mail · then
`file_write`"), when it last ran and what happened. A rule Marvi proposed is
banded above the list saying it arrived switched off; Marvi cannot turn one on.
A webhook rule shows its `POST /hooks/{id}` path, and its secret only after an
explicit Show. The dry run fires the rule once by hand with an empty event and
reports the result inline, including "nothing matched" when the condition did
not hold -- never silence.

**The board.** One column per state, in the order a job travels through them:
To do, Running, Needs you, Blocked, Done, Failed. **Needs you** and **Blocked**
are the only elements on the page that carry the accent colour, and only while
they hold cards: they are the two states that want something from the person,
and a board where everything is coloured says nothing. A blocked card says why
in words ("waiting on an answer", "the Gateway restarted while it ran"), never
by field name. A card opens a drawer with every attempt, comment and
transition; a comment on a live card is a steer that reaches the running
sub-agent, and the drawer says so rather than leaving it to be discovered.

The board does not repaint on a timer. It holds `GET /jobs?after=<revision>`
open and repaints when the Gateway says something changed; the only interval in
the page is a three-second back-off for a Gateway that is not answering.

## Chat composer commands

A `/` at the **start** of the draft opens the command list; a slash anywhere
else is a slash ("and/or", a path, a date). Arrow keys and Enter choose;
`data-highlighted` means the pointer and the keys highlight the same row. The
list stays open while the argument is typed, because `/goal buy milk before six`
is one command and a list that vanished at the space would leave no way to run
it.

A command is only here if typing English cannot already do it. `/compress`
folds what has scrolled out of the window into the conversation's summary,
`/goal` puts the line on the jobs board, `/new` starts a conversation. Each
clears the draft itself and says what happened in one line above the field --
a command that leaves `/compress` sitting in the box looks like something still
to send.

## Memory view

Memory shows what is stored, how much, and where each entry came from. An entry
that originated outside the machine is labelled untrusted rather than shown as
an ordinary fact. Deleting everything is a two-step action, never a single
click, and export returns the user's own data verbatim.

## About view

About uses the app icon, not the repository banner. It contains:

- product name and product version;
- Git commit, build time, architecture, and update channel;
- Marvi Gateway and LiveKit versions;
- selected STT/TTS model and revision;
- update channel, check, download/handoff, and last-result controls;
- diagnostics export action.

The sidebar and status bar remain visible in About.

## Settings behavior

Settings include:

- separate Speech recognition (STT), Voice synthesis (TTS), and Wake word pages;
- an Appearance page for the control center, Island, and desktop companion;
- startup and Island placement;
- microphone, camera, wake word, presence, and gesture controls;
- a separate wake-word crash-restart switch, defaulting on, plus an off action
  that stops the currently running listener as well as its next-login start;
- voice models and residency profile;
- OpenCode Go key/model selection;
- Marvi's own bundled plugins (e.g. Smart Room) — third-party plugins live at
  Capabilities > Plugins instead;
- Smart Room endpoint;
- memory policy;
- Confirm/YOLO mode;
- update channel and update checks;
- privacy and audit retention.

Enabling YOLO requires an explicit settings action and immediately updates the
status bar and tray. It does not keep the idle Island expanded. The product
does not add per-action confirmations while YOLO is active.
