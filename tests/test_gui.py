import os
import sys
import tempfile
import time
import unittest

from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.backend import Result, output_paths

try:
    from ui.theme import create_app
    from ui.main_window import MainWindow
    from core import translation_worker

    QT_AVAILABLE = True

except ModuleNotFoundError as exc:
    if exc.name not in ("PySide6", "PySide2"):
        raise

    QT_AVAILABLE = False


@unittest.skipUnless(
    QT_AVAILABLE,
    "A Qt Python binding is required"
)
class GuiTests(unittest.TestCase):
    def test_preview_and_worker(self):
        app = create_app()

        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            video = folder / "test.mp4"
            video.touch()

            def fake_run(settings, progress, status, cancelled):
                assert settings.batch_size == 16
                assert settings.text_color == "#FFEEDD"
                assert settings.video_quality == 23
                assert settings.output_directory is not None

                status("Exporting test video")

                progress("translation", 1.0)
                progress("encoding", 0.6)

                time.sleep(0.03)

                srt, output = output_paths(settings)

                srt.write_text("test", encoding="utf-8")
                output.touch()

                progress("encoding", 1.0)

                return Result(
                    subtitles=srt,
                    video=output,
                    language="ar",
                    device="cuda"
                )

            with patch.object(
                translation_worker,
                "run_translation",
                side_effect=fake_run
            ):
                win = MainWindow()
                win.show()

                app.processEvents()

                self.assertFalse(win.generate.isEnabled())

                # Select a video.
                win._select_file(str(video))

                self.assertTrue(win.generate.isEnabled())

                # Validate subtitle colours.
                win.text_color.input.setText("#INVALID")

                self.assertFalse(win.generate.isEnabled())

                win.text_color.input.setText("#FFEEDD")

                self.assertTrue(win.generate.isEnabled())

                self.assertIn(
                    "#FFEEDD",
                    win.preview_text.styleSheet()
                )

                # Check available video quality presets.
                qualities = [
                    win.video_quality.itemData(index)
                    for index in range(
                        win.video_quality.count()
                    )
                ]

                self.assertEqual(
                    qualities, [15, 23, 28, 32, 40]
                )

                # Moderate should be the default.
                self.assertEqual(
                    win.video_quality.currentData(), 28
                )

                # Select Good quality.
                win.video_quality.setCurrentIndex(
                    win.video_quality.findData(23)
                )

                self.assertEqual(
                    win._settings().video_quality, 23
                )

                # Start translation.
                win._start_job()

                self.assertFalse(win.generate.isEnabled())

                deadline = time.monotonic() + 10

                while (
                    win.thread is not None
                    and time.monotonic() < deadline
                ):
                    app.processEvents()
                    time.sleep(0.01)

                app.processEvents()

                # Verify translation completion.
                self.assertIsNone(win.thread)

                self.assertEqual(
                    win.translation_progress.value(), 1000
                )

                self.assertEqual(
                    win.encoding_progress.value(), 1000
                )

                self.assertTrue(win.open_video.isVisible())
                self.assertTrue(win.open_folder.isVisible())
                self.assertTrue(win.generate.isEnabled())

                # Verify generated output files.
                self.assertIsNotNone(win.result)

                self.assertTrue(
                    win.result.video.is_file()
                )

                self.assertTrue(
                    win.result.subtitles.is_file()
                )

                self.assertEqual(
                    win.result.video.name, "test_en.mp4"
                )

                self.assertEqual(
                    win.result.subtitles.name, "test_en.srt"
                )

                # Verify timestamped output folder.
                output_folder = win.result.video.parent

                self.assertRegex(
                    output_folder.name,
                    r"^test_date_\d{4}-\d{2}-\d{2}"
                    r"_time_\d{2}-\d{2}-\d{2}-\d{3}$"
                )

                self.assertEqual(
                    output_folder.parent, folder.resolve()
                )

                self.assertEqual(
                    win.result.subtitles.parent,
                    output_folder
                )

                # Verify that the original remains untouched.
                self.assertTrue(video.is_file())
                self.assertEqual(video.stat().st_size, 0)

                win.close()


if __name__ == "__main__":
    unittest.main()