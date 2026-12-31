"""Entry point: `python -m ucatch` or `ucatch`."""

import argparse
import sys
from pathlib import Path

from ucatch import __version__

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    parser = argparse.ArgumentParser(prog="ucatch", description="Streamflow in ungauged catchments")
    parser.add_argument("--version", action="version", version=f"U-CATCH PRO {__version__}")
    parser.add_argument("--check", action="store_true",
                        help="check that this computer is ready for the demo, without opening the app")
    options, qt_arguments = parser.parse_known_args()
    if options.check:
        return check(ROOT)

    from ucatch.gui.app import run  # deferred import: the core works without PySide6

    return run([sys.argv[0], *qt_arguments])


def check(root: Path) -> int:
    """Print the state of each requirement. Returns 1 if something is missing, as command line tools do."""
    from ucatch.services.setup_check import check_files, check_simulation

    def show(checks: list) -> bool:
        for item in checks:
            print(f"[{'ok' if item.ok else 'FAILED':^6}] {item.name}: {item.detail}", flush=True)
        return all(item.ok for item in checks)

    files = check_files(root)
    ready = show(files)
    if {item.name: item.ok for item in files}["Dataset"]:
        print("Simulating the demo catchment...", flush=True)
        ready = show(check_simulation(root)) and ready
    print("Ready for the demo." if ready else "Not ready yet.")
    return 0 if ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
