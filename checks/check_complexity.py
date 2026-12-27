"""Fail if a function is more complex than the quality gate allows.

Cyclomatic complexity per function is limited to 10 (code quality standard of
the software factory). Ruff measures it (rule C901); ``noqa`` has no effect
here. Functions from before the gate are listed in
``tools/complexity-exceptions.txt``: ``path::function value  # reason``.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from checks.exceptions import check

LIMIT = 10
EXCEPTIONS_FILE = Path("tools/complexity-exceptions.txt")
MESSAGE = re.compile(r"`(?P<name>.+)` is too complex \((?P<value>\d+) > \d+\)")


def parse(report: str, root: Path) -> dict[str, int]:
    """Functions above the limit from Ruff's JSON report.

    A further function of the same name in a file gets a number (``run#2``), so
    that an exception never covers more than one function.
    """
    measured: dict[str, int] = {}
    for item in json.loads(report):
        match = MESSAGE.fullmatch(item["message"])
        if match is None:
            raise ValueError(f"unexpected Ruff message: {item['message']}")
        function = f"{Path(item['filename']).relative_to(root).as_posix()}::{match['name']}"
        name, number = function, 1
        while name in measured:
            number += 1
            name = f"{function}#{number}"
        measured[name] = int(match["value"])
    return measured


def measure(root: Path) -> dict[str, int]:
    command = ["ruff", "check", "--isolated", "--ignore-noqa", "--no-cache", "--exit-zero"]
    command += ["--select", "C901", "--config", f"lint.mccabe.max-complexity={LIMIT}"]
    command += ["--output-format", "json", str(root)]
    return parse(subprocess.run(command, capture_output=True, text=True, check=True).stdout, root)


def main() -> int:
    return check(measure(Path.cwd()), LIMIT, EXCEPTIONS_FILE)


if __name__ == "__main__":
    sys.exit(main())
