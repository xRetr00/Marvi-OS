"""Apple Silicon dictation worker and interruptible macOS system speech."""

import base64
import ctypes
import io
import json
import re
import select
import subprocess
import sys
import tempfile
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


class EchoCanceller:
    """One SpeexDSP filter per microphone session, 20 ms frames, 320 ms tail."""

    FRAME = RATE // 50

    def __init__(self):
        from ctypes import CDLL, c_int, c_void_p, byref

        lib = self.lib = CDLL(str(ASSETS / "libspeexdsp.1.dylib"))
        lib.speex_echo_state_init.argtypes = [c_int, c_int]
        lib.speex_echo_state_init.restype = c_void_p
        lib.speex_echo_ctl.argtypes = [c_void_p, c_int, c_void_p]
        lib.speex_echo_cancellation.argtypes = [c_void_p] * 4
        lib.speex_echo_cancellation.restype = None
        lib.speex_echo_state_destroy.argtypes = [c_void_p]
        lib.speex_echo_state_destroy.restype = None
        lib.speex_preprocess_state_init.argtypes = [c_int, c_int]
        lib.speex_preprocess_state_init.restype = c_void_p
        lib.speex_preprocess_ctl.argtypes = [c_void_p, c_int, c_void_p]
        lib.speex_preprocess_run.argtypes = [c_void_p, c_void_p]
        lib.speex_preprocess_state_destroy.argtypes = [c_void_p]
        lib.speex_preprocess_state_destroy.restype = None
        self.echo = lib.speex_echo_state_init(self.FRAME, self.FRAME * 16)
        self.pre = lib.speex_preprocess_state_init(self.FRAME, RATE)
        if not self.echo or not self.pre:
            raise MemoryError("Could not initialize SpeexDSP")
        # SPEEX_ECHO_SET_SAMPLING_RATE and SPEEX_PREPROCESS_SET_ECHO_STATE.
        if (lib.speex_echo_ctl(self.echo, 24, byref(c_int(RATE))) or
                lib.speex_preprocess_ctl(self.pre, 24, self.echo)):
            raise RuntimeError("Could not configure SpeexDSP")
        # Preserve near-end speech during double talk.
        lib.speex_preprocess_ctl(self.pre, 22, byref(c_int(-6)))
        lib.speex_preprocess_ctl(self.pre, 20, byref(c_int(-24)))
        import numpy as np
        self.history = np.zeros(self.FRAME * 17, dtype=np.float64)
        self.echo_frame = False
        self.playback_recent = False
        self.out = ctypes.create_string_buffer(self.FRAME * 2)

    def process(self, mic: bytes, reference: bytes) -> bytes:
        if len(mic) != self.FRAME * 2 or len(reference) != len(mic):
            raise ValueError("Invalid echo frame")
        self.lib.speex_echo_cancellation(self.echo, mic, reference, self.out)
        self.lib.speex_preprocess_run(self.pre, self.out)
        # During adaptation, keep a delayed copy of playback from opening
        # VAD. Speex preprocessing delays the signal by one frame.
        import numpy as np

        self.history[:-self.FRAME] = self.history[self.FRAME:]
        self.history[-self.FRAME:] = np.frombuffer(reference, dtype="<i2")
        previous = self.echo_frame
        self.playback_recent = bool(self.history.any())
        self.echo_frame = self.playback_recent and self.matches_playback(mic)
        if previous:
            return bytes(len(mic))
        return self.out.raw

    def matches_playback(self, mic: bytes) -> bool:
        import numpy as np

        near = np.frombuffer(mic, dtype="<i2").astype(np.float64)
        # Normalized correlation over the filter tail. A nearby talker
        # changes the waveform, leaving Speex to separate the two signals.
        power = near @ near
        if not power:
            return False
        sums = np.cumsum(np.square(self.history))
        energy = sums[self.FRAME - 1:].copy()
        energy[1:] -= sums[:-self.FRAME]
        correlation = np.correlate(self.history, near, "valid")
        return bool(np.any(correlation ** 2 > 0.78 ** 2 * power * energy))

    def __del__(self):
        if getattr(self, "pre", None):
            self.lib.speex_preprocess_state_destroy(self.pre)
        if getattr(self, "echo", None):
            self.lib.speex_echo_state_destroy(self.echo)


