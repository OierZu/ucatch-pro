"""Base of the ViewModels that read from the shared workspace."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from PySide6.QtCore import QObject, Signal

from ucatch.core.exceptions import UCatchError
from ucatch.services.workspace_service import WorkspaceService


class ModuleViewModel(QObject):
    catchments_changed = Signal(object)      # {catchment_id: name}
    figure_changed = Signal(object)          # Figure
    table_changed = Signal(object)           # pd.DataFrame ready to display
    message = Signal(str, str)               # "success" | "info" | "error", text

    def __init__(self, workspace: WorkspaceService) -> None:
        super().__init__()
        self.workspace = workspace
        self._loaded = False

    def load(self) -> None:
        """Called every time the page is opened. After a failure it tries again."""
        if self._loaded:
            return
        with self.reported():
            self._load()
            self._loaded = True

    def _load(self) -> None:
        self.catchments_changed.emit(self.workspace.names)

    @contextmanager
    def reported(self) -> Iterator[None]:
        """Expected failures (missing files, bad input) become a message instead of a crash."""
        try:
            yield
        except (UCatchError, OSError, ValueError, KeyError) as exc:
            self.message.emit("error", str(exc))
