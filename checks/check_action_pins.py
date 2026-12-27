"""Fail if a workflow references a third-party GitHub Action without a commit SHA.

Third-party actions must be pinned to a full 40-character commit SHA with the
version as a comment, e.g. ``actions/checkout@<sha> # v7.0.1`` (ADR-0016).
Container images (``docker://``) need a digest; local actions (``./...``) are not checked.

Usage: check_action_pins.py [files]  (default: all workflows and action.yml files)
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterator
from pathlib import Path

import yaml

from checks.repository import tracked_files

# YAML also accepts the key in quotes and with spaces before the colon.
KEY = r"""(?:uses|"uses"|'uses')\s*:(?=\s|$)"""
USES = re.compile(rf"^\s*(?:-\s+)*{KEY}(?P<value>.*)$")
VALUE = re.compile(r"^\s*(?P<ref>[^\s#]+)\s*(?:#\s*(?P<comment>\S.*))?$")
INLINE = re.compile(rf"^\s*(?:-\s+)*\{{(?:.*,)?\s*{KEY}")
PINNED = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")
DIGEST = re.compile(r"@sha256:[0-9a-f]{64}$")


def line_problems(text: str) -> list[str]:
    """References without a version comment, or written so that it cannot be checked."""
    found = []
    for number, line in enumerate(text.splitlines(), start=1):
        if INLINE.match(line):
            found.append(f"line {number}: write uses: on a line of its own")
            continue
        uses = USES.match(line)
        if not uses:
            continue
        match = VALUE.match(uses.group("value"))
        if not match:
            found.append(f"line {number}: the action must follow uses: on the same line")
            continue
        ref = match.group("ref").strip("'\"")
        if ref.startswith(("./", "docker://")):
            continue
        if PINNED.match(ref) and not match.group("comment"):
            found.append(f"line {number}: {ref} has no version comment")
    return found


def references(node: object) -> Iterator[str]:
    """Every value of a key ``uses``, however the YAML is written."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "uses" and isinstance(value, str):
                yield value
            yield from references(value)
    elif isinstance(node, list):
        for item in node:
            yield from references(item)


def unpinned(text: str) -> list[str]:
    """Actions without a commit and container images without a digest."""
    found = []
    for reference in references(yaml.safe_load(text)):
        if reference.startswith("docker://"):
            if not DIGEST.search(reference):
                found.append(f"{reference} is not pinned to a digest")
        elif not reference.startswith("./") and not PINNED.match(reference):
            found.append(f"{reference} is not pinned to a full commit SHA")
    return found


def violations(text: str) -> list[str]:
    """Return a message for every problem of a workflow or action."""
    return [*line_problems(text), *unpinned(text)]


def workflow_files() -> list[Path]:
    """Tracked workflows and actions of the repository."""
    patterns = (".github/workflows/*.yml", ".github/workflows/*.yaml")
    return [Path(p) for p in tracked_files(*patterns, "**/action.yml", "**/action.yaml")]


def main(argv: list[str]) -> int:
    files = [Path(p) for p in argv] or workflow_files()
    failed = False
    for path in files:
        for message in violations(path.read_text(encoding="utf-8")):
            print(f"{path}: {message}")
            failed = True
    if failed:
        return 1
    print(f"All third-party actions in {len(files)} file(s) are pinned to commit SHAs.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
