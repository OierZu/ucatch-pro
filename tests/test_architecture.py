"""Fails if anyone breaks the layers (e.g. imports PySide6 from ucatch.ml)."""

import shutil
import subprocess

import pytest


@pytest.mark.skipif(shutil.which("lint-imports") is None, reason="import-linter not installed")
def test_import_contracts():
    result = subprocess.run(["lint-imports"], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout
