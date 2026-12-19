import re
from pathlib import Path

from ui.ui_common import (
    Qt, QtGui, QtWidgets, Signal,
    ASSET_DIR, VIDEO_EXTENSIONS
)


def label(text: str, name: str = "fieldLabel") -> QtWidgets.QLabel:
    widget = QtWidgets.QLabel(text)
    widget.setObjectName(name)
    widget.setTextFormat(Qt.PlainText)
    return widget


def repolish(widget: QtWidgets.QWidget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def spin_box(minimum, maximum, value, name):
    spin = QtWidgets.QSpinBox()
    spin.setRange(minimum, maximum)
    spin.setValue(value)
    spin.setAccessibleName(name)
    return spin


def progress_bar():
    bar = QtWidgets.QProgressBar()
    bar.setRange(0, 1000)
    bar.setValue(0)
    bar.setFormat("0%")
    return bar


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

        self.icon.setPixmap(
            icon.scaled(32, 32, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )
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
            raise ValueError(
                f"Invalid color: {value}. Enter a six-digit hexadecimal color."
            )

        return "#" + rgb.upper()

    def _updated(self, *_):
        try:
            color = self.color()

            self.swatch.setStyleSheet(
                f"QPushButton {{ background: {color}; "
                "border: 1px solid #677183; "
                "border-radius: 7px; padding: 0px; }"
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

        chosen = QtWidgets.QColorDialog.getColor(
            initial, self, "Select subtitle color"
        )

        if chosen.isValid():
            self.input.setText(chosen.name().upper())