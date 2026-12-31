import threading
import traceback

from ui.ui_common import QtCore, Signal

from core.backend import (
    CancelledError,
    Settings,
    run_translation
)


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
                self.settings,
                self.progress.emit,
                self.status.emit,
                self.cancel_event.is_set
            )

        except CancelledError:
            self.cancelled.emit()

        except Exception as exc:
            traceback.print_exc()
            self.failed.emit(str(exc))

        else:
            self.succeeded.emit(result)