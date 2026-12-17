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


def test_mac_voice_round_trip(tmp_path):
    """The real system voice writes a WAV. Feed that into the real dictation worker."""
    import base64
    import wave

    import pytest

    from marvi_gateway.mac_voice import SAY, available

    if sys.platform != "darwin" or not available():
        pytest.skip("requires macOS and npm run voice:mac")
    audio = tmp_path / "speech.wav"
    subprocess.run(
        [SAY, "-v", "Samantha", "-r", "155", "-o", audio, "--data-format=LEI16@16000"],
        input=b"What is the capital of France?",
        check=True,
    )
    with gateway() as client:
        assert client.get("/runtime").json()["components"]["mac_voice"]["state"] == "ready"
        url = "/chat/dictation"
        session = client.post(url, json={"language": "en-US"}).json()["id"]
        with wave.open(str(audio), "rb") as wav:
            while chunk := wav.readframes(1600):
                sent = client.post(
                    f"{url}/{session}/audio", json={"pcm16": base64.b64encode(chunk).decode()}
                )
                assert sent.status_code == 200
        result = client.post(f"{url}/{session}/stop", timeout=30).json()
        assert "capital of france" in result["text"].lower()
        assert client.post(f"{url}/{session}/stop").status_code == 400
        assert client.post("/speech/stop").json() == {"stopped": False}
        assert client.post("/speech/read-aloud", json={"text": ""}).status_code == 422
        session = client.post(url, json={}).json()["id"]
        assert client.post(f"{url}/{session}/audio", json={"pcm16": "!"}).status_code == 400
        assert client.delete(f"{url}/{session}").json()["cancelled"]
        assert client.post(f"{url}/{session}/stop").status_code == 400
        session = client.post(url, json={}).json()["id"]
        silence = base64.b64encode(bytes(32000)).decode()
        assert client.post(f"{url}/{session}/audio", json={"pcm16": silence}).is_success
        assert client.post(f"{url}/{session}/stop").json()["text"] == ""


def test_mac_speech_interrupt(monkeypatch):
    """Exercise cancellation against a live child without playing sound."""
    import threading
    from concurrent.futures import ThreadPoolExecutor

    from marvi_gateway import mac_voice

    popen = subprocess.Popen
    running = threading.Event()

    def substitute(command, **kwargs):
        assert command == [mac_voice.SAY]
        child = popen([sys.executable, "-c", "import time; time.sleep(10)"], **kwargs)
        running.set()
        return child

    monkeypatch.setattr(mac_voice.subprocess, "Popen", substitute)
    speech = mac_voice.MacSpeech()
    with ThreadPoolExecutor() as pool:
        outcome = pool.submit(speech.speak, "This should be interrupted.")
        assert running.wait(3)
        assert speech.stop()
        assert outcome.result(timeout=3) == {"cancelled": True}
        assert not speech.stop()
