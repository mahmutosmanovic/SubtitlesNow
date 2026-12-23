from __future__ import annotations


import os
import subprocess

from pathlib import Path
from datetime import datetime
from dataclasses import replace

from ui.ui_common import (
    QtCore, QtGui, QtWidgets,
    VIDEO_EXTENSIONS
)

from ui.widgets import repolish
from ui.ui_layout import build_ui
from core.translation_worker import TranslationWorker

from core.backend import (
    Settings,
    Result,
    detect_device,
    hex_to_ass,
    output_paths
)

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("SubtitlesNow")
        self.resize(690, 765)
        self.setMinimumSize(500, 620)

        self.video: Path | None = None
        self.output_directory: Path | None = None
        self.result: Result | None = None
        self.worker: TranslationWorker | None = None
        self.thread: QtCore.QThread | None = None
        self.close_when_finished = False

        build_ui(self)

        self._update_preview()
        self._refresh_generate_button()

        QtCore.QTimer.singleShot(0, self._detect_device)

    def _detect_device(self):
        info = detect_device()

        if info.cuda_available:
            self.device_badge.setText("CUDA ready")
            self.device_badge.setToolTip(
                f"NVIDIA CUDA devices: {info.cuda_count}"
            )
            self.device_badge.setProperty("cpu", False)

        else:
            self.device_badge.setText("CPU available")
            self.device_badge.setToolTip(
                info.detail or
                "No CUDA device detected. CPU inference is available if dependencies are installed."
            )
            self.device_badge.setProperty("cpu", True)

        repolish(self.device_badge)

    def _browse_file(self):
        initial_directory = (
            self.video.parent if self.video else Path.cwd()
        )

        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "Select a video",
            str(initial_directory),
            "Videos (*.mp4 *.mov *.mkv *.webm *.avi *.m4v *.wmv *.ts);;All files (*)"
        )

        if path:
            self._select_file(path)

    def _select_file(self, path):
        video = Path(path).expanduser().resolve()

        if (
            not video.is_file()
            or video.suffix.lower() not in VIDEO_EXTENSIONS
        ):
            QtWidgets.QMessageBox.warning(
                self,
                "Invalid video",
                "Select an existing supported video file."
            )
            return

        self.video = video
        self.output_directory = None

        self.output_label.setText(
            "Same folder as the source video"
        )

        self.drop_zone.set_file(video)

        self.result = None
        self.progress_card.hide()

        self._refresh_generate_button()

    def _choose_output(self):
        initial = self.output_directory or (
            self.video.parent if self.video else Path.home()
        )

        path = QtWidgets.QFileDialog.getExistingDirectory(
            self,
            "Choose output folder",
            str(initial)
        )

        if path:
            self.output_directory = Path(path)
            self.output_label.setText(str(self.output_directory))
            self.output_label.setToolTip(str(self.output_directory))

    def _update_language_availability(self, *_):
        # Cantonese is only supported by large-v3.
        cantonese_index = self.source.findData("yue")

        if cantonese_index >= 0:
            item = self.source.model().item(cantonese_index)

            if item is not None:
                item.setEnabled(
                    self.model.currentData() == "large-v3"
                )

                if (
                    not item.isEnabled()
                    and self.source.currentData() == "yue"
                ):
                    self.source.setCurrentIndex(0)

    def _update_preview(self, *_):
        if not hasattr(self, "preview_text"):
            return

        try:
            foreground = self.text_color.color()
            background = self.background_color.color()

        except ValueError:
            self._refresh_generate_button()
            return

        size = min(
            36,
            max(
                10,
                self.font_size.value()
                if hasattr(self, "font_size")
                else 22
            )
        )

        self.preview_text.setStyleSheet(
            f"QLabel {{ background: {background}; "
            f"color: {foreground}; "
            f"font-size: {size}px; padding: 6px 12px; }}"
        )

        self.preview_text.adjustSize()
        self._refresh_generate_button()

    def _refresh_generate_button(self):
        if not hasattr(self, "generate"):
            return

        valid = self.video is not None and self.thread is None

        try:
            self.text_color.color()
            self.background_color.color()

        except ValueError:
            valid = False

        self.generate.setEnabled(valid)

    def _settings(self) -> Settings:
        if self.video is None:
            raise ValueError("Select a video first.")

        return Settings(
            video=self.video,
            source_language=self.source.currentData(),
            target_language=self.target.currentData(),
            model=self.model.currentData(),
            device=self.device.currentData(),
            compute_type=self.compute.currentData(),
            batch_size=self.batch.value(),
            beam_size=self.beam.value(),
            video_quality=self.video_quality.currentData(),
            font_size=self.font_size.value(),
            text_color=self.text_color.color(),
            background_color=self.background_color.color(),
            output_directory=self.output_directory,
        )

    def _start_job(self):
        if self.thread is not None:
            return

        try:
            settings = self._settings()

            hex_to_ass(settings.text_color)
            hex_to_ass(settings.background_color)

            # Create a unique timestamped output folder.
            timestamp = datetime.now().strftime(
                "date_%Y-%m-%d_time_%H-%M-%S-%f"
            )[:-3]

            base_directory = (
                self.output_directory or settings.video.parent
            )

            job_directory = (
                base_directory
                / f"{settings.video.stem}_{timestamp}"
            )

            job_directory.mkdir(
                parents=True,
                exist_ok=False
            )

            settings = replace(
                settings,
                output_directory=job_directory
            )

            srt, output = output_paths(settings)

        except (ValueError, OSError) as exc:
            QtWidgets.QMessageBox.warning(
                self, "Invalid settings", str(exc)
            )
            return

        if srt.exists() or output.exists():
            answer = QtWidgets.QMessageBox.question(
                self,
                "Replace existing files?",
                f"The output names already exist:\n"
                f"{srt.name}\n{output.name}\n\nReplace them?",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
                QtWidgets.QMessageBox.No
            )

            if answer != QtWidgets.QMessageBox.Yes:
                return

            settings = replace(settings, overwrite=True)

        self.result = None

        self.open_video.hide()
        self.open_folder.hide()

        self.translation_progress.setRange(0, 1000)
        self.translation_progress.setValue(0)
        self.translation_progress.setFormat("0%")

        self.encoding_progress.setValue(0)
        self.encoding_progress.setFormat("0%")

        self.progress_status.setText("Preparing…")

        transcribing = (
            settings.target_language == "source"
            or settings.source_language == "en"
        )

        self.translation_title.setText(
            "Transcribing audio"
            if transcribing
            else "Translating audio"
        )

        for combo in self.settings_card.findChildren(QtWidgets.QComboBox):
            combo.hidePopup()
    
        self.progress_card.show()
        self.settings_card.setEnabled(False)

        self.generate.setEnabled(False)
        self.generate.setText("Processing…")

        self.cancel.setEnabled(True)
        self.cancel.show()

        thread = QtCore.QThread(self)
        worker = TranslationWorker(settings)

        worker.moveToThread(thread)

        self.thread = thread
        self.worker = worker

        thread.started.connect(worker.run)

        worker.progress.connect(self._progress)
        worker.status.connect(self._status)
        worker.succeeded.connect(self._succeeded)
        worker.failed.connect(self._failed)
        worker.cancelled.connect(self._cancelled)

        for signal in (
            worker.succeeded,
            worker.failed,
            worker.cancelled
        ):
            signal.connect(thread.quit)

        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(self._thread_finished)
        thread.finished.connect(thread.deleteLater)

        thread.start()

        QtCore.QTimer.singleShot(
            30, self._scroll_to_progress
        )

    def _scroll_to_progress(self):
        parent = self.progress_card.parentWidget()
        scroll = parent

        while (
            scroll is not None
            and not isinstance(scroll, QtWidgets.QScrollArea)
        ):
            scroll = scroll.parentWidget()

        if scroll is not None:
            scroll.ensureWidgetVisible(self.progress_card)

    @QtCore.Slot(str, float)
    def _progress(self, stage, fraction):
        bar = (
            self.translation_progress
            if stage == "translation"
            else self.encoding_progress
        )

        if fraction < 0:
            bar.setRange(0, 0)
            bar.setFormat("")
            return

        if bar.maximum() == 0:
            bar.setRange(0, 1000)

        value = round(
            max(0.0, min(1.0, fraction)) * 1000
        )

        bar.setValue(value)
        bar.setFormat(f"{value / 10:.0f}%")

    @QtCore.Slot(str)
    def _status(self, message):
        if self.worker and self.worker.cancel_event.is_set():
            return

        self.progress_status.setText(message)

    @QtCore.Slot(object)
    def _succeeded(self, result):
        self.result = result

        self._progress("translation", 1.0)
        self._progress("encoding", 1.0)

        self.progress_status.setText(
            f"Finished · {result.video.name}"
        )

        self.open_video.show()
        self.open_folder.show()

    @QtCore.Slot(str)
    def _failed(self, error):
        self.progress_status.setText(
            "Could not complete the video."
        )

        if not self.close_when_finished:
            box = QtWidgets.QMessageBox(self)

            box.setIcon(QtWidgets.QMessageBox.Critical)
            box.setWindowTitle("Processing failed")
            box.setText(
                error.splitlines()[0] or "Unknown error"
            )

            if "\n" in error:
                box.setDetailedText(error)

            run_dialog = getattr(box, "exec", None) or box.exec_
            run_dialog()

    @QtCore.Slot()
    def _cancelled(self):
        self.progress_status.setText("Cancelled.")

    def _cancel_job(self):
        if self.worker:
            self.worker.cancel_event.set()
            self.cancel.setEnabled(False)

            self.progress_status.setText(
                "Cancelling… Waiting for the active operation to finish."
            )

    @QtCore.Slot()
    def _thread_finished(self):
        if self.translation_progress.maximum() == 0:
            self.translation_progress.setRange(0, 1000)
            self.translation_progress.setValue(0)
            self.translation_progress.setFormat("0%")

        self.worker = None
        self.thread = None

        self.settings_card.setEnabled(True)
        self.generate.setText("Generate subtitles")
        self.cancel.hide()

        self._refresh_generate_button()

        if self.close_when_finished:
            self.close()

    def _open_path(self, path):
        if os.environ.get("WSL_DISTRO_NAME"):
            windows_path = subprocess.check_output(
                ["wslpath", "-w", str(path)],
                text=True
            ).strip()

            escaped_path = windows_path.replace("'", "''")

            subprocess.Popen([
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                f"Invoke-Item -LiteralPath '{escaped_path}'"
            ])
        else:
            QtGui.QDesktopServices.openUrl(
                QtCore.QUrl.fromLocalFile(str(path))
            )

    def _open_video(self):
        if self.result:
            self._open_path(self.result.video)

    def _open_folder(self):
        if self.result:
            self._open_path(self.result.video.parent)

    def closeEvent(self, event):
        if self.thread is not None:
            answer = QtWidgets.QMessageBox.question(
                self,
                "Cancel active job?",
                "Cancel the current job and close SubtitlesNow?",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
                QtWidgets.QMessageBox.No
            )

            if answer == QtWidgets.QMessageBox.Yes:
                self.close_when_finished = True
                self._cancel_job()

            event.ignore()

        else:
            event.accept()