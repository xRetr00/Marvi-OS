# /// script
# requires-python = ">=3.12"
# dependencies = ["cmake==4.5.1"]
# ///
"""Stage the pinned, local Metal recognizer for development and packaging."""

import hashlib
import platform
import shutil
import subprocess
import tempfile
from pathlib import Path

VERSION = "1.8.3"
SOURCE = "870ba21409cdf66697dc4db15ebdb13bc67037d76c7cc63756c81471d8f1731a"
MODEL = "60ed5bc3dd14eea856493d334349b405782ddcaf0028d4b5df4088345fba2efe"
LICENSE = "b5d65a59060e68c4ff940e1eddfa6f94b2d68fdf58ed7f4dd57721c997e35e9d"
OUT = Path(__file__).resolve().parents[1] / "services/gateway/dist/mac-voice"


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def download(url: str, dest: Path, expected: str) -> None:
    if dest.exists() and digest(dest) == expected:
        return
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        target = Path(tmp) / "download"
        subprocess.run(["curl", "-fsSL", "--retry", "3", url, "-o", target], check=True)
        if digest(target) != expected:
            raise RuntimeError(f"Checksum mismatch for {dest.name}")
        target.replace(dest)


def build_echo() -> None:
    source = "8c777343e4a6399569c72abc38a95b24db56882c83dbdb6c6424a5f4aeb54d3d"
    lib = OUT / "libspeexdsp.1.dylib"
    stamp = OUT / "echo.txt"
    if lib.exists() and stamp.exists() and stamp.read_text() == source + digest(lib):
        return
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "speexdsp.tar.gz"
        download("https://downloads.xiph.org/releases/speex/speexdsp-1.2.1.tar.gz", archive, source)
        subprocess.run(["tar", "xzf", archive, "-C", tmp], check=True)
        src = Path(tmp) / "speexdsp-1.2.1"
        subprocess.run(["./configure", "--disable-examples", "--disable-static",
                        "--disable-dependency-tracking"], cwd=src, check=True)
        subprocess.run(["make", "-C", "libspeexdsp", "-j6"], cwd=src, check=True)
        shutil.copy(src / "COPYING", OUT / "LICENSE-speexdsp")
        shutil.copy(src / "libspeexdsp/.libs" / lib.name, lib)
        stamp.write_text(source + digest(lib))


def build() -> None:
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise RuntimeError("The native voice preview requires Apple Silicon")
    OUT.mkdir(parents=True, exist_ok=True)
    helper = OUT / "marvi-mic"
    swift = Path(__file__).resolve().parents[1] / "apps/desktop/native/MacVoice.swift"
    info = swift.with_name("VoiceInfo.plist")
    if not helper.exists() or max(swift.stat().st_mtime_ns, info.stat().st_mtime_ns) > helper.stat().st_mtime_ns:
        subprocess.run([
            "xcrun", "swiftc", "-O", "-target", "arm64-apple-macos13.0",
            "-Xlinker", "-sectcreate", "-Xlinker", "__TEXT",
            "-Xlinker", "__info_plist", "-Xlinker", str(info),
            str(swift), "-o", str(helper),
        ], check=True)
    build_echo()
    download(
        "https://huggingface.co/ggerganov/whisper.cpp/resolve/"
        "5359861c739e955e79d9a303bcbc70fb988958b1/ggml-base.bin",
        OUT / "ggml-base.bin", MODEL,
    )
    download(
        "https://raw.githubusercontent.com/openai/whisper/v20250625/LICENSE",
        OUT / "LICENSE-whisper", LICENSE,
    )
    cli = OUT / "whisper-cli"
    stamp = OUT / "build.txt"
    if cli.exists() and stamp.exists() and stamp.read_text() == SOURCE + digest(cli):
        return
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "source.tar.gz"
        download(
            f"https://codeload.github.com/ggml-org/whisper.cpp/tar.gz/refs/tags/v{VERSION}",
            archive, SOURCE,
        )
        subprocess.run(["tar", "xzf", archive, "-C", tmp], check=True)
        src = Path(tmp) / f"whisper.cpp-{VERSION}"
        output = Path(tmp) / "build"
        subprocess.run([
            "cmake", "-S", src, "-B", output, "-DBUILD_SHARED_LIBS=OFF",
            "-DGGML_METAL=ON", "-DGGML_METAL_EMBED_LIBRARY=ON", "-DGGML_NATIVE=OFF",
            "-DWHISPER_BUILD_TESTS=OFF", "-DCMAKE_BUILD_TYPE=Release",
        ], check=True)
        subprocess.run(["cmake", "--build", output, "--target", "whisper-cli", "-j", "6"], check=True)
        shutil.copy(src / "LICENSE", OUT / "LICENSE-whisper.cpp")
        shutil.copy(output / "bin/whisper-cli", cli)
        stamp.write_text(SOURCE + digest(cli))


if __name__ == "__main__":
    build()