class HandsFree:
    """Frame WebRTC VAD input independently of the browser's capture rate."""

    FRAME = 640  # 20 ms of 16 kHz PCM16

    def __init__(self):
        import webrtcvad

        self.vad = webrtcvad.Vad(2)
        self.echo = EchoCanceller()
        self.reference = bytearray()
        self.pending = bytearray()
        self.audio = bytearray()
        self.active = False
        self.onset_frames_left = 0
        self.voiced = self.quiet = 0

    def feed(self, pcm: bytes, reference: bytes = b"") -> dict:
        if reference and len(reference) != len(pcm):
            raise ValueError("Unpaired audio")
        self.reference.extend(reference or bytes(len(pcm)))
        self.pending.extend(pcm)
        event = {"ok": True, "kind": "partial", "text": ""}
        while len(self.pending) >= self.FRAME:
            frame = bytes(self.pending[:self.FRAME])
            del self.pending[:self.FRAME]
            frame = self.echo.process(frame, bytes(self.reference[:self.FRAME]))
            del self.reference[:self.FRAME]
            if self.vad.is_speech(frame, RATE):
                self.voiced += 1
                self.quiet = 0
                if not self.active and self.echo.playback_recent:
                    # VAD hangover can turn faint residual echo into a full
                    # onset. Require one frame above -48 dBFS during playback.
                    # Keep the pre-roll intact and never gate ongoing speech.
                    import numpy as np

                    samples = np.frombuffer(frame, dtype="<i2").astype(np.float32)
                    if samples @ samples >= len(samples) * 128 ** 2:
                        self.onset_frames_left = 9
            else:
                self.quiet += 1
                if self.quiet >= 3:
                    self.voiced = self.onset_frames_left = 0
            self.audio.extend(frame)
            if not self.active:
                del self.audio[:-15 * self.FRAME]  # 300 ms pre-roll
                if self.voiced >= 9 and (not self.echo.playback_recent or self.onset_frames_left):
                    self.active = True
                    self.onset_frames_left = 0
                    event["kind"] = "speech"
                self.onset_frames_left = max(0, self.onset_frames_left - 1)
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
            if re.fullmatch(r"\[.*?\]|\(.*?\)", text, re.S):
                text = ""
            return {"ok": True, "kind": "utterance", "text": text}
        return event


def worker() -> None:
    """Match the existing DictationManager protocol. PCM never goes to disk."""
    try:
        hands_free = HandsFree() if "--hands-free" in sys.argv[3:] else None
    except (ImportError, OSError, RuntimeError):
        print(json.dumps({"ok": False, "error": "Reinstall Mac voice with npm run setup:mac."}), flush=True)
        return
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
                ref = base64.b64decode(message.get("reference", ""), validate=True)
                print(json.dumps(hands_free.feed(pcm, ref)), flush=True)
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

    def render(self, text: str, voice: str = "") -> bytes:
        # A private file is required for say to finalize the WAV header.
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "reply.wav"
            result = self.speak(text, output, voice)
            if result.get("cancelled") or result.get("error"):
                return b""
            return output.read_bytes()

    def speak(self, text: str, output: Path | None = None, voice: str = "") -> dict:
        # Strip embedded Apple speech directives, including pauses and rate changes.
        plain = re.sub(r"\[\[.*?\]\]", " ", text, flags=re.S).replace("[[", " ")
        started = time.monotonic()
        with self.lock:
            self._stop()
            args = [SAY, "-v", voice] if voice else [SAY]
            if output:
                args.extend(["-o", output, "--data-format=LEI16@16000"])
            child = subprocess.Popen(
                args, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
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
