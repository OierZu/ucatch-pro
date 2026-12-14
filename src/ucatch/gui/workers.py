"""Runs long services (training, delineation) off the GUI thread."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, QRunnable, Signal


class WorkerSignals(QObject):
    progress = Signal(float, str)
    finished = Signal(object)
    failed = Signal(str)


class ServiceWorker(QRunnable):
    """Wraps a `ucatch.services` function and injects a progress callback."""

    def __init__(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> None:
        super().__init__()
        self.signals = WorkerSignals()
        self._fn, self._args, self._kwargs = fn, args, kwargs

    def run(self) -> None:
        try:
            result = self._fn(*self._args, progress=self.signals.progress.emit, **self._kwargs)
        except Exception as exc:  # noqa: BLE001 - shown to the user, never swallowed
            self.signals.failed.emit(str(exc))
        else:
            self.signals.finished.emit(result)
