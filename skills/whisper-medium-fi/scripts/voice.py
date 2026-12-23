#!/usr/bin/env python3
"""Local Whisper Medium and Finnish speech for MiniSamantha. Only prepare can download weights."""
import argparse
import hashlib
import re
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import name_review

CACHE = Path.home() / ".cache/whisper"
MAX_BYTES = 12 * 1024 * 1024
MAX_SECONDS = 300
RATE = 16000
FORMATS = "wav,aiff,ogg,mp3,flac,mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,aac,amr"


def weights(model):
    import whisper
    if model not in ("medium", "turbo"):
        raise ValueError("Unknown model")
    _, digest, filename = whisper._MODELS[model].rsplit("/", 2)
    path = CACHE / filename
    if path.is_symlink() or not path.is_file():
        raise ValueError("Prepare weights first")
    with path.open("rb") as stream:
        checksum = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
        if checksum.hexdigest() != digest:
            raise ValueError("Bad model checksum")
    return path


def prepare(model):
    import whisper
    whisper.load_model(model, device="cpu", download_root=str(CACHE))
    weights(model)
    print("Verified local weights:", model)


def ffmpeg():
    try:
        import imageio_ffmpeg
        engine = imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        engine = shutil.which("ffmpeg")
    if not engine:
        raise ValueError("FFmpeg missing")
    return [engine, "-nostdin", "-v", "error", "-xerror"]


def inbound_bytes(root, path, stamp=None):
    root, path = Path(root), Path(path)
    if (not root.is_absolute() or root.resolve(strict=True) != root or not path.is_absolute()
            or path.resolve(strict=True) != path or path.parent != root):
        raise ValueError("Outside inbound store")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_nlink != 1 or not 0 < info.st_size <= (64 * 1024 * 1024 if stamp else MAX_BYTES)):
            raise ValueError("Invalid attachment")
        if stamp and stamp != f"{info.st_ino}/{info.st_size}/{info.st_mtime_ns}":
            raise ValueError("Invalid attachment")
        data = stream.read(info.st_size + 1)
    if len(data) != info.st_size:
        raise ValueError("Attachment changed")
    return data


def decode_pcm(path, start, seconds, root=None, stamp=None):
    if not (0 <= start <= 36000 and 1 <= seconds <= MAX_SECONDS):
        raise ValueError("Clip out of range")
    if root is not None:
        # A note must fit in full. Read one extra second to catch excess duration.
        data = inbound_bytes(root, path, stamp)
        source = ["-protocol_whitelist", "pipe", "-format_whitelist", FORMATS, "-i", "pipe:0"]
        if stamp:
            source.extend(["-ss", str(start)])
    else:
        source_path = Path(path).resolve(strict=True)
        if not source_path.is_file():
            raise ValueError("Local files only")
        data = None
        source = ["-protocol_whitelist", "file", "-format_whitelist", FORMATS,
                  "-ss", str(start), "-i", str(source_path)]
    pcm = subprocess.run(ffmpeg() + source + [
        "-t", str(seconds + int(root is not None and not stamp)), "-vn", "-ac", "1", "-ar", str(RATE),
        "-f", "s16le", "pipe:1"], input=data, capture_output=True, timeout=90, check=True).stdout
    if not RATE // 4 <= len(pcm) // 2 <= seconds * RATE:
        raise ValueError("Empty, too short or too long")
    return pcm


def transcribe(pcm, language="fi", start=0, glossary=None, model=None):
    import numpy as np
    import torch
    import whisper
    if language not in ("fi", "en", "auto"):
        raise ValueError("Unsupported language")
    model = model or ("medium" if language == "fi" else "turbo")
    audio = np.frombuffer(pcm, dtype="<i2").astype("float32") / 32768
    torch.set_num_threads(min(6, os.cpu_count() or 2))
    network = whisper.load_model(str(weights(model)), device="cpu")

    def run(prompt):
        begin = time.monotonic()
        result = network.transcribe(audio, initial_prompt=prompt,
                                    language=None if language == "auto" else language,
                                    verbose=None, temperature=0.0, fp16=False,
                                    word_timestamps=True, condition_on_previous_text=False)
        segments = []
        for seg in result["segments"]:
            words = [dict(word=w["word"], start=round(start + w["start"], 2),
                          end=round(start + w["end"], 2)) for w in seg.get("words", [])]
            segments.append(dict(start=round(start + seg["start"], 2),
                                 end=round(start + seg["end"], 2),
                                 text=seg["text"].strip(), words=words))
        return dict(model=model, language=result["language"], audio_seconds=len(audio) / RATE,
                    compute_seconds=round(time.monotonic() - begin, 2), segments=segments)

    raw = run(None)
    if not any(s["text"] for s in raw["segments"]):
        raise ValueError("No transcript")
    if glossary is None:
        return raw
    terms = name_review.validate(glossary)["terms"][:35]
    guided = run(", ".join(terms) + ".") if terms else None
    return dict(raw=raw, guided=guided, name_review=name_review.review(raw, glossary))


