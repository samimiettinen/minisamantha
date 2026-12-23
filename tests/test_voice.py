"""No speech, network, model weights, provider login or gateway needed."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/whisper-medium-fi"
sys.path.insert(0, str(SKILL / "scripts"))
import name_review
import voice


def glossary():
    return {"revision": 4, "terms": ["Kultalahti", "Kuusimäki"], "rules": [
        {"from": "Kulta lahti", "to": "Kultalahti", "status": "approved"},
        {"from": "Kuusimaki", "to": "Kuusimäki", "status": "review"}]}


class VoiceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.file = self.root / "note.ogg"
        self.file.write_bytes(b"synthetic")

    def test_inbound_identity_and_bounds(self):
        info = self.file.stat()
        stamp = f"{info.st_ino}/{info.st_size}/{info.st_mtime_ns}"
        self.assertEqual(voice.inbound_bytes(self.root, self.file, stamp), b"synthetic")
        link = self.root / "link"
        link.symlink_to(self.file)
        for file in (link, self.root.parent, "https://example.org/note.ogg", "note.ogg"):
            with self.assertRaises((ValueError, OSError)):
                voice.inbound_bytes(self.root, file)
        self.file.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            voice.inbound_bytes(self.root, self.file, stamp)
        with self.file.open("wb") as stream:
            stream.truncate(voice.MAX_BYTES + 1)
        with self.assertRaises(ValueError):
            voice.inbound_bytes(self.root, self.file)

    @unittest.skipUnless(shutil.which("ffmpeg"), "Needs FFmpeg with libopus")
    def test_real_opus_round_trip_and_duration_guard(self):
        tone = self.root / "tone.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "sine=frequency=600:duration=2", "-ar", "16000", str(tone)], check=True)
        self.file.write_bytes(voice.encode(tone))
        self.assertIn(b"OpusHead", self.file.read_bytes()[:100])
        self.assertEqual(len(voice.decode_pcm(self.file, 0, 300, self.root)), 64000)
        with self.assertRaises(ValueError):
            voice.decode_pcm(self.file, 0, 1, self.root)
        self.assertEqual(len(voice.decode_pcm(self.file, 1, 1)), 32000)

    def test_no_truncated_notes_or_silent_clips(self):
        for start, duration in [(0, 301), (-1, 60), (36001, 1), (0, 0)]:
            with self.assertRaises(ValueError):
                voice.decode_pcm(self.file, start, duration)
        with mock.patch.object(voice, "ffmpeg", return_value=["ffmpeg"]), \
                mock.patch.object(voice.subprocess, "run", return_value=SimpleNamespace(stdout=b"")):
            with self.assertRaises(ValueError):
                voice.decode_pcm(self.file, 0, 300, self.root)
            with self.assertRaises(ValueError):
                voice.encode(self.file)

    def test_raw_medium_settings_word_offsets_and_guidance(self):
        whisper, torch, numpy = mock.Mock(), mock.Mock(), mock.MagicMock()
        network = whisper.load_model.return_value
        network.transcribe.return_value = {"language": "fi", "segments": [
            {"start": 0.1, "end": 1.2, "text": " Kulta lahti", "words": [
                {"word": " Kulta", "start": 0.1, "end": 0.6}]}]}
        numpy.frombuffer.return_value.astype.return_value.__truediv__.return_value = range(32000)
        with mock.patch.dict(sys.modules, {"whisper": whisper, "torch": torch, "numpy": numpy}), \
                mock.patch.object(voice, "weights", return_value=self.file) as weights:
            raw = voice.transcribe(b"test")
            self.assertEqual(raw["model"], "medium")
            weights.assert_called_once_with("medium")
            whisper.load_model.assert_called_once_with(str(self.file), device="cpu")
            self.assertEqual(network.transcribe.call_count, 1)
            self.assertEqual(network.transcribe.call_args.kwargs, {
                "initial_prompt": None, "language": "fi", "temperature": 0.0, "fp16": False,
                "verbose": None, "word_timestamps": True, "condition_on_previous_text": False})
            self.assertLessEqual(torch.set_num_threads.call_args.args[0], 6)
            review = voice.transcribe(b"test", start=20, glossary=glossary())
            self.assertEqual(network.transcribe.call_args.kwargs["initial_prompt"], "Kultalahti, Kuusimäki.")
            self.assertEqual(review["raw"]["segments"][0]["words"][0]["start"], 20.1)
            self.assertEqual(review["raw"]["segments"][0]["text"], "Kulta lahti")
            self.assertEqual(review["name_review"]["segments"][0]["text"], "Kultalahti")
            voice.transcribe(b"test", language="auto")
            weights.assert_called_with("turbo")
            self.assertIsNone(network.transcribe.call_args.kwargs["language"])

    def test_corrupt_or_missing_weight_never_downloaded(self):
        fake = mock.Mock()
        digest = hashlib.sha256(self.file.read_bytes()).hexdigest()
        fake._MODELS = {"medium": "https://example.org/" + digest + "/note.ogg"}
        with mock.patch.dict(sys.modules, {"whisper": fake}), mock.patch.object(voice, "CACHE", self.root):
            self.assertEqual(voice.weights("medium"), self.file)
            self.file.write_bytes(b"tamper")
            with self.assertRaises(ValueError):
                voice.weights("medium")
            self.file.unlink()
            with self.assertRaises(ValueError):
                voice.weights("medium")
            fake.load_model.assert_not_called()

    def test_name_review_never_auto_learns(self):
        data = glossary()
        raw = {"segments": [{"start": 0, "end": 2, "text": "Kulta lahti. Kuusimaki Kultalaht Kulta lahti.fi"}]}
        out = name_review.review(raw, data)
        self.assertEqual(out["segments"][0]["text"], "Kultalahti. Kuusimaki Kultalaht Kulta lahti.fi")
        self.assertEqual([x["status"] for x in out["changes"]], ["approved", "review", "review"])
        self.assertEqual(out["candidates"][0]["suggestion"], "Kultalahti")
        self.assertEqual(data, glossary())
        self.assertEqual(name_review.validate(json.loads((SKILL / "glossary.example.json").read_text()))["terms"], [])
        data["rules"][0]["to"] = "Kuusimaki"
        with self.assertRaises(ValueError):
            name_review.validate(data)

    def test_local_reply_avoids_text_in_arguments(self):
        for text in ("", "T" * 701, "[[slnc 100]]", "https://example.org/", "<audio>"):
            with self.assertRaises(ValueError):
                voice.speak(text)
        for system in ("darwin", "linux"):
            with mock.patch.object(sys, "platform", system), mock.patch.object(voice, "encode"), \
                    mock.patch.object(voice.subprocess, "run") as run:
                voice.speak("Hyvää päivää.")
                self.assertNotIn("päivää", " ".join(run.call_args.args[0]))
                self.assertNotIn("shell", run.call_args.kwargs)
                self.assertIn("Satu" if system == "darwin" else "fi", run.call_args.args[0])

    @unittest.skipUnless(shutil.which("node"), "Needs Node")
    def test_room_scope(self):
        subprocess.run(["node", "--test", "test.mjs"], cwd=ROOT / "extensions/whisper-room",
                       check=True, timeout=30)
