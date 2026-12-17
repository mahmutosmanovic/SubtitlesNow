"""SubtitlesNow desktop interface."""
from __future__ import annotations

import re
import sys
import threading
from pathlib import Path

try:
    from PySide6 import QtCore, QtGui, QtWidgets
except ModuleNotFoundError:
    from PySide2 import QtCore, QtGui, QtWidgets

from backend import (
    CancelledError, Settings, Result, detect_device, hex_to_ass,
    output_paths, run_translation
)

Signal = QtCore.Signal
Qt = QtCore.Qt
ASSET_DIR = Path(__file__).resolve().parent / "assets"

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".wmv", ".ts"}
LANGUAGES = {
    "af": "Afrikaans", "am": "Amharic", "ar": "Arabic", "as": "Assamese",
    "az": "Azerbaijani", "ba": "Bashkir", "be": "Belarusian", "bg": "Bulgarian",
    "bn": "Bengali", "bo": "Tibetan", "br": "Breton", "bs": "Bosnian",
    "ca": "Catalan", "cs": "Czech", "cy": "Welsh", "da": "Danish",
    "de": "German", "el": "Greek", "en": "English", "es": "Spanish",
    "et": "Estonian", "eu": "Basque", "fa": "Persian", "fi": "Finnish",
    "fo": "Faroese", "fr": "French", "gl": "Galician", "gu": "Gujarati",
    "ha": "Hausa", "haw": "Hawaiian", "he": "Hebrew", "hi": "Hindi",
    "hr": "Croatian", "ht": "Haitian Creole", "hu": "Hungarian", "hy": "Armenian",
    "id": "Indonesian", "is": "Icelandic", "it": "Italian", "ja": "Japanese",
    "jw": "Javanese", "ka": "Georgian", "kk": "Kazakh", "km": "Khmer",
    "kn": "Kannada", "ko": "Korean", "la": "Latin", "lb": "Luxembourgish",
    "ln": "Lingala", "lo": "Lao", "lt": "Lithuanian", "lv": "Latvian",
    "mg": "Malagasy", "mi": "Maori", "mk": "Macedonian", "ml": "Malayalam",
    "mn": "Mongolian", "mr": "Marathi", "ms": "Malay", "mt": "Maltese",
    "my": "Burmese", "ne": "Nepali", "nl": "Dutch", "nn": "Norwegian Nynorsk",
    "no": "Norwegian", "oc": "Occitan", "pa": "Punjabi", "pl": "Polish",
    "ps": "Pashto", "pt": "Portuguese", "ro": "Romanian", "ru": "Russian",
    "sa": "Sanskrit", "sd": "Sindhi", "si": "Sinhala", "sk": "Slovak",
    "sl": "Slovenian", "sn": "Shona", "so": "Somali", "sq": "Albanian",
    "sr": "Serbian", "su": "Sundanese", "sv": "Swedish", "sw": "Swahili",
    "ta": "Tamil", "te": "Telugu", "tg": "Tajik", "th": "Thai",
    "tk": "Turkmen", "tl": "Tagalog", "tr": "Turkish", "tt": "Tatar",
    "uk": "Ukrainian", "ur": "Urdu", "uz": "Uzbek", "vi": "Vietnamese",
    "yi": "Yiddish", "yo": "Yoruba", "zh": "Chinese (Mandarin)", "yue": "Cantonese",
}

