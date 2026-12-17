# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["mlx-lm==0.32.2"]
# ///
"""Opt-in Apple Silicon Chat preview with a separate, local-only profile."""

import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

from huggingface_hub import snapshot_download

MODEL = "mlx-community/Qwen2.5-1.5B-Instruct-4bit"
REVISION = "8b403126fc14f14cfc99bb4cfa72ecbc129ea677"
ROOT = Path(__file__).resolve().parents[1]


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def interrupted(*_):
    raise KeyboardInterrupt


def main():
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    parser = argparse.ArgumentParser()
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--smoke", action="store_true")
    options.add_argument("--app", type=Path, help="Built Marvi OS.app to open")
    args = parser.parse_args()
    smoke = args.smoke
    desktop = ROOT / "node_modules/electron/dist/Electron.app/Contents/MacOS/Electron"
    target = ROOT / ("scripts/smoke-macos.cjs" if smoke else "apps/desktop")
    command = [desktop, target]
    if args.app:
        command = [args.app / "Contents/MacOS/Marvi OS"]
        if not command[0].is_file():
            sys.exit("Marvi OS.app is missing.")
    elif not desktop.is_file() or not (ROOT / "apps/desktop/out/main/index.js").exists():
        sys.exit("Run npm ci, npm run setup:mac and npm run build:mac first.")

    print("Preparing local Chat…", flush=True)
    try:
        model = snapshot_download(MODEL, revision=REVISION, local_files_only=True)
    except FileNotFoundError:
        model = snapshot_download(MODEL, revision=REVISION)
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    url = f"http://127.0.0.1:{port}/v1"
    server = subprocess.Popen(
        [sys.executable, "-m", "mlx_lm.server", "--model", model, "--host", "127.0.0.1",
         "--port", str(port), "--allowed-origins", "", "--log-level", "ERROR"],
        env={**os.environ, "HF_HUB_OFFLINE": "1"},
    )
    try:
        opener = build_opener(ProxyHandler({}))
        for _ in range(180):
            if server.poll() is not None:
                sys.exit("The local model server exited during startup.")
            try:
                with opener.open(url + "/models", timeout=1) as response:
                    if any(row["id"] == model for row in json.load(response)["data"]):
                        break
            except OSError:
                pass
            time.sleep(0.5)
        else:
            sys.exit("The local model did not become ready.")

        home = Path.home() / "Library/Application Support/Marvi-OS/LocalChat"
        env = {
            **os.environ, "MARVI_HOME": str(home), "MARVI_LOCAL_ONLY": "true",
            "MARVI_PROVIDER": "llamacpp", "MARVI_LLAMACPP_ENABLED": "true",
            "MARVI_LOCAL_OPENAI_MODEL": model, "MARVI_LOCAL_OPENAI_URL": url,
        }
        if smoke:
            env["MARVI_TEST_LOCAL_CHAT"] = "1"
        print("Open Voice or Chat in Marvi. Quit Marvi to stop the model.", flush=True)
        app = subprocess.Popen([*command, f"--user-data-dir={home / 'profile'}"], env=env)
        try:
            while app.poll() is None:
                if server.poll() is not None:
                    sys.exit("The local model stopped unexpectedly.")
                time.sleep(0.4)
            return app.returncode
        finally:
            stop(app)
    finally:
        stop(server)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
