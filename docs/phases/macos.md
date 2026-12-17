# macOS Chat preview

## Run from a checkout

On Apple Silicon, use Node 24, npm 11 and uv. From the repository root run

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
weights stay outside the archive. This preview has no hardened runtime,
Developer ID signature or notarization.

- `npm run test:mac` checks the compiled windows, private Gateway, thread
  creation and hide/restore using an isolated profile.
- `npm run chat:mac -- --smoke` also enters a question in the Chat composer,
  checks the streamed answer against stored history and verifies it appears
  on the page. Quit other preview instances first.
- `npm test` runs desktop regression tests. From services/gateway, run
  `PYTHONPATH=src .venv/bin/python -m pytest tests/test_mac_desktop.py`
  to check authentication, route restrictions and persistence across restarts.

On macOS 27.2.1 arm64 with Electron 43.4.1 and Python 3.12.16, 627 desktop
and 253 focused Gateway tests passed. The real MLX model answered the capital
of France question with Paris. The extracted archive passed strict signature
verification and started its own Python child and two renderers.

The overall runtime reports degraded because voice, vision, room and accounts
are offline. Browser automation, agent tools, desktop pet, wake word and the
Windows updater remain unavailable. Some shared screens still show Windows
controls. Intel, Windows and cloud provider calls were not tested in this pass.
