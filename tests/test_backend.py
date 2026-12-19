import shutil
import subprocess
import sys
import tempfile
import types
import unittest

from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import backend


class Model:
    def __init__(self, *args, **kwargs):
        self.kwargs = kwargs

    def transcribe(self, audio, **kwargs):
        assert len(audio) > 0
        assert kwargs["task"] == "translate"

        return iter([
            types.SimpleNamespace(
                start=0.1,
                end=1.5,
                text="Test subtitles"
            )
        ]), types.SimpleNamespace(language="ar")


class BatchModel:
    def __init__(self, model):
        self.model = model

    def transcribe(self, audio, **kwargs):
        assert kwargs["batch_size"] == 16
        assert kwargs["without_timestamps"] is False

        return self.model.transcribe(audio, **kwargs)


class BackendTests(unittest.TestCase):
    def test_hex_color(self):
        self.assertEqual(
            backend.hex_to_ass("#123456"), "&H00563412"
        )
        self.assertEqual(
            backend.hex_to_ass("#FFFFFF"), "&H00FFFFFF"
        )
        self.assertEqual(
            backend.hex_to_ass("#000000"), "&H00000000"
        )

        with self.assertRaises(ValueError):
            backend.hex_to_ass("#INVALID")

    def test_output_paths(self):
        settings = backend.Settings(Path("/tmp/example.mp4"))

        srt, mp4 = backend.output_paths(settings)

        self.assertEqual(srt.name, "example_en.srt")
        self.assertEqual(mp4.name, "example_en.mp4")

        settings = backend.Settings(
            Path("/tmp/example.mp4"),
            source_language=None,
            target_language="source"
        )

        srt, _ = backend.output_paths(settings)

        self.assertEqual(srt.name, "example_source.srt")

    def test_custom_output_directory(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            destination = folder / "output"

            settings = backend.Settings(
                video=folder / "example.mp4",
                output_directory=destination
            )

            srt, mp4 = backend.output_paths(settings)

            self.assertEqual(srt.parent, destination.resolve())
            self.assertEqual(mp4.parent, destination.resolve())

    def test_video_quality(self):
        video = Path("/tmp/example.mp4")

        settings = backend.Settings(video)

        self.assertEqual(settings.video_quality, 28)

        for quality in (15, 23, 28, 32, 40):
            with self.subTest(quality=quality):
                settings = backend.Settings(
                    video=video,
                    video_quality=quality
                )

                self.assertEqual(
                    settings.video_quality, quality
                )

    @unittest.skipUnless(
        shutil.which("ffmpeg") and shutil.which("ffprobe"),
        "FFmpeg and FFprobe required"
    )
    def test_full_export(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            video = folder / "test input.mp4"

            subprocess.run(
                [
                    "ffmpeg",
                    "-v", "error",
                    "-f", "lavfi",
                    "-i", "color=c=red:s=320x240:d=2",
                    "-f", "lavfi",
                    "-i", "sine=frequency=440:sample_rate=48000:duration=2",
                    "-c:v", "libx264",
                    "-c:a", "aac",
                    "-shortest",
                    str(video)
                ],
                check=True
            )

            source_bytes = video.read_bytes()

            fake = types.ModuleType("faster_whisper")
            fake.WhisperModel = Model
            fake.BatchedInferencePipeline = BatchModel

            events = []

            with patch.dict(
                sys.modules, {"faster_whisper": fake}
            ), patch.object(
                backend, "_get_model_path",
                return_value=folder
            ), patch.object(
                backend, "detect_device",
                return_value=backend.DeviceInfo(
                    1, ("float16",)
                )
            ):
                settings = backend.Settings(
                    video=video,
                    video_quality=28
                )

                result = backend.run_translation(
                    settings,
                    progress=lambda s, f: events.append((s, f))
                )

                self.assertTrue(result.subtitles.is_file())
                self.assertTrue(result.video.is_file())

                self.assertIn(
                    "Test subtitles",
                    result.subtitles.read_text(encoding="utf-8")
                )

                self.assertIn(("translation", 1.0), events)
                self.assertIn(("encoding", 1.0), events)

                self.assertEqual(
                    source_bytes, video.read_bytes()
                )

                streams = subprocess.check_output(
                    [
                        "ffprobe",
                        "-v", "error",
                        "-show_entries",
                        "stream=codec_type,codec_name",
                        "-of", "csv=p=0",
                        str(result.video)
                    ],
                    text=True
                )

                self.assertIn("aac,audio", streams)
                self.assertIn("h264,video", streams)

                with self.assertRaises(FileExistsError):
                    backend.run_translation(settings)

    @unittest.skipUnless(
        shutil.which("ffmpeg"),
        "FFmpeg required"
    )
    def test_cancel(self):
        with tempfile.TemporaryDirectory() as work:
            video = Path(work) / "test.mp4"
            video.touch()

            with patch.object(
                backend, "detect_device",
                return_value=backend.DeviceInfo(0, ())
            ):
                with self.assertRaises(backend.CancelledError):
                    backend.run_translation(
                        backend.Settings(video),
                        cancelled=lambda: True
                    )


if __name__ == "__main__":
    unittest.main()