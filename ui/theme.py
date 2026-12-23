import sys

from ui.ui_common import QtGui, QtWidgets, ASSET_DIR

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
QComboBox {
    padding-right: 27px;
    combobox-popup: 0;
}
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

    app.setStyleSheet(
        STYLE.replace("ASSET_PATH", ASSET_DIR.as_posix())
    )

    return app