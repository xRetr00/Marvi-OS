"""Apple Silicon dictation worker and interruptible macOS system speech."""

import base64
import io
import json
import re
import select
import subprocess
import sys
import threading
import time
import wave
from array import array
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[2] / "dist" / "mac-voice"
CLI = ASSETS / "whisper-cli"
MODEL = ASSETS / "ggml-base.bin"
SAY = Path("/usr/bin/say")
RATE = 16_000
MAX_BYTES = 2 * RATE * 32  # 30 second capture plus the last device buffer


def available() -> bool:
    return CLI.is_file() and MODEL.is_file() and SAY.is_file()


def transcribe(pcm: bytes, *, hands_free: bool = False) -> str:
    # Whisper sometimes invents words on silence. Reject empty input locally.
    if len(pcm) < RATE // 2 or max(map(abs, array("h", pcm))) < 100:
        return ""
    audio = io.BytesIO()
    with wave.open(audio, "wb") as wav:
        wav.setparams((1, 2, RATE, 0, "NONE", ""))
        wav.writeframes(pcm)
    # The short name alone is often decoded as "Marvin". Supply vocabulary
    # context without relaxing the wake check to accept a different name.
    context = ["--prompt", "Marvi."] if hands_free else []
    result = subprocess.run(
        [CLI, *context, "-m", MODEL, "-l", "auto", "-nt", "-np", "-otxt", "-of", "-", "-f", "-"],
        input=audio.getvalue(),
        capture_output=True,
        check=True,
        timeout=24,
    )
    return " ".join(result.stdout.decode().split())


class HandsFree:
    """Frame WebRTC VAD input independently of the browser's capture rate."""

    FRAME = 640  # 20 ms of 16 kHz PCM16

    def __init__(self):
        import webrtcvad

        self.vad = webrtcvad.Vad(2)
        self.pending = bytearray()
        self.audio = bytearray()
        self.active = False
        self.voiced = self.quiet = 0

    def feed(self, pcm: bytes) -> dict:
        self.pending.extend(pcm)
        event = {"ok": True, "kind": "partial", "text": ""}
        while len(self.pending) >= self.FRAME:
            frame = bytes(self.pending[:self.FRAME])
            del self.pending[:self.FRAME]
            if self.vad.is_speech(frame, RATE):
                self.voiced += 1
                self.quiet = 0
            else:
                self.quiet += 1
                if self.quiet >= 3:
                    self.voiced = 0
            self.audio.extend(frame)
            if not self.active:
                del self.audio[:-15 * self.FRAME]  # 300 ms pre-roll
                if self.voiced >= 9:
                    self.active = True
                    event["kind"] = "speech"
                continue
            if self.quiet < 35 and len(self.audio) < 30 * RATE * 2:
                continue
            # Discard overlong turns instead of sending a truncated command.
            limited = self.quiet < 35
            clip = bytes(self.audio[:-25 * self.FRAME])
            self.audio.clear()
            self.active = False
            self.voiced = self.quiet = 0
            if limited:
                return {"ok": False, "error": "Recording limit reached."}
            text = transcribe(clip, hands_free=True)
            return {"ok": True, "kind": "utterance", "text": text}
        return event


def worker() -> None:
    """Match the existing DictationManager protocol. PCM never goes to disk."""
    hands_free = HandsFree() if "--hands-free" in sys.argv[3:] else None
    audio = bytearray()
    print('{"ok":true,"kind":"ready"}', flush=True)
    while select.select([sys.stdin], [], [], 45)[0]:
        line = sys.stdin.readline()
        if not line:
            return
        message = json.loads(line)
        if message["op"] == "flush":
            try:
                text = transcribe(bytes(audio))
            except (OSError, subprocess.SubprocessError):
                print('{"ok":false,"error":"Whisper could not transcribe this recording."}', flush=True)
            else:
                print(json.dumps({"ok": True, "kind": "final", "text": text}), flush=True)
            return
        pcm = base64.b64decode(message["pcm16"], validate=True)
        if hands_free:
            try:
                print(json.dumps(hands_free.feed(pcm)), flush=True)
            except (OSError, subprocess.SubprocessError):
                print('{"ok":false,"error":"Whisper failed."}', flush=True)
                return
            continue
        audio.extend(pcm)
        if len(audio) > MAX_BYTES:
            print('{"ok":false,"error":"Recording limit reached."}', flush=True)
            return
        print('{"ok":true,"kind":"partial","text":""}', flush=True)


class MacSpeech:
    """Feed text over stdin so neither shell options nor process listings carry it."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.child: subprocess.Popen | None = None

    def _stop(self) -> bool:
        child, self.child = self.child, None
        if child is None or child.poll() is not None:
            return False
        child.terminate()
        return True

    def stop(self) -> bool:
        with self.lock:
            return self._stop()

    def speak(self, text: str) -> dict:
        # Strip embedded Apple speech directives, including pauses and rate changes.
        plain = re.sub(r"\[\[.*?\]\]", " ", text, flags=re.S).replace("[[", " ")
        started = time.monotonic()
        with self.lock:
            self._stop()
            child = subprocess.Popen(
                [SAY], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            self.child = child
        try:
            child.communicate(" ".join(plain.split()).encode(), timeout=285)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
        with self.lock:
            if self.child is not child:
                return {"cancelled": True}
            self.child = None
        if child.returncode:
            return {"error": "macOS could not play speech. Check the system voice and audio output."}
        return {"played": True, "seconds": time.monotonic() - started}


if __name__ == "__main__":
    worker()
