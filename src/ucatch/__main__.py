"""Entry point: `python -m ucatch` or `ucatch`."""

import sys


def main() -> int:
    from ucatch.gui.app import run  # deferred import: the core works without PySide6

    return run(sys.argv)


if __name__ == "__main__":
    raise SystemExit(main())