STYLE = """
QWidget {
    background: #17191f;
    color: #eef0f5;
    font-size: 13px;
}
QMainWindow { background: #17191f; }
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QLabel#appTitle { font-size: 26px; font-weight: 700; color: #f8fafc; }
QLabel#sectionTitle { font-size: 15px; font-weight: 650; color: #f8fafc; }
QLabel#fieldLabel { color: #b6bdcc; font-size: 12px; font-weight: 500; }
QLabel#muted { color: #a0a9ba; font-size: 12px; }
QLabel#dropTitle { font-size: 16px; font-weight: 600; }
QLabel#deviceBadge {
    background: #20342e;
    color: #9ce3b9;
    border: 1px solid #33564a;
    border-radius: 12px;
    padding: 5px 10px;
    font-size: 11px;
    font-weight: 600;
}
QLabel#deviceBadge[cpu="true"] {
    background: #292e3a; color: #b7c2d6; border-color: #3b465b;
}
QFrame#card {
    background: #20232c;
    border: 1px solid #343946;
    border-radius: 12px;
}
QFrame#card QLabel, QFrame#card QWidget#transparent { background: transparent; }
QFrame#dropZone {
    background: #1d2029;
    border: 1px dashed #596579;
    border-radius: 10px;
}
QFrame#dropZone:hover, QFrame#dropZone[dragging="true"] {
    background: #242d40;
    border: 1px dashed #659cff;
}
QFrame#dropZone QLabel { background: transparent; }
QFrame#dropZone[selected="true"] {
    border: 1px solid #4b76bf;
    background: #21293a;
}
QComboBox, QLineEdit, QSpinBox {
    background: #171b23;
    border: 1px solid #414754;
    border-radius: 7px;
    padding: 8px 10px;
    min-height: 20px;
    color: #f0f3f8;
    selection-background-color: #356bd6;
}
QComboBox:hover, QLineEdit:hover, QSpinBox:hover { border-color: #67748b; }
QComboBox:focus, QLineEdit:focus, QSpinBox:focus { border-color: #6999ff; }
QComboBox { padding-right: 27px; }
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 26px;
    border: none;
}
QComboBox::down-arrow {
    image: url("ASSET_PATH/chevron_down.png");
    width: 16px;
    height: 16px;
}
QSpinBox { padding-right: 24px; }
QSpinBox::up-button, QSpinBox::down-button {
    subcontrol-origin: border;
    width: 22px;
    border: none;
    background: #20232c;
}
QSpinBox::up-button { subcontrol-position: top right; border-top-right-radius: 6px; }
QSpinBox::down-button { subcontrol-position: bottom right; border-bottom-right-radius: 6px; }
QSpinBox::up-arrow { image: url("ASSET_PATH/chevron_up.png"); width: 12px; height: 12px; }
QSpinBox::down-arrow { image: url("ASSET_PATH/chevron_down.png"); width: 12px; height: 12px; }
QSpinBox::up-button:hover, QSpinBox::down-button:hover { background: #343c4d; }
QComboBox QAbstractItemView {
    background: #252a35; color: #eef0f5; selection-background-color: #305db5;
    border: 1px solid #4a5060;
}
QLineEdit[invalid="true"] { border-color: #e87979; }
QPushButton {
    background: #2a303d;
    border: 1px solid #434c5d;
    border-radius: 7px;
    padding: 8px 12px;
    font-weight: 550;
}
QPushButton:hover { background: #333c4d; border-color: #68768b; }
QPushButton:pressed { background: #262c37; }
QPushButton#primary {
    background: #2864da;
    color: #ffffff;
    border: 1px solid #3c78ee;
    border-radius: 9px;
    font-size: 14px;
    font-weight: 650;
    padding: 12px;
    min-height: 23px;
}
QPushButton#primary:hover { background: #3474ef; }
QPushButton#primary:pressed { background: #1f55bf; }
QPushButton#primary:disabled { background: #28364d; color: #97a8c3; border-color: #3a4b64; }
QPushButton:disabled, QComboBox:disabled, QLineEdit:disabled, QSpinBox:disabled {
    color: #8a93a3;
    background: #272b35;
    border-color: #383e4c;
}
QFrame#preview { background: #374151; border-radius: 8px; }
QLabel#subtitlePreview { padding: 6px 12px; }
QFrame#divider { background: #363b48; max-height: 1px; min-height: 1px; }
QProgressBar {
    background: #151922;
    border: 1px solid #3a4150;
    border-radius: 6px;
    color: #e9edf8;
    text-align: center;
    min-height: 20px;
}
QProgressBar::chunk { background: #3976e7; border-radius: 5px; }
QScrollBar:vertical { width: 9px; background: #17191f; margin: 0px; }
QScrollBar::handle:vertical { background: #444c5b; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
"""


