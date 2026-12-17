"""Exercise the actual private desktop process and durable Chat store."""

import os
import secrets
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

import httpx


@contextmanager
def gateway():
    token = secrets.token_hex(32)
    env = {
        **os.environ,
        "MARVI_PARENT_PID": str(os.getpid()),
        "MARVI_LOCAL_TOKEN": token,
        "MARVI_LAUNCH_ID": "",
        "MARVI_LOCAL_ONLY": "true",
    }
    with subprocess.Popen(
        [sys.executable, "-B", "-s", "-m", "marvi_gateway.mac_desktop"],
        cwd=Path(__file__).resolve().parents[1] / "src",
        env=env,
        stdout=subprocess.PIPE,
        text=True,
    ) as process:
        try:
            assert process.stdout
            line = process.stdout.readline()
            assert line.startswith("MARVI_PORT="), line
            port = int(line.split("=")[1])
            with httpx.Client(
                base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=10
            ) as client:
                assert client.get("/chat").status_code == 403
                client.headers["x-marvi-local"] = token
                yield client
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()


def test_private_chat_gateway():
    with gateway() as client:
        assert client.get("/health").json()["components"]["gateway"]["state"] == "ready"
        assert client.get("/runtime").json()["components"]["voice"]["state"] == "offline"
        assert client.get("/chat", headers={"sec-fetch-site": "cross-site"}).status_code == 403
        assert client.get("/chat", headers={"x-marvi-local": "bad"}).status_code == 403
        assert client.get("/providers").status_code == 200
        assert client.get("/models").status_code == 200
        assert client.get("/agents").status_code == 404
        thread = client.post("/chat/threads", json={"title": "Mac test"}).json()
        assert thread["id"]
        assert not (Path(os.environ["MARVI_HOME"]) / "state/local-token").exists()
    with gateway() as client:
        assert thread["id"] in {t["id"] for t in client.get("/chat/threads").json()["threads"]}
