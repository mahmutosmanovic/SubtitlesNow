import sys

from ui.theme import create_app
from ui.main_window import MainWindow


if __name__ == "__main__":
    app = create_app()
    window = MainWindow()
    window.show()

    exec_app = getattr(app, "exec", None) or app.exec_
    sys.exit(exec_app())