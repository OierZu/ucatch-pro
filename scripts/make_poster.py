"""Prints reports/poster/poster.html to an A0 PDF with Chrome, Chromium or Edge.

Usage: python scripts/make_poster.py [output.pdf]

The figures are already in reports/poster/figures; scripts/make_figures.py draws them again.
If the browser is somewhere unusual, put its path in the BROWSER_PATH variable.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

POSTER = Path("reports/poster/poster.html")
OUTPUT = Path("reports/poster/U-CATCH_PRO_poster_A0.pdf")
NAMES = ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge", "microsoft-edge")
INSTALLED = (
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
)


def find_browser() -> str:
    candidates = [os.environ.get("BROWSER_PATH"), *map(shutil.which, NAMES),
                  *(path for path in INSTALLED if Path(path).exists())]
    for path in candidates:
        if path:
            return path
    raise SystemExit("No Chrome, Chromium or Edge found. Set BROWSER_PATH to its executable.")


def main(output: Path = OUTPUT) -> None:
    # A profile of its own: with the user's one, an open browser would swallow the command.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        command = [find_browser(), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                   f"--user-data-dir={profile}", f"--print-to-pdf={output.resolve()}"]
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            command.append("--no-sandbox")  # Chrome refuses to run as root otherwise, e.g. in Docker
        subprocess.run([*command, POSTER.resolve().as_uri()], check=True, timeout=120, capture_output=True)
    print(output)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:2]))