def label(text: str, name: str = "fieldLabel") -> QtWidgets.QLabel:
    widget = QtWidgets.QLabel(text)
    widget.setObjectName(name)
    widget.setTextFormat(Qt.PlainText)
    return widget


def repolish(widget: QtWidgets.QWidget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


class DropZone(QtWidgets.QFrame):
    clicked = Signal()
    file_dropped = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName("Select or drop a video")
        self.setMinimumHeight(116)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(5)
        layout.setAlignment(Qt.AlignCenter)

        self.icon = QtWidgets.QLabel()
        icon = QtGui.QPixmap(str(ASSET_DIR / "video_file.png"))
        self.icon.setPixmap(icon.scaled(32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.icon.setAlignment(Qt.AlignCenter)
        self.title = label("Select or drop a video", "dropTitle")
        self.title.setAlignment(Qt.AlignCenter)
        self.title.setWordWrap(True)
        self.detail = label("MP4, MOV, MKV, WebM", "muted")
        self.detail.setAlignment(Qt.AlignCenter)

        for child in (self.icon, self.title, self.detail):
            child.setAttribute(Qt.WA_TransparentForMouseEvents)
            layout.addWidget(child)

    def set_file(self, path: Path):
        self.title.setText(path.name)
        self.detail.setText("Click to select a different video")
        self.setToolTip(str(path))
        self.setProperty("selected", True)
        repolish(self)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.isEnabled():
            self.clicked.emit()
        super().mousePressEvent(event)

    def _dropped_file(self, event):
        if not event.mimeData().hasUrls():
            return None
        for url in event.mimeData().urls():
            if url.isLocalFile():
                path = Path(url.toLocalFile())
                if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS:
                    return path
        return None

    def dragEnterEvent(self, event):
        if self.isEnabled() and self._dropped_file(event):
            self.setProperty("dragging", True)
            repolish(self)
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.setProperty("dragging", False)
        repolish(self)
        event.accept()

    def dropEvent(self, event):
        path = self._dropped_file(event)
        self.setProperty("dragging", False)
        repolish(self)
        if self.isEnabled() and path:
            self.file_dropped.emit(str(path))
            event.acceptProposedAction()
        else:
            event.ignore()


class ColorPicker(QtWidgets.QWidget):
    changed = Signal()

    def __init__(self, value: str, accessible_name: str):
        super().__init__()
        self.setObjectName("transparent")
        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self.input = QtWidgets.QLineEdit(value)
        self.input.setMaxLength(7)
        self.input.setAccessibleName(accessible_name)
        self.input.setPlaceholderText("#RRGGBB")

        self.swatch = QtWidgets.QPushButton()
        self.swatch.setFixedSize(38, 38)
        self.swatch.setCursor(Qt.PointingHandCursor)
        self.swatch.setToolTip(f"Choose {accessible_name.lower()}")
        self.swatch.setAccessibleName(f"Choose {accessible_name.lower()}")
        self.swatch.clicked.connect(self.choose_color)

        layout.addWidget(self.swatch)
        layout.addWidget(self.input, 1)
        self.input.textChanged.connect(self._updated)
        self._updated()

    def color(self) -> str:
        value = self.input.text().strip()
        rgb = value.removeprefix("#")
        if not re.fullmatch(r"[0-9a-fA-F]{6}", rgb):
            raise ValueError(f"Invalid color: {value}. Enter a six-digit hexadecimal color.")
        return "#" + rgb.upper()

    def _updated(self, *_):
        try:
            color = self.color()
            self.swatch.setStyleSheet(
                f"QPushButton {{ background: {color}; border: 1px solid #677183; border-radius: 7px; padding: 0px; }}"
            )
            self.input.setProperty("invalid", False)
        except ValueError:
            self.input.setProperty("invalid", True)
        repolish(self.input)
        self.changed.emit()

    def choose_color(self):
        try:
            initial = QtGui.QColor(self.color())
        except ValueError:
            initial = QtGui.QColor("#FFFFFF")
        chosen = QtWidgets.QColorDialog.getColor(initial, self, "Select subtitle color")
        if chosen.isValid():
            self.input.setText(chosen.name().upper())


class TranslationWorker(QtCore.QObject):
    progress = Signal(str, float)
    status = Signal(str)
    succeeded = Signal(object)
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self, settings: Settings):
        super().__init__()
        self.settings = settings
        self.cancel_event = threading.Event()

    @QtCore.Slot()
    def run(self):
        try:
            result = run_translation(
                self.settings, self.progress.emit, self.status.emit,
                self.cancel_event.is_set
            )
        except CancelledError:
            self.cancelled.emit()
        except Exception as exc:
            self.failed.emit(str(exc))
        else:
            self.succeeded.emit(result)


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

        self._build_ui()
        self._update_preview()
        self._refresh_generate_button()
        QtCore.QTimer.singleShot(0, self._detect_device)

    def _build_ui(self):
        root = QtWidgets.QWidget()
        self.setCentralWidget(root)
        outer = QtWidgets.QVBoxLayout(root)
        outer.setContentsMargins(22, 18, 22, 18)
        outer.setSpacing(12)

        heading = QtWidgets.QHBoxLayout()
        heading.addWidget(label("SubtitlesNow", "appTitle"))
        heading.addStretch()
        self.device_badge = label("Checking CUDA…", "deviceBadge")
        heading.addWidget(self.device_badge)
        outer.addLayout(heading)

        # The settings scroll on short displays; the action button remains visible.
        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        outer.addWidget(scroll, 1)

        page = QtWidgets.QWidget()
        scroll.setWidget(page)
        body = QtWidgets.QVBoxLayout(page)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(12)

        self.settings_card = QtWidgets.QFrame()
        self.settings_card.setObjectName("card")
        settings_layout = QtWidgets.QVBoxLayout(self.settings_card)
        settings_layout.setContentsMargins(16, 16, 16, 16)
        settings_layout.setSpacing(13)
        body.addWidget(self.settings_card)

        self.drop_zone = DropZone()
        self.drop_zone.clicked.connect(self._browse_file)
        self.drop_zone.file_dropped.connect(self._select_file)
        settings_layout.addWidget(self.drop_zone)

        languages = QtWidgets.QGridLayout()
        languages.setHorizontalSpacing(12)
        languages.setVerticalSpacing(5)
        languages.setColumnStretch(0, 1)
        languages.setColumnStretch(1, 1)

        self.source = QtWidgets.QComboBox()
        self.source.setAccessibleName("Source language")
        self.source.addItem("Auto-detect", None)
        for code, name in sorted(LANGUAGES.items(), key=lambda item: item[1]):
            self.source.addItem(name, code)
        self.source.setCurrentIndex(self.source.findData("ar"))

        self.target = QtWidgets.QComboBox()
        self.target.setAccessibleName("Target language")
        self.target.addItem("English", "en")
        self.target.addItem("Same as source", "source")
        self.target.setToolTip("Whisper translates foreign speech into English, or transcribes in the original language.")

        languages.addWidget(label("Source language"), 0, 0)
        languages.addWidget(label("Target language"), 0, 1)
        languages.addWidget(self.source, 1, 0)
        languages.addWidget(self.target, 1, 1)
        settings_layout.addLayout(languages)

        colors = QtWidgets.QGridLayout()
        colors.setHorizontalSpacing(12)
        colors.setVerticalSpacing(5)
        colors.setColumnStretch(0, 1)
        colors.setColumnStretch(1, 1)

        self.text_color = ColorPicker("#FFFFFF", "Text color")
        self.background_color = ColorPicker("#000000", "Background color")
        self.text_color.changed.connect(self._update_preview)
        self.background_color.changed.connect(self._update_preview)

        colors.addWidget(label("Text colour"), 0, 0)
        colors.addWidget(label("Background colour"), 0, 1)
        colors.addWidget(self.text_color, 1, 0)
        colors.addWidget(self.background_color, 1, 1)
        settings_layout.addLayout(colors)

        self.preview = QtWidgets.QFrame()
        self.preview.setObjectName("preview")
        self.preview.setFixedHeight(90)
        preview_layout = QtWidgets.QVBoxLayout(self.preview)
        preview_layout.setAlignment(Qt.AlignCenter)
        self.preview_text = QtWidgets.QLabel("Subtitle preview")
        self.preview_text.setObjectName("subtitlePreview")
        self.preview_text.setAlignment(Qt.AlignCenter)
        preview_layout.addWidget(self.preview_text, 0, Qt.AlignCenter)
        settings_layout.addWidget(self.preview)

        divider = QtWidgets.QFrame()
        divider.setObjectName("divider")
        settings_layout.addWidget(divider)
        settings_layout.addWidget(label("Advanced settings", "sectionTitle"))

        advanced = QtWidgets.QGridLayout()
        advanced.setHorizontalSpacing(10)
        advanced.setVerticalSpacing(5)
        for col in range(3):
            advanced.setColumnStretch(col, 1)

        self.batch = self._spin(1, 64, 16, "Batch size")
        self.batch.setToolTip("1 retains sequential decoding; larger values process independent chunks in parallel.")
        self.beam = self._spin(1, 20, 5, "Beam size")
        self.font_size = self._spin(8, 80, 22, "Font size")
        self.font_size.valueChanged.connect(self._update_preview)

        self.model = QtWidgets.QComboBox()
        for name in ("large-v3", "medium", "small", "base", "tiny"):
            self.model.addItem(name, name)
        self.model.setAccessibleName("Model")
        self.model.currentIndexChanged.connect(self._update_language_availability)

        self.device = QtWidgets.QComboBox()
        self.device.setAccessibleName("Device")
        for text, value in (("Auto", "auto"), ("NVIDIA GPU", "cuda"), ("CPU", "cpu")):
            self.device.addItem(text, value)

        self.compute = QtWidgets.QComboBox()
        self.compute.setAccessibleName("Precision")
        for text, value in (("Auto", "auto"), ("FP16", "float16"), ("FP32", "float32"),
                            ("INT8", "int8"), ("INT8 + FP16", "int8_float16")):
            self.compute.addItem(text, value)

        for index, (name, widget) in enumerate((
            ("Batch size", self.batch), ("Beam size", self.beam), ("Font size", self.font_size),
            ("Model", self.model), ("Device", self.device), ("Precision", self.compute)
        )):
            row, col = divmod(index, 3)
            advanced.addWidget(label(name), row*2, col)
            advanced.addWidget(widget, row*2+1, col)

        settings_layout.addLayout(advanced)

        output_row = QtWidgets.QHBoxLayout()
        output_info = QtWidgets.QVBoxLayout()
        output_info.setSpacing(3)
        output_info.addWidget(label("Save output"))
        self.output_label = label("Same folder as the source video", "muted")
        self.output_label.setWordWrap(True)
        output_info.addWidget(self.output_label)
        output_row.addLayout(output_info, 1)
        self.output_button = QtWidgets.QPushButton("Change…")
        self.output_button.clicked.connect(self._choose_output)
        output_row.addWidget(self.output_button)
        settings_layout.addLayout(output_row)
        self._update_language_availability()

        self.progress_card = QtWidgets.QFrame()
        self.progress_card.setObjectName("card")
        progress_layout = QtWidgets.QVBoxLayout(self.progress_card)
        progress_layout.setContentsMargins(16, 14, 16, 14)
        progress_layout.setSpacing(8)
        self.progress_status = label("Preparing…", "sectionTitle")
        self.progress_status.setWordWrap(True)
        progress_layout.addWidget(self.progress_status)

        self.translation_progress = self._progress_bar()
        self.encoding_progress = self._progress_bar()
        self.translation_title = label("Translating audio")
        progress_layout.addWidget(self.translation_title)
        progress_layout.addWidget(self.translation_progress)
        progress_layout.addWidget(label("Encoding video"))
        progress_layout.addWidget(self.encoding_progress)

        actions = QtWidgets.QHBoxLayout()
        self.open_video = QtWidgets.QPushButton("Open video")
        self.open_video.clicked.connect(self._open_video)
        self.open_folder = QtWidgets.QPushButton("Open output folder")
        self.open_folder.clicked.connect(self._open_folder)
        for action in (self.open_video, self.open_folder):
            action.hide()
            actions.addWidget(action)
        actions.addStretch()
        progress_layout.addLayout(actions)

        body.addWidget(self.progress_card)
        self.progress_card.hide()
        body.addStretch()

        self.generate = QtWidgets.QPushButton("Generate subtitles")
        self.generate.setObjectName("primary")
        self.generate.clicked.connect(self._start_job)
        self.generate.setCursor(Qt.PointingHandCursor)
        self.cancel = QtWidgets.QPushButton("Cancel")
        self.cancel.clicked.connect(self._cancel_job)
        self.cancel.hide()
        footer = QtWidgets.QHBoxLayout()
        footer.addWidget(self.generate, 1)
        footer.addWidget(self.cancel)
        outer.addLayout(footer)

    @staticmethod
    def _spin(minimum, maximum, value, name):
        spin = QtWidgets.QSpinBox()
        spin.setRange(minimum, maximum)
        spin.setValue(value)
        spin.setAccessibleName(name)
        return spin

    @staticmethod
    def _progress_bar():
        bar = QtWidgets.QProgressBar()
        bar.setRange(0, 1000)
        bar.setValue(0)
        bar.setFormat("0%")
        return bar

    def _detect_device(self):
        info = detect_device()
        if info.cuda_available:
            self.device_badge.setText("CUDA ready")
            self.device_badge.setToolTip(f"NVIDIA CUDA devices: {info.cuda_count}")
            self.device_badge.setProperty("cpu", False)
        else:
            self.device_badge.setText("CPU available")
            self.device_badge.setToolTip(info.detail or "No CUDA device detected. CPU inference is available if dependencies are installed.")
            self.device_badge.setProperty("cpu", True)
        repolish(self.device_badge)

    def _browse_file(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select a video", str(self.video.parent if self.video else Path.cwd()),
            "Videos (*.mp4 *.mov *.mkv *.webm *.avi *.m4v *.wmv *.ts);;All files (*)"
        )
        if path:
            self._select_file(path)

    def _select_file(self, path):
        video = Path(path).expanduser().resolve()
        if not video.is_file() or video.suffix.lower() not in VIDEO_EXTENSIONS:
            QtWidgets.QMessageBox.warning(self, "Invalid video", "Select an existing supported video file.")
            return
        self.video = video
        self.output_directory = None
        self.output_label.setText("Same folder as the source video")
        self.drop_zone.set_file(video)
        self.result = None
        self.progress_card.hide()
        self._refresh_generate_button()

    def _choose_output(self):
        initial = self.output_directory or (self.video.parent if self.video else Path.home())
        path = QtWidgets.QFileDialog.getExistingDirectory(self, "Choose output folder", str(initial))
        if path:
            self.output_directory = Path(path)
            self.output_label.setText(str(self.output_directory))
            self.output_label.setToolTip(str(self.output_directory))

    def _update_language_availability(self, *_):
        # Cantonese was added in large-v3. Keep the menu compatible with older models.
        cantonese_index = self.source.findData("yue")
        if cantonese_index >= 0:
            item = self.source.model().item(cantonese_index)
            if item is not None:
                item.setEnabled(self.model.currentData() == "large-v3")
                if not item.isEnabled() and self.source.currentData() == "yue":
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

        size = min(36, max(10, self.font_size.value() if hasattr(self, "font_size") else 22))
        self.preview_text.setStyleSheet(
            f"QLabel {{ background: {background}; color: {foreground}; "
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
            srt, output = output_paths(settings)
        except ValueError as exc:
            QtWidgets.QMessageBox.warning(self, "Invalid settings", str(exc))
            return

        if srt.exists() or output.exists():
            answer = QtWidgets.QMessageBox.question(
                self, "Replace existing files?",
                f"The output names already exist:\n{srt.name}\n{output.name}\n\nReplace them?",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
                QtWidgets.QMessageBox.No
            )
            if answer != QtWidgets.QMessageBox.Yes:
                return
            from dataclasses import replace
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
        transcribing = settings.target_language == "source" or settings.source_language == "en"
        self.translation_title.setText("Transcribing audio" if transcribing else "Translating audio")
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
        for signal in (worker.succeeded, worker.failed, worker.cancelled):
            signal.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(self._thread_finished)
        thread.finished.connect(thread.deleteLater)
        thread.start()

        # Bring active progress into view without blocking the interface.
        QtCore.QTimer.singleShot(30, self._scroll_to_progress)

    def _scroll_to_progress(self):
        parent = self.progress_card.parentWidget()
        scroll = parent
        while scroll is not None and not isinstance(scroll, QtWidgets.QScrollArea):
            scroll = scroll.parentWidget()
        if scroll is not None:
            scroll.ensureWidgetVisible(self.progress_card)

    @QtCore.Slot(str, float)
    def _progress(self, stage, fraction):
        bar = self.translation_progress if stage == "translation" else self.encoding_progress
        if fraction < 0:
            bar.setRange(0, 0)
            bar.setFormat("")
            return
        if bar.maximum() == 0:
            bar.setRange(0, 1000)
        value = round(max(0.0, min(1.0, fraction)) * 1000)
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
        self.progress_status.setText(f"Finished · {result.video.name}")
        self.open_video.show()
        self.open_folder.show()

    @QtCore.Slot(str)
    def _failed(self, error):
        self.progress_status.setText("Could not complete the video.")
        if not self.close_when_finished:
            box = QtWidgets.QMessageBox(self)
            box.setIcon(QtWidgets.QMessageBox.Critical)
            box.setWindowTitle("Processing failed")
            box.setText(error.splitlines()[0] or "Unknown error")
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
            self.progress_status.setText("Cancelling… Waiting for the active operation to finish.")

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

    def _open_video(self):
        if self.result:
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(self.result.video)))

    def _open_folder(self):
        if self.result:
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(str(self.result.video.parent)))

    def closeEvent(self, event):
        if self.thread is not None:
            answer = QtWidgets.QMessageBox.question(
                self, "Cancel active job?", "Cancel the current job and close SubtitlesNow?",
                QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
                QtWidgets.QMessageBox.No
            )
            if answer == QtWidgets.QMessageBox.Yes:
                self.close_when_finished = True
                self._cancel_job()
            event.ignore()
        else:
            event.accept()


