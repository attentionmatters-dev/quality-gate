"""Lists of exceptions for code from before the gate.

Each line reads ``name value  # reason``. The lists only get shorter: a listed
item must not get worse, and an entry that is no longer needed is a problem.
"""

from __future__ import annotations

import re
from pathlib import Path

ENTRY = re.compile(r"(?P<name>\S+)\s+(?P<value>\d+)\s+#\s*\S.*")


def read_exceptions(path: Path) -> dict[str, int]:
    """Parse the list; a missing file is an empty list, any other line an error."""
    exceptions: dict[str, int] = {}
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        entry = ENTRY.fullmatch(line)
        if entry is None:
            raise ValueError(f"{path}:{number}: expected 'name value  # reason': {line}")
        exceptions[entry["name"]] = int(entry["value"])
    return exceptions


def problems(measured: dict[str, int], limit: int, exceptions: dict[str, int]) -> list[str]:
    """Compare the measured values with the limit and the exceptions."""
    found = []
    for name, value in sorted(measured.items()):
        allowed = exceptions.get(name, limit)
        if value > allowed:
            found.append(f"{name}: {value} (allowed {allowed}); split it")
    for name, value in sorted(exceptions.items()):
        now = measured.get(name, 0)
        if now <= limit:
            found.append(f"{name}: no longer above {limit}; remove its exception")
        elif now < value:
            found.append(f"{name}: now {now}; lower the value of its exception")
    return found


def check(measured: dict[str, int], limit: int, path: Path) -> int:
    """Print all problems; the exit code of a check."""
    try:
        exceptions = read_exceptions(path)
    except ValueError as error:
        print(error)
        return 1
    found = problems(measured, limit, exceptions)
    for problem in found:
        print(problem)
    if found:
        return 1
    print(f"All within {limit}, except for {len(exceptions)} in {path}.")
    return 0
