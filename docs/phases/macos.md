# macOS desktop preview

## Run from source

Use a standard Node 24 installation with npm 11. From the repository root
run `npm ci`, then `npm run dev`. Exit from the menu bar before testing.

## Package and check

Run `npm run build:mac` on a Mac. It type-checks both sides of the Electron
bridge and builds for the Node process architecture. The build stages outside
the checkout because synced folders may attach Finder metadata during signing.
It verifies the ad hoc signature and produces
`apps/desktop/dist/Marvi-OS-mac-arm64.zip` on Apple Silicon.
Extract the archive in a local folder and open Marvi OS. This local preview
uses ad hoc signing without hardened runtime, Developer ID or notarization.

Run `npm run test:mac` after the build. This runs Electron against the compiled
files using an isolated profile. It checks both windows, offline IPC, hide and
restore, disabled pet and browser state, and absence of the Gateway token.
Run `npm test` for the desktop regression suite.

## Scope

The control center, menu bar and Dynamic Island run with offline status.
Service-backed controls may appear but cannot start chat, voice, vision,
browser automation or other Gateway actions. The preview ignores Gateway
overrides. Windows wake, location, pet and update helpers are unavailable.
Local state defaults to `~/Library/Application Support/Marvi-OS` and respects
`MARVI_HOME`. Electron manages its own profile separately.

## Acceptance evidence

On Apple Silicon with macOS 27.2.1, Node 24.14.0 and Electron 43.4.1,
both windows rendered and reported offline. Closing and reactivating the main
window passed. All 627 desktop tests passed across 102 files. Intel Mac
and Windows builds were not exercised in this pass.
