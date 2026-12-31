"""Work around a DLL clash on Windows that stops Qt from loading."""

from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path


def prefer_system_icu() -> None:
    """Load the ICU library of Windows before Qt asks for it.

    Anaconda ships another `icuuc.dll` without the functions that Qt needs. A virtual environment made from
    Anaconda finds that one first, and PySide6 fails with "DLL load failed while importing QtCore".
    """
    if sys.platform != "win32":
        return
    library = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32" / "icuuc.dll"
    if library.is_file():
        ctypes.WinDLL(str(library))
