"""Fail if a tracked source file is longer than 300 lines.

Large files are an early sign of architecture erosion. Documentation, lock
files and data files are not checked. Files from before the gate are listed in
``tools/file-size-exceptions.txt``: ``path lines  # reason``.
"""

from __future__ import annotations

import sys
from pathlib import Path

from checks.exceptions import check
from checks.repository import tracked_files

LIMIT = 300
SUFFIXES = (".py", ".sh", ".js", ".ts", ".css", ".tf", ".tftpl", ".yml", ".yaml")
EXCEPTIONS_FILE = Path("tools/file-size-exceptions.txt")


def measure() -> dict[str, int]:
    return {
        path: len(Path(path).read_text(encoding="utf-8").splitlines())
        for path in tracked_files()
        if path.endswith(SUFFIXES)
    }


def main() -> int:
    return check(measure(), LIMIT, EXCEPTIONS_FILE)


if __name__ == "__main__":
    sys.exit(main())
