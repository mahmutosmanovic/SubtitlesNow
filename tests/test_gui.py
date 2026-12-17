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

try:
    import app as gui
except ImportError:
    gui = None


@unittest.skipIf(gui is None, "A Qt Python binding is required")
class GuiTests(unittest.TestCase):
    def test_preview_and_worker(self):
        app = gui.create_app()
        with tempfile.TemporaryDirectory() as work:
            video = Path(work) / "test.mp4"
            video.touch()

            def fake_run(settings, progress, status, cancelled):
                assert settings.batch_size == 16
                assert settings.text_color == "#FFEEDD"
                status("Exporting test video")
                progress("translation", 1.0)
                progress("encoding", 0.6)
                time.sleep(0.03)
                srt, output = gui.output_paths(settings)
                srt.write_text("test")
                output.touch()
                progress("encoding", 1.0)
                return gui.Result(srt, output, "ar", "cuda")

            with patch.object(gui, "run_translation", side_effect=fake_run):
                win = gui.MainWindow()
                win.show()
                app.processEvents()
                self.assertFalse(win.generate.isEnabled())
                win._select_file(str(video))
                self.assertTrue(win.generate.isEnabled())
                win.text_color.input.setText("#INVALID")
                self.assertFalse(win.generate.isEnabled())
                win.text_color.input.setText("#FFEEDD")
                self.assertTrue(win.generate.isEnabled())
                self.assertIn("#FFEEDD", win.preview_text.styleSheet())
                win._start_job()
                self.assertFalse(win.generate.isEnabled())
                deadline = time.monotonic() + 10
                while win.thread is not None and time.monotonic() < deadline:
                    app.processEvents()
                    time.sleep(0.01)
                app.processEvents()
                self.assertIsNone(win.thread)
                self.assertEqual(win.translation_progress.value(), 1000)
                self.assertEqual(win.encoding_progress.value(), 1000)
                self.assertTrue(win.open_video.isVisible())
                self.assertTrue(win.generate.isEnabled())
                win.close()


if __name__ == "__main__":
    unittest.main()
