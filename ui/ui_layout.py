from ui.ui_common import Qt, QtCore, QtWidgets, LANGUAGES

from ui.widgets import (
    label, DropZone, ColorPicker,
    spin_box, progress_bar
)

def build_ui(self):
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

    # Scrollable settings area.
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

    # Video selection.
    self.drop_zone = DropZone()
    self.drop_zone.clicked.connect(self._browse_file)
    self.drop_zone.file_dropped.connect(self._select_file)

    settings_layout.addWidget(self.drop_zone)

    # Language selection.
    languages = QtWidgets.QGridLayout()
    languages.setHorizontalSpacing(12)
    languages.setVerticalSpacing(5)
    languages.setColumnStretch(0, 1)
    languages.setColumnStretch(1, 1)

    self.source = QtWidgets.QComboBox()
    self.source.setAccessibleName("Source language")
    self.source.addItem("Auto-detect", None)

    for code, name in sorted(
        LANGUAGES.items(), key=lambda item: item[1]
    ):
        self.source.addItem(name, code)

    self.source.setCurrentIndex(self.source.findData("ar"))

    self.target = QtWidgets.QComboBox()
    self.target.setAccessibleName("Target language")
    self.target.addItem("English", "en")
    self.target.addItem("Same as source", "source")
    self.target.setToolTip(
        "Whisper translates foreign speech into English, "
        "or transcribes in the original language."
    )

    languages.addWidget(label("Source language"), 0, 0)
    languages.addWidget(label("Target language"), 0, 1)
    languages.addWidget(self.source, 1, 0)
    languages.addWidget(self.target, 1, 1)

    settings_layout.addLayout(languages)

    # Subtitle colours.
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

    # Subtitle preview.
    self.preview = QtWidgets.QFrame()
    self.preview.setObjectName("preview")
    self.preview.setFixedHeight(90)

    preview_layout = QtWidgets.QVBoxLayout(self.preview)
    preview_layout.setAlignment(Qt.AlignCenter)

    self.preview_text = QtWidgets.QLabel("Subtitle preview")
    self.preview_text.setObjectName("subtitlePreview")
    self.preview_text.setAlignment(Qt.AlignCenter)

    preview_layout.addWidget(
        self.preview_text, 0, Qt.AlignCenter
    )

    settings_layout.addWidget(self.preview)

    divider = QtWidgets.QFrame()
    divider.setObjectName("divider")

    settings_layout.addWidget(divider)
    settings_layout.addWidget(
        label("Advanced settings", "sectionTitle")
    )

    # Advanced settings.
    advanced = QtWidgets.QGridLayout()
    advanced.setHorizontalSpacing(10)
    advanced.setVerticalSpacing(5)

    for col in range(3):
        advanced.setColumnStretch(col, 1)

    self.batch = spin_box(1, 64, 16, "Batch size")
    self.batch.setToolTip(
        "1 retains sequential decoding; larger values "
        "process independent chunks in parallel."
    )

    self.beam = spin_box(1, 20, 5, "Beam size")
    self.font_size = spin_box(8, 80, 22, "Font size")
    self.font_size.valueChanged.connect(self._update_preview)

    self.model = QtWidgets.QComboBox()

    for name in ("large-v3", "medium", "small", "base", "tiny"):
        self.model.addItem(name, name)

    self.model.setAccessibleName("Model")
    self.model.currentIndexChanged.connect(
        self._update_language_availability
    )

    self.device = QtWidgets.QComboBox()
    self.device.setAccessibleName("Device")

    for text, value in (
        ("Auto", "auto"),
        ("NVIDIA GPU", "cuda"),
        ("CPU", "cpu"),
    ):
        self.device.addItem(text, value)

    self.compute = QtWidgets.QComboBox()
    self.compute.setAccessibleName("Precision")

    for text, value in (
        ("Auto", "auto"),
        ("FP16", "float16"),
        ("FP32", "float32"),
        ("INT8", "int8"),
        ("INT8 + FP16", "int8_float16"),
    ):
        self.compute.addItem(text, value)

    for index, (name, widget) in enumerate((
        ("Batch size", self.batch),
        ("Beam size", self.beam),
        ("Font size", self.font_size),
        ("Model", self.model),
        ("Device", self.device),
        ("Precision", self.compute),
    )):
        row, col = divmod(index, 3)

        advanced.addWidget(label(name), row * 2, col)
        advanced.addWidget(widget, row * 2 + 1, col)

    self.video_quality = QtWidgets.QComboBox()
    self.video_quality.setAccessibleName("Video quality")

    for name, value in (
        ("Very High", 15),
        ("Good", 23),
        ("Moderate", 28),
        ("Low", 32),
        ("Very Low", 40),
    ):
        self.video_quality.addItem(name, value)

    self.video_quality.setCurrentIndex(
        self.video_quality.findData(28)
    )

    advanced.addWidget(label("Video quality"), 4, 0, 1, 3)
    advanced.addWidget(self.video_quality, 5, 0, 1, 3)

    settings_layout.addLayout(advanced)

    # Output directory.
    output_row = QtWidgets.QHBoxLayout()
    output_info = QtWidgets.QVBoxLayout()
    output_info.setSpacing(3)

    output_info.addWidget(label("Save output"))

    self.output_label = label(
        "Same folder as the source video", "muted"
    )
    self.output_label.setWordWrap(True)

    output_info.addWidget(self.output_label)
    output_row.addLayout(output_info, 1)

    self.output_button = QtWidgets.QPushButton("Change…")
    self.output_button.clicked.connect(self._choose_output)

    output_row.addWidget(self.output_button)
    settings_layout.addLayout(output_row)

    self._update_language_availability()

    # Translation progress.
    self.progress_card = QtWidgets.QFrame()
    self.progress_card.setObjectName("card")

    progress_layout = QtWidgets.QVBoxLayout(self.progress_card)
    progress_layout.setContentsMargins(16, 14, 16, 14)
    progress_layout.setSpacing(8)

    self.progress_status = label("Preparing…", "sectionTitle")
    self.progress_status.setWordWrap(True)
    progress_layout.addWidget(self.progress_status)

    self.translation_progress = progress_bar()
    self.encoding_progress = progress_bar()

    self.translation_title = label("Translating audio")

    progress_layout.addWidget(self.translation_title)
    progress_layout.addWidget(self.translation_progress)
    progress_layout.addWidget(label("Encoding video"))
    progress_layout.addWidget(self.encoding_progress)

    # Output actions.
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

    # Generate and cancel buttons.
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

    for combo in self.findChildren(QtWidgets.QComboBox):
        combo.activated.connect(
            lambda _, box=combo:
                QtCore.QTimer.singleShot(0, box.hidePopup)
        )
        combo.setMaxVisibleItems(12)