def encode(path):
    encoded = subprocess.run(ffmpeg() + [
        "-protocol_whitelist", "file", "-format_whitelist", "aiff,wav", "-i", str(path),
        "-vn", "-ar", "48000", "-ac", "1", "-c:a", "libopus", "-application", "voip",
        "-b:a", "32k", "-f", "ogg", "pipe:1"], capture_output=True, check=True, timeout=10).stdout
    if not (encoded.startswith(b"OggS") and b"OpusHead" in encoded[:100] and 512 < len(encoded) < 2**20):
        raise ValueError("No usable voice output")
    return encoded


def speak(text):
    if (not 1 <= len(text) <= 700 or not text.strip() or any(
            t in text.lower() for t in ("[[", "]]", "<", ">", "://", "www.", "\x00"))):
        raise ValueError("Use text for long or marked-up replies")
    with tempfile.TemporaryDirectory() as tmp:
        if sys.platform == "darwin":
            path = Path(tmp) / "reply.aiff"
            script = Path(tmp) / "reply.txt"
            script.write_text(text, encoding="utf-8")
            cmd = ["/usr/bin/say", "-v", "Satu", "-o", str(path), "-f", str(script)]
            data = None
        else:
            path = Path(tmp) / "reply.wav"
            cmd = ["espeak-ng", "-v", "fi", "--stdin", "-w", str(path)]
            data = text.encode("utf-8")
        subprocess.run(cmd, input=data, capture_output=True, timeout=15, check=True)
        return encode(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    setup = commands.add_parser("prepare")
    setup.add_argument("--model", default="medium", choices=["medium", "turbo"])
    note = commands.add_parser("listen")
    note.add_argument("--root", required=True)
    note.add_argument("file")
    review = commands.add_parser("review")
    review.add_argument("file")
    review.add_argument("--language", default="fi", choices=["fi", "en", "auto"])
    review.add_argument("--model", choices=["medium", "turbo"])
    review.add_argument("--inbound-stamp", help=argparse.SUPPRESS)
    review.add_argument("--start", type=int, default=0)
    review.add_argument("--seconds", type=int, default=60)
    review.add_argument("--glossary", type=Path)
    commands.add_parser("speak")
    commands.add_parser("selftest")
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.model)
    elif args.action == "speak":
        sys.stdout.buffer.write(speak(sys.stdin.buffer.read(4096).decode("utf-8").strip()))
    elif args.action == "review":
        glossary = None
        if args.glossary:
            with args.glossary.open("rb") as stream:
                glossary = name_review.validate(json.loads(stream.read(48000)))
        root = None
        if args.inbound_stamp is not None:
            if not re.fullmatch(r"[0-9]+/[0-9]+/[0-9]+", args.inbound_stamp):
                raise ValueError("Invalid file stamp")
            root = Path.home() / ".openclaw-minisamantha/media/inbound"
        pcm = decode_pcm(args.file, args.start, args.seconds, root, args.inbound_stamp)
        result = transcribe(pcm, args.language, args.start, glossary, args.model)
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, default=float))
    elif args.action == "selftest":
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp).resolve() / "note.ogg"
            path.write_bytes(speak("Tämä on ääniviesti. Tänään on maanantai."))
            transcript = transcribe(decode_pcm(path, 0, MAX_SECONDS, path.parent))
            if "maanantai" not in " ".join(s["text"] for s in transcript["segments"]).casefold():
                raise ValueError("Round trip mismatch")
        print("PASS local Finnish speech, Ogg Opus and Whisper Medium")
    else:
        raw = transcribe(decode_pcm(args.file, 0, MAX_SECONDS, args.root))
        print(" ".join(s["text"] for s in raw["segments"]))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except Exception as error:
        print("Local voice failed:", type(error).__name__, file=sys.stderr)
        raise SystemExit(1)
