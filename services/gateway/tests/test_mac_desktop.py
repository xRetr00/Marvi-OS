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
        assert command == [mac_voice.SAY, "-v", "José (Enhanced)"]
        child = popen([sys.executable, "-c", "import time; time.sleep(10)"], **kwargs)
        running.set()
        return child

    monkeypatch.setattr(mac_voice.subprocess, "Popen", substitute)
    speech = mac_voice.MacSpeech()
    with ThreadPoolExecutor() as pool:
        outcome = pool.submit(speech.speak, "This should be interrupted.", voice="José (Enhanced)")
        assert running.wait(3)
        assert speech.stop()
        assert outcome.result(timeout=3) == {"cancelled": True}
        assert not speech.stop()


def test_mac_hands_free(tmp_path):
    """Reuse one worker across idle audio, wake phrase and follow-up speech."""
    import base64
    import wave

    import pytest

    from marvi_gateway.mac_voice import SAY, available

    if sys.platform != "darwin" or not available():
        pytest.skip("requires macOS and npm run setup:mac")
    with gateway() as client:
        url = "/chat/dictation"
        session = client.post(url, json={"hands_free": True}).json()["id"]
        path = f"{url}/{session}"

        def feed(audio):
            events = []
            for offset in range(0, len(audio), 2730):
                pcm = base64.b64encode(audio[offset:offset + 2730]).decode()
                response = client.post(f"{path}/audio", json={"pcm16": pcm}, timeout=30)
                assert response.is_success
                event = response.json()
                if event["kind"] != "partial":
                    events.append(event)
            return events

        assert feed(bytes(32000)) == []
        for i, phrase in enumerate(["Hey Marvi", "What is the capital of France?"]):
            clip = tmp_path / f"{i}.wav"
            subprocess.run(
                [SAY, "-v", "Samantha", "-r", "155", "-o", clip, "--data-format=LEI16@16000", phrase],
                check=True,
            )
            with wave.open(str(clip)) as wav:
                events = feed(wav.readframes(wav.getnframes()) + bytes(48000))
            assert [event["kind"] for event in events] == ["speech", "utterance"]
            assert ("hey marv" if i == 0 else "capital of france") in events[-1]["text"].lower()
        assert client.delete(path).json()["cancelled"]
        assert client.post(path + "/audio", json={"pcm16": "AAAAAA=="}).status_code == 400


def test_mac_echo_and_interruption():
    """Measure a deterministic synthetic room. No microphone or speakers required."""
    import base64
    import io
    import wave

    import pytest

    from marvi_gateway.mac_voice import ASSETS, EchoCanceller, HandsFree

    if sys.platform != "darwin" or not (ASSETS / "libspeexdsp.1.dylib").exists():
        pytest.skip("requires the Apple Silicon voice build")
    import numpy as np

    with gateway() as client:
        def render(text):
            res = client.post("/speech/render", json={"text": text})
            assert res.status_code == 200 and res.headers["cache-control"] == "no-store"
            with wave.open(io.BytesIO(res.content)) as wav:
                assert wav.getframerate() == 16000 and wav.getnchannels() == 1
                return np.frombuffer(wav.readframes(wav.getnframes()), "<i2").astype(float)

        far = render("The capital of France is Paris. Can I help you with anything else today?")
        near = render("What is the capital of France?")
        session = client.post("/chat/dictation", json={"hands_free": True}).json()["id"]
        path = f"/chat/dictation/{session}"
        data = {"pcm16": base64.b64encode(bytes(640)).decode(), "reference": "AAAAAA=="}
        assert client.post(path + "/audio", json=data).status_code == 400
        data["reference"] = data["pcm16"]
        assert client.post(path + "/audio", json=data).json()["kind"] == "partial"
        client.delete(path)

    def room(ref, first=1280):
        mic = np.random.default_rng(555).normal(0, 10, len(ref))
        for delay, gain in [(first, 0.4), (first + 340, 0.11), (first + 960, 0.05)]:
            mic[delay:] += ref[:-delay] * gain
        return mic

    def frames(mic, ref):
        for index in range(0, len(ref) - 319, 320):
            yield tuple(s[index:index + 320].astype("<i2").tobytes() for s in (mic, ref))

    ref = np.concatenate([far, np.zeros(24000)])
    for delay_ms in (20, 80, 160, 220, 250):
        delayed = room(ref, delay_ms * 16)
        echo = EchoCanceller()
        out = b"".join(echo.process(m, r) for m, r in frames(delayed, ref))
        filtered = np.frombuffer(out, "<i2").astype(float)
        reduction = 10 * np.log10(np.sum(delayed ** 2) / max(1, filtered @ filtered))
        assert reduction > 15, (delay_ms, reduction)
        worker = HandsFree()
        assert all(
            worker.feed(m, r)["kind"] == "partial" for m, r in frames(delayed, ref)
        ), delay_ms

    # The user starts 500 ms into the reply. Playback stops 400 ms later.
    ref[14400:] = 0
    mic = room(ref)
    mic[8000:8000 + len(near)] += near
    worker = HandsFree()
    events = [worker.feed(m, r) for m, r in frames(mic, ref)]
    signals = [(i, e) for i, e in enumerate(events) if e["kind"] != "partial"]
    assert [event["kind"] for _, event in signals] == ["speech", "utterance"]
    assert 25 <= signals[0][0] < 45
    assert "capital" in signals[1][1]["text"].lower()


def test_mac_standby_soak():
    """Exercise two hours of 80 ms input packets without a physical recording."""
    import pytest

    from marvi_gateway.mac_voice import ASSETS, HandsFree

    if sys.platform != "darwin" or not (ASSETS / "libspeexdsp.1.dylib").exists():
        pytest.skip("requires the Apple Silicon voice build")
    import numpy as np

    worker = HandsFree()
    rng = np.random.default_rng(234)
    for minute in range(120):
        for _ in range(750):
            packet = rng.normal(0, 9, 1280).astype("<i2").tobytes()
            assert worker.feed(packet)["kind"] == "partial", minute
        assert not worker.active
        assert len(worker.pending) == len(worker.reference) == 0
        assert len(worker.audio) <= 15 * worker.FRAME
