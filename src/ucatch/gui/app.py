"""Qt application startup. The only place where QApplication is created."""

from __future__ import annotations

from PySide6.QtWidgets import QApplication

from ucatch.gui.main_window import MainWindow


def run(argv: list[str]) -> int:
    app = QApplication(argv)
    app.setApplicationName("U-CATCH PRO")
    window = MainWindow()
    window.show()
    return app.exec()
