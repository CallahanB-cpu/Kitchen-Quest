"""Run HTTP work in a thread and deliver callbacks on the Qt UI thread."""
from PySide6.QtCore import QObject, QThread, Signal

if __package__:
    from .api_client import ApiError
else:
    from api_client import ApiError


class RequestWorker(QThread):
    def __init__(self, operation, parent):
        super().__init__(parent)
        self.operation = operation
        self.result = None
        self.error = ""

    def run(self):
        try:
            self.result = self.operation()
        except ApiError as exc:
            self.error = str(exc)
        except Exception:
            self.error = "Could not complete the request. Please try again."
        finally:
            self.operation = None


class RequestRunner(QObject):
    busy_changed = Signal(bool)
    settled = Signal()

    def __init__(self, parent):
        super().__init__(parent)
        self.worker = None

    @property
    def busy(self):
        return self.worker is not None

    def start(self, operation, success, failure):
        if self.busy:
            return False
        self.success, self.failure = success, failure
        self.worker = RequestWorker(operation, self)
        self.worker.finished.connect(self._complete)
        self.busy_changed.emit(True)
        self.worker.start()
        return True

    def _complete(self):
        worker, self.worker = self.worker, None
        success, failure = self.success, self.failure
        self.success = self.failure = None
        worker.deleteLater()
        self.busy_changed.emit(False)
        try:
            if worker.error:
                failure(worker.error)
            else:
                success(worker.result)
        finally:
            self.settled.emit()