def create_app():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    app.setApplicationName("SubtitlesNow")
    app.setStyle("Fusion")
    palette = QtGui.QPalette()
    for role, color in (
        (QtGui.QPalette.Window, "#17191f"),
        (QtGui.QPalette.WindowText, "#eef0f5"),
        (QtGui.QPalette.Base, "#171b23"),
        (QtGui.QPalette.AlternateBase, "#252a35"),
        (QtGui.QPalette.Text, "#eef0f5"),
        (QtGui.QPalette.Button, "#2a303d"),
        (QtGui.QPalette.ButtonText, "#eef0f5"),
        (QtGui.QPalette.Highlight, "#2864da"),
        (QtGui.QPalette.HighlightedText, "#ffffff"),
        (QtGui.QPalette.ToolTipBase, "#252a35"),
        (QtGui.QPalette.ToolTipText, "#eef0f5"),
    ):
        palette.setColor(role, QtGui.QColor(color))
    app.setPalette(palette)
    font = app.font()
    font.setPointSize(10)
    app.setFont(font)
    app.setStyleSheet(STYLE.replace("ASSET_PATH", ASSET_DIR.as_posix()))
    return app


if __name__ == "__main__":
    app = create_app()
    window = MainWindow()
    window.show()
    exec_app = getattr(app, "exec", None) or app.exec_
    sys.exit(exec_app())